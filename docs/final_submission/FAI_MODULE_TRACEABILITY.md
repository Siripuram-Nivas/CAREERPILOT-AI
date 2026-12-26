# FAI Module Traceability Matrix

Syllabus authority: `docs/AI_MODULE_MAPPING.md`. "Verified" = executed output observed (not merely code presence).

| Module | Syllabus concept | Implementation file | API | Verified example (actual output) | Tests | Limitation |
|--------|------------------|--------------------|-----|----------------------------------|-------|-----------|
| I Agent | Agent/environment/sensors/actions/goals/perf. measures | `ai_engine/agent.py` | `POST /ai-coach/analyze` | Profile python/sql/stats → Data Analyst top match with real score (58.7% skill in unit example) | test_phase3 agent test, E2E coach | Stateless per request |
| II BFS | Uninformed search | `search/bfs.py` | `POST /ai-lab/bfs` | A→B,C; B,C→D: path `[A,B,D]`, order `[A,B,C,D]`, expanded 4 | unit+API+E2E | User-supplied graph |
| III A* | Informed search f=g+h | `search/astar.py` | `POST /ai-lab/astar` | Weighted example: path `[A,B,D]`, cost 2, expanded 3, optimal true | unit+API | Heuristic supplied by caller |
| IV Minimax | Game trees, minimax, alpha-beta | `games/minimax_demo.py` | `POST /ai-lab/minimax` | `XX·/OO·/...` X→move 2 (winning, value +1, 35 nodes) | unit+API (win/block/terminal/draw/invalid) | Tic-Tac-Toe only |
| V Inference | Rule-based forward chaining | `reasoning/inference_engine.py` | `POST /ai-lab/inference` | html+css+js → `suggest_react_readiness` via rule1; partial facts → no_match | unit+API | 3 hand-authored rules |
| VI Knowledge | Structured representation + reasoning | `knowledge/knowledge_base.py` | `GET /ai-lab/knowledge`, `POST /knowledge/query` | Snapshot 3 careers/18 skills; react prereqs `[html,css,javascript]` w/ evidence ref | API tests | Structured records, not graph DB/ontology |
| VII Planning | STRIPS state-space planning | `planning/state_planner.py` | `POST /ai-lab/plan` | mock=true → `[complete_dsa, become_interview_ready]`; mock=false → unreachable + reason | API live (reachable/unreachable) | Fixed Interview-Ready actions |
| VIII Bayesian | Uncertainty, CPTs, Bayes posterior | `uncertainty/bayesian_network.py` | `POST /ai-lab/bayesian` | prior high + partial → posterior 0.2308 (hand-checked) | unit (good/partial/poor, normalization, invalid) | Educational CPT |
| IX ML | Learning agent (sklearn) | `learning/career_classifier.py` | `POST /ai-lab/classifier/train|predict` | Train acc 1.0 (3-row synthetic, test est. 0.5); predict → Data Analyst conf 0.7 | API tests | Predict = rule-based fallback (conf fixed 0.7), **not** the tree; no real-world accuracy claimed |
