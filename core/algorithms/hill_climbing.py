"""Leo đồi (Hill Climbing, dạng dốc nhất: steepest-ascent).

Mỗi vòng chọn hàng xóm có VALUE lớn nhất; nếu nó không tốt hơn current thì dừng (đã ở đỉnh, có thể chỉ là
cực đại cục bộ, không phải đích). Không quay lui, không nhớ nút đã đi.
Trả về (trạng thái cuối, đường leo = danh sách trạng thái đã đi qua).
Giao diện hiển thị cả ba hàm HILL_CLIMBING, highest_valued_successor, expand và chạy từng dòng.
"""
from core.local_search import expand, value_of


def HILL_CLIMBING(problem):
    current = problem.initial_state
    path = [current]
    while True:
        neighbor = highest_valued_successor(problem, current)
        if value_of(problem, neighbor) <= value_of(problem, current):
            return current, path
        current = neighbor
        path.append(current)


def highest_valued_successor(problem, state):
    successors = expand(problem, state)
    if len(successors) == 0:
        return state
    best = successors[0]
    for neighbor in successors:
        if value_of(problem, neighbor) > value_of(problem, best):
            best = neighbor
    return best
