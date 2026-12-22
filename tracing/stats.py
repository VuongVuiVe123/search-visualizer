"""Chạy nhanh thuật toán (không ghi từng dòng) để đếm số bước và số nút phải mở,
và tạo bài ngẫu nhiên vừa sức trình chiếu. Vẫn dùng đúng hàm trong core/algorithms/.
"""
import random

from core.algorithms import (ALGORITHMS, AND_OR_SEARCH, BEAM_K, DEEPENING_ALGORITHMS, LIMITED_ALGORITHMS,
                             LOCAL_ALGORITHMS, LOCAL_BEAM_SEARCH, RECURSIVE_ALGORITHMS, schedule)
from core.algorithms.and_or import failure
from core.local_search import value_of
from core.problem import Problem, is_goal
from problems import PROBLEMS
from tracing.algorithm_info import (ALGORITHM_INFO, BELIEF_ALGORITHM_INFO, DEEPENING_ALGORITHM_INFO,
                                    LIMITED_ALGORITHM_INFO, LOCAL_ALGORITHM_INFO)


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


# ---------------- Hill Climbing, Simulated Annealing, RBFS ----------------

def quick_local(algo_key, problem, seed=1, cap=None):
    """Chạy nhanh Hill Climbing / SA / RBFS. Trả về [số bước, số nút, câu nhận xét, có tới đích không];
    None nếu RBFS phải sinh quá `cap` nút (mặc định: limit trong algorithm_info)."""
    if algo_key == "hill":
        current, path = LOCAL_ALGORITHMS["hill"](problem)
        steps, goal = len(path) - 1, is_goal(problem, current)
        if goal:
            return [steps, steps + 1, f"Leo đồi tới ĐÍCH sau {steps} bước leo.", True]
        return [steps, steps + 1, f"Leo đồi dừng sau {steps} bước, kẹt ở cực đại cục bộ (VALUE = "
                                  f"{value_of(problem, current)}), chưa tới đích.", False]
    if algo_key == "sa":
        saved = random.getstate()
        random.seed(seed)
        try:
            current, history = LOCAL_ALGORITHMS["sa"](problem, schedule)
        finally:
            random.setstate(saved)
        moved = sum(1 for row in history if row[5] != "từ chối")
        goal = is_goal(problem, current)
        tail = "kết thúc ở ĐÍCH." if goal else f"kết thúc ở VALUE = {value_of(problem, current)}, chưa tới đích."
        return [moved, moved + 1, f"SA (seed {seed}) chạy {len(history)} lần lặp, đổi current {moved} lần, {tail}", goal]
    cap = cap or LOCAL_ALGORITHM_INFO[algo_key]["limit"]
    made = 0

    def counting_result(state, action):
        nonlocal made
        made += 1
        if made >= cap:
            raise _TooBig
        return problem.result(state, action)

    counted = Problem(problem.initial_state, problem.goal_condition, problem.actions, counting_result,
                      problem.step_cost, problem.heuristic, problem.value)
    try:
        path = RECURSIVE_ALGORITHMS[algo_key](counted)
    except (_TooBig, RecursionError):
        return None
    if path is None:
        return None
    steps = len(path) - 1
    return [steps, made + 1, f"RBFS tìm được lời giải {steps} bước, sinh {made + 1} nút.", True]


