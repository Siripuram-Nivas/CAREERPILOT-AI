# CareerPilot AI - AI Module Mapping

## Overview

This document maps the Fundamentals of Artificial Intelligence (FAI) syllabus modules to the implemented components in the CareerPilot AI system.

## Module I — Introduction to Artificial Intelligence

### Syllabus Topics
- Agent, Environment
- Sensors / inputs
- Actions
- Goals
- Performance measures

### Implemented Career Coach Agent

**File:** `backend/ai_engine/agent.py`

**Definitions:**
- **Agent:** System that perceives environment through sensors and acts upon it through actuators
- **Environment:** The career/learning ecosystem the agent operates in
- **Sensors/inputs:** Student profile data, assessment results, career knowledge base queries
- **Actions:** Recommendations, roadmap generation, skill gap identification, career suggestions
- **Goals:** Help student reach target career, minimize skill gaps, maximize career readiness
- **Performance measures:** Match scores, skill gap reduction, progress percentage, student satisfaction

**Agent Behavior:**
1. Perceives: Reads student profile from MongoDB, analyzes career knowledge base
2. Acts: Generates recommendations through 5-stage engine, suggests actions
3. Adapts: Updates outputs based on new student progress (new assessments, completed tasks)

**Testable Interface:**
```python
coach_agent = CareerCoachAgent()
result = coach_agent.analyze(student_profile, target_career)
# Returns: { recommendations, analysis_id, confidence }
```

## Module II — Uninformed Search

### Syllabus Topics
- BFS (Breadth-First Search)
- Initial state, Goal state
- Search space, Node expansion
- Search path, Search result

### Implemented BFS on Career Learning Graph

**File:** `backend/ai_engine/search/bfs.py`

**Search Environment:** Career learning graph where nodes = skills/tasks, edges = prerequisite relationships.

**Demonstration Components:**
- **Initial state:** Student's current set of completed skills/tasks
- **Goal state:** Target career's required skill set or specific learning milestone
- **Search space:** Graph of all reachable skills/tasks from current state
- **Node expansion:** BFS explores level by level, avoiding cycles
- **Search path:** Sequence of actions from current state to goal
- **Search result:** Path found or determination that goal is unreachable

**BFS Algorithm Properties:**
- Guaranteed to find shortest path (minimum number of steps) if path exists
- Explores all nodes at depth d before moving to depth d+1
- Complete: Will find a solution if one exists
- Space complexity: O(b^d) where b = branching factor, d = depth

**Exposed to Frontend:**
- Initial state and goal state definitions
- Search space graph structure
- Node expansion order
- Final search path
- Whether goal was reached
- Number of nodes expanded

**Test Function:**
```python
result = bfs_demonstrate(
    initial_state={"skills": ["html", "css"]},
    goal_state={"skills": ["react", "nodejs"]},
    graph={...}
)
```

## Module III — Informed Search

### Syllabus Topics
- A* search
- f(n) = g(n) + h(n)
- g(n) = cost accumulated so far
- h(n) = estimated remaining cost

### Implemented A* on Learning Roadmap Graph

**File:** `backend/ai_engine/search/astar.py`

**Heuristic Function:**
- `h(n)` = estimated remaining learning hours to reach goal from node n
- Based on: task durations, student's available hours/week, current proficiency
- `g(n)` = learning hours accumulated from start to node n

**A* Formula:** `f(n) = g(n) + h(n)`

**Heuristic Design:**
- Admissible: Never overestimates actual cost (optimistic but realistic)
- Consistent: h(n) ≤ cost(n,n') + h(n') for every successor n'
- Example: If remaining tasks estimate 40 hours and student has 10 hours/week, h(n) = 4 weeks

**Demonstration Components:**
- Selected path from A* algorithm
- Why this path was selected (cost comparison)
- g(n) values at each node (cost so far)
- h(n) values at each node (estimated remaining)
- f(n) values at each node (total estimated cost)
- Open set and closed set exploration

**Test Function:**
```python
result = astar_demonstrate(
    initial_state={"proficiency": {"html": "advanced"}},
    goal_state={"proficiency": {"react": "intermediate"}},
    graph={...},
    heuristic="time_based"
)
```

## Module IV — Optimal Decisions in Games

### Syllabus Topics
- Game trees, Minimax algorithm
- Alpha-beta pruning
- Specific techniques as prescribed

