# Module IV — Minimax Implementation

File: `backend/app/ai_engine/games/minimax_demo.py` (rewritten from the Phase ≤5
placeholder, which always returned `best_move: null`).

## Design (per syllabus AI_MODULE_MAPPING §IV: game trees, minimax, alpha-beta, Tic-Tac-Toe)

- **State:** 3×3 board, cells `"X" | "O" | null` (row-major indices 0–8).
- **Players:** MAX = the requested `player`, MIN = opponent; strict alternation.
- **Terminal:** any of the 8 lines completed, or board full.
- **Utility:** +1 if `player` wins, −1 if opponent wins, 0 draw.
- **Search:** recursive minimax with alpha-beta pruning (bounds passed down,
  cutoffs counted implicitly via `nodes_explored`).
- **Optimal selection:** highest-value legal move; ties keep the lowest index
  (deterministic). Response explains the choice (`description`).

## API

`POST /api/v1/ai-lab/minimax` body `{"game_state": {"board": [...9...], "player": "X"}}`
(embedded single param; a bare board list is also accepted by the engine).

Response: `{board ("." for empty), player, terminal, winner, legal_moves,
best_move {index,row,col}|null, minimax_value, nodes_explored,
alpha_beta_pruned: true, description}`. Invalid boards/players → `422`.

## Verified examples (tests)

- X can complete the top row → best move index 2, value +1.
- X must block O's top-row threat → best move index 2.
- Terminal win/draw boards → `best_move: null` with correct utility.
- Impossible cell counts / malformed boards → rejected.

Frontend AI Lab Module IV provides a 3×3 board editor + player select and
renders the backend's chosen move — no frontend simulation.
