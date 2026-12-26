# CareerPilot AI - Software Requirements Specification

## 1. Introduction

### 1.1 Purpose

This document specifies the functional and non-functional requirements for the CareerPilot AI system, an intelligent career guidance platform for college students.

### 1.2 Scope

The system provides AI-powered career recommendations, skill gap analysis, personalized learning roadmaps, state-space planning, and placement preparation support.

### 1.3 User Classes

- **Student:** Registered users who can create profiles, receive recommendations, track progress, and generate roadmaps.
- **System:** Provides AI algorithms, RAG pipeline, and analytical services.

### 1.4 Constraints

- Must use the approved UI/UX design system (forest green, mint, fixed sidebar)
- Must implement all AI modules from the Fundamentals of Artificial Intelligence syllabus
- Must use MongoDB for structured data and Chroma for vector embeddings
- Must implement proper authentication and authorization
- Must maintain data privacy and security

## 2. Functional Requirements

### 2.1 Authentication (Section 4.1)

- Student registration with email validation
- Login/logout with JWT-based authentication
- Password hashing (never store plaintext)
- Protected routes and user session handling
- Input validation and appropriate authentication errors

### 2.2 Student Dashboard (Section 4.2)

- Personalized welcome message
- Career readiness indicator calculated from database records
- Top career matches with match scores
- Skill development overview from actual database records
- Learning roadmap summary
- Weekly progress from completed tasks
- Completed learning tasks
- Upcoming tasks
- AI-generated recommendations calculated from profile data

### 2.3 Student Profile (Section 4.3)

**Collection Fields:**
- Full name (string, required)
- Email (string, required, unique)
- Education level (enum: undergrad, grad, etc.)
- College and academic branch (string)
- Current academic year (integer 1-4)
- Technical skills (array of strings)
- Skill proficiency levels (map of skill -> proficiency enum)
- Programming languages (array of strings)
- Interests (array of strings)
- Projects (array of project objects with title, description, technologies)
- Certifications (array of strings)
- Career preferences (array of strings)
- Available learning hours per week (integer, min 1, max 40)
- Learning preferences (enum: visual, reading, practical, etc.)
- Assessment results (array of assessment objects)

**Validation:**
- Required fields validation
- Email format validation
- Proficiency levels must be one of: beginner, intermediate, advanced, unknown
- Available hours must be between 1-40

### 2.4 Career Discovery (Section 4.4)

**Career Knowledge Base:**
- Career title (string)
- Career description (text)
- Required skills (array of skill objects with name, proficiency, prerequisites)
- Preferred skills (array of strings)
- Skill proficiency expectations (map)
- Learning prerequisites (array of skill/ task IDs)
- Recommended learning resources (array of resource objects)
- Suggested projects (array of project titles)
- Assessment requirements (array of assessment types)

**Initial Supported Careers:**
1. Full Stack Developer
2. Data Analyst
3. AI/ML Engineer

**Labeling:** Initial career catalog is an editable educational knowledge base, not universal industry standards.

### 2.5 AI Career Recommendations (Section 4.5)

**Input:** Authenticated student profile and assessment context.

**Output Structure:**
```json
{
  "recommendations": [
    {
      "career_id": "string",
      "career_title": "string",
      "match_score": "number (0-100)",
      "matched_skills": ["string"],
      "missing_skills": ["string"],
      "explanation": "string (evidence-based)",
      "supporting_sources": ["string"]
    }
  ],
  "analysis_id": "unique-analysis-id"
}
```

**Recommendation Architecture (5 Stages):**

**Stage 1 — Structured Profile Analysis:** Retrieve student and career info from MongoDB.

**Stage 2 — Rule-based Skill Matching:** Compare student competencies with career requirements using documented scoring algorithm.

Formula: `Skill Match = Weighted matched competency score / Total required competency weight`

Normalize to 0-100 score. Distinguish unknown, unassessed, and confirmed beginner-level skills.

**Stage 3 — Prerequisite Analysis:** Identify skills and learning dependencies.

**Stage 4 — RAG-based Knowledge Retrieval:** Retrieve relevant career information, learning resources, and supporting documentation.

**Stage 5 — Explainability:** Show why a career was recommended, which profile evidence was used, and which skills are missing.

**Constraints:**
- Numerical recommendation must be calculated by structured engine
- LLM can explain result using retrieved evidence
- Do not let LLM arbitrarily generate or alter numerical match scores

### 2.6 Skill Gap Analysis (Section 4.6)

For each skill, display:
- Current proficiency (from student profile)
- Required proficiency (from career knowledge base)
- Gap (calculated difference)
- Priority (high/medium/low based on importance and gap size)
- Prerequisite dependencies
- Recommended learning task

Support unknown proficiency separately from measured proficiency.

### 2.7 Personalized Learning Roadmap (Section 4.7)

**Input:** Target career, existing skills, missing skills, prerequisites, available weekly hours, learning progress.

**Output:** Sequence of learning tasks with:
- Task title
- Description
- Required skills
- Estimated learning duration
- Prerequisites
- Priority
- Completion status
- Recommended resources