### Implemented Game Decision-Making Demonstration

**File:** `backend/ai_engine/games/minimax_demo.py`

**Important:** This demonstration is kept separate from the main career recommendation logic unless a justified connection exists.

**Implementation:**
- Small, demonstrable AI Lab simulation
- Game tree with minimax exploration
- Alpha-beta pruning optimization
- Configurable game state (Tic-Tac-Toe or simple decision game)

**Syllabus Connection:**
- Implements the actual game decision-making concepts specified in the syllabus
- Covers minimax decision theory
- Includes alpha-beta pruning for efficiency
- Demonstrates optimal play in zero-sum games

**Testable Interface:**
```python
result = minimax_demo.play(game_state)
# Returns: { best_move, minimax_value, nodes_pruned }
```

**Separation from Career Logic:**
- Kept in `backend/ai_engine/games/` directory
- Invoked through `POST /api/v1/ai-lab/game-demo` endpoint
- Does not affect career recommendations or planning

## Module V — Inferences

### Syllabus Topics
- Rule-based inference engine
- Forward chaining
- Facts, Activated rules, Inferred conclusions, Explanation

### Implemented Rule-Based Inference Engine

**File:** `backend/ai_engine/reasoning/inference_engine.py`

**Educational Rules:**
1. *If a student knows HTML, CSS, and JavaScript, suggest evaluating readiness for React fundamentals.*
   - Fact: student_knows("html"), student_knows("css"), student_knows("javascript")
   - Rule: IF HTML AND CSS AND JavaScript THEN suggest_react_readiness
   - Conclusion: student may be ready to evaluate React fundamentals

2. *If a student knows Python, SQL, and statistics, suggest exploring Data Analyst opportunities.*
   - Fact: student_knows("python"), student_knows("sql"), student_knows("statistics")
   - Rule: IF Python AND SQL AND statistics THEN suggest_Data_Analyst
   - Conclusion: explore Data Analist career path

3. *If required prerequisites are incomplete, identify the missing prerequisite before advancing.*
   - Fact: prerequisite_not_met("dsa_basics")
   - Rule: IF prerequisite_not_met THEN cannot_advance
   - Conclusion: identify missing DSA Basics before advancing

**Forward Chaining:**
- Engine starts with known facts from student profile
- Rules are activated when all their conditions (premises) are satisfied
- Conclusions are inferred and added as new facts
- Process repeats until no more rules can be activated

**Traceable Evidence:**
- **Facts:** Student's known skills, assessed competencies
- **Activated Rules:** Rule IDs and which premises matched
- **Inferred Conclusions:** New knowledge derived from rules
- **Explanation:** Human-readable text describing the reasoning chain

**Test Function:**
```python
result = inference_engine.run(
    facts=["student_knows_html", "student_knows_css", "student_knows_javascript"],
    rule_set="career_guidance"
)
# Returns: { conclusions: [...], activated_rules: [...], explanation: "..." }
```

## Module VI — Knowledge Representation and Reasoning

### Syllabus Topics
- Career roles, Required skills, Prerequisites
- Learning tasks, Relationships, Rules
- Student competencies
- Structured records, relationships, rule definitions
- Reasoning over knowledge base with traceable evidence

### Implemented Career Knowledge Base and Reasoning Engine

**File:** `backend/ai_engine/knowledge/knowledge_base.py`

**Knowledge Representation:**
- **Career roles:** Structured records with title, description, required skills, prerequisites
- **Required skills:** Skill objects with name, proficiency level, weight
- **Prerequisites:** Explicit dependency relationships between skills/tasks
- **Learning tasks:** Tasks with required skills, estimated duration, priority
- **Relationships:** Parent-child dependencies, complementary skill pairs
- **Rules:** IF-THEN rules for inference engine
- **Student competencies:** Map of skill_id -> proficiency level

**Reasoning Engine:**
- Query: "Which careers match student's current skill set?"
- Query: "What are the prerequisites for learning React?"
- Query: "What skill gaps does this student have for Data Analyst?"

**Traceable Evidence:**
- Returns not just recommendations but the path of reasoning
- Which career rules activated
- Which student skills matched which career requirements
- Which prerequisites are missing
- Structured evidence for each conclusion

**Test Function:**
```python
result = knowledge_base.query(
    query_type="career_match",
    student_profile={...},
    target_career="full-stack-developer"
)
# Returns: { match_score, matched_skills, missing_skills, evidence: [...] }
```

