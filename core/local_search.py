"""Phần dùng chung của tìm kiếm cục bộ (Hill Climbing, Simulated Annealing).

Tìm kiếm cục bộ không dựng cây nút: chỉ giữ một trạng thái current và nhìn các trạng thái kề của nó.
    value_of(problem, state)  độ "tốt" của trạng thái (bài toán tự định nghĩa hàm value), càng lớn càng tốt
    expand(problem, state)    các trạng thái kề: thử mọi hành động, bỏ những hành động không làm đổi trạng thái
"""


def value_of(problem, state):
    return problem.value(state, problem.goal_condition)


def expand(problem, state):
    successors = []
    for action in problem.actions(state):
        new_state = problem.result(state, action)
        if new_state != state:
            successors.append(new_state)
    return successors