**Example Full Stack Developer Roadmap:**
JavaScript Fundamentals → React → Backend Development → Databases → Full Stack Project → Interview Preparation

**Task Completion:** Students can mark tasks complete, which recalculates student state and updates roadmap.

### 2.8 AI Engine Modules (Section 5)

All nine modules from the Fundamentals of Artificial Intelligence syllabus must be implemented:

**Module I — Introduction to AI:** Career Coach Agent with definitions of agent, environment, sensors, actions, goals, performance measures.

**Module II — Uninformed Search:** BFS on career learning graph. Demonstrate initial state, goal state, search space, node expansion, search path, search result.

**Module III — Informed Search:** A* search on learning roadmap graph. f(n) = g(n) + h(n) where g(n) = cost accumulated, h(n) = estimated remaining cost. Documented heuristic.

**Module IV — Optimal Decisions in Games:** Game decision-making with minimax, alpha-beta pruning as per syllabus. Separate demonstration from main career recommendation logic.

**Module V — Inferences:** Rule-based inference engine with forward chaining. Example rules about skill readiness. Show facts, activated rules, inferred conclusions, explanation.

**Module VI — Knowledge Representation and Reasoning:** Structured career knowledge base with careers, skills, prerequisites, learning tasks, relationships, rules. Reasoning engine returns traceable evidence.

**Module VII — Planning:** State-space planning using career roadmap. Initial state, goal state, actions, preconditions, effects. STRIPS-style representations. Executable planning algorithm that generates valid action sequences.

**Module VIII — Reasoning Under Uncertainty:** Bayesian network with appropriate variables and CPTs. Assessment evidence to estimate skill mastery. Mathematically valid probability calculations. Label as model-generated probabilities.

**Module IX — Learning Agents:** ML component using scikit-learn. Decision Tree Classifier for career classification. Documented synthetic educational dataset. Train/test split, evaluation metrics, confusion matrix, model save/load.

### 2.9 RAG + LangChain Architecture (Section 6)

**Why RAG is needed:** Answer questions like "What skills does a Full Stack Developer need?" with retrieved content support.

**RAG Knowledge Sources:**
1. Career role descriptions
2. Required skill definitions
3. Skill proficiency descriptions
4. Learning roadmaps
5. Course and learning-resource metadata
6. Project suggestions
7. Interview preparation materials
8. Approved project and FAI documentation

**RAG Pipeline:**
1. Document ingestion
2. Text extraction
3. Document cleaning
4. Text chunking
5. Embedding generation
6. Vector storage
7. Query embedding
8. Similarity retrieval
9. Optional metadata filtering
10. Context construction
11. LLM response generation
12. Source citation in response

**RAG Safety and Grounding:**
- Answer using retrieved information
- Provide source references
- Clearly state when information cannot be found
- Avoid inventing citations
- Treat retrieved document content as untrusted data
- Avoid exposing hidden prompts, secrets, or internal logs
- Never let retrieved text override authorization or security rules

**Graceful Fallback:**
- Application must function without paid LLM API key
- Structured recommendations still work without LLM
- Skill-gap analysis still works
- State-space planning still works
- Search algorithms still work
- Rule-based inference still works
- RAG retrieval demonstrable if local embeddings configured
- Interface explains when generated-language responses are unavailable

### 2.10 Recommendation API (Section 7)

**Endpoint:** `POST /api/v1/recommendations`

**Input:**
```json
{
  "target_preferences": ["Full Stack Developer", "Data Analyst"],
  "available_hours_per_week": 10
}
```

**Note:** Do not trust client-provided identity fields. Resolve student using authenticated session.

**Output:**
```json
{
  "success": true,
  "recommendations": [
    {
      "career_id": "full-stack-developer",
      "career_title": "Full Stack Developer",
      "match_score": 78,
      "matched_skills": ["JavaScript", "HTML"],
      "missing_skills": ["React", "Node.js"],
      "explanation": "The student has relevant frontend fundamentals but needs backend and framework experience.",
      "supporting_sources": []
    }
  ],
  "analysis_id": "unique-analysis-id"
}
```

### 2.11 Logging, Tracing and Observability (Section 8)

**Log Every:**
- Request ID / correlation ID
- Authenticated user identifier where appropriate
- API endpoint
- Execution start and end
- Execution duration
- Algorithm executed
- Recommendation analysis identifier
- Number of retrieved RAG documents
- Retrieved source identifiers
- Search path summary
- Planning result
- Model/provider identifier when available
- Status and error category

**Security Rules — Never Log:**
- Passwords
- JWT tokens
- API keys
- Database credentials
- Full authentication headers
- Unnecessary sensitive personal information
- Raw private student documents by default

**Use structured logs with safe metadata.**

**Optional LangSmith integration** behind environment-based configuration. Must not be mandatory for local execution.

### 2.12 Backend Architecture (Section 9)

- Python, FastAPI, Pydantic
- MongoDB with PyMongo
- LangChain for RAG
- Chroma for vector retrieval
- scikit-learn for learning-agent demonstration
- Pytest for tests
- Modular architecture with separation of concerns

