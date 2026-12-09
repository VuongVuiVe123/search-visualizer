"""Tìm kiếm A* (A-star).

Frontier là hàng đợi ưu tiên theo f(n) = g(n) + h(n): chi phí đã đi cộng ước lượng còn lại tới đích.
Kiểm tra đích khi LẤY nút ra; với heuristic không đánh giá quá cao (admissible), lời giải tìm được rẻ nhất.
Hàm A_STAR_SEARCH bên dưới chính là hàm giao diện chạy và hiển thị từng dòng.
"""
from core.best_first import PriorityQueue, find_in_frontier, h_value, is_empty, pop, push
from core.node import Node, child_node, solution
from core.problem import is_goal


def A_STAR_SEARCH(problem):
    node = Node(problem.initial_state)
    node.priority = node.path_cost + h_value(problem, node.state)
    frontier = PriorityQueue()
    push(frontier, node)
    explored = []
    while not is_empty(frontier):
        node = pop(frontier)
        if is_goal(problem, node.state):
            return solution(node)
        explored.append(node.state)
        for action in problem.actions(node.state):
            child = child_node(problem, node, action)
            child.priority = child.path_cost + h_value(problem, child.state)
            existing = find_in_frontier(frontier, child.state)
            if child.state not in explored and existing is None:
                push(frontier, child)
            elif existing is not None:
                if child.priority < existing.priority:
                    frontier.remove(existing)
                    push(frontier, child)
    return None
