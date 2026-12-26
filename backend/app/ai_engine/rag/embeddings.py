"""TF-IDF embedding provider (configurable, deterministic, no downloads).

The same fitted vectorizer is used for indexing and querying (persisted via
pickle next to the Chroma store). Cosine similarity over TF-IDF vectors is
the retrieval metric (Chroma collection configured with hnsw:space=cosine).
Swap this class for a remote provider (e.g. OpenAI embeddings) without
changing callers — both index and query paths go through this interface.
"""

import logging
import pickle
import threading
from pathlib import Path
from typing import List, Optional

from langchain_core.embeddings import Embeddings
from sklearn.feature_extraction.text import TfidfVectorizer

logger = logging.getLogger(__name__)


class TfidfEmbeddings(Embeddings):
    provider_name = "tfidf"

    def __init__(self, max_features: int = 4000):
        self.vectorizer = TfidfVectorizer(
            max_features=max_features,
            ngram_range=(1, 2),
            sublinear_tf=True,
            lowercase=True,
            stop_words="english",
        )
        self._fitted = False
        self._lock = threading.Lock()

    # -- fitting ---------------------------------------------------------
    def fit(self, texts: List[str]) -> None:
        with self._lock:
            clean = [t or " " for t in texts] or ["empty"]
            self.vectorizer.fit(clean)
            self._fitted = True

    def persist(self, path: Path) -> None:
        with self._lock:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "wb") as fh:
                pickle.dump(self.vectorizer, fh)

    @classmethod
    def load(cls, path: Path) -> Optional["TfidfEmbeddings"]:
        try:
            with open(path, "rb") as fh:
                vectorizer = pickle.load(fh)
        except Exception:
            return None
        emb = cls()
        emb.vectorizer = vectorizer
        emb._fitted = True
        return emb

    # -- Embeddings interface -------------------------------------------
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        clean = [t or " " for t in texts]
        if not self._fitted:
            self.fit(clean)
        matrix = self.vectorizer.transform(clean)
        return matrix.toarray().tolist()

    def embed_query(self, text: str) -> List[float]:
        if not self._fitted:
            self.fit([text])
        return self.vectorizer.transform([text or " "]).toarray().tolist()[0]
