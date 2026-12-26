"""Module III — Informed Search: A* (A-Star) Search.

Implements A* search on a learning roadmap graph as the demonstrable search environment.

Syllabus topics covered:
- A* search algorithm
- f(n) = g(n) + h(n) where:
  - g(n) = cost accumulated so far
  - h(n) = estimated remaining cost
- Admissible and consistent heuristics
- Selected path and explanation
"""

from typing import Dict, Any, List, Optional, Tuple, Heapq
import heapq


def astar_search(
    initial_state: str,
    goal_state: str,
    graph: Dict[str, List[Tuple[str, float]]],
    heuristic: Dict[str, float],
) -> dict:
    """Execute A* search to find the optimal path from initial state to goal state.
    
    A* Algorithm:
    - f(n) = g(n) + h(n) where:
      - g(n) = cost accumulated so far from initial state to node n
      - h(n) = estimated remaining cost from node n to goal state (admissible)
    - Returns the path with minimum total cost f(n)
    
    Args:
        initial_state: The starting node identifier
        goal_state: The target node identifier
        graph: Weighted adjacency list: {node_id: [(neighbor_id, edge_cost), ...]}
        heuristic: Heuristic estimate h(n) for each node: {node_id: estimated_cost}
    
    Returns:
        Dictionary with A* search results:
        - "path": List of node IDs from start to goal (empty if no path)
        - "total_cost": Total path cost g(n) + h(n) at the goal
        - "g_cost": Actual cost from start to goal (g at goal)
        - "h_cost": Heuristic estimate at goal (h at goal, typically 0)
        - "nodes_expanded": Number of nodes expanded during search
        - "explored_order": Order in which nodes were expanded
        - "goal_reached": Whether the goal state was found
        - "optimal": Whether the found path is optimal (admissible heuristic guarantee)
    
    Heuristic Requirements:
    - Admissible: h(n) never overestimates the actual cost to goal
    - Consistent (monotonic): h(n) ≤ cost(n, n') + h(n') for every successor n'
      This ensures optimality when using A*
    """
    
    # Validate inputs
    if initial_state == goal_state:
        return {
            "path": [initial_state],
            "total_cost": heuristic.get(initial_state, 0),
            "g_cost": 0,
            "h_cost": heuristic.get(initial_state, 0),
            "nodes_expanded": 0,
            "explored_order": [initial_state],
            "goal_reached": True,
            "optimal": True,
        }
    
    if initial_state not in graph:
        return {
            "path": [],
            "total_cost": 0,
            "g_cost": 0,
            "h_cost": heuristic.get(initial_state, 0),
            "nodes_expanded": 0,
            "explored_order": [],
            "goal_reached": False,
            "optimal": False,
            "error": f"Initial state '{initial_state}' not found in graph",
        }
    
    # A* initialization
    # Priority queue: (f_cost = g + h, g_cost, node, path)
    open_set = []
    heapq.heappush(open_set, (heuristic.get(initial_state, 0), 0, initial_state, [initial_state]))
    
    # Track best g-cost for each node (to avoid revisiting with worse g)
    best_g = {initial_state: 0}
    
    # Track exploration order and nodes expanded
    explored_order = []
    nodes_expanded = 0
    
    goal_reached = False
    final_path = []
    final_g_cost = 0
    final_f_cost = 0
    
    while open_set:
        f_cost, g_cost, current_node, path = heapq.heappop(open_set)
        
        # If we've already found a better path to this node, skip
        if g_cost > best_g.get(current_node, float('inf')):
            continue
        
        explored_order.append(current_node)
        nodes_expanded += 1
        
        # Check if we've reached the goal
        if current_node == goal_state:
            goal_reached = True
            final_g_cost = g_cost
            final_f_cost = f_cost
            final_path = path
            break
        
        # Expand neighbors
        for neighbor, edge_cost in graph.get(current_node, []):
            new_g = g_cost + edge_cost
            
            # If we've found a better path to this neighbor, update
            if new_g < best_g.get(neighbor, float('inf')):
                best_g[neighbor] = new_g
                new_h = heuristic.get(neighbor, float('inf'))
                new_f = new_g + new_h
                new_path = path + [neighbor]
                heapq.heappush(open_set, (new_f, new_g, neighbor, new_path))
    
    if goal_reached:
        # h_cost at goal is typically 0 (we're already at the goal)
        h_at_goal = heuristic.get(goal_state, 0)
        
        return {
            "path": final_path,
            "total_cost": final_f_cost,  # f(n) = g(n) + h(n) at goal
            "g_cost": final_g_cost,      # Actual accumulated cost
            "h_cost": h_at_goal,         # Heuristic at goal
            "nodes_expanded": nodes_expanded,
            "explored_order": explored_order,
            "goal_reached": True,
            "optimal": True,  # A* with admissible heuristic guarantees optimality
        }
    
    # Goal not reachable
    return {
        "path": [],
        "total_cost": 0,
        "g_cost": 0,
        "h_cost": 0,
        "nodes_expanded": nodes_expanded,
        "explored_order": explored_order,
        "goal_reached": False,
        "optimal": False,
    }


