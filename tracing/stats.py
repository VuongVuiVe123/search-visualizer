"""Chạy nhanh thuật toán (không ghi từng dòng) để đếm số bước và số nút phải mở,
và tạo bài ngẫu nhiên vừa sức trình chiếu. Vẫn dùng đúng hàm trong core/algorithms/.
"""
from core.algorithms import ALGORITHMS, DEEPENING_ALGORITHMS, LIMITED_ALGORITHMS
from core.problem import Problem
from problems import PROBLEMS
from tracing.algorithm_info import ALGORITHM_INFO, DEEPENING_ALGORITHM_INFO, LIMITED_ALGORITHM_INFO


class _TooBig(Exception):
    pass


def quick(algo_key, problem, limit=None):
    """(số bước của lời giải, số nút đã mở); None nếu không có lời giải hoặc phải mở quá `limit` nút.

    Đếm số nút đã mở bằng cách đếm số lần thuật toán gọi problem.actions(...) (mỗi nút mở gọi đúng 1 lần).
    """
    limit = limit or ALGORITHM_INFO[algo_key]["limit"]
    opened = 0

    def counting_actions(state):
        nonlocal opened
        opened += 1
        if opened > limit:
            raise _TooBig
        return problem.actions(state)

    counted = Problem(problem.initial_state, problem.goal_condition, counting_actions, problem.result,
                      problem.step_cost, problem.heuristic)
    try:
        path = ALGORITHMS[algo_key](counted)
    except _TooBig:
        return None
    if path is None:
        return None
    return len(path) - 1, opened


def random_initial(problem_id, algo_key, goal_state=None, tries=120):
    """Xáo trạng thái đầu ngẫu nhiên tới khi thuật toán giải được trong giới hạn số nút."""
    pmod = PROBLEMS[problem_id]
    goal_state = tuple(goal_state) if goal_state is not None else pmod.random_goal()
    s = goal_state
    for _ in range(tries):
        s = pmod.scramble(goal_state)
        if quick(algo_key, pmod.make_problem(s, goal_state)) is not None:
            break
    return s, goal_state


# ---------------- thuật toán có giới hạn độ sâu (DLS) ----------------

def quick_limited(algo_key, problem, limit, cap=None):
    """Chạy DLS(problem, limit) không ghi từng dòng. Trả về (kết quả, số bước, số nút đã sinh):
    kết quả là "found" / "cutoff" / "failure", số bước là None nếu không tìm thấy lời giải.
    Trả về None nếu phải sinh quá `cap` nút (đếm số lần gọi problem.result(...), cộng thêm nút gốc)."""
    cap = cap or LIMITED_ALGORITHM_INFO[algo_key]["limit"]
    made = 0

    def counting_result(state, action):
        nonlocal made
        made += 1
        if made >= cap:
            raise _TooBig
        return problem.result(state, action)

    counted = Problem(problem.initial_state, problem.goal_condition, problem.actions, counting_result,
                      problem.step_cost, problem.heuristic)
    try:
        r = LIMITED_ALGORITHMS[algo_key](counted, limit)
    except _TooBig:
        return None
    if isinstance(r, list):
        return "found", len(r) - 1, made + 1
    return r, None, made + 1


def shallowest(algo_key, problem):
    """Giới hạn nhỏ nhất để DLS tìm thấy lời giải: thử limit = 0, 1, 2, ... (giống tìm kiếm sâu dần IDS).
    Trả về (số bước, số nút đã sinh, giới hạn); None nếu không có lời giải, quá max_depth hoặc quá nhiều nút."""
    for limit in range(LIMITED_ALGORITHM_INFO[algo_key]["max_depth"] + 1):
        r = quick_limited(algo_key, problem, limit)
        if r is None or r[0] == "failure":
            return None
        if r[0] == "found":
            return r[1], r[2], limit
    return None


def fit_limit(algo_key, problem):
    """Giới hạn nên dùng cho một bài tự đặt: giới hạn nhỏ nhất tìm thấy lời giải, nếu không có thì
    giới hạn lớn nhất mà số nút sinh ra vẫn vừa sức trình chiếu."""
    best = 0
    for limit in range(LIMITED_ALGORITHM_INFO[algo_key]["max_depth"] + 1):
        r = quick_limited(algo_key, problem, limit)
        if r is None:
            break
        best = limit
        if r[0] != "cutoff":
            break
    return best


def random_limited(problem_id, algo_key, goal_state=None, tries=200):
    """Bài ngẫu nhiên cho DLS: xáo tới khi DLS giải được với giới hạn vừa đủ nhỏ.
    Trả về (trạng thái đầu, đích, giới hạn nhỏ nhất tìm được lời giải)."""
    pmod = PROBLEMS[problem_id]
    cap = LIMITED_ALGORITHM_INFO[algo_key]["limit"] // 3          # bài vừa sức theo dõi
    for _ in range(tries):
        goal = tuple(goal_state) if goal_state is not None else pmod.random_goal()
        init = pmod.scramble(goal)
        best = shallowest(algo_key, pmod.make_problem(init, goal))
        if best is not None and best[2] >= 1 and best[1] <= cap:
            return init, goal, best[2]
    _, init, goal, limit = pmod.DLS_PRESETS[0]
    return init, goal, limit


# ---------------- IDS: gọi DLS với giới hạn 0, 1, 2, ... ----------------

def quick_deepening(algo_key, problem, cap=None):
    """Chạy IDS không ghi từng dòng. Trả về (số bước, số nút đã sinh qua mọi vòng, depth của vòng tìm thấy);
    None nếu không có lời giải, phải sinh quá `cap` nút hoặc lời giải sâu hơn max_depth."""
    info = DEEPENING_ALGORITHM_INFO[algo_key]
    cap = cap or info["limit"]
    made = 0

    def counting_result(state, action):
        nonlocal made
        made += 1
        if made >= cap:
            raise _TooBig
        return problem.result(state, action)

    counted = Problem(problem.initial_state, problem.goal_condition, problem.actions, counting_result,
                      problem.step_cost, problem.heuristic)
    try:
        r = DEEPENING_ALGORITHMS[algo_key](counted)
    except _TooBig:
        return None
    if not isinstance(r, list) or len(r) - 1 > info["max_depth"]:
        return None
    steps = len(r) - 1
    return steps, made + steps + 1, steps


def random_deepening(problem_id, algo_key, goal_state=None, tries=200):
    """Bài ngẫu nhiên cho IDS: xáo tới khi IDS giải được với số nút vừa sức theo dõi. Trả về (đầu, đích)."""
    pmod = PROBLEMS[problem_id]
    cap = DEEPENING_ALGORITHM_INFO[algo_key]["limit"] // 2
    for _ in range(tries):
        goal = tuple(goal_state) if goal_state is not None else pmod.random_goal()
        init = pmod.scramble(goal)
        best = quick_deepening(algo_key, pmod.make_problem(init, goal), cap)
        if best is not None and best[0] >= 1:
            return init, goal
    _, init, goal = pmod.IDS_PRESETS[0]
    return init, goal
