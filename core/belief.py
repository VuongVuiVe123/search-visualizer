"""Tìm kiếm trong không gian belief: môi trường KHÔNG CẢM BIẾN (sensorless) và QUAN SÁT MỘT PHẦN (partially observable),
như hai notebook BFS_DFS_Sensorless_8puzzle_vacuum và BFS_DFS_PartiallyObservable_8puzzle_vacuum.

Tác tử không biết chắc mình đang ở trạng thái nào, nên nó tìm trên các BELIEF: một belief là tuple các trạng thái vật lý
có thể đang xảy ra (đã bỏ trùng và sắp xếp, để hai belief cùng các trạng thái thì bằng nhau).
    không cảm biến      belief ban đầu gồm mọi trạng thái có thể (8-puzzle: một nhóm bàn cờ cho trước)
    quan sát một phần   cảm biến loại bớt các trạng thái không khớp với điều nhìn thấy → belief ban đầu nhỏ hơn
Hai môi trường dùng CHUNG thuật toán: BFS và DFS của core/algorithms chạy nguyên văn trên bài toán belief.
    actions(belief)          mọi hành động (8-puzzle: cả 4 hướng, đi vào tường thì ô trống đứng yên)
    result(belief, action)   apply_action: làm hành động trên từng trạng thái trong belief
    is_goal                  belief là đích khi MỌI trạng thái trong nó là đích. Vì apply_action đã bỏ trùng,
                             điều đó đúng khi và chỉ khi belief == (goal,): nên goal_condition = (goal,)
                             và hàm is_goal(problem, state) chung (state == problem.goal_condition) dùng được luôn.
"""
from core.problem import Problem

ENVS = ("sensorless", "partial")
ENV_TEXT = {"sensorless": "không cảm biến", "partial": "quan sát một phần"}


def apply_action(belief, action, result):
    new_states = []
    for state in belief:
        new_state = result(state, action)
        if new_state not in new_states:
            new_states.append(new_state)
    new_states.sort()
    return tuple(new_states)


def is_goal_belief(problem, belief):
    """is_goal của notebook (mọi trạng thái trong belief đều là đích); dùng để kiểm tra, thuật toán không gọi."""
    for state in belief:
        if state not in problem.goal_condition:
            return False
    return True


def make_belief(states):
    """Belief từ một danh sách trạng thái: bỏ trùng, sắp xếp."""
    out = []
    for s in states:
        if s not in out:
            out.append(s)
    out.sort()
    return tuple(out)


def make_belief_problem(initial_belief, goal_state, actions, result, describe=None):
    """Bài toán trên không gian belief. actions: danh sách hành động (giống nhau với mọi belief),
    result: hàm result(state, action) của bài toán vật lý."""
    problem = Problem(make_belief(initial_belief), (goal_state,), lambda belief: list(actions),
                      lambda belief, action: apply_action(belief, action, result))
    problem.belief = True
    problem.describe = describe
    return problem