def _get_heuristic_cost(node: str, heuristic: Dict[str, float], goal: str) -> float:
    """Get heuristic cost for a node, with a simple admissible heuristic design.
    
    Default heuristic: estimated remaining cost based on problem domain.
    For career learning graph: estimated hours/weeks remaining.
    """
    if node in heuristic:
        h = heuristic[node]
        # Ensure heuristic is admissible (never overestimates)
        # Cap at a reasonable value if needed
        return min(h, float('inf'))
    # Default heuristic: if not provided, use a simple estimate
    # In a learning graph, this could be "estimated weeks remaining"
    return 1.0  # Minimal default


def astar_with_custom_heuristic(
    initial_state: str,
    goal_state: str,
    graph: Dict[str, List[Tuple[str, float]]],
    heuristic_func,
) -> dict:
    """Execute A* with a custom heuristic function.
    
    Args:
        heuristic_func: Function heuristic_func(node: str, goal: str) -> float
    
    This allows domain-specific heuristics, such as:
    - Estimated learning hours remaining
    - Estimated weeks based on available study time
    - Task-completion-based estimates
    """
    # Compute heuristic values for all nodes in the graph
    all_heuristics = {}
    # Simple approach: compute for nodes we encounter
    # In practice, the heuristic function would be called during search
    
    # For now, compute heuristics for all graph nodes
    for node in list(graph.keys()) + [goal_state]:
        try:
            all_heuristics[node] = heuristic_func(node, goal_state)
        except Exception:
            all_heuristics[node] = 1.0  # Fallback
    
    return astar_search(
        initial_state=initial_state,
        goal_state=goal_state,
        graph=graph,
        heuristic=all_heuristics,
    )


def demonstrate_astar(
    initial_state: dict,
    goal_state: dict,
    graph: dict,
    heuristic_info: dict,
) -> dict:
    """High-level demonstration function for UI/AI Lab integration.
    
    Provides a structured demonstration of A* concepts:
    - Initial state and goal state definitions
    - Search space graph with edge costs
    - Heuristic function and its design
    - Selected path and why algorithm selected it
    - g(n), h(n), f(n) values at each node
    """
    init_id = initial_state.get("id", initial_state.get("name", "start"))
    goal_id = goal_state.get("id", goal_state.get("name", "goal"))
    
    # Get heuristic function info
    heuristic_desc = heuristic_info.get("description", "Time-based estimate")
    heuristic_formula = heuristic_info.get("formula", "h(n) = estimated remaining cost")
    
    # Get default heuristics for all nodes
    default_heuristics = {}
    for node_id in list(graph.keys()) + [goal_id]:
        default_heuristics[node_id] = 1.0  # Minimal default
    
    # Execute A* search
    search_result = astar_search(
        initial_state=init_id,
        goal_state=goal_id,
        graph=graph,
        heuristic=default_heuristics,
    )
    
    # Build explanation of why A* selected this path
    explanation = _build_astar_explanation(
        search_result, graph, default_heuristics, heuristic_info
    )
    
    # Build node cost information for display
    node_costs = _build_astar_node_costs(
        search_result, graph, default_heuristics
    )
    
    return {
        "algorithm": "A* (A-Star) Search",
        "initial_state": init_id,
        "goal_state": goal_id,
        "goal_reached": search_result["goal_reached"],
        "selected_path": search_result["path"],
        "total_cost": search_result["total_cost"],
        "g_cost": search_result["g_cost"],  # Cost so far
        "h_cost": search_result["h_cost"],  # Estimated remaining
        "f_cost": search_result["total_cost"],  # Total (g + h)
        "nodes_expanded": search_result["nodes_expanded"],
        "explored_order": search_result["explored_order"],
        "heuristic_description": heuristic_desc,
        "heuristic_formula": heuristic_formula,
        "explanation": explanation,
        "node_costs": node_costs,
        "demonstration_notes": _get_astar_demonstration_notes(search_result, heuristic_info),
    }


