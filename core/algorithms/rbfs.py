"""Tìm kiếm tốt nhất đầu tiên đệ quy (Recursive Best-First Search, RBFS).

Giống A* (f = g + h) nhưng chỉ dùng bộ nhớ tuyến tính: đi sâu xuống nút con có f nhỏ nhất, kèm giới hạn
f_limit = f của phương án tốt thứ hai (alternative). Khi f của nhánh đang đi vượt f_limit thì quay lui,
và ghi nhớ f mới (best.f) của nhánh đó để sau này còn quay lại nếu nó lại trở thành tốt nhất.
Trả về danh sách trạng thái từ đầu tới đích, hoặc None.
Giao diện hiển thị cả hai hàm RBFS, RBFS_RECURSIVE và chạy từng dòng (tracing/rbfs_tracer.py).
"""
from core.best_first import h_value
from core.node import Node, child_node, solution
from core.problem import is_goal

infinity = float("inf")


def expand_node(problem, node):
    successors = []
    for action in problem.actions(node.state):
        successors.append(child_node(problem, node, action))
    return successors


def find_best(successors):
    best = successors[0]
    for child in successors:
        if child.f < best.f:
            best = child
    return best


def second_lowest_f(successors, best):
    alternative = float("inf")
    for child in successors:
        if child is not best and child.f < alternative:
            alternative = child.f
    return alternative


def RBFS(problem):
    node = Node(problem.initial_state)
    node.f = h_value(problem, node.state)
    result, f = RBFS_RECURSIVE(node, problem, infinity)
    return result


def RBFS_RECURSIVE(node, problem, f_limit):
    if is_goal(problem, node.state):
        return solution(node), node.f

    successors = expand_node(problem, node)
    if len(successors) == 0:
        return None, infinity

    for child in successors:
        child.f = max(child.path_cost + h_value(problem, child.state), node.f)

    while True:
        best = find_best(successors)
        if best.f > f_limit:
            return None, best.f
        alternative = second_lowest_f(successors, best)
        result, best.f = RBFS_RECURSIVE(best, problem, min(f_limit, alternative))
        if result is not None:
            return result, best.f
