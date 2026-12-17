"""AND-OR Search cho môi trường không tất định: một hành động có thể cho NHIỀU kết quả (problem.results).

Kế hoạch trả về là kế hoạch có điều kiện:
    empty_plan                  đã ở đích, không cần làm gì
    [action, {state: plan}]     làm action, rồi tùy trạng thái thực sự gặp phải mà làm tiếp kế hoạch con
    failure                     không có kế hoạch nào chắc chắn tới đích
OR_SEARCH chọn MỘT hành động dùng được; AND_SEARCH đòi MỌI kết quả của hành động đó đều có kế hoạch.
path là các trạng thái trên nhánh đang xét: gặp lại một trạng thái trên path thì coi là vòng lặp → failure.
"""
failure = "failure"
empty_plan = []


def GOAL_TEST(problem, state):
    return state == problem.goal_condition


def AND_OR_SEARCH(problem):
    return OR_SEARCH(problem.initial_state, problem, [])


def OR_SEARCH(state, problem, path):
    if GOAL_TEST(problem, state):
        return empty_plan

    if state in path:
        return failure

    for action in problem.actions(state):
        plan = AND_SEARCH(problem.results(state, action), problem, path + [state])
        if plan != failure:
            return [action, plan]
    return failure


def AND_SEARCH(states, problem, path):
    conditional_plan = {}

    for state in states:
        plan = OR_SEARCH(state, problem, path)
        if plan == failure:
            return failure
        conditional_plan[state] = plan

    return conditional_plan
