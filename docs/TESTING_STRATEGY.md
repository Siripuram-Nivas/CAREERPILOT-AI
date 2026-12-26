# CareerPilot AI - Testing Strategy

## 1. Overview

Write actual automated tests. The application must be testable with demonstrable input, execution, and output for every important AI feature.

## 2. Backend Tests

### 2.1 Authentication Tests

Test files: `tests/test_auth.py`

**Test Cases:**
1. **Successful registration** - New student registers with valid data, gets JWT token
2. **Duplicate email** - Registration fails with email already registered error
3. **Weak password** - Registration rejected if password doesn't meet complexity requirements
4. **Valid login** - Correct email/password combination returns JWT
5. **Invalid login** - Wrong password returns 401 Unauthorized
6. **Password hashing** - Passwords never stored as plaintext (verify bcrypt hash in DB)
7. **Token expiration** - Token expires after configured minutes
8. **Protected route access** - Without token, endpoint returns 401; with valid token, returns data

**Test Structure:**
```python
def test_successful_registration(client, new_user):
    response = client.post("/api/v1/auth/register", json=new_user_data)
    assert response.status_code == 201
    data = response.json()
    assert data["success"] == True
    assert "token" in data["data"]

def test_duplicate_email_registration(client, existing_user, new_user_data):
    response = client.post("/api/v1/auth/register", json=new_user_data)
    assert response.status_code == 400
```

### 2.2 Profile Tests

Test files: `tests/test_profiles.py`

**Test Cases:**
1. **Create student profile** - Authenticated user creates profile with all fields
2. **Profile retrieval** - GET /api/v1/profile returns user's profile data
3. **Profile update** - PUT /api/v1/profile updates fields successfully
4. **Input validation** - Invalid education_level rejected, available_hours_out_of_range rejected
5. **Unknown proficiency handling** - skill_proficiency = "unknown" accepted
6. **Ownership check** - User can only access/update their own profile
7. **Missing required fields** - Profile creation fails without required fields

**Test Structure:**
```python
def test_create_profile(client, authenticated_user, sample_profile_data):
    response = client.put("/api/v1/profile", json=sample_profile_data)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] == True

def test_profile_ownership_check(client, authenticated_user, other_user_profile):
    # Attempting to access another user's profile should fail or return own profile
    response = client.get("/api/v1/profile")
    assert response.status_code == 200  # Returns own profile
```

### 2.3 Recommendation Tests

Test files: `tests/test_recommendations.py`

**Test Cases:**
1. **Recommendation scoring** - Engine calculates match scores using structured algorithm
2. **Unknown skill handling** - Student with "unknown" proficiency doesn't get treated as having confirmed zero-skill
3. **Skill gap identification** - Correctly identifies matched and missing skills
4. **Explanation generation** - Recommendation includes evidence-based explanation
5. **Target preferences** - Multiple target preferences considered
6. **Available hours consideration** - Roadmap generation considers available hours/week
7. **Analysis ID generation** - Each recommendation gets unique analysis ID

**Recommendation Scoring Algorithm Test:**
```python
def test_skill_match_calculation():
    """Test the documented scoring algorithm:
    Skill Match = Weighted matched competency score / Total required competency weight
    """
    from backend.ai_engine.recommendations.scoring import calculate_match_score
    
    student_skills = {
        "javascript": "intermediate",  # weight 5, student has intermediate
        "html": "advanced",            # weight 3, student has advanced
        "css": "beginner"              # weight 3, student has beginner
    }
    career_requirements = {
        "javascript": {"weight": 5, "proficiency": "advanced"},
        "html": {"weight": 3, "proficiency": "advanced"},
        "css": {"weight": 3, "proficiency": "advanced"},
        "react": {"weight": 4, "proficiency": "intermediate"}
    }
    
    score = calculate_match_score(student_skills, career_requirements)
    # Javascript: intermediate vs advanced = partial match (not full weight)
    # HTML: advanced vs advanced = full weight match
    # CSS: beginner vs advanced = partial match (lower weight)
    # Expected: calculated score between 0-100, not hardcoded
    assert 0 <= score <= 100
    # Score should reflect that student knows HTML fully but CSS and JS partially
```

