"""Mô tả một bài toán tìm kiếm.

Mỗi bài toán (xem thư mục problems/) đưa vào:
    initial_state   trạng thái ban đầu
    goal_condition  trạng thái đích
    actions         hàm actions(state)            -> danh sách hành động làm được
    result          hàm result(state, action)     -> trạng thái mới sau hành động
    step_cost       hàm step_cost(state, action)  -> chi phí của một bước đi (UCS dùng)
                    bỏ trống thì mọi bước đều tốn 1
    heuristic       hàm heuristic(state, goal)    -> ước lượng chi phí còn lại tới đích (Greedy, A*, RBFS dùng)
                    bỏ trống thì luôn bằng 0
    value           hàm value(state, goal)        -> độ "tốt" của trạng thái, càng lớn càng tốt (Hill Climbing,
                    Simulated Annealing dùng); bỏ trống thì luôn bằng 0
    results         hàm results(state, action)    -> DANH SÁCH các trạng thái có thể xảy ra (môi trường không tất
                    định, AND-OR Search dùng); bỏ trống thì chỉ có một kết quả [result(state, action)]
    random_state    hàm random_state()            -> một trạng thái ngẫu nhiên (Local Beam Search dùng)
"""


def unit_step_cost(state, action):
    """Chi phí mặc định: bước nào cũng tốn 1."""
    return 1


def zero_heuristic(state, goal):
    """Heuristic mặc định: luôn bằng 0."""
    return 0


def no_value(state, goal):
    """VALUE mặc định: luôn bằng 0 (bài toán nên tự định nghĩa hàm value)."""
    return 0


class Problem:
    def __init__(self, initial_state, goal_condition, actions, result, step_cost=unit_step_cost,
                 heuristic=zero_heuristic, value=no_value, results=None, random_state=None):
        self.initial_state = initial_state
        self.goal_condition = goal_condition
        self.actions = actions
        self.result = result
        self.step_cost = step_cost
        self.heuristic = heuristic
        self.value = value
        self.results = results or (lambda state, action: [result(state, action)])
        self.random_state = random_state


def is_goal(problem, state):
    return state == problem.goal_condition