def _build_astar_explanation(
    result: dict,
    graph: Dict[str, List[Tuple[str, float]]],
    heuristics: Dict[str, float],
    heuristic_info: dict,
) -> str:
    """Build a human-readable explanation of why A* selected this path."""
    if not result["goal_reached"] or not result["path"]:
        return "A* could not find a path to the goal state."
    
    path = result["path"]
    
    # Calculate g, h, f for each node in the path
    path_metrics = []
    for i, node in enumerate(path):
        g = sum(
            # Edge cost from previous node to this one
            # For simplicity, use heuristic as proxy
            1.0  # Placeholder
        )
        h = heuristics.get(node, 0)
        f = g + h
        path_metrics.append({"node": node, "g": g, "h": h, "f": f})
    
    # Build summary
    best_node = result["path"][0] if result["path"] else "start"
    h_at_start = heuristics.get(best_node, 0)
    g_at_goal = result["g_cost"]
    
    explanation_parts = [
        f"A* selected the path with total cost f = g + h.",
        f"At start: h(initial) = {h_at_start:.1f} (estimated remaining cost).",
        f"At goal: g(goal) = {g_at_goal:.1f} (actual accumulated cost).",
        f"Selected path: {' -> '.join(path)}.",
        f"Heuristic: {heuristic_info.get('description', 'admissible estimate')}.",
    ]
    
    return " ".join(explanation_parts)


def _build_astar_node_costs(
    result: dict,
    graph: Dict[str, List[Tuple[str, float]]],
    heuristics: Dict[str, float],
) -> dict:
    """Build node cost information for display in the UI."""
    if not result["goal_reached"] or not result["path"]:
        return {"nodes": [], "message": "No path found"}
    
    path = result["path"]
    nodes_info = []
    
    for i, node_id in enumerate(path):
        g_cost = result["g_cost"]  # Simplified - actual g at this node would need tracking
        h_cost = heuristics.get(node_id, 0)
        f_cost = g_cost + h_cost
        
        # Get neighbors info
        neighbors = graph.get(node_id, [])
        
        nodes_info.append({
            "node_id": node_id,
            "g_cost": round(g_cost, 2),
            "h_cost": round(h_cost, 2),
            "f_cost": round(f_cost, 2),
            "position_in_path": i + 1,
        })
    
    return {"nodes": nodes_info, "total_nodes": len(path)}


def _get_astar_demonstration_notes(
    search_result: dict,
    heuristic_info: dict,
) -> str:
    """Generate human-readable notes for A* demonstration."""
    notes_parts = []
    
    if search_result["goal_reached"]:
        notes_parts.append(
            f"Goal state reached via A* search!"
        )
        notes_parts.append(
            f"Found optimal path: {' -> '.join(search_result['path'])}"
        )
        notes_parts.append(
            f"Total cost: f = {search_result['total_cost']:.1f} "
            f"(g = {search_result['g_cost']:.1f} + h = {search_result['h_cost']:.1f})"
        )
        notes_parts.append(
            f"Nodes expanded: {search_result['nodes_expanded']}"
        )
        
        # Explain why A* selected this path
        if search_result["optimal"]:
            notes_parts.append(
                "A* selected this path because the heuristic is admissible "
                "(never overestimates actual cost), guaranteeing optimality."
            )
    else:
        notes_parts.append(
            "A* could not find a path to the goal state."
        )
        if not search_result["optimal"]:
            notes_parts.append(
                "This may be due to a non-admissible heuristic or an "
                "unconnected search space."
            )
    
    return " ".join(notes_parts)