### 2.4 Skill Gap Analysis Tests

Test files: `tests/test_skill_gaps.py`

**Test Cases:**
1. **Basic gap calculation** - Student skill vs career requirement comparison
2. **Unknown proficiency** - "unknown" handled separately from "beginner"
3. **Priority ranking** - Gaps ranked by priority (high/medium/low)
4. **Prerequisite dependencies** - Prerequisite skills identified for each gap
5. **Recommended learning task** - Correct task recommended for each gap
6. **Empty skill set** - Student with no matching skills
7. **All skills met** - Student has all required skills

### 2.5 BFS Algorithm Tests

Test files: `tests/test_bfs.py`

**Test Cases:**
1. **Simple path found** - BFS finds shortest path in small graph
2. **No path exists** - BFS returns empty path when goal unreachable
3. **Initial state = goal state** - Same state returns empty path
4. **Node expansion order** - Correct BFS level-by-level expansion
5. **Cycle avoidance** - BFS doesn't revisit nodes (avoids infinite loops)
6. **Graph structure test** - Specific graph structure produces expected path

**BFS Test Example:**
```python
def test_bfs_shortest_path():
    from backend.ai_engine.search.bfs import bfs_find_path
    
    graph = {
        "html": ["css", "javascript"],
        "css": ["html", "react"],
        "javascript": ["html", "nodejs"],
        "react": ["css", "nodejs"],
        "nodejs": ["javascript", "react"]
    }
    
    # Find path from html to nodejs
    path, nodes_expanded = bfs_find_path(
        initial_state="html",
        goal_state="nodejs",
        graph=graph
    )
    
    # Should find shortest path: html -> javascript -> nodejs (2 steps)
    # Or: html -> css -> react -> nodejs (3 steps)
    # BFS should return the shortest: html -> javascript -> nodejs
    assert path == ["html", "javascript", "nodejs"] or path == ["html", "css", "react", "nodejs"]
    assert nodes_expanded > 0
```

### 2.6 A* Algorithm Tests

Test files: `tests/test_astar.py`

**Test Cases:**
1. **Path found** - A* finds optimal path from start to goal
2. **Heuristic admissibility** - Heuristic never overestimates actual cost
3. **Heuristic consistency** - f(n) = g(n) + h(n) satisfies consistency condition
4. **Optimal path verification** - Returned path has minimum cost among all paths
5. **Start = goal** - Same start and goal returns empty path with cost 0
6. **Custom heuristic** - Different heuristic produces different (but optimal) path

**A* Test Example:**
```python
def test_a_star_admissible_heuristic():
    from backend.ai_engine.search.astar import a_star_search
    
    graph = {
        "A": [("B", 1), ("C", 4)],
        "B": [("A", 1), ("D", 2), ("E", 5)],
        "C": [("A", 4), ("F", 3)],
        "D": [("B", 2)],
        "E": [("B", 5), ("F", 1)],
        "F": [("C", 3), ("E", 1)]
    }
    
    # Heuristic: estimated cost to goal
    # h(n) must be admissible (never overestimate)
    h = {
        "A": 6,  # to goal F
        "B": 4,
        "C": 3,
        "D": 2,
        "E": 1,
        "F": 0  # goal
    }
    
    path, cost = a_star_search(
        initial_state="A",
        goal_state="F",
        graph=graph,
        heuristic=h
    )
    
    # Should find path A -> C -> F with cost 4 + 3 = 7
    # Or A -> B -> E -> F with cost 1 + 5 + 1 = 7 (also optimal)
    assert cost <= 7  # Found optimal or better path
```

### 2.7 State-Space Planning Tests

Test files: `tests/test_planning.py`

**Test Cases:**
1. **Valid action sequence** - Planner generates sequence from initial to goal state
2. **Precondition checking** - Action unavailable when preconditions not met
3. **State transition verification** - State changes correctly after action execution
4. **Unreachable goal detection** - Planner detects when goal cannot be reached
5. **Partial-order planning** - Independent tasks not unnecessarily ordered
6. **Single-action plan** - Goal reachable in one action from initial state