def random_local(problem_id, algo_key, goal_state=None, tries=150):
    """Bài ngẫu nhiên cho Hill Climbing / SA / RBFS. Trả về (đầu, đích, seed hoặc None).
    RBFS: xáo tới khi lời giải có ít nhất 2 bước mà số nút vẫn vừa sức theo dõi (một phần ba giới hạn)."""
    pmod = PROBLEMS[problem_id]
    seed = random.randint(2, 999) if algo_key == "sa" else None
    for _ in range(tries):
        goal = tuple(goal_state) if goal_state is not None else pmod.random_goal()
        init = pmod.scramble(goal)
        if init == goal:
            continue
        if algo_key != "rbfs":
            return init, goal, seed
        st = quick_local(algo_key, pmod.make_problem(init, goal), cap=LOCAL_ALGORITHM_INFO[algo_key]["limit"] // 3)
        if st is not None and st[0] >= 2:
            return init, goal, seed
    presets = pmod.PRESETS[algo_key] if isinstance(pmod.PRESETS, dict) else pmod.ALGO_PRESETS[algo_key]
    p = presets[0]
    return p[1], p[2] if len(p) > 2 else pmod.GOAL_STATE, seed


# ---------------- AND-OR Search, Local Beam Search ----------------

def plan_size(plan):
    """Số hành động trong kế hoạch có điều kiện (đếm mọi nhánh)."""
    if plan == failure or len(plan) == 0:
        return 0
    return 1 + sum(plan_size(sub) for sub in plan[1].values())


def quick_belief(algo_key, problem, param=None, cap=None):
    """Chạy nhanh AND-OR / Beam. Trả về [số bước, số nút, câu nhận xét, có kết quả không];
    None nếu AND-OR phải gọi problem.results quá `cap` lần (mặc định: limit trong algorithm_info).
    param: seed của random với Beam (AND-OR không dùng: kiểu môi trường đã nằm trong problem.results)."""
    if algo_key == "beam":
        seed = 1 if param is None else param
        saved = random.getstate()
        random.seed(seed)
        try:
            found, history = LOCAL_BEAM_SEARCH(problem, BEAM_K)
        finally:
            random.setstate(saved)
        rounds = len(history) - 1
        head = f"Beam không dùng trạng thái đầu: tự sinh k = {BEAM_K} trạng thái ngẫu nhiên (seed {seed}), "
        if found is not None:
            return [rounds, BEAM_K * len(history), head + f"tới ĐÍCH ở vòng {rounds}.", True]
        return [rounds, BEAM_K * len(history), head + f"dừng sau {len(history)} vòng, chưa tới đích.", False]
    cap = cap or BELIEF_ALGORITHM_INFO[algo_key]["limit"]
    calls = 0

    def counting_results(state, action):
        nonlocal calls
        calls += 1
        if calls > cap:
            raise _TooBig
        return problem.results(state, action)

    counted = Problem(problem.initial_state, problem.goal_condition, problem.actions, problem.result,
                      problem.step_cost, problem.heuristic, problem.value, counting_results, problem.random_state)
    try:
        plan = AND_OR_SEARCH(counted)
    except (_TooBig, RecursionError):
        return None
    if plan == failure:
        return [0, calls, "AND-OR trả về failure: không có kế hoạch nào chắc chắn tới đích.", False]
    if len(plan) == 0:
        return [0, calls, "Trạng thái đầu đã là đích: empty_plan.", True]
    n = plan_size(plan)
    return [n, calls, f"AND-OR tìm được kế hoạch có điều kiện gồm {n} hành động, bắt đầu bằng «{plan[0]}».", True]


def random_belief(problem_id, algo_key, goal_state=None, tries=150):
    """Bài ngẫu nhiên cho AND-OR / Beam. Trả về (đầu, đích, tham số): seed với Beam,
    kiểu môi trường với AND-OR ("erratic" với robot hút bụi, None với 8-puzzle)."""
    pmod = PROBLEMS[problem_id]
    if algo_key == "beam":
        goal = tuple(goal_state) if goal_state is not None else pmod.random_goal()
        return pmod.scramble(goal), goal, random.randint(2, 999)
    model = "erratic" if problem_id == "vacuum" else None
    cap = BELIEF_ALGORITHM_INFO[algo_key]["limit"] // 2
    for _ in range(tries):
        goal = tuple(goal_state) if goal_state is not None else pmod.random_goal()
        init = pmod.scramble(goal)
        if init != goal and quick_belief(algo_key, pmod.make_problem(init, goal, model), cap=cap) is not None:
            return init, goal, model
    p = pmod.ALGO_PRESETS[algo_key][1] if hasattr(pmod, "ALGO_PRESETS") else pmod.PRESETS[algo_key][0]
    return p[1], p[2], p[3]


# ---------------- BFS / DFS trên belief: môi trường không cảm biến / quan sát một phần ----------------

def random_env(problem_id, algo_key, env, goal_state=None, tries=80):
    """Belief ngẫu nhiên cho BFS / DFS mà thuật toán giải được trong giới hạn số nút.
    Trả về (belief ban đầu, đích, môi trường, ghi chú); hết lượt thử thì dùng bài mẫu đầu."""
    pmod = PROBLEMS[problem_id]
    for _ in range(tries):
        init, goal, note = pmod.random_belief_initial(env, goal_state)
        if quick(algo_key, pmod.make_belief_problem(init, goal)) is not None:
            return init, goal, env, note
    p = pmod.BELIEF_PRESETS[env][0]
    return p[1], p[2], env, p[3]