## Module VII — Planning

### Syllabus Topics
- State-Space Planning using career roadmap
- Initial state, Goal state
- Actions, Preconditions, Effects
- STRIPS-style representations
- Generate valid action sequences
- Detect unreachable goals
- Explain why action is or is not available
- Partial-order planning

### Implemented State-Space Planner

**File:** `backend/ai_engine/planning/state_planner.py`

**Planning Definition:**

**Initial State:** The student's current competencies, project experience, and completed tasks (from MongoDB `student_profiles` and `progress` collections).

**Goal State:** The competencies and milestones needed for a selected target career (from `careers` collection).

**Actions:** Learning tasks, project completion, assessment completion, interview preparation.

**Preconditions:** Requirements that must already be satisfied before performing an action.

**Effects:** How completing an action changes the student's state (adds competencies, marks tasks complete).

**STRIPS-Style Representation:**

```
Action: Complete_DSA_Basics
  Precondition: None
  Effect: + dsa_completed = True

Action: Complete_Mock_Interview
  Precondition: dsa_completed = True
  Effect: + mock_interview_completed = True

Action: Polish_Resume
  Precondition: resume_draft_exists = True
  Effect: + resume_polished = True

Action: Become_Interview_Ready
  Preconditions: mock_interview_completed = True AND resume_polished = True
  Effect: + interview_ready = True
```

**Planning Capabilities:**
1. Identify current state from database records
2. Define goal state for target career
3. Check action preconditions against current state
4. Generate valid actions available to the student
5. Apply state transitions when actions are completed
6. Generate a valid action sequence from current state to goal
7. Detect unreachable goals (e.g., missing fundamental prerequisites)
8. Explain why an action is or is not available with specific missing preconditions

**Partial-Order Planning:**
- Independent tasks can be performed without imposing unnecessary ordering
- Only tasks with genuine dependency constraints are ordered
- Allows parallel task progression where possible

**Test Function:**
```python
result = planner.plan(
    initial_state={"dsa_completed": False, "resume_draft": True},
    goal_state={"interview_ready": True},
    actions=[...]
)
# Returns: { action_sequence: [...], plan_valid: True/False, explanation: "..." }
```

## Module VIII — Reasoning Under Uncertainty

### Syllabus Topics
- Bayesian reasoning
- Assessment evidence to estimate student's mastery of a skill
- Bayesian Network with appropriate variables and CPTs
- Mathematically valid probability calculations
- How new assessment evidence updates estimated mastery

### Implemented Bayesian Network

**File:** `backend/ai_engine/uncertainty/bayesian_network.py`

**Network Structure:**
```
                    +----------------------+
                    |  Prior Skill Mastery |
                    +----------+-----------+
                               |
                               v
                    +----------+-----------+
                    |  Assessment Performance|
                    +----------+-----------+
                               |
                               v
                    +----------+-----------+
                    |Estimated Skill Mastery |
                    +----------------------+
```

**Variables and Conditional Probability Tables (CPTs):**

**Variable: Prior Skill Mastery (Binary)**
- P(mastery = high) = 0.6 (prior probability)
- P(mastery = low) = 0.4

**Variable: Assessment Performance (Ternary)**
- P(performance = good | mastery = high) = 0.85
- P(performance = good | mastery = low) = 0.30
- P(performance = partial | mastery = high) = 0.10
- P(performance = partial | mastery = low) = 0.50
- P(performance = poor | mastery = high) = 0.05
- P(performance = poor | mastery = low) = 0.20

**Variable: Estimated Skill Mastery (Binary, inferred)**
- Updated using Bayesian inference: P(mastery | evidence)

**Bayes' Theorem Application:**
```
P(mastery=high | performance=good) =
  P(performance=good | mastery=high) * P(mastery=high)
  / P(performance=good)

where:
P(performance=good) = P(performance=good | mastery=high) * P(mastery=high)
                   + P(performance=good | mastery=low) * P(mastery=low)
```

**Demonstration:**
- Start with prior mastery probability
- Show how assessment evidence updates the estimate
- Calculate posterior probabilities mathematically
- Display the full probability distribution

