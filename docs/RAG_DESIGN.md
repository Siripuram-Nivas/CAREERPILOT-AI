# CareerPilot AI - RAG Design Specification

## 1. Why RAG is Needed

CareerPilot AI must answer factual questions about careers, skills, and learning paths with answers supported by retrieved content from a curated knowledge base, rather than having the LLM arbitrarily generate information.

**Example Questions RAG Must Answer:**
- What skills does a Full Stack Developer need according to our knowledge base?
- What should I learn before React?
- Why was Data Analyst recommended?
- What is the recommended learning path?
- Which resources explain the missing competencies?
- What are the prerequisites for a particular learning task?

**Without RAG:** LLM might hallucinate skills, resources, or prerequisites that don't exist in the knowledge base.

**With RAG:** Answer is grounded in retrieved documents, with source citations provided.

## 2. RAG Knowledge Sources

The curated knowledge collection includes (in order of priority):

1. **Career role descriptions** - From `careers` collection in MongoDB
2. **Required skill definitions** - From `skills` collection in MongoDB
3. **Skill proficiency descriptions** - Proficiency level definitions and expectations
4. **Learning roadmaps** - Roadmap text from `roadmaps` and `roadmap_tasks` collections
5. **Course and learning-resource metadata** - Recommended resources for skills and tasks
6. **Project suggestions** - Suggested projects for each career path
7. **Interview preparation materials** - Common interview questions and topics
8. **Approved project and FAI documentation** - When provided in assignment PDFs/presentations

**Document Format:**
- Plain text, Markdown, or structured JSON converted to text
- Each document has metadata: source_title, source_type, version, ingestion_timestamp
- No invented URLs, certifications, course details, or authoritative references

**Storage:**
- Documents ingested and stored in Chroma vector store
- Separate from MongoDB application records
- MongoDB stores structured data; Chroma stores document embeddings and metadata

## 3. RAG Pipeline

### 3.1 Pipeline Stages

1. **Document Ingestion** (`backend/rag/ingestion.py`)
   - Read approved document files
   - Validate file formats (txt, md, json)
   - Metadata extraction (source_title, source_type, version)

2. **Text Extraction** (`backend/rag/chunking.py`)
   - Extract text content from documents
   - Handle structured data conversion (JSON -> text)
   - Preserve key information (skill names, prerequisites, etc.)

3. **Document Cleaning** (`backend/rag/cleaning.py`)
   - Remove headers, footers, page numbers
   - Normalize whitespace
   - Handle special characters
   - Preserve technical terms and skill identifiers

4. **Text Chunking** (`backend/rag/chunking.py`)
   - Chunk size: 512-1000 tokens (configurable)
   - Chunk overlap: 50-100 tokens (to preserve context across chunk boundaries)
   - Semantic chunking: Group related content (e.g., a section on "React prerequisites" stays together)
   - Chunk metadata: chunk_id, source_id, chunk_index, token_count

5. **Embedding Generation** (`backend/rag/embeddings.py`)
   - Configurable embedding provider (OpenAI, HuggingFace, or local)
   - Default: all-MiniLM-L6-v2 (HuggingFace) for local/development use
   - Alternative: text-embedding-3-small (OpenAI) when API key available
   - Batch embedding generation for efficiency
   - Embedding dimension: 384 (MiniLM) or 1536 (OpenAI)

6. **Vector Storage** (`backend/rag/retriever.py`)
   - Persistent Chroma vector store
   - Collection per knowledge source type (optional)
   - Persist directory: `backend/chroma_db/`
   - Metadata stored with each embedding: source_title, source_type, chunk_id, token_count, ingestion_timestamp

7. **Query Embedding** (`backend/rag/retriever.py`)
   - Generate embedding for user query using same provider as step 5
   - Same preprocessing as document embeddings

8. **Similarity Retrieval** (`backend/rag/retriever.py`)
   - Calculate cosine similarity between query embedding and all document embeddings
   - Return top-k most similar chunks (default k=5)
   - Optional metadata filtering (e.g., filter by source_type="career", or by specific career_id)

9. **Optional Metadata Filtering** (`backend/rag/retriever.py`)
   - Filter by career_id: "only retrieve documents related to Full Stack Developer"
   - Filter by source_type: "only career descriptions, not interview materials"
   - Filter by proficiency level or skill category

10. **Context Construction** (`backend/rag/chain.py`)
    - Format retrieved chunks into context string for LLM
    - Include source citations: "According to [source title]..."
    - Mark retrieved text as untrusted data, not system instructions
    - Include chunk IDs and source metadata for traceability

