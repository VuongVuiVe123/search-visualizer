"""Local Beam Search: giữ k trạng thái cùng lúc (bắt đầu từ k trạng thái ngẫu nhiên, problem.random_state).
Mỗi vòng gom mọi hàng xóm của cả k trạng thái (all_successors), rồi giữ lại k hàng xóm có VALUE lớn nhất (k_best).
Dừng khi một trạng thái là đích, khi không còn hàng xóm, hoặc sau max_loops vòng.
Trả về (trạng thái đích hoặc None, history = danh sách k trạng thái của từng vòng).
"""
from core.local_search import expand, value_of
from core.problem import is_goal


def all_successors(problem, states):
    successors = []
    for state in states:
        for neighbor in expand(problem, state):
            if neighbor not in successors:
                successors.append(neighbor)
    return successors


def k_best(problem, successors, k):
    remaining = successors.copy()
    best = []
    while len(best) < k and len(remaining) > 0:
        top = remaining[0]
        for state in remaining:
            if value_of(problem, state) > value_of(problem, top):
                top = state
        best.append(top)
        remaining.remove(top)
    return best


def LOCAL_BEAM_SEARCH(problem, k, max_loops=50):
    states = []
    while len(states) < k:
        state = problem.random_state()
        if state not in states:
            states.append(state)

    history = []
    loops = 0
    while loops < max_loops:
        history.append(states)

        for state in states:
            if is_goal(problem, state):
                return state, history

        successors = all_successors(problem, states)
        if len(successors) == 0:
            return None, history

        states = k_best(problem, successors, k)
        loops = loops + 1
    return None, history
