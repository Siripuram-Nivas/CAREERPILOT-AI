"""RAG ingestion: discovery, cleaning, section-aware chunking, Chroma upsert.

Sources (genuine content only):
- curated project docs (docs/*.md subset listed below),
- seed-generated career/skill knowledge (from app.database.seed_data),
- optional drop-in files under backend/data/knowledge/**.{md,txt,pdf}.

Chunk ids are deterministic (sha256 of document_id + chunk index + content),
existing chunks of a document are deleted before re-adding, so re-ingestion
is idempotent and updates never duplicate.
"""

import hashlib
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.ai_engine.rag.embeddings import TfidfEmbeddings
from app.core.config import settings
from app.database.seed_data import DATA_SOURCE, SEED_VERSION, career_documents, skill_documents

logger = logging.getLogger(__name__)

COLLECTION_NAME = "careerpilot_knowledge"
BACKEND_DIR = Path(__file__).resolve().parents[3]  # backend/
PROJECT_ROOT = BACKEND_DIR.parent  # workspace root

_CURATED_DOCS = [
    ("docs/CAREER_RECOMMENDATION_DESIGN.md", "career-recommendations"),
    ("docs/SKILL_GAP_ANALYSIS_DESIGN.md", "skill-gaps"),
    ("docs/ROADMAP_GENERATION_DESIGN.md", "roadmaps"),
    ("docs/ASSESSMENT_ENGINE_DESIGN.md", "assessments"),
    ("docs/DATABASE_SCHEMA.md", "database"),
    ("docs/AUTHENTICATION_DESIGN.md", "authentication"),
    ("docs/STUDENT_PROFILE_DESIGN.md", "profiles"),
    ("docs/RAG_DESIGN.md", "rag"),
]

_SECRET_LINE = re.compile(r"(?i)(password\s*[:=]|secret\s*[:=]|api[_-]?key\s*[:=]|mongodb(\+srv)?://|bearer\s+[A-Za-z0-9._-]{10,})")
_HEADING = re.compile(r"^(#{1,3})\s+(.+)$", re.M)


def _clean(text: str) -> str:
    lines = [ln for ln in text.splitlines() if not _SECRET_LINE.search(ln)]
    return "\n".join(lines).strip()