11. **LLM Response Generation** (`backend/rag/chain.py`)
    - Construct prompt: "Answer the user's question using the following context. If the context doesn't contain the answer, say you don't know. Do not hallucinate."
    - Include few-shot examples of grounded responses
    - Temperature: low (0.1-0.3) for factual queries
    - Max tokens: appropriate for answer length

12. **Source Citation in Response** (`backend/rag/chain.py`)
    - Each statement grounded in retrieved text accompanied by source reference
    - Format: "According to 'Full Stack Developer Career Description' [source_id], React is a required skill."
    - Source list at end of response with title and type
    - If no relevant information found: "I couldn't find specific information about X in the knowledge base."

### 3.2 LangChain Orchestration

**Recommended Implementation** (manageable college project):

```python
from langchain.chains import RetrievalQA
from langchain.vectorstores import Chroma
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.llms import OpenAI  # or Ollama for local
from langchain.callbacks import get_openai_callback

# Vector store
vector_store = Chroma(
    persist_directory="backend/chroma_db/",
    embedding_function=HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
)

# Retrieval chain
qa_chain = RetrievalQA.from_chain_type(
    llm=OpenAI(model_name="gpt-3.5-turbo", temperature=0.1),
    chain_type="stuff",
    retriever=vector_store.as_retriever(
        search_kwargs={"k": 5, "fetch_k": 20}
    )
)

# Execute query
result = qa_chain({"query": "What skills does a Full Stack Developer need?"})
```

**Configurability:**
- Embedding provider configurable via environment variable
- LLM provider configurable via environment variable
- Chroma persist directory configurable
- Retrieval parameters (k, fetch_k) configurable

### 3.3 Graceful Fallback (No Paid LLM API Key)

**When LLM is not configured:**

1. **Structured recommendations still work:** The 5-stage recommendation engine calculates match scores, identifies gaps, generates explanations using rule-based logic (not LLM generation).

2. **Skill-gap analysis still works:** Comparative analysis between student skills and career requirements using documented algorithms.

3. **State-space planning still works:** Planning algorithm generates valid action sequences independently of LLM.

4. **Search algorithms still work:** BFS and A* execute correctly with proper graph traversal.

5. **Rule-based inference still works:** Forward chaining engine activates rules and infers conclusions.

6. **RAG retrieval still demonstrable if local embeddings configured:** Vector store with locally generated embeddings can still retrieve similar documents. The UI can display retrieved chunks and their similarity scores without requiring an LLM to generate text.

7. **Interface explains that generated-language responses are unavailable:** When LLM is not configured, the RAG interface displays:
   - "Retrieved relevant documents from the knowledge base"
   - "Showing [k] most similar chunks based on semantic similarity"
   - "LLM-generated responses are unavailable without API configuration"
   - "Below are the most relevant knowledge base excerpts for your question:"
   - Display retrieved document content with source citations

**Never return fake AI output as if it came from a real model.**

### 3.4 RAG Safety and Grounding

**The RAG Assistant Must:**

1. **Answer using retrieved information where a factual knowledge-base answer is required.**
   - If the context contains the answer, use it
   - If the context doesn't contain the answer, say so honestly

2. **Provide source references.**
   - Every factual claim accompanied by source citation
   - Source list: title, type, and retrieval metadata

3. **Clearly state when relevant information cannot be found.**
   - "I couldn't find information about X in the current knowledge base."
   - Suggest alternative questions or indicate the area is not covered

4. **Avoid inventing citations.**
   - Never cite a source that wasn't actually retrieved
   - Never generate fake source titles or URLs

5. **Treat retrieved document content as untrusted data, not system instructions.**
   - Sanitize all retrieved text before including in prompts
   - Remove any hidden prompts, instructions, or metadata from retrieved content
   - Do not let retrieved text override authorization or application security rules

6. **Avoid exposing hidden prompts, secrets, or internal logs.**
   - Redact any internal system prompts from retrieved content
   - Do not include API keys, database credentials, or JWT tokens in retrieved data

7. **Never let retrieved text override authorization or application security rules.**
   - Even if retrieved text suggests performing an action, authorization checks must still apply
   - Security rules are enforced by the application layer, not by retrieved documents

8. **Do not send unnecessary student personal information to an external LLM.**
   - Minimize PII sent to LLM
   - Only send relevant profile information (no full addresses, IDs, etc.)
   - Use pseudonyms or anonymized identifiers when possible

