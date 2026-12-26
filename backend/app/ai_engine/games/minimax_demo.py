"""Module IV — Optimal Decisions in Games (Tic-Tac-Toe minimax).

Implements the syllabus game-decision demonstration (AI_MODULE_MAPPING §IV):
3x3 Tic-Tac-Toe with MAX/MIN players, terminal detection, utility,
recursive minimax with alpha-beta pruning, and optimal-move selection.
Kept separate from career logic; invoked via POST /api/v1/ai-lab/minimax.
"""

from typing import Any, Dict, List, Optional, Tuple

WIN_LINES = [
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6),
]

Cell = Optional[str]  # "X" | "O" | None


def _winner(board: List[Cell]) -> Optional[str]:
    for a, b, c in WIN_LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    return None


def _is_terminal(board: List[Cell]) -> bool:
    return _winner(board) is not None or all(cell is not None for cell in board)


def _utility(board: List[Cell], maximizing: str) -> float:
    winner = _winner(board)
    if winner == maximizing:
        return 1.0
    if winner is not None:
        return -1.0
    return 0.0


def _other(player: str) -> str:
    return "O" if player == "X" else "X"


def _minimax(board, current, maximizing, alpha, beta, counter):
    counter[0] += 1
    if _is_terminal(board):
        return _utility(board, maximizing)
    if current == maximizing:
        value = float("-inf")
        for i in range(9):
            if board[i] is None:
                board[i] = current
                value = max(value, _minimax(board, _other(current), maximizing, alpha, beta, counter))
                board[i] = None
                alpha = max(alpha, value)
                if alpha >= beta:
                    break
        return value
    value = float("inf")
    for i in range(9):
        if board[i] is None:
            board[i] = current
            value = min(value, _minimax(board, _other(current), maximizing, alpha, beta, counter))
            board[i] = None
            beta = min(beta, value)
            if alpha >= beta:
                break
    return value


def _validate_board(board: Any) -> List[Cell]:
    if not isinstance(board, list) or len(board) != 9:
        raise ValueError("board must be a list of 9 cells (\"X\", \"O\", or null)")
    normalized: List[Cell] = []
    for cell in board:
        if cell in ("X", "x"):
            normalized.append("X")
        elif cell in ("O", "o"):
            normalized.append("O")
        elif cell in (None, "", " "):
            normalized.append(None)
        else:
            raise ValueError(f"Invalid board cell: {cell!r} (expected \"X\", \"O\", or null)")
    xs, os_ = normalized.count("X"), normalized.count("O")
    if os_ > xs + 1 or xs > os_ + 1:
        raise ValueError("Impossible board: X and O counts differ by more than one")
    return normalized


def minimax_demo(game_state: Dict[str, Any]) -> Dict[str, Any]:
    """Run minimax for `player` (default \"X\") on a 3x3 Tic-Tac-Toe board.

    Request: {"board": [9 cells], "player": "X"|"O"} — a bare list is also
    accepted as the board for backward compatibility.
    """
    if isinstance(game_state, list):
        board_raw, player = game_state, "X"
    elif isinstance(game_state, dict):
        board_raw = game_state.get("board")
        player = str(game_state.get("player", "X")).upper()
    else:
        raise ValueError("game_state must be an object with a board")
    if player not in ("X", "O"):
        raise ValueError("player must be \"X\" or \"O\"")

    board = _validate_board(board_raw)
    winner = _winner(board)
    legal = [i for i, c in enumerate(board) if c is None]
    terminal = _is_terminal(board)

    counter = [0]
    printable = [c if c else "." for c in board]
    base = {
        "board": printable,
        "player": player,
        "terminal": terminal,
        "winner": winner,
        "legal_moves": legal,
        "nodes_explored": 0,
        "alpha_beta_pruned": True,
    }
    if terminal:
        outcome = "win for " + winner if winner == player else ("loss" if winner else "draw")
        return {
            **base,
            "best_move": None,
            "minimax_value": _utility(board, player),
            "description": f"Terminal position: {outcome}. No move to make.",
        }
    if not legal:
        return {**base, "best_move": None, "minimax_value": 0.0, "description": "Draw: board full with no winner."}

    best_index: Optional[int] = None
    best_value = float("-inf")
    alpha, beta = float("-inf"), float("inf")
    for i in legal:
        board[i] = player
        value = _minimax(board, _other(player), player, alpha, beta, counter)
        board[i] = None
        if value > best_value:
            best_value, best_index = value, i
        alpha = max(alpha, best_value)

    move = None
    if best_index is not None:
        move = {"index": best_index, "row": best_index // 3, "col": best_index % 3}
    label = {1.0: "a winning move", 0.0: "a drawing move (best achievable)", -1.0: "a losing move (all moves lose)"}[best_value]
    return {
        **base,
        "best_move": move,
        "minimax_value": best_value,
        "nodes_explored": counter[0],
        "description": (
            f"Minimax with alpha-beta pruning evaluated {counter[0]} nodes; "
            f"best move for {player} is index {best_index} (row {best_index // 3}, col {best_index % 3}) — {label}."
        ),
    }