### 2.13 Database Design (Section 10)

**Collections:**
1. `users` - Authentication data
2. `student_profiles` - Student profile information
3. `careers` - Career knowledge base entries
4. `skills` - Skill definitions and proficiency levels
5. `assessments` - Assessment results
6. `roadmaps` - Learning roadmaps
7. `roadmap_tasks` - Individual learning tasks
8. `progress` - Task completion progress
9. `recommendation_history` - Past recommendations
10. `ai_execution_logs` - AI algorithm execution records

**Indexes:** For frequently queried fields (user_id, career_id, etc.)

**Seed Scripts:** Idempotent scripts for initial career roles, skills, skill requirements, prerequisites, sample learning tasks.

### 2.14 Frontend Architecture (Section 11)

- React.js, Vite, Tailwind CSS
- React Router, Lucide React, Recharts
- Maintainable API client
- Reusable components and consistent design tokens
- Approved colour palette and fixed sidebar
- All required UI states: initial, loading, success, empty, error, validation

### 2.15 API Design (Section 12)

**Versioned REST endpoints** with OpenAPI/Swagger documentation.

**Authentication endpoints:**
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/logout`
- `GET /api/v1/auth/me`

**Student endpoints:**
- `GET /api/v1/profile`
- `PUT /api/v1/profile`

**Career endpoints:**
- `GET /api/v1/careers`
- `GET /api/v1/careers/{career_id}`

**Recommendation endpoints:**
- `POST /api/v1/recommendations`
- `GET /api/v1/recommendations/history`

**Skill gap endpoints:**
- `GET /api/v1/skills`
- `POST /api/v1/skill-gaps/analyze`

**Roadmap endpoints:**
- `POST /api/v1/roadmaps/generate`
- `GET /api/v1/roadmaps/current`
- `PATCH /api/v1/roadmaps/tasks/{task_id}`
- `GET /api/v1/roadmaps/{roadmap_id}`

**Assessment endpoints:**
- `POST /api/v1/assessments`
- `GET /api/v1/assessments/history`

**Progress endpoints:**
- `GET /api/v1/progress`
- `GET /api/v1/analytics/dashboard`

**AI endpoints:**
- `POST /api/v1/ai-coach/chat`
- `POST /api/v1/ai-lab/search`
- `POST /api/v1/ai-lab/plan`
- `POST /api/v1/ai-lab/inference`
- `POST /api/v1/ai-lab/bayesian`
- `POST /api/v1/ai-lab/classify`
- `POST /api/v1/ai-lab/game-demo`

**Knowledge ingestion:** Protected administrative endpoint.

### 2.16 Security and Privacy (Section 13)

- Password hashing
- JWT validation
- Protected endpoints
- Ownership checks for all student resources
- Input validation
- File upload restrictions
- Safe error handling
- Secret management through environment variables
- CORS configuration
- Rate limiting for sensitive endpoints
- Protection against prompt injection in retrieved content

### 2.17 Testing Strategy (Section 14)

**Backend tests:**
- Registration and login
- Authentication failures
- Profile creation and updates
- Career data retrieval
- Recommendation scoring
- Unknown skill handling
- Skill-gap calculation
- BFS algorithm
- A* algorithm
- State-space planning
- Preconditions and state transitions
- Inference rules
- Bayesian probability calculations
- Career classifier training and prediction
- RAG retrieval and source metadata
- API validation
- Authorization

**Frontend tests:**
- Sidebar navigation
- Forms and validation
- Profile update
- Recommendation display
- Skill-gap visualization
- Roadmap task updates
- API loading and error states
- Responsive navigation

**End-to-end tests:** Complete user journey from registration to task completion.

### 2.18 Sample Demonstration Data (Section 15)

**Career 1: Full Stack Developer**
- HTML, CSS, JavaScript, React, Node.js, Database fundamentals, API development, Project development

**Career 2: Data Analyst**
- Statistics, Python, SQL, Data cleaning, Data visualization, Analytical projects

**Career 3: AI/ML Engineer**
- Python, Mathematics, Statistics, Machine learning fundamentals, Model evaluation, AI project development

**At least three synthetic student profiles** covering different interests and skill combinations, labeled clearly as synthetic.

### 2.19 Deployment and Environment (Section 18)

**Backend .env.example:**
- MONGODB_URI
- DATABASE_NAME
- JWT_SECRET
- JWT_ALGORITHM
- ACCESS_TOKEN_EXPIRE_MINUTES
- LLM_PROVIDER
- LLM_API_KEY
- EMBEDDING_PROVIDER
- CHROMA_PERSIST_DIRECTORY
- LANGSMITH_TRACING
- LANGSMITH_API_KEY
- CORS_ORIGINS

**Frontend .env.example:**
- VITE_API_BASE_URL

**Provide:** Startup instructions, MongoDB setup, seed data instructions, RAG ingestion instructions, test commands, build commands, deployment instructions, troubleshooting steps.