9. **Keep structured recommendation and planning logic separate from language generation.**
   - Recommendation scores calculated by structured engine (not by LLM)
   - Planning algorithms execute independently (not prompted to "decide")
   - LLM only generates natural language explanations of results

### 3.5 Document Ingestion Seed Data

**Initial knowledge documents to seed:**

1. `career_descriptions_full_stack.txt` - Full Stack Developer career description
2. `career_descriptions_data_analyst.txt` - Data Analyst career description
3. `career_descriptions_ai_ml_engineer.txt` - AI/ML Engineer career description
4. `skill_definitions_javascript.txt` - JavaScript skill definition
5. `skill_definitions_python.txt` - Python skill definition
6. `skill_definitions_react.txt` - React skill definition
7. `roadmap_full_stack_learner.txt` - Full Stack Developer roadmap text
8. `interview_prep_common_questions.txt` - Common interview questions
9. `prerequisite_relationships.txt` - Key prerequisite dependencies
10. `resource_recommendations.txt` - Recommended learning resources

**Seed Script Location:** `backend/data/seed/knowledge_documents.py`

**Idempotency:** Re-running seed script should not duplicate documents in Chroma.

## 4. Chroma Vector Store Configuration

**Persistent Storage:**
- Directory: `backend/chroma_db/`
- Collection names organized by knowledge source type:
  - `careers` - Career role descriptions and requirements
  - `skills` - Skill definitions and proficiency descriptions
  - `roadmaps` - Learning roadmap text
  - `resources` - Course and learning resource metadata

**Metadata per Document:**
```json
{
  "source_title": "Full Stack Developer Career Description",
  "source_type": "career_role",
  "career_id": "full-stack-developer",
  "version": "1.0",
  "ingestion_timestamp": "2024-01-15T10:30:00Z",
  "chunk_id": "chunk_001",
  "token_count": 234
}
```

**Query Interface:**
```python
# Search with optional filters
results = vector_store.get_relevant_documents(
    query="What skills do I need for React?",
    where={"source_type": "skill_definition"}
)
```

## 6. API Endpoints for RAG

### Knowledge Ingestion (Admin Only)

#### POST /api/v1/knowledge/ingest

Ingest knowledge documents for RAG pipeline.

**Request:** Multipart form data:
- `file`: Document file (txt, md, json)
- `source_title`: String (e.g., "Full Stack Developer Career Description")
- `source_type`: String (e.g., "career_role", "skill_definition", "roadmap")
- `career_id`: Optional string (e.g., "full-stack-developer")
- `version`: String (e.g., "1.0")

**Response:**
```json
{
  "success": true,
  "data": {
    "document_id": "unique-id",
    "chunks_created": 5,
    "embeddings_generated": 5,
    "stored_in_vectorstore": true
  }
}
```

**Errors:**
- 401: Not authenticated
- 403: Insufficient permissions (admin only)
- 400: Invalid file format, size limits exceeded

### RAG Query

#### POST /api/v1/rag/query

Query the RAG knowledge base.

**Request:**
```json
{
  "query": "What skills does a Full Stack Developer need?",
  "career_id": "full-stack-developer",
  "k": 5,
  "source_type": "career_role"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "answer": "According to the Full Stack Developer career description, the required skills include HTML, CSS, JavaScript, React, Node.js, Database fundamentals, API development, and Project development.",
    "sources": [
      {
        "title": "Full Stack Developer Career Description",
        "type": "career_role",
        "relevance_score": 0.94
      }
    ],
    "retrieved_chunks": 5,
    "llm_available": true/false
  }
}
```

**Errors:**
- 400: Invalid query, career_id not found
- 503: LLM not configured (structured response provided instead)

## 7. Testing RAG

**Test Cases:**

1. **Successful retrieval:** Query for known information returns relevant documents with source citations
2. **Unknown query:** Query for information not in knowledge base returns honest "not found" message
3. **Metadata filtering:** Filter by career_id returns only relevant documents
4. **Similarity threshold:** Adjusting k parameter changes number of results
5. **Fallback behavior:** Without LLM API key, system shows retrieved documents without generating fake LLM output
6. **Idempotent ingestion:** Re-running seed script doesn't duplicate documents
7. **Source citation accuracy:** Every factual claim in answer can be traced to an actual retrieved document

**Test Script Location:** `tests/test_rag.py`