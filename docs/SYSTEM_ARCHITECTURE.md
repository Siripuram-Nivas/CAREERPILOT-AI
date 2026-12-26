# CareerPilot AI - System Architecture

## 1. Overview

The system follows a modular full-stack architecture with separate backend and frontend components, integrating AI algorithms, RAG pipeline, and traditional web application functionality.

## 2. High-Level Architecture

```
+----------------------+         +----------------------+
|  React Frontend      | <-----> |  FastAPI Backend     |
|  (Vite + Tailwind)   |         |  (Python + Pydantic) |
+----------------------+         +----------------------+
        |                               |
        |   REST API (JSON)             |
        |   WebSockets (optional)       |
        +------------------------>       |
                                          v
+----------------------+         +----------------------+
|  MongoDB Database    |         |  Chroma Vector Store |
|  (Structured Data)   |         |  (Embeddings + Metadata)|
+----------------------+         +----------------------+
```

## 3. Component Diagram

### 3.1 Backend Modules

```
backend/app/
    main.py          # Application entry point, FastAPI setup
    config.py        # Environment configuration, settings
    database/        # MongoDB connection and operations
        connection.py  # MongoDB client setup
        schemas.py   # Database schema definitions
    api/             # REST API routes
        v1/
            auth.py      # Registration, login, logout
            users.py     # Profile CRUD operations
            careers.py   # Career knowledge base queries
            recommendations.py # Recommendation engine
            skill_gaps.py  # Skill gap analysis
            roadmaps.py    # Roadmap generation and tasks
            assessments.py # Assessment management
            progress.py    # Progress tracking
            ai_coach.py      # AI Coach agent
            ai_lab.py        # AI Lab demonstrations
    models/          # Pydantic data models
        user.py      # User authentication model
        profile.py   # Student profile model
        career.py    # Career knowledge model
    services/        # Business logic services
        recommendation_engine.py  # 5-stage recommendation
        skill_gap_service.py      # Gap analysis service
        roadmap_service.py        # Roadmap generation
        planning_service.py       # State-space planner
        bayesian_service.py       # Bayesian reasoning
        ml_service.py             # ML career classifier
        rag_service.py            # RAG pipeline
    middleware/      # FastAPI middleware
        auth.py    # JWT validation
        logging.py # Structured logging
    core/          # Core utilities
        security.py  # Password hashing, token generation
        exceptions.py  # Custom exceptions
    ai_engine/     # Independent AI modules
        agent.py         # Module I: Career Coach Agent
        search/          # Modules II-III: BFS, A*
            bfs.py
            astar.py
        planning/        # Module VII: State-space planner
            state_planner.py
        reasoning/       # Module V: Inference engine
            inference_engine.py
        knowledge/       # Module VI: Knowledge base
            knowledge_base.py
        uncertainty/     # Module VIII: Bayesian reasoning
            bayesian_network.py
        learning/        # Module IX: Learning agent
            career_classifier.py
    rag/           # RAG pipeline (Section 6)
        ingestion.py
        chunking.py
        embeddings.py
        retriever.py
        chain.py
    data/          # Seed data and knowledge base
        seed/
        knowledge_base/
```

### 3.2 Frontend Modules

```
frontend/src/
    app/           # Root application component
    components/    # Reusable UI components
        layout/      # Sidebar, header layout
            sidebar.tsx
            layout.tsx
        common/      # Buttons, inputs, cards
        dashboard/   # Dashboard widgets
        career/      # Career discovery components
        skills/      # Skill gap visualization
        roadmap/     # Learning roadmap components
        assessments/ # Assessment components
        ai/          # AI Coach chat interface
        charts/      # Recharts-based charts
    pages/         # Page-level components
        Login/
        Register/
        Dashboard/
        Profile/
        CareerDiscovery/
        Recommendations/
        SkillGap/
        Roadmap/
        PlacementPrep/
        Analytics/
        CareerCoach/
        AILab/
        Settings/
    services/      # API client service
    hooks/         # Custom React hooks (useAuth, useProgress, etc.)
    context/       # React context (AuthContext, ProfileContext)
    utils/         # Utility functions
    styles/        # Design tokens and themes
    routes/        # Route definitions
```

## 4. Data Flow Architecture

### 4.1 Authentication Flow

1. Student registers or logs in via `POST /api/v1/auth/register` or `POST /api/v1/auth/login`
2. Backend validates credentials, hashes password, generates JWT
3. JWT returned to frontend, stored in memory or secure http-only cookie
4. Subsequent requests include JWT in Authorization header
5. Backend middleware validates JWT, extracts user ID, attaches to request context

### 4.2 Recommendation Flow

1. Frontend calls `POST /api/v1/recommendations` with target preferences
2. Backend middleware authenticates request, resolves student from JWT
3. Recommendation engine (Stage 1-5) processes:
   - Stage 1: Retrieve student profile and career info from MongoDB
   - Stage 2: Rule-based skill matching with documented scoring
   - Stage 3: Prerequisite analysis
   - Stage 4: RAG retrieval of career knowledge
   - Stage 5: Explainability with evidence
4. Recommendation result returned to frontend
5. Analysis logged in `recommendation_history` and `ai_execution_logs`

### 4.3 RAG Flow

1. Document ingestion adds career knowledge documents
2. Documents are cleaned, chunked, and embedded
3. Embeddings stored in Chroma vector store
4. User query generates embedding, similarity search retrieves top-k documents
5. Retrieved documents provide context for LLM response generation
6. Source citations included in response

### 4.4 Planning Flow

1. Student's current state loaded from MongoDB (competencies, completed tasks)
2. Goal state defined for target career
3. State-space planner generates valid action sequences
4. Preconditions checked for each action
5. Valid sequence returned with explanations
6. Student progresses through actions, state updated in MongoDB

## 5. AI Module Integration

Each AI module (I-IX) is implemented as an independent, testable service in `backend/ai_engine/`. Modules communicate through well-defined interfaces and share the central knowledge base in MongoDB. The modules are invoked through the `ai_lab` API endpoints.

## 6. Technology Stack Summary

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Frontend | React.js, Vite | UI framework, build tool |
| Frontend CSS | Tailwind CSS | Styling, responsive design |
| Frontend Icons | Lucide React | Navigation icons |
| Frontend Charts | Recharts | Data visualization |
| Frontend Routing | React Router | Navigation |
| Backend | Python 3.11+ | Runtime |
| Backend Framework | FastAPI | API framework |
| Data Validation | Pydantic | Schema validation |
| API Docs | OpenAPI/Swagger | Documentation |
| Database | MongoDB | Structured application data |
| Vector Store | Chroma | Embeddings and similarity search |
| AI/ML | scikit-learn | ML demonstration |
| AI Orchestration | LangChain | RAG pipeline |
| Authentication | JWT | Session management |
| Logging | Python structlog | Structured logs |

## 7. Deployment Architecture

**Development:**
- Frontend: Vite dev server on port 5173
- Backend: Uvicorn/FastAPI on port 8000
- MongoDB: Local or MongoDB Atlas
- Chroma: Persistent local storage

**Production:**
- Containerized with Docker (when compatible)
- Environment-based configuration
- Separate MongoDB and Chroma instances
- Optional LangSmith tracing behind feature flag
- SSL/TLS for HTTPS connections