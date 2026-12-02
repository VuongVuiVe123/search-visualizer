"""Tìm kiếm giới hạn độ sâu (Depth-Limited Search), viết bằng đệ quy.

Giống DFS nhưng không đi sâu quá `limit` bước:
  - mỗi lần gọi đệ quy xuống nút con thì limit giảm 1; tới limit == 0 thì dừng nhánh đó và trả về "cutoff";
  - kết quả có 3 loại: lời giải (danh sách trạng thái), "cutoff" (chưa thấy trong giới hạn này,
    tăng limit có thể thấy), "failure" (đã thử hết, chắc chắn không có lời giải);
  - không có frontier hay explored: ngăn xếp chính là ngăn xếp lời gọi đệ quy.
Khác BFS / DFS / UCS: hàm nhận thêm tham số `limit`, nên không nằm trong ALGORITHMS
(giao diện web hiện chỉ phát lại thuật toán dạng vòng lặp có frontier). Bản trực quan hóa DLS
nằm ở desktop/8puzzle_dls.py và desktop/vacuum_dls.py.
"""
from core.node import Node, child_node, solution
from core.problem import is_goal


def recursive_dls(problem, node, limit):
    if is_goal(problem, node.state):
        return solution(node)
    if limit == 0:
        return "cutoff"
    cutoff_occurred = False
    for action in problem.actions(node.state):
        child = child_node(problem, node, action)
        result = recursive_dls(problem, child, limit - 1)
        if result == "cutoff":
            cutoff_occurred = True
        elif result != "failure":
            return result
    if cutoff_occurred:
        return "cutoff"
    return "failure"


def DLS(problem, limit):
    node = Node(problem.initial_state)
    return recursive_dls(problem, node, limit)
