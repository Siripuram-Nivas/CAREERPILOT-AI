# AI Lab Module Mapping (Phase 7 status)

Supersedes the endpoint claims in `AI_MODULE_MAPPING.md` where they differ;
syllabus topics there remain the authority for algorithm selection.

| Module | Implementation | API | Frontend panel | Status |
|--------|---------------|-----|----------------|--------|
| I Agent | `agent.py` CareerCoachAgent (real scoring since Phase 3) | `POST /ai-coach/analyze` (+ `/chat` RAG) | Module I: runs agent on live profile | ✅ working |
| II BFS | `search/bfs.py` | `POST /ai-lab/bfs` | Graph editor (JSON), path/order/rendered | ✅ working |
| III A* | `search/astar.py` | `POST /ai-lab/astar` | Weighted graph + heuristic editor | ✅ working |
| IV Minimax | `games/minimax_demo.py` — **real Tic-Tac-Toe minimax + alpha-beta (Phase 7)** | `POST /ai-lab/minimax` | 3×3 board editor, optimal move display | ✅ working (was placeholder) |
| V Inference | `reasoning/inference_engine.py` forward chaining | **`POST /ai-lab/inference` (new)** | Facts editor → conclusions/explanation | ✅ working (was API-less) |
| VI Knowledge | `knowledge/knowledge_base.py` implemented over seed records (structured records + explicit relationships; **not** a graph DB/ontology) | `GET /ai-lab/knowledge`, `POST /ai-lab/knowledge/query` | Career/skill lists + prerequisite & career-match queries | ✅ working (was stub) |
| VII Planning | `planning/state_planner.py` STRIPS BFS (fixes in Phases 5–7) | `POST /ai-lab/plan` | Initial-state toggles, action table, plan/unreachable reason | ✅ working |
| VIII Bayesian | `uncertainty/bayesian_network.py` — full CPT incl. partial/poor (Phase 7) | `POST /ai-lab/bayesian` | Prior/evidence selects, posterior display | ✅ working |
| IX ML | `learning/career_classifier.py` sklearn DecisionTree on 3-row **synthetic** dataset | `POST /ai-lab/classifier/{train,predict}` | Train + feature form, prediction/confidence/importances | ⚠️ real model, synthetic-data limits labelled in UI/docs |

Planner distinction preserved: Module VII state-space planning (STRIPS demo)
is separate from the product roadmap planner/scheduler (`roadmap_service` +
`scheduling_service`).
