"""Module II — BFS Demonstration.

Implements Breadth-First Search on a career learning graph.
"""

from collections import deque
from typing import Dict, List, Optional


def bfs_demonstrate(
    initial_state: str,
    goal_state: str,
    graph: Dict[str, List[str]],
) -> dict:
    """Execute BFS to find a path from initial state to goal state.
    
    Args:
        initial_state: The starting node identifier
        goal_state: The target node identifier
        graph: Adjacency list representing the search space
    
    Returns:
        Dictionary with BFS search results
    """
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
        }
    
    visited = set()
    queue = deque([(initial_state, [initial_state])])
    visited.add(initial_state)
    search_order = []
    nodes_expanded = 0
    
    while queue:
        current_node, path = queue.popleft()
        nodes_expanded += 1
        search_order.append(current_node)
        
        if current_node == goal_state:
            return {
                "path": path,
                "nodes_expanded": nodes_expanded,
                "search_order": search_order,
                "goal_reached": True,
                "path_length": len(path) - 1,
            }
        
        for neighbor in graph.get(current_node, []):
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, path + [neighbor]))
    
    return {
        "path": [],
        "nodes_expanded": nodes_expanded,
        "search_order": search_order,
        "goal_reached": False,
        "path_length": 0,
    }