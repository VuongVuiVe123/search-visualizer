"""Tìm kiếm tham lam (Greedy Best-First Search).

Frontier là hàng đợi ưu tiên theo h(n): luôn mở nút TRÔNG GẦN ĐÍCH NHẤT trước, không để ý chi phí đã đi.
Nhanh nhưng không đảm bảo lời giải rẻ nhất.
Hàm GREEDY_BEST_FIRST_SEARCH bên dưới chính là hàm giao diện chạy và hiển thị từng dòng.
"""
from core.best_first import PriorityQueue, find_in_frontier, h_value, is_empty, pop, push
from core.node import Node, child_node, solution
from core.problem import is_goal


def GREEDY_BEST_FIRST_SEARCH(problem):
    node = Node(problem.initial_state)
    node.priority = h_value(problem, node.state)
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
            child.priority = h_value(problem, child.state)
            existing = find_in_frontier(frontier, child.state)
            if child.state not in explored and existing is None:
                push(frontier, child)
            elif existing is not None:
                if child.priority < existing.priority:
                    frontier.remove(existing)
                    push(frontier, child)
    return None
