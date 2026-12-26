"""Module III — A* Demonstration.

Implements A* (A-Star) search on a learning roadmap graph.
"""

from typing import Dict, List, Optional


def astar_demonstrate(
    initial_state: str,
    goal_state: str,
    graph: Dict[str, List],
    heuristic: Optional[Dict[str, float]] = None,
) -> dict:
    """Execute A* search to find the optimal path from initial state to goal.
    
    Args:
        initial_state: The starting node identifier
        goal_state: The target node identifier
        graph: Weighted adjacency list or unweighted graph
        heuristic: Optional heuristic estimates h(n) for each node
    
    Returns:
        Dictionary with A* search results
    """
    if initial_state == goal_state:
        return {
            "path": [initial_state],
            "total_cost": 0,
            "g_cost": 0,
            "h_cost": heuristic.get(initial_state, 0) if heuristic else 0,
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
            "h_cost": 0,
            "nodes_expanded": 0,
            "explored_order": [],
            "goal_reached": False,
            "optimal": False,
        }
    
    # Simple A* implementation
    open_set = [(0, initial_state, [initial_state])]
    visited = set()
    g_costs = {initial_state: 0}
    nodes_expanded = 0
    explored_order = []
    
    while open_set:
        open_set.sort()  # Simple priority queue
        current_f, current, path = open_set.pop(0)
        
        if current in visited:
            continue
        
        visited.add(current)
        explored_order.append(current)
        nodes_expanded += 1
        
        if current == goal_state:
            total_g = g_costs.get(current, 0)
            h = heuristic.get(current, 0) if heuristic else 0
            return {
                "path": path,
                "total_cost": total_g + h,
                "g_cost": total_g,
                "h_cost": h,
                "nodes_expanded": nodes_expanded,
                "explored_order": explored_order,
                "goal_reached": True,
                "optimal": True,
            }
        
        for neighbor, *edge_data in graph.get(current, []):
            edge_cost = edge_data[0] if edge_data else 1
            new_g = g_costs.get(current, 0) + edge_cost
            
            if neighbor not in g_costs or new_g < g_costs.get(neighbor, float('inf')):
                g_costs[neighbor] = new_g
                new_path = path + [neighbor]
                h = heuristic.get(neighbor, 0) if heuristic else 0
                f = new_g + h
                open_set.append((f, neighbor, new_path))
    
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