**Planning Test Example:**
```python
def test_planning_with_preconditions():
    from backend.ai_engine.planning.state_planner import StateSpacePlanner
    
    planner = StateSpacePlanner()
    
    initial_state = {
        "dsa_completed": False,
        "resume_draft": True,
        "mock_interview": False
    }
    
    goal_state = {
        "interview_ready": True
    }
    
    # Action: Complete DSA Basics
    # Precondition: None
    # Effect: dsa_completed = True
    
    # Action: Polish Resume
    # Precondition: resume_draft = True
    # Effect: resume_polished = True
    
    # Action: Become Interview Ready
    # Preconditions: mock_interview = True AND resume_polished = True
    # Effect: interview_ready = True
    
    result = planner.plan(
        initial_state=initial_state,
        goal_state=goal_state,
        actions=[
            {"id": "complete_dsa", "precondition": [], "effect": {"dsa_completed": True}},
            {"id": "polish_resume", "precondition": ["resume_draft"], "effect": {"resume_polished": True}},
            {"id": "become_ready", "precondition": ["mock_interview", "resume_polished"], "effect": {"interview_ready": True}}
        ]
    )
    
    # From initial state, should generate: complete_dsa -> become_ready is not available yet
    # Because become_ready needs mock_interview which we don't have
    # Should: complete_dsa first, then depending on available actions
    
    assert "action_sequence" in result
```

### 2.8 Inference Engine Tests

Test files: `tests/test_inference.py`

**Test Cases:**
1. **Rule activation** - Rules with all premises satisfied are activated
2. **Forward chaining** - New conclusions added as facts, enabling more rules
3. **Traceable evidence** - Conclusions accompanied by facts and rules that led to them
4. **Missing prerequisites** - Rule identifies incomplete prerequisites
5. **Multiple rule sets** - Different rule sets for different domains
6. **No conclusions possible** - When no rules activate, engine returns empty conclusions

**Inference Test Example:**
```python
def test_rule_activation_with_evidence():
    from backend.ai_engine.reasoning.inference_engine import InferenceEngine
    
    engine = InferenceEngine(rule_set="career_guidance")
    
    # Facts from student profile
    facts = [
        "student_knows_html",
        "student_knows_css", 
        "student_knows_javascript"
    ]
    
    result = engine.run(facts=facts)
    
    # Rule: IF student_knows_html AND student_knows_css AND student_knows_javascript
    # THEN suggest_react_readiness
    
    assert len(result["conclusions"]) > 0
    assert "suggest_react_readiness" in result["conclusions"]
    assert len(result["activated_rules"]) > 0
    assert "html_css_js_to_react" in result["activated_rules"]
    assert "explanation" in result
    assert "Based on your skills in HTML, CSS, and JavaScript" in result["explanation"]
```

### 2.9 Bayesian Network Tests

Test files: `tests/test_bayesian.py`

**Test Cases:**
1. **Probability calculation** - Valid Bayes' theorem calculation
2. **Prior updating** - New evidence updates prior probability
3. **CPT validation** - Probabilities in CPT sum to 1.0
4. **Multiple evidence** - Multiple assessment results compound
5. **Edge cases** - Extreme prior probabilities
6. **Label as model-generated** - Output clearly labeled as probability estimate

**Bayesian Test Example:**
```python
def test_bayesian_probability_update():
    from backend.ai_engine.uncertainty.bayesian_network import BayesianNetwork
    
    bn = BayesianNetwork()
    
    # Prior: P(mastery = high) = 0.6, P(mastery = low) = 0.4
    # CPT: P(performance=good | mastery=high) = 0.85
    # CPT: P(performance=good | mastery=low) = 0.30
    
    # With assessment "good", calculate posterior
    result = bn.update(
        prior_mastery=0.6,
        assessment_performance="good"
    )
    
    # P(mastery=high | performance=good) = 
    #   0.85 * 0.6 / (0.85 * 0.6 + 0.30 * 0.4)
    # = 0.51 / (0.51 + 0.12)
    # = 0.51 / 0.63
    # ≈ 0.81
    
    assert 0 <= result["estimated_mastery"] <= 1
    assert abs(result["estimated_mastery"] - 0.81) < 0.1  # Approximately 0.81
    assert "probability_distribution" in result
    assert "explanation" in result
```