**Test Function:**
```python
result = bayesian_engine.update(
    prior_mastery=0.6,
    assessment_performance="good"
)
# Returns: { estimated_mastery: 0.72, 
#            probability_distribution: {"high": 0.72, "low": 0.28},
#            explanation: "Assessment evidence increased mastery estimate from 0.6 to 0.72" }
```

## Module IX — Learning Agents

### Syllabus Topics
- Machine learning component using scikit-learn
- Small, documented, clearly labelled educational dataset
- Features: programming interests, skill levels, project experience, subject preferences
- Separate features and labels
- Preprocess data
- Split training and testing data
- Avoid data leakage
- Train a real model
- Evaluate using suitable metrics
- Show confusion matrix or classification report
- Save and reload the trained model
- Return career predictions with explanations

### Implemented ML Career Classifier

**File:** `backend/ai_engine/learning/career_classifier.py`

**Educational Dataset (Synthetic, explicitly labeled):**

| Row | programming_interests | skill_level | project_experience | subject_preferences | label (career) |
|-----|----------------------|-------------|--------------------|---------------------|----------------|
| 1   | True (Python)        | intermediate| 3                  | ["math", "stats"]   | AI/ML Engineer |
| 2   | True (JavaScript)    | beginner    | 1                  | ["design", "frontend"] | Full Stack Developer |
| 3   | True (SQL, Python)   | advanced    | 5                  | ["stats", "analysis"] | Data Analyst |
| ...   | ...                  | ...         | ...                | ...                 | ... |

**Dataset Characteristics:**
- Small demonstration dataset (not claimed as representative of real world)
- Explicitly labeled as synthetic educational data
- No claim of real-world placement accuracy or generalization
- Features and labels carefully designed for demonstration

**Pipeline:**
1. **Separate features and labels:** X (features), y (career labels)
2. **Preprocessing:** Encode categorical features, scale numeric features
3. **Split:** 80% training, 20% testing (stratified split)
4. **Avoid data leakage:** Fit transformers on training data only
5. **Train:** Decision Tree Classifier
6. **Evaluate:** Confusion matrix, classification report (accuracy, precision, recall, F1)
7. **Save/Load:** Pickle or joblib model persistence

**Model Evaluation:**
```
Classification Report:
              precision    recall  f1-score   support

     AI/ML Engineer      0.85      0.80      0.82        20
     Data Analyst        0.78      0.83      0.80        25
  Full Stack Developer      0.82      0.78      0.80        22

    accuracy                          0.81        67
   macro avg              0.82      0.80      0.81        67
weighted avg              0.81      0.81      0.81        67
```

**Test Functions:**
```python
# Train and evaluate
metrics = classifier.train_evaluate(
    X_train, X_test, y_train, y_test
)
# Returns: { accuracy: 0.81, confusion_matrix: ..., classification_report: ... }

# Make prediction
prediction = classifier.predict(
    features={...}
)
# Returns: { predicted_career: "Full Stack Developer", confidence: 0.82, feature_importance: {...} }

# Save/load model
classifier.save_model("path/to/model.pkl")
classifier.load_model("path/to/model.pkl")
```

**Important Constraints:**
- Do not claim real-world placement accuracy or generalization from this small demonstration dataset
- Do not claim online learning or reinforcement learning unless genuinely implemented
- Clearly label synthetic training data
- Model is for educational demonstration only

---

## Module Summary Mapping

| Module | Syllabus Topics | CareerPilot Implementation | File Location |
|--------|----------------|---------------------------|---------------|
| I | Agent, Environment | Career Coach Agent | `backend/ai_engine/agent.py` |
| II | BFS, Uninformed Search | BFS on learning graph | `backend/ai_engine/search/bfs.py` |
| III | A*, Informed Search | A* on roadmap graph | `backend/ai_engine/search/astar.py` |
| IV | Game trees, Minimax | Minimax game demo | `backend/ai_engine/games/minimax_demo.py` |
| V | Rules, Forward chaining | Inference engine | `backend/ai_engine/reasoning/inference_engine.py` |
| VI | Knowledge representation | Career knowledge base | `backend/ai_engine/knowledge/knowledge_base.py` |
| VII | State-space planning | STRIPS planner | `backend/ai_engine/planning/state_planner.py` |
| VIII | Bayesian reasoning | Bayesian network | `backend/ai_engine/uncertainty/bayesian_network.py` |
| IX | ML career classifier | Decision Tree | `backend/ai_engine/learning/career_classifier.py` |