def _doc_id(source_path: str, content: str, version: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", source_path.lower()).strip("-")[:60]
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()[:10]
    return f"{slug}-{digest}-v{version}"


def _sections(text: str) -> List[Tuple[str, str]]:
    """Split markdown into (section_title, body) preserving headings."""
    parts = re.split(r"(?m)^(?=#{1,3}\s)", text)
    out = []
    for part in parts:
        m = _HEADING.match(part.strip())
        title = m.group(2).strip() if m else "Introduction"
        out.append((title, part.strip()))
    return [(t, b) for t, b in out if b]


def _extract_pdf(path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def discover_sources() -> List[Dict[str, Any]]:
    """Return [{text, title, source_type, source_path, category, version}]."""
    sources: List[Dict[str, Any]] = []

    for rel, category in _CURATED_DOCS:
        path = PROJECT_ROOT / rel
        if path.exists() and path.suffix.lower() in {".md", ".txt"}:
            sources.append({
                "text": path.read_text(encoding="utf-8", errors="ignore"),
                "title": path.stem.replace("_", " ").title(),
                "source_type": "project_doc",
                "source_path": rel,
                "category": category,
                "version": "1",
            })

    drop_dir = BACKEND_DIR / "data" / "knowledge"
    if drop_dir.exists():
        for path in sorted(drop_dir.rglob("*")):
            if path.is_dir() or path.name.lower() == "readme.md":
                continue
            try:
                if path.suffix.lower() == ".pdf":
                    text = _extract_pdf(path)
                elif path.suffix.lower() in {".md", ".txt"}:
                    text = path.read_text(encoding="utf-8", errors="ignore")
                else:
                    continue
            except Exception as exc:
                logger.warning("RAG ingest skipped unreadable file %s (%s)", path.name, type(exc).__name__)
                continue
            sources.append({
                "text": text,
                "title": path.stem.replace("_", " ").replace("-", " ").title(),
                "source_type": "drop_in",
                "source_path": str(path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
                "category": "knowledge",
                "version": "1",
            })

    # Seed-generated career/skill knowledge (genuine knowledge-base content).
    for career in career_documents():
        lines = [f"# {career['title']}", "", career.get("description", ""), "", "## Required skills"]
        for req in career.get("required_skills", []):
            lines.append(
                f"- {req['name']} ({req['skill_id']}): reach {req['required_proficiency']}, "
                f"weight {req['weight']}, prerequisites: {', '.join(req.get('prerequisites') or []) or 'none'}"
            )
        lines += ["", "## Learning tasks"]
        for task in career.get("learning_tasks", []):
            lines.append(f"- {task['title']}: {task['description']} (about {task['estimated_hours']} hours)")
        if career.get("suggested_projects"):
            lines += ["", "## Suggested projects"] + [f"- {p}" for p in career["suggested_projects"]]
        sources.append({
            "text": "\n".join(lines),
            "title": career.get("title", career["career_id"]),
            "source_type": "seed_career",
            "source_path": f"seed:careers/{career['career_id']}",
            "category": "career",
            "version": SEED_VERSION,
        })

    for skill in skill_documents():
        lines = [
            f"# {skill['name']}",
            "",
            skill.get("description", ""),
            "",
            f"Category: {skill.get('category', '')}. Difficulty weight: {skill.get('difficulty_weight', '')}.",
            f"Prerequisite skills: {', '.join(skill.get('prerequisite_skills') or []) or 'none'}.",
            "",
            "## Proficiency levels",
        ]
        for level, desc in (skill.get("proficiency_levels") or {}).items():
            lines.append(f"- {level}: {desc}")
        sources.append({
            "text": "\n".join(lines),
            "title": skill.get("name", skill["skill_id"]),
            "source_type": "seed_skill",
            "source_path": f"seed:skills/{skill['skill_id']}",
            "category": "skill",
            "version": SEED_VERSION,
        })

    return sources


def chunk_source(source: Dict[str, Any]) -> List[Document]:
    text = _clean(source["text"])
    if not text:
        return []
    document_id = _doc_id(source["source_path"], text, str(source.get("version", "1")))
    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
    docs: List[Document] = []
    index = 0
    for section_title, body in _sections(text):
        for chunk in splitter.split_text(body):
            chunk = chunk.strip()
            if len(chunk) < 40:
                continue
            chunk_id = hashlib.sha256(f"{document_id}|{index}|{chunk}".encode()).hexdigest()[:24]
            docs.append(Document(
                page_content=chunk,
                metadata={
                    "document_id": document_id,
                    "chunk_id": chunk_id,
                    "title": source["title"],
                    "source_type": source["source_type"],
                    "source_path": source["source_path"],
                    "category": source.get("category", "knowledge"),
                    "section": section_title[:120],
                    "version": str(source.get("version", "1")),
                    "chunk_index": index,
                },
            ))
            index += 1
    return docs


def get_persist_dir() -> Path:
    raw = settings.CHROMA_PERSIST_DIRECTORY or "./chroma_db"
    path = Path(raw)
    if not path.is_absolute():
        path = BACKEND_DIR / path if not str(raw).startswith("backend") else PROJECT_ROOT / path
    path.mkdir(parents=True, exist_ok=True)
    return path


_store_cache: Dict[str, Any] = {}


def get_vector_store(embedding: Optional[TfidfEmbeddings] = None) -> Chroma:
    persist = str(get_persist_dir())
    key = persist
    if key in _store_cache and embedding is None:
        return _store_cache[key]
    emb = embedding or TfidfEmbeddings.load(get_persist_dir() / "tfidf_vectorizer.pkl") or TfidfEmbeddings()
    store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=emb,
        persist_directory=persist,
        collection_metadata={"hnsw:space": "cosine"},
    )
    _store_cache[key] = store
    return store


def reset_store_cache() -> None:
    _store_cache.clear()


def ingest_all(persist_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Discover, chunk, embed and upsert all sources. Idempotent per document."""
    if persist_dir is not None:
        # Test/manual override: temporarily point the configured dir there.
        original = settings.CHROMA_PERSIST_DIRECTORY
        settings.CHROMA_PERSIST_DIRECTORY = str(persist_dir)
        reset_store_cache()
        try:
            return ingest_all()
        finally:
            settings.CHROMA_PERSIST_DIRECTORY = original
            reset_store_cache()

    sources = discover_sources()
    all_chunks: List[Document] = []
    per_doc: Dict[str, List[Document]] = {}
    for source in sources:
        chunks = chunk_source(source)
        if chunks:
            doc_id = chunks[0].metadata["document_id"]
            per_doc[doc_id] = chunks
            all_chunks.extend(chunks)

    if not all_chunks:
        return {"documents": 0, "chunks": 0, "sources": len(sources), "data_source_note": DATA_SOURCE}

    embeddings = TfidfEmbeddings()
    embeddings.fit([d.page_content for d in all_chunks])
    embeddings.persist(get_persist_dir() / "tfidf_vectorizer.pkl")
    store = get_vector_store(embeddings)

    for doc_id, chunks in per_doc.items():
        try:
            store._collection.delete(where={"document_id": doc_id})
        except Exception:
            pass
        store.add_documents(
            documents=chunks,
            ids=[c.metadata["chunk_id"] for c in chunks],
        )

    return {
        "documents": len(per_doc),
        "chunks": len(all_chunks),
        "sources": len(sources),
        "collection": COLLECTION_NAME,
        "persist_directory": str(get_persist_dir()),
        "embedding_provider": embeddings.provider_name,
    }


def index_stats() -> Dict[str, Any]:
    try:
        store = get_vector_store()
        count = store._collection.count()
    except Exception:
        return {"chunks": 0, "documents": 0, "collection": COLLECTION_NAME}
    docs = set()
    try:
        data = store._collection.get(include=["metadatas"])
        for meta in data.get("metadatas") or []:
            if meta and meta.get("document_id"):
                docs.add(meta["document_id"])
    except Exception:
        pass
    return {"chunks": int(count), "documents": len(docs), "collection": COLLECTION_NAME}


if __name__ == "__main__":
    import json as _json

    print(_json.dumps(ingest_all(), indent=2))
