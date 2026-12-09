"""Tìm kiếm sâu dần (Iterative Deepening Search).

Gọi DLS với giới hạn độ sâu 0, 1, 2, ... cho tới khi kết quả không còn là "cutoff":
  - tìm được lời giải (danh sách trạng thái) thì trả về ngay, lời giải có ít bước nhất (giống BFS);
  - "failure" nghĩa là đã thử hết mọi nhánh, chắc chắn không có lời giải.
DLS ở đây viết đệ quy: Recursive_DLS(node, problem, limit) giảm limit 1 mỗi lần gọi xuống nút con,
tới limit == 0 thì cắt nhánh và trả về "cutoff".
Giao diện hiển thị cả ba hàm IDS, DLS, Recursive_DLS và chạy từng dòng (tracing/ids_tracer.py).
"""
from core.node import Node, child_node, solution
from core.problem import is_goal


def IDS(problem):
    depth = 0
    while True:
        result = DLS(problem, depth)
        if result != "cutoff":
            return result
        depth = depth + 1


def DLS(problem, limit):
    return Recursive_DLS(Node(problem.initial_state), problem, limit)


def Recursive_DLS(node, problem, limit):
    if is_goal(problem, node.state):
        return solution(node)
    elif limit == 0:
        return "cutoff"
    else:
        cutoff_occurred = False
        for action in problem.actions(node.state):
            child = child_node(problem, node, action)
            result = Recursive_DLS(child, problem, limit - 1)
            if result == "cutoff":
                cutoff_occurred = True
            elif result != "failure":
                return result
        if cutoff_occurred:
            return "cutoff"
        else:
            return "failure"
