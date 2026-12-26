"""Module II — Uninformed Search: Breadth-First Search (BFS).

Implements BFS on a career learning graph as the demonstrable search environment.

Syllabus topics covered:
- Initial state, Goal state
- Search space, Node expansion
- Search path, Search result
- BFS properties: shortest path, completeness, optimality
"""

from collections import deque
from typing import Dict, Any, List, Optional, Tuple


def bfs_find_path(
    initial_state: str,
    goal_state: str,
    graph: Dict[str, List[str]],
) -> dict:
    """Execute BFS to find a path from initial state to goal state.
    
    Args:
        initial_state: The starting node identifier
        goal_state: The target node identifier
        graph: Adjacency list representing the search space:
               {node_id: [neighbor_node_ids, ...]}
    
    Returns:
        Dictionary with BFS search results:
        - "path": List of node IDs from start to goal (empty if no path)
        - "nodes_expanded": Number of nodes expanded during search
        - "search_order": Order in which nodes were visited/expanded
        - "goal_reached": Whether the goal state was found
        - "path_length": Number of edges in the found path
    
    BFS Properties:
    - Guaranteed to find shortest path (minimum number of steps) if path exists
    - Complete: Will find a solution if one exists (in finite state space)
    - Explores all nodes at depth d before moving to depth d+1
    - Space complexity: O(b^d) where b = branching factor, d = depth
    """
    
    # Validate inputs
    if initial_state == goal_state:
        return {
            "path": [initial_state],
            "nodes_expanded": 0,
            "search_order": [initial_state],
            "goal_reached": True,
            "path_length": 0,
        }
    
    if initial_state not in graph:
        return {
            "path": [],
            "nodes_expanded": 0,
            "search_order": [],
            "goal_reached": False,
            "path_length": 0,
            "error": f"Initial state '{initial_state}' not found in graph",
        }
    
    if goal_state not in graph and goal_state not in {
        node for node in graph for neighbor in graph[node] for _ in [neighbor]
    }:
        # Goal state not in graph at all
        return {
            "path": [],
            "nodes_expanded": 0,
            "search_order": [],
            "goal_reached": False,
            "path_length": 0,
        }
    
    # BFS initialization
    visited = set()
    queue = deque()  # (current_node, path_from_start)
    search_order = []  # Order of node expansion
    
    # Start from initial state
    visited.add(initial_state)
    queue.append((initial_state, [initial_state]))
    
    nodes_expanded = 0
    
    while queue:
        current_node, path = queue.popleft()
        nodes_expanded += 1
        search_order.append(current_node)
        
        # Check if we've reached the goal
        if current_node == goal_state:
            return {
                "path": path,
                "nodes_expanded": nodes_expanded,
                "search_order": search_order,
                "goal_reached": True,
                "path_length": len(path) - 1,  # Number of edges
            }
        
        # Expand neighbors (uninformed: no heuristic)
        for neighbor in graph.get(current_node, []):
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, path + [neighbor]))
    
    # Goal not reachable
    return {
        "path": [],
        "nodes_expanded": nodes_expanded,
        "search_order": search_order,
        "goal_reached": False,
        "path_length": 0,
    }


def bfs_search_space_info(
    initial_state: str,
    goal_state: str,
    graph: Dict[str, List[str]],
) -> dict:
    """Provide search space analysis for demonstration purposes.
    
    Returns information about the search space structure,
    useful for demonstrating BFS concepts to students.
    """
    # Count reachable nodes from initial state (BFS would visit these)
    visited_bfs = set()
    queue = deque([initial_state])
    reachable = []
    
    while queue:
        node = queue.popleft()
        if node in visited_bfs:
            continue
        visited_bfs.add(node)
        reachable.append(node)
        for neighbor in graph.get(node, []):
            if neighbor not in visited_bfs:
                queue.append(neighbor)
    
    # Count goal neighbors, depth, etc.
    goal_distance = None
    if goal_state in visited_bfs:
        # Find shortest path length
        dist = 0
        search_queue = deque([(initial_state, 0)])
        searched = {initial_state}
        
        while search_queue:
            current, d = search_queue.popleft()
            if current == goal_state:
                goal_distance = d
                break
            for neighbor in graph.get(current, []):
                if neighbor not in searched:
                    searched.add(neighbor)
                    search_queue.append((neighbor, d + 1))
    
    # Branching factor estimation
    total_edges = sum(len(neighbors) for neighbors in graph.values())
    avg_branching = total_edges / len(graph) if graph else 0
    
    return {
        "initial_state": initial_state,
        "goal_state": goal_state,
        "total_nodes_in_graph": len(graph),
        "reachable_from_initial": len(reachable),
        "nodes_expanded_bfs": len(visited_bfs),
        "goal_reachable": goal_state in visited_bfs,
        "shortest_path_length": goal_distance,
        "average_branching_factor": round(avg_branching, 2),
        "search_space_size": f"{len(graph)} nodes, {avg_branching:.1f} avg branches per node",
    }


def demonstrate_bfs(
    initial_state: dict,
    goal_state: dict,
    graph: dict,
) -> dict:
    """High-level demonstration function for UI/AI Lab integration.
    
    Provides a structured demonstration of BFS concepts:
    - Initial state and goal state definitions
    - Search space graph structure
    - Node expansion order
    - Final search path and result
    """
    init_id = initial_state.get("id", initial_state.get("name", "start"))
    goal_id = goal_state.get("id", goal_state.get("name", "goal"))
    
    # Get search results
    search_result = bfs_find_path(
        initial_state=init_id,
        goal_state=goal_id,
        graph=graph,
    )
    
    # Get space info
    space_info = bfs_search_space_info(
        initial_state=init_id,
        goal_state=goal_id,
        graph=graph,
    )
    
    return {
        "algorithm": "BFS (Breadth-First Search)",
        "initial_state": init_id,
        "goal_state": goal_id,
        "goal_reached": search_result["goal_reached"],
        "search_path": search_result["path"],
        "nodes_expanded": search_result["nodes_expanded"],
        "search_order": search_result["search_order"],
        "path_length": search_result["path_length"],
        "search_space_info": space_info,
        "demonstration_notes": _get_bfs_demonstration_notes(search_result, space_info),
    }


def _get_bfs_demonstration_notes(
    search_result: dict,
    space_info: dict,
) -> str:
    """Generate human-readable notes for BFS demonstration."""
    notes_parts = []
    
    if search_result["goal_reached"]:
        notes_parts.append(
            f"Goal state '{search_result['path'][-1]}' was reached!"
        )
        notes_parts.append(
            f"Found path in {search_result['path_length']} steps: "
            f"{' -> '.join(search_result['path'])}"
        )
    else:
        notes_parts.append(
            f"Goal state '{space_info['goal_reachable']}' is not reachable "
            f"from initial state within this search space."
        )
    
    notes_parts.append(
        f"BFS expanded {search_result['nodes_expanded']} nodes "
        f"in its search for the goal."
    )
    
    if not search_result["goal_reached"] and space_info["goal_reachable"]:
        notes_parts.append(
            f"Note: The goal exists in the graph but is not reachable "
            f"from the initial state via the available edges."
        )
    
    return " ".join(notes_parts)