### 2.10 ML Career Classifier Tests

Test files: `tests/test_classifier.py`

**Test Cases:**
1. **Train and evaluate** - Model trains on training data, evaluated on test data
2. **Confusion matrix** - Shows true positives, false positives, etc.
3. **Classification report** - Accuracy, precision, recall, F1-score
4. **No data leakage** - Fit transformers on training only, transform test separately
5. **Train/test split** - 80/20 stratified split
6. **Model save/load** - Pickle persistence works
7. **Prediction with explanation** - Prediction includes feature importance info

**Classifier Test Example:**
```python
def test_classifier_train_evaluate():
    from backend.ai_engine.learning.career_classifier import CareerClassifier
    
    # Synthetic educational dataset
    X = [
        [True, "intermediate", 3, ["math", "stats"]],  # features
        [False, "beginner", 1, ["design", "frontend"]],
        [True, "advanced", 5, ["stats", "analysis"]],
        # ... more samples
    ]
    
    y = ["AI/ML Engineer", "Full Stack Developer", "Data Analyst"]  # labels
    
    # Train
    metrics = classifier.train_evaluate(X, y, test_size=0.2)
    
    # Should return metrics
    assert "accuracy" in metrics
    assert "confusion_matrix" in metrics
    assert "classification_report" in metrics
    assert 0 <= metrics["accuracy"] <= 1
    
    # Predict
    prediction = classifier.predict([
        True, "intermediate", 3, ["math", "stats"]
    ])
    
    assert "predicted_career" in prediction
    assert "confidence" in prediction
    assert "feature_importance" in prediction
    
    # Save/load
    classifier.save_model("/tmp/career_classifier.pkl")
    classifier.load_model("/tmp/career_classifier.pkl")
    
    # Predict after load still works
    prediction2 = classifier.predict([True, "intermediate", 3, ["math", "stats"]])
    assert prediction2["predicted_career"] == prediction["predicted_career"]
```

### 2.11 RAG Retrieval Tests

Test files: `tests/test_rag_retrieval.py`

**Test Cases:**
1. **Document retrieval** - Query returns relevant chunks
2. **Metadata filtering** - Filter by career_id works
3. **Similarity scoring** - Results have similarity scores
4. **Unknown query** - Query for uninterpretable information
5. **Idempotent ingestion** - Re-running doesn't duplicate
6. **Source citation accuracy** - Every cited source was actually retrieved

### 2.12 API Validation Tests

Test files: `tests/test_api_validation.py`

**Test Cases:**
1. **Request validation** - Invalid JSON rejected with 400
2. **Missing required fields** - Required fields validation
3. **Type validation** - Wrong types rejected
4. **Authorization failures** - Unauthenticated access rejected
5. **Rate limiting** - Rate limits enforced

### 2.13 Logging Redaction Tests

Test files: `tests/test_logging.py`

**Test Cases:**
1. **No passwords in logs** - JWT tokens, passwords not written to structured logs
2. **No API keys in logs** - Environment variable values not exposed
3. **User ID logged appropriately** - Authenticated user identified in logs
4. **Request ID correlated** - Correlation ID present in all log entries
5. **Algorithm execution logged** - Which AI module ran is recorded

## 3. Frontend Tests

Test files: `tests/test_frontend/`

**Test Libraries:** React Testing Library, Jest

**Test Cases:**
1. **Sidebar navigation** - All 11 navigation items present and clickable
2. **Forms and validation** - Input validation displays error messages
3. **Profile update** - Successful profile update reflects in UI
4. **Recommendation display** - Recommendations rendered from API data
5. **Skill-gap visualization** - Progress bars and status labels display correctly
6. **Roadmap task updates** - Marking task complete updates UI
7. **API loading state** - Spinner/skeleton displayed during data fetch
8. **Empty state** - Empty state displayed when no data available
9. **Error state** - Error boundary shows error message and retry option
10. **Responsive navigation** - Navigation adapts from desktop to mobile

## 4. End-to-End Tests

**Complete User Journey:**

1. **Student registers** - `POST /api/v1/auth/register` with valid data
2. **Student logs in** - `POST /api/v1/auth/login` returns JWT
3. **Student completes profile** - PUT /api/v1/profile with all fields
4. **Student receives career recommendations** - `POST /api/v1/recommendations`
5. **Student explores skill gaps** - `GET /api/v1/skills`, `POST /api/v1/skill-gaps/analyze`
6. **Student generates roadmap** - `POST /api/v1/roadmaps/generate`
7. **Student views AI planning explanation** - Planning algorithm output displayed
8. **Student completes a learning task** - PATCH /api/v1/roadmaps/tasks/{task_id}
9. **Progress updates** - GET /api/v1/progress shows updated completion percentage
10. **Career Coach answers knowledge question** - RAG query with source citations
11. **AI execution logs record operations** - Logs written safely without exposing secrets

**E2E Test Structure:**
```python
def test_complete_user_journey(e2e_client, test_database):
    """Full demonstration of CareerPilot AI functionality."""
    
    # 1. Register
    register_data = {
        "email": "journey@test.com",
        "password": "SecurePass123",
        "full_name": "Journey Test Student",
        "education_level": "undergrad",
        "college": "Test University",
        "academic_branch": "CSE"
    }
    resp = e2e_client.post("/api/v1/auth/register", json=register_data)
    assert resp.status_code == 201
    token = resp.json()["data"]["token"]
    
    # 2. Login
    resp = e2e_client.post("/api/v1/auth/login", json={
        "email": "journey@test.com",
        "password": "SecurePass123"
    })
    assert resp.status_code == 200
    
    # 3. Complete profile
    resp = e2e_client.put("/api/v1/profile", json={
        "full_name": "Journey Test Student",
        "available_hours_per_week": 15,
        "technical_skills": ["html", "css", "javascript"],
        "skill_proficiency": {"html": "intermediate", "css": "beginner", "javascript": "intermediate"},
        "career_preferences": ["Full Stack Developer"]
    })
    assert resp.status_code == 200
    
    # 4. Get recommendations
    headers = {"Authorization": f"Bearer {token}"}
    resp = e2e_client.post("/api/v1/recommendations", json={
        "target_preferences": ["Full Stack Developer"]
    }, headers=headers)
    assert resp.status_code == 200
    rec_data = resp.json()
    assert rec_data["success"] == True
    
    # 5. Check skill gaps
    resp = e2e_client.post("/api/v1/skill-gaps/analyze", headers=headers)
    assert resp.status_code == 200
    
    # 6. Generate roadmap
    resp = e2e_client.post("/api/v1/roadmaps/generate", json={
        "target_career_id": "full-stack-developer",
        "available_hours_per_week": 15
    }, headers=headers)
    assert resp.status_code == 200
    
    # 7. Complete a task
    resp = e2e_client.patch("/api/v1/roadmaps/tasks/task_js_fundamentals", json={
        "completion_status": "complete"
    }, headers=headers)
    assert resp.status_code == 200
    
    # 8. Check progress updates
    resp = e2e_client.get("/api/v1/progress", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["data"]["completion_percentage"] > 0
```

## 5. Test Execution

**Running Tests:**
```bash
# Backend tests
cd backend
pytest tests/ -v

# Specific test categories
pytest tests/test_auth.py -v
pytest tests/test_bfs.py -v
pytest tests/test_astar.py -v
pytest tests/test_planning.py -v
pytest tests/test_bayesian.py -v
pytest tests/test_classifier.py -v
pytest tests/test_recommendations.py -v

# With coverage
pytest tests/ --cov=backend --cov-report=html

# Frontend tests
cd frontend
npm test

# All tests
pytest --tb=short  # Quick overview
pytest --tb=long   # Full tracebacks
```

**Test Markers:**
- `@pytest.mark.unit` - Unit tests for individual functions
- `@pytest.mark.integration` - Integration tests for API endpoints
- `@pytest.mark.slow` - Tests that take longer (RAG, model training)
- `@pytest.mark.e2e` - End-to-end journey tests

**Continuous Integration:**
- Tests run on every commit
- Failing tests block merge
- Coverage threshold maintained (minimum 80% for critical modules)

**Do Not Claim Tests Passed Unless Actually Executed.**
All test results must be verified by actual execution.