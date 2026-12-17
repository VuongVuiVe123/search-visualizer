import ctypes
import inspect
import math
import random
import re
import sys

if sys.version_info < (3, 8):
    raise SystemExit("Cần Python 3.8 trở lên (máy này đang là " + sys.version.split()[0] + ").")


def _stop(message):
    print("\n" + message + "\n")
    try:
        input("Bấm Enter để đóng...")
    except EOFError:
        pass
    raise SystemExit(1)


class Node:
    def __init__(self, state, parent=None, action=None, path_cost=0, f=0):
        self.state = state
        self.parent = parent
        self.action = action
        self.path_cost = path_cost
        self.f = f


class Problem:
    def __init__(self, initial_state, goal_condition, actions, result, step_cost, heuristic, value):
        self.initial_state = initial_state
        self.goal_condition = goal_condition
        self.actions = actions
        self.result = result
        self.step_cost = step_cost
        self.heuristic = heuristic
        self.value = value


def is_goal(problem, state):
    return state == problem.goal_condition


def child_node(problem, parent, action):
    new_state = problem.result(parent.state, action)
    new_path_cost = parent.path_cost + problem.step_cost(parent.state, action)
    return Node(state=new_state, parent=parent, action=action, path_cost=new_path_cost)


def solution(node):
    path = []
    while node is not None:
        path.append(node.state)
        node = node.parent
    path.reverse()
    return path


def value_of(problem, state):
    return problem.value(state, problem.goal_condition)


def h_value(problem, state):
    return problem.heuristic(state, problem.goal_condition)


def expand(problem, state):
    successors = []
    for action in problem.actions(state):
        new_state = problem.result(state, action)
        if new_state != state:
            successors.append(new_state)
    return successors


def expand_node(problem, node):
    successors = []
    for action in problem.actions(node.state):
        successors.append(child_node(problem, node, action))
    return successors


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


def schedule(t):
    T = 0.98 ** t
    if T < 0.02:
        return 0
    return T


def SIMULATED_ANNEALING(problem, schedule):
    current = problem.initial_state
    history = []
    t = 0
    while True:
        t = t + 1
        T = schedule(t)
        if T == 0:
            return current, history

        next_state = random.choice(expand(problem, current))
        delta = value_of(problem, next_state) - value_of(problem, current)

        before = current
        if delta > 0:
            current = next_state
            outcome = "nhận (tốt hơn)"
        elif random.random() < math.exp(delta / T):
            current = next_state
            outcome = "nhận (theo xác suất)"
        else:
            outcome = "từ chối"
        history.append((t, T, before, next_state, delta, outcome))


infinity = float("inf")


def find_best(successors):
    best = successors[0]
    for child in successors:
        if child.f < best.f:
            best = child
    return best


def second_lowest_f(successors, best):
    alternative = float("inf")
    for child in successors:
        if child is not best and child.f < alternative:
            alternative = child.f
    return alternative


def RBFS(problem):
    node = Node(problem.initial_state)
    node.f = h_value(problem, node.state)
    result, f = RBFS_RECURSIVE(node, problem, infinity)
    return result


def RBFS_RECURSIVE(node, problem, f_limit):
    if is_goal(problem, node.state):
        return solution(node), node.f

    successors = expand_node(problem, node)
    if len(successors) == 0:
        return None, infinity

    for child in successors:
        child.f = max(child.path_cost + h_value(problem, child.state), node.f)

    while True:
        best = find_best(successors)
        if best.f > f_limit:
            return None, best.f
        alternative = second_lowest_f(successors, best)
        result, best.f = RBFS_RECURSIVE(best, problem, min(f_limit, alternative))
        if result is not None:
            return result, best.f


INITIAL_STATE = ("A", "D", "D")
GOAL_STATE = ("B", "C", "C")

PRESETS = {
    "hill": [
        ("2 phòng", INITIAL_STATE, GOAL_STATE),
        ("3 phòng", ("B", "D", "D", "D"), ("A", "C", "C", "C")),
        ("4 phòng", ("C", "C", "D", "D", "D"), ("D", "C", "C", "C", "C")),
    ],
    "sa": [
        ("2 phòng", INITIAL_STATE, GOAL_STATE, 1),
        ("3 phòng", ("A", "D", "D", "D"), ("C", "C", "C", "C"), 3),
        ("4 phòng", ("B", "D", "D", "D", "D"), ("D", "C", "C", "C", "C"), 2),
    ],
    "rbfs": [
        ("2 phòng", INITIAL_STATE, GOAL_STATE),
        ("3 phòng", ("C", "D", "D", "C"), ("A", "C", "C", "C")),
        ("4 phòng", ("C", "D", "D", "D", "C"), ("A", "C", "C", "C", "C")),
    ],
}
DEFAULT_ALGO = "hill"
MIN_ROOMS, MAX_ROOMS = 2, 6


def letter(i):
    return chr(65 + i)


def room_index(state):
    return ord(state[0]) - ord("A")


def make_state(pos, dirt):
    return (letter(pos),) + tuple("D" if d else "C" for d in dirt)


def make_goal(n, pos):
    return (letter(pos),) + ("C",) * n


def chi_so_phong(vi_tri):
    return ord(vi_tri) - ord("A") + 1


def ten_phong(k):
    return chr(ord("A") + k - 1)


def actions_vacuum(state):
    return ["Suck", "Left", "Right"]


def result_vacuum(state, action):
    new_state = list(state)
    so_phong = len(state) - 1
    k = chi_so_phong(state[0])
    if action == "Suck":
        new_state[k] = "C"
    elif action == "Left":
        if k > 1:
            new_state[0] = ten_phong(k - 1)
    elif action == "Right":
        if k < so_phong:
            new_state[0] = ten_phong(k + 1)
    return tuple(new_state)


def step_cost_vacuum(state, action):
    if action == "Suck":
        return 1
    return 2


def h_vacuum(state, goal):
    count = 0
    for i in range(len(state)):
        if state[i] != goal[i]:
            count = count + 1
    return count


def value_vacuum(state, goal):
    count = 0
    for k in range(len(state)):
        if state[k] != goal[k]:
            count = count + 1
    return -count


def move_cost_vacuum(prev_state, state):
    if prev_state[0] != state[0]:
        return 2
    return 1


move_cost = move_cost_vacuum

VALUE_HINT = "VALUE = - số vị trí khác đích, tính cả chỗ robot đứng"


def to_text_vacuum(state):
    return "(" + ",".join(state) + ")"


state_text = to_text_vacuum


def make_problem(initial_state=INITIAL_STATE, goal_state=GOAL_STATE):
    return Problem(tuple(initial_state), tuple(goal_state), actions_vacuum, result_vacuum, step_cost_vacuum, h_vacuum,
                   value_vacuum)


def solvable(initial_state, goal_state):
    return len(initial_state) == len(goal_state)


def random_goal(algo):
    n = random.randint(2, 4)
    return (ten_phong(random.randint(1, n)),) + ("C",) * n


def scramble(goal_state):
    n = len(goal_state) - 1
    dirt = [random.random() < 0.6 for _ in range(n)]
    if not any(dirt):
        dirt[random.randrange(n)] = True
    return (ten_phong(random.randint(1, n)),) + tuple("D" if d else "C" for d in dirt)


MO_TA = {
    "Suck": "hút bụi phòng hiện tại",
    "Left": "robot sang phòng bên trái",
    "Right": "robot sang phòng bên phải",
}


def describe_action(action):
    return MO_TA[action]


def action_between(a, b):
    if room_index(b) < room_index(a):
        return "Left"
    if room_index(b) > room_index(a):
        return "Right"
    if a != b:
        return "Suck"
    return None


def random_start(current_goal, algo):
    goal = random_goal(algo)
    return scramble(goal), goal


ALGO_ORDER = ["hill", "sa", "rbfs"]

ALGO_INFO = {
    "hill": dict(key="hill", name="Hill", full="Hill Climbing", l1="Leo đồi", fn=HILL_CLIMBING, kind="hill",
                 color=(110, 200, 255), replay="Chạy đường leo",
                 gates=("VALUE neighbor > best ?", "VALUE neighbor <= current ?"),
                 gate_col=(((104, 224, 150), (126, 140, 166)), ((255, 98, 112), (104, 224, 150))),
                 tags=("ĐÚNG", "SAI")),
    "sa": dict(key="sa", name="SA", full="Simulated Annealing", l1="Luyện kim", fn=SIMULATED_ANNEALING, kind="sa",
               color=(255, 150, 90), replay="Chạy đường đi",
               gates=("delta > 0 ?", "random() < e^(delta/T) ?"),
               gate_col=(((104, 224, 150), (126, 140, 166)), ((255, 214, 90), (255, 98, 112))),
               tags=("ĐÚNG", "SAI")),
    "rbfs": dict(key="rbfs", name="RBFS", full="Recursive Best-First Search", l1="Đệ quy f", fn=RBFS, kind="rbfs",
                 color=(190, 150, 255), replay="Chạy lời giải", limit=320,
                 gates=("is_goal(node.state) ?", "best.f > f_limit ?"),
                 gate_col=(((255, 214, 90), (104, 224, 150)), ((255, 98, 112), (104, 224, 150))),
                 tags=("ĐÚNG", "SAI")),
}

HC_ROLES = [
    ("hc_init", r"^current = problem\.initial_state$"),
    ("hc_path", r"^path = \[current\]$"),
    ("hc_loop", r"^while True:$"),
    ("hc_call", r"^neighbor = highest_valued_successor\(problem, current\)$"),
    ("hc_check", r"^if value_of\(problem, neighbor\) <= value_of\(problem, current\):$"),
    ("hc_return", r"^return current, path$"),
    ("hc_move", r"^current = neighbor$"),
    ("hc_append", r"^path\.append\(current\)$"),
]

HV_ROLES = [
    ("hv_expand", r"^successors = expand\(problem, state\)$"),
    ("hv_empty", r"^if len\(successors\) == 0:$"),
    ("hv_return_state", r"^return state$"),
    ("hv_best0", r"^best = successors\[0\]$"),
    ("hv_for", r"^for neighbor in successors:$"),
    ("hv_cmp", r"^if value_of\(problem, neighbor\) > value_of\(problem, best\):$"),
    ("hv_set", r"^best = neighbor$"),
    ("hv_return", r"^return best$"),
]

EX_ROLES = [
    ("ex_init", r"^successors = \[\]$"),
    ("ex_for", r"^for action in problem\.actions\(state\):$"),
    ("ex_result", r"^new_state = problem\.result\(state, action\)$"),
    ("ex_same", r"^if new_state != state:$"),
    ("ex_add", r"^successors\.append\(new_state\)$"),
    ("ex_return", r"^return successors$"),
]

SA_ROLES = [
    ("sa_init", r"^current = problem\.initial_state$"),
    ("sa_hist", r"^history = \[\]$"),
    ("sa_t0", r"^t = 0$"),
    ("sa_loop", r"^while True:$"),
    ("sa_tick", r"^t = t \+ 1$"),
    ("sa_temp", r"^T = schedule\(t\)$"),
    ("sa_zero", r"^if T == 0:$"),
    ("sa_return", r"^return current, history$"),
    ("sa_next", r"^next_state = random\.choice\(expand\(problem, current\)\)$"),
    ("sa_delta", r"^delta = value_of\(problem, next_state\) - value_of\(problem, current\)$"),
    ("sa_before", r"^before = current$"),
    ("sa_better", r"^if delta > 0:$"),
    ("sa_accept", r"^current = next_state$"),
    ("sa_out_better", r'^outcome = "nhận \(tốt hơn\)"$'),
    ("sa_prob", r"^elif random\.random\(\) < math\.exp\(delta / T\):$"),
    ("sa_out_prob", r'^outcome = "nhận \(theo xác suất\)"$'),
    ("sa_out_reject", r'^outcome = "từ chối"$'),
    ("sa_append", r"^history\.append\(\(t, T, before, next_state, delta, outcome\)\)$"),
]

RB_ROLES = [
    ("r_root", r"^node = Node\(problem\.initial_state\)$"),
    ("r_rootf", r"^node\.f = h_value\(problem, node\.state\)$"),
    ("r_call", r"^result, f = RBFS_RECURSIVE\(node, problem, infinity\)$"),
    ("r_return", r"^return result$"),
]

RR_ROLES = [
    ("goal_test", r"^if is_goal\(problem, node\.state\):$"),
    ("return_solution", r"^return solution\(node\), node\.f$"),
    ("expand", r"^successors = expand_node\(problem, node\)$"),
    ("empty", r"^if len\(successors\) == 0:$"),
    ("return_inf", r"^return None, infinity$"),
    ("for_child", r"^for child in successors:$"),
    ("set_f", r"^child\.f = max\(child\.path_cost \+ h_value\(problem, child\.state\), node\.f\)$"),
    ("loop", r"^while True:$"),
    ("find_best", r"^best = find_best\(successors\)$"),
    ("over", r"^if best\.f > f_limit:$"),
    ("return_fail", r"^return None, best\.f$"),
    ("alt", r"^alternative = second_lowest_f\(successors, best\)$"),
    ("recurse", r"^result, best\.f = RBFS_RECURSIVE\(best, problem, min\(f_limit, alternative\)\)$"),
    ("found", r"^if result is not None:$"),
    ("return_result", r"^return result, best\.f$"),
]


def role_of(line, table):
    text = line.strip()
    for role, pattern in table:
        if re.match(pattern, text):
            return role
    return None


def source_of(fn):
    lines, first = inspect.getsourcelines(fn)
    return [ln.rstrip("\n") for ln in lines], first


def build_code(parts):
    code, roles, offs = [], [], {}
    for fn, table in parts:
        if code:
            code.append("")
            roles.append(None)
        lines, first = source_of(fn)
        if table is not None:
            offs[fn.__code__] = (len(code), first)
        code += lines
        roles += [role_of(ln, table) if table else None for ln in lines]
    return code, roles, offs


CODE, ROLES, OFFS, NODE_LINE = {}, {}, {}, {}
CODE["hill"], ROLES["hill"], OFFS["hill"] = build_code([(HILL_CLIMBING, HC_ROLES), (highest_valued_successor, HV_ROLES),
                                                       (expand, EX_ROLES)])
CODE["sa"], ROLES["sa"], OFFS["sa"] = build_code([(SIMULATED_ANNEALING, SA_ROLES), (schedule, None)])
CODE["rbfs"], ROLES["rbfs"], OFFS["rbfs"] = build_code([(RBFS, RB_ROLES), (RBFS_RECURSIVE, RR_ROLES)])
NODE_LINE["hill"] = ROLES["hill"].index("hc_call")
NODE_LINE["sa"] = ROLES["sa"].index("sa_tick")
NODE_LINE["rbfs"] = ROLES["rbfs"].index("goal_test")

DURATION = {
    "hc_init": 0.9, "hc_path": 0.7, "hc_loop": 0.5, "hc_call_start": 0.9, "hc_call_end": 1.1, "hc_check": 1.2,
    "hc_return": 2.4, "hc_move": 1.0, "hc_append": 0.8,
    "hv_expand_start": 0.8, "hv_expand_end": 0.9, "hv_empty": 0.5, "hv_return_state": 0.9, "hv_best0": 0.9,
    "hv_for": 0.6, "hv_cmp": 0.9, "hv_set": 0.8, "hv_return": 0.9,
    "ex_init": 0.5, "ex_for": 0.5, "ex_result": 0.8, "ex_same": 0.6, "ex_add": 0.7, "ex_return": 0.6,
    "sa_init": 0.9, "sa_hist": 0.6, "sa_t0": 0.6, "sa_loop": 0.25, "sa_tick": 0.4, "sa_temp": 0.55, "sa_zero": 0.3,
    "sa_return": 2.4, "sa_next": 0.75, "sa_delta": 0.65, "sa_before": 0.3, "sa_better": 0.5, "sa_accept": 0.55,
    "sa_out_better": 0.45, "sa_prob": 0.95, "sa_out_prob": 0.45, "sa_out_reject": 0.5, "sa_append": 0.4,
    "r_root": 0.9, "r_rootf": 0.9, "r_call_start": 1.0, "r_call_end": 1.2, "r_return": 2.4,
    "goal_test": 0.7, "return_solution": 1.4, "expand": 1.1, "empty": 0.5, "return_inf": 0.9, "for_child": 0.4,
    "set_f": 0.8, "loop": 0.4, "find_best": 0.9, "over": 0.8, "return_fail": 1.1, "alt": 0.9,
    "recurse_call": 1.0, "recurse_end": 1.1, "found": 0.6, "return_result": 0.8,
}


def fmt(v):
    if v is None:
        return "–"
    if v == infinity:
        return "∞"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def signed(v):
    return f"+{v}" if v > 0 else str(v)


def actions_text(acts):
    acts = [a for a in acts if a]
    return " → ".join(acts) if len(acts) <= 10 else " → ".join(acts[:9]) + " → …"


def hill_caption(role, c):
    cv, nv, bv = c["cur_val"], c["nb_val"], c["best_val"]
    if role == "hc_init":
        return f"current = problem.initial_state: bắt đầu leo từ trạng thái đầu, VALUE = {cv} ({VALUE_HINT})."
    if role == "hc_path":
        return "path = [current]: ghi lại đường leo, hiện mới có trạng thái đầu."
    if role == "hc_loop":
        return f"while True: vòng leo thứ {c['step'] + 1}, tìm hàng xóm tốt nhất của current."
    if role == "hc_call_start":
        return "neighbor = highest_valued_successor(problem, current): gọi hàm tìm hàng xóm có VALUE lớn nhất."
    if role == "hc_call_end":
        if c["no_succ"]:
            return "highest_valued_successor(...) trả về chính current vì không có hàng xóm nào."
        return f"highest_valued_successor(...) trả về neighbor tốt nhất, VALUE = {nv}."
    if role == "hc_check":
        if c["stop"]:
            if c["is_goal"]:
                return f"if VALUE neighbor ({nv}) <= VALUE current ({cv}): ĐÚNG, current đã là đích (VALUE = 0), không leo cao hơn được."
            return (f"if VALUE neighbor ({nv}) <= VALUE current ({cv}): ĐÚNG, không hàng xóm nào tốt hơn → "
                    "dừng ở cực đại cục bộ.")
        return f"if VALUE neighbor ({nv}) <= VALUE current ({cv})? SAI, neighbor tốt hơn → leo lên."
    if role == "hc_return":
        n = c["step"]
        if c["is_goal"]:
            return f"return current, path: dừng tại ĐÍCH sau {n} bước leo."
        return (f"return current, path: dừng sau {n} bước, kẹt ở cực đại cục bộ (VALUE = {cv}), chưa phải đích. "
                "Leo đồi không lùi lại được.")
    if role == "hc_move":
        return f"current = neighbor: leo lên hàng xóm tốt nhất, VALUE tăng thành {cv}."
    if role == "hc_append":
        return f"path.append(current): đường leo giờ có {c['step'] + 1} trạng thái ({c['step']} bước)."
    if role == "hv_expand_start":
        return "successors = expand(problem, state): sinh mọi trạng thái kề của current."
    if role == "hv_expand_end":
        return f"expand(...) trả về {c['n_succ']} hàng xóm (đã bỏ những hành động không làm đổi trạng thái)."
    if role == "hv_empty":
        if c["n_succ"] == 0:
            return "if len(successors) == 0: ĐÚNG, không có hàng xóm."
        return f"if len(successors) == 0? Không, có {c['n_succ']} hàng xóm."
    if role == "hv_return_state":
        return "return state: không có hàng xóm nên trả về chính trạng thái hiện tại."
    if role == "hv_best0":
        return f"best = successors[0]: tạm coi hàng xóm đầu tiên là tốt nhất (VALUE = {bv})."
    if role == "hv_for":
        return f"for neighbor in successors: xét hàng xóm «{c['action']}», VALUE = {nv}."
    if role == "hv_cmp":
        if nv > bv:
            return f"if VALUE neighbor ({nv}) > VALUE best ({bv}): ĐÚNG → neighbor tốt hơn best."
        return f"if VALUE neighbor ({nv}) > VALUE best ({bv})? SAI → giữ best."
    if role == "hv_set":
        return f"best = neighbor: best mới có VALUE = {bv}."
    if role == "hv_return":
        return f"return best: hàng xóm tốt nhất có VALUE = {bv}."
    if role == "ex_init":
        return "successors = []: danh sách hàng xóm, ban đầu rỗng."
    if role == "ex_for":
        return f"for action in problem.actions(state): thử hành động «{c['action']}»."
    if role == "ex_result":
        return f"new_state = problem.result(state, «{c['action']}»): {c['describe']}, VALUE = {nv}."
    if role == "ex_same":
        if c["changed"]:
            return "if new_state != state: ĐÚNG, trạng thái có thay đổi."
        return "if new_state != state? SAI, hành động không làm đổi trạng thái → bỏ."
    if role == "ex_add":
        return f"successors.append(new_state): thêm vào danh sách, giờ có {c['n_succ']} hàng xóm."
    if role == "ex_return":
        return f"return successors: trả về {c['n_succ']} hàng xóm."
    return c["line"].strip()


def sa_caption(role, c):
    t, T, d = c["t"], c["T"], c["delta"]
    if role == "sa_init":
        return f"current = problem.initial_state: bắt đầu từ trạng thái đầu, VALUE = {c['cur_val']}."
    if role == "sa_hist":
        return "history = []: lưu lại từng lần lặp (t, T, before, next_state, delta, outcome)."
    if role == "sa_t0":
        return "t = 0: đếm số lần lặp."
    if role == "sa_loop":
        return "while True: lặp cho tới khi nhiệt độ T về 0."
    if role == "sa_tick":
        return f"t = t + 1: lần lặp thứ {t}."
    if role == "sa_temp":
        if T == 0:
            return f"T = schedule({t}): 0.98^{t} < 0.02 nên schedule trả về 0 (nguội hẳn)."
        return f"T = schedule({t}) = 0.98^{t} = {T:.3f}: nhiệt độ giảm dần theo t."
    if role == "sa_zero":
        if T == 0:
            return "if T == 0: ĐÚNG → dừng."
        return f"if T == 0? Chưa, T = {T:.3f}."
    if role == "sa_return":
        if c["is_goal"]:
            return f"return current, history: sau {t - 1} lần lặp, current là ĐÍCH (VALUE = 0)."
        return f"return current, history: sau {t - 1} lần lặp, current có VALUE = {c['cur_val']}, chưa phải đích."
    if role == "sa_next":
        return (f"next_state = random.choice(expand(...)): chọn NGẪU NHIÊN một hàng xóm («{c['action']}»), "
                f"VALUE = {c['nb_val']}.")
    if role == "sa_delta":
        return f"delta = VALUE next_state - VALUE current = {c['nb_val']} - ({c['cur_val']}) = {signed(d)}."
    if role == "sa_before":
        return "before = current: nhớ trạng thái trước khi quyết định."
    if role == "sa_better":
        if d > 0:
            return f"if delta > 0: ĐÚNG (delta = {signed(d)}), next_state tốt hơn → nhận luôn."
        return f"if delta > 0? SAI (delta = {signed(d)}) → xét xác suất."
    if role == "sa_accept":
        return f"current = next_state: chuyển sang next_state, VALUE = {c['cur_val']}."
    if role == "sa_out_better":
        return 'outcome = "nhận (tốt hơn)".'
    if role == "sa_prob":
        p, r = c["p"], c["r"]
        head = f"elif random() < e^(delta/T): e^({d}/{T:.3f}) = {p:.3f}, random() = {r:.3f}"
        if r < p:
            return head + " → NHẬN dù không tốt hơn."
        return head + " → không nhận."
    if role == "sa_out_prob":
        return 'outcome = "nhận (theo xác suất)": đôi khi chấp nhận bước xấu để thoát cực đại cục bộ.'
    if role == "sa_out_reject":
        return 'outcome = "từ chối": giữ nguyên current.'
    if role == "sa_append":
        return f"history.append(...): ghi lần lặp t = {t} ({c['outcome']})."
    return c["line"].strip()


def rbfs_caption(role, c):
    lim, f = fmt(c["f_limit"]), fmt(c["node_f"])
    if role == "r_root":
        return "node = Node(initial_state): tạo nút gốc, chi phí g = 0."
    if role == "r_rootf":
        return f"node.f = h(initial_state) = {f}: f của nút gốc chính là ước lượng h."
    if role == "r_call_start":
        return "result, f = RBFS_RECURSIVE(node, problem, infinity): gọi đệ quy với f_limit = ∞."
    if role == "r_call_end":
        if c["result"] is not None:
            return f"RBFS_RECURSIVE(...) trả về lời giải {len(c['result']) - 1} bước."
        return "RBFS_RECURSIVE(...) trả về None: không có lời giải."
    if role == "r_return":
        if c["result"] is not None:
            return (f"return result: RBFS tìm được lời giải {len(c['solution'])} bước, chi phí g = {c['cost']}: "
                    + (actions_text(c["solution"]) or "đã ở đích"))
        return "return result: không có lời giải."
    if role == "goal_test":
        if c["is_goal"]:
            return f"is_goal(problem, node.state): ĐÚNG! Nút ở độ sâu {c['depth']} là đích."
        return f"is_goal(problem, node.state)? Chưa (độ sâu {c['depth']}, f = {f}, f_limit = {lim})."
    if role == "return_solution":
        return f"return solution(node), node.f: trả lời giải {len(c['solution'])} bước lên trên."
    if role == "expand":
        return f"successors = expand_node(problem, node): sinh {c['n_succ']} nút con."
    if role == "empty":
        if c["n_succ"] == 0:
            return "if len(successors) == 0: ĐÚNG, không có nút con."
        return f"if len(successors) == 0? Không, có {c['n_succ']} nút con."
    if role == "return_inf":
        return "return None, infinity: nhánh cụt."
    if role == "for_child":
        return f"for child in successors: xét nút con «{c['action']}»."
    if role == "set_f":
        g, h = c["child_g"], c["child_h"]
        return (f"child.f = max(g + h, node.f) = max({g} + {h}, {f}) = {fmt(c['child_f'])}: f của con không nhỏ hơn "
                "f của cha.")
    if role == "loop":
        return "while True: chọn lại nút con tốt nhất sau mỗi lần quay lui."
    if role == "find_best":
        return f"best = find_best(successors): nút con có f nhỏ nhất, f = {fmt(c['best_f'])} («{c['action']}»)."
    if role == "over":
        if c["over"]:
            return f"if best.f > f_limit: ĐÚNG ({fmt(c['best_f'])} > {lim}) → nhánh này không còn tốt nhất, quay lui."
        return f"if best.f > f_limit? SAI ({fmt(c['best_f'])} ≤ {lim}) → đi tiếp xuống best."
    if role == "return_fail":
        return f"return None, best.f: báo thất bại, kèm f mới = {fmt(c['best_f'])} để cha cập nhật."
    if role == "alt":
        return f"alternative = second_lowest_f(...): f nhỏ thứ hai trong các con = {fmt(c['alt'])}."
    if role == "recurse_call":
        return (f"RBFS_RECURSIVE(best, problem, min(f_limit, alternative)): gọi đệ quy với f_limit mới = "
                f"min({lim}, {fmt(c['alt'])}) = {fmt(c['new_limit'])}.")
    if role == "recurse_end":
        if c["result"] is not None:
            return "RBFS_RECURSIVE(...) trả về LỜI GIẢI."
        return f"RBFS_RECURSIVE(...) trả về None, best.f được cập nhật thành {fmt(c['best_f'])} (ghi nhớ nhánh đã thử)."
    if role == "found":
        if c["result"] is not None:
            return "if result is not None: ĐÚNG → có lời giải."
        return "if result is not None? Không → quay lại vòng while, chọn best mới."
    if role == "return_result":
        return "return result, best.f: chuyển lời giải lên lời gọi phía trên."
    return c["line"].strip()


class Recorder:
    KIND = {}

    def __init__(self, problem, algo):
        self.problem, self.algo = problem, algo
        self.code, self.roles, self.offs = CODE[algo], ROLES[algo], OFFS[algo]
        self.init, self.goal = problem.initial_state, problem.goal_condition
        self.nodes, self.events = [], []
        self.result = None
        self.replay_states = None

    def value(self, state):
        return value_of(self.problem, state)

    def add_node(self, state, parent, depth, **kw):
        self.nodes.append(dict(state=state, parent=parent, depth=depth, **kw))
        return len(self.nodes) - 1

    def trace(self, call):
        pending = {}
        offs, roles = self.offs, self.roles

        def index_of(frame):
            base, first = offs[frame.f_code]
            return base + frame.f_lineno - first

        def local(frame, event, arg):
            key = id(frame)
            if event == "line":
                idx = index_of(frame)
                role = roles[idx]
                if key in pending:
                    self._finish(*pending[key], role, frame.f_locals, None)
                pending[key] = (idx, role)
                self._start(idx, role, frame.f_locals)
            elif event == "return":
                if key in pending:
                    self._finish(*pending.pop(key), None, frame.f_locals, arg)
                self._leave(frame.f_code, frame.f_locals, arg)
            return local

        def on_call(frame, event, arg):
            if frame.f_code in offs:
                self._enter(frame.f_code, frame.f_locals)
                return local
            return None

        old = sys.gettrace()
        sys.settrace(on_call)
        try:
            self.result = call()
        finally:
            sys.settrace(old)

    def _enter(self, code, L):
        pass

    def _leave(self, code, L, ret):
        pass

    def _start(self, idx, role, L):
        pass


class HillRecorder(Recorder):
    KIND = {"hc_return": "done"}

    def __init__(self, problem, algo="hill"):
        super().__init__(problem, algo)
        self.cur, self.path, self.succ, self.exp = None, [], [], {}
        self.best, self.nb, self.child, self.act = None, None, None, None
        self.gate, self.verdict = [None, None], None
        self.ckey = 0
        self.trace(lambda: HILL_CLIMBING(self.problem))
        cur, path = self.result
        self.replay_states = list(path)

    def reset_view(self):
        self.succ, self.exp = [], {}
        self.best, self.nb, self.child, self.act = None, None, None, None
        self.gate, self.verdict = [None, None], None

    def val(self, eid):
        return None if eid is None else self.nodes[eid]["value"]

    def emit(self, idx, role, extra):
        cur_state = self.init if self.cur is None else self.nodes[self.cur]["state"]
        c = dict(line=self.code[idx], cur_val=self.value(cur_state), nb_val=None if self.child is None
                 else self.value(self.child[0]), best_val=self.val(self.best), step=max(0, len(self.path) - 1),
                 action=self.act, n_succ=len(self.succ), no_succ=False, stop=False, is_goal=False, changed=False,
                 describe="")
        c.update(extra)
        self.events.append(dict(
            line=idx, cap=hill_caption(role, c), dur=DURATION.get(role, 0.6), kind=self.KIND.get(role, "n"),
            node_eid=self.cur, node_state=cur_state, node_val=c["cur_val"], child=self.child, child_eid=self.nb,
            child_val=c["nb_val"], act=self.act, succ=tuple(self.succ), best=self.best, path=tuple(self.path),
            gate=tuple(self.gate), verdict=self.verdict, tn=len(self.nodes), step=c["step"]))

    def _start(self, idx, role, L):
        if role == "hc_call":
            self.reset_view()
            self.emit(idx, "hc_call_start", {})
        elif role == "hv_expand":
            self.emit(idx, "hv_expand_start", {})

    def _finish(self, idx, role, next_role, L, ret):
        if role == "hc_init":
            self.cur = self.add_node(L["current"], None, 0, value=self.value(L["current"]), action=None)
            self.emit(idx, role, {})
        elif role == "hc_path":
            self.path = [self.cur]
            self.emit(idx, role, {})
        elif role == "hc_loop":
            if next_role != "hc_call":
                return
            self.reset_view()
            self.emit(idx, role, {})
        elif role == "hc_call":
            nb = L["neighbor"]
            self.nb = self.exp.get(nb)
            self.best = self.nb
            self.ckey += 1
            self.child = (nb, self.ckey)
            self.act = None if self.nb is None else self.nodes[self.nb]["action"]
            self.emit(idx, "hc_call_end", {"no_succ": self.nb is None})
        elif role == "hc_check":
            stop = self.value(L["neighbor"]) <= self.value(L["current"])
            goal = is_goal(self.problem, L["current"])
            self.gate[1] = stop
            self.verdict = ("goal" if goal else "peak") if stop else "climb"
            self.emit(idx, role, {"stop": stop, "is_goal": goal})
        elif role == "hc_return":
            goal = is_goal(self.problem, L["current"])
            self.verdict = "goal" if goal else "peak"
            self.emit(idx, role, {"is_goal": goal})
        elif role == "hc_move":
            self.cur = self.nb
            self.emit(idx, role, {})
        elif role == "hc_append":
            self.path.append(self.cur)
            self.emit(idx, role, {})
        elif role == "hv_expand":
            self.emit(idx, "hv_expand_end", {})
        elif role == "hv_best0":
            self.best = self.exp[L["best"]]
            self.emit(idx, role, {})
        elif role == "hv_for":
            if next_role != "hv_cmp":
                return
            self.nb = self.exp[L["neighbor"]]
            self.ckey += 1
            self.child = (L["neighbor"], self.ckey)
            self.act = self.nodes[self.nb]["action"]
            self.gate[0], self.verdict = None, None
            self.emit(idx, role, {})
        elif role == "hv_cmp":
            better = self.value(L["neighbor"]) > self.value(L["best"])
            self.gate[0] = better
            self.verdict = "better" if better else "worse"
            self.emit(idx, role, {})
        elif role == "hv_set":
            self.best = self.nb
            self.emit(idx, role, {})
        elif role == "hv_return":
            self.verdict = None
            self.emit(idx, role, {})
        elif role == "ex_for":
            if next_role != "ex_result":
                return
            self.act = L["action"]
            self.child, self.nb, self.verdict = None, None, None
            self.emit(idx, role, {})
        elif role == "ex_result":
            self.ckey += 1
            self.child = (L["new_state"], self.ckey)
            self.emit(idx, role, {"describe": describe_action(L["action"])})
        elif role == "ex_same":
            changed = L["new_state"] != L["state"]
            self.verdict = "ok" if changed else "dup"
            self.emit(idx, role, {"changed": changed})
        elif role == "ex_add":
            st = L["new_state"]
            eid = self.add_node(st, self.cur, len(self.path), value=self.value(st), action=L["action"])
            self.exp[st] = eid
            self.succ.append(eid)
            self.nb = eid
            self.verdict = "added"
            self.emit(idx, role, {})
        elif role == "ex_return":
            self.child, self.nb, self.act, self.verdict = None, None, None, None
            self.emit(idx, role, {})
        else:
            self.emit(idx, role, {})


class SARecorder(Recorder):
    KIND = {"sa_return": "done"}
    OUT = {"nhận (tốt hơn)": "better", "nhận (theo xác suất)": "prob", "từ chối": "reject"}

    def __init__(self, problem, seed, algo="sa"):
        super().__init__(problem, algo)
        self.seed = seed
        self.t, self.T = 0, None
        self.cur_state = self.init
        self.child, self.act, self.delta, self.p, self.r = None, None, None, None, None
        self.gate, self.verdict = [None, None], None
        self.series, self.trail = [], [self.init]
        self.counts = {"better": 0, "prob": 0, "reject": 0}
        self.outcome = None
        self.ckey = 0
        saved = random.getstate()
        random.seed(seed)
        try:
            self.trace(lambda: SIMULATED_ANNEALING(self.problem, schedule))
        finally:
            random.setstate(saved)
        self.replay_states = list(self.trail)
        vals = [self.value(self.init)] + [v for row in self.series for v in (row[2], row[3])]
        self.vmin, self.vmax = min(vals), max(0, max(vals))

    def reset_view(self):
        self.child, self.act, self.delta, self.p, self.r = None, None, None, None, None
        self.gate, self.verdict, self.outcome = [None, None], None, None

    def emit(self, idx, role, extra):
        c = dict(line=self.code[idx], t=self.t, T=self.T, delta=self.delta, cur_val=self.value(self.cur_state),
                 nb_val=None if self.child is None else self.value(self.child[0]), action=self.act, p=self.p, r=self.r,
                 is_goal=False, outcome=self.outcome)
        c.update(extra)
        self.events.append(dict(
            line=idx, cap=sa_caption(role, c), dur=DURATION.get(role, 0.5), kind=self.KIND.get(role, "n"),
            node_state=self.cur_state, node_val=c["cur_val"], node_eid=None, child=self.child, child_eid=None,
            child_val=c["nb_val"], act=self.act, t=self.t, T=self.T, delta=self.delta, p=self.p, r=self.r,
            gate=tuple(self.gate), verdict=self.verdict, nh=len(self.series), ntrail=len(self.trail),
            counts=(self.counts["better"], self.counts["prob"], self.counts["reject"]), tn=0, path=()))

    def _start(self, idx, role, L):
        if role == "sa_prob":
            st = random.getstate()
            self.r = random.random()
            random.setstate(st)
            self.p = math.exp(L["delta"] / L["T"])

    def _finish(self, idx, role, next_role, L, ret):
        if role == "sa_loop":
            if next_role != "sa_tick":
                return
            self.emit(idx, role, {})
        elif role == "sa_tick":
            self.reset_view()
            self.t = L["t"]
            self.emit(idx, role, {})
        elif role == "sa_temp":
            self.T = L["T"]
            self.emit(idx, role, {})
        elif role == "sa_zero":
            if L["T"] == 0:
                self.verdict = "cold"
            self.emit(idx, role, {})
        elif role == "sa_return":
            self.verdict = "goal" if is_goal(self.problem, self.cur_state) else "cold"
            self.emit(idx, role, {"is_goal": is_goal(self.problem, self.cur_state)})
        elif role == "sa_next":
            nxt = L["next_state"]
            self.ckey += 1
            self.child = (nxt, self.ckey)
            self.act = action_between(L["current"], nxt)
            self.emit(idx, role, {})
        elif role == "sa_delta":
            self.delta = L["delta"]
            self.emit(idx, role, {})
        elif role == "sa_better":
            self.gate[0] = L["delta"] > 0
            if L["delta"] > 0:
                self.verdict = "acc_better"
            self.emit(idx, role, {})
        elif role == "sa_prob":
            ok = self.r < self.p
            self.gate[1] = ok
            self.verdict = "acc_prob" if ok else "reject"
            self.emit(idx, role, {})
        elif role == "sa_accept":
            self.cur_state = L["current"]
            self.trail.append(self.cur_state)
            self.emit(idx, role, {})
        elif role in ("sa_out_better", "sa_out_prob", "sa_out_reject"):
            self.outcome = L["outcome"]
            self.emit(idx, role, {})
        elif role == "sa_append":
            t, T, before, nxt, delta, outcome = L["history"][-1]
            code = self.OUT[outcome]
            self.counts[code] += 1
            self.series.append((t, T, self.value(before), self.value(nxt), self.value(self.cur_state), code, before, nxt))
            self.emit(idx, role, {})
        else:
            self.emit(idx, role, {})


class RBFSRecorder(Recorder):
    KIND = {"r_return": "done"}

    def __init__(self, problem, algo="rbfs"):
        super().__init__(problem, algo)
        self._eid, self._keep = {}, []
        self.frames = []
        self.calls = 0
        self.path, self.solution = (), []
        self.root_eid = None
        self.root_view = self.new_view()
        self.ckey = 0
        self.trace(lambda: RBFS(self.problem))
        if self.result is not None:
            self.replay_states = list(self.result)

    @staticmethod
    def new_view():
        return dict(best=None, focus=None, alt=None, child=None, act=None, gate=[None, None], verdict=None, succ=())

    @property
    def view(self):
        return self.frames[-1]["view"] if self.frames else self.root_view

    def node_add(self, node):
        parent = None if node.parent is None else self._eid[id(node.parent)]
        depth = 0 if parent is None else self.nodes[parent]["depth"] + 1
        eid = self.add_node(node.state, parent, depth, action=node.action, g=node.path_cost,
                            h=h_value(self.problem, node.state), fh=[], ret=None, ret_at=None)
        self._eid[id(node)] = eid
        self._keep.append(node)
        return eid

    def set_f(self, eid, f):
        self.nodes[eid]["fh"].append((len(self.events), f))

    def f_at(self, eid, i):
        val = None
        for at, f in self.nodes[eid]["fh"]:
            if at > i:
                break
            val = f
        return val

    def chain(self, eid):
        out = []
        while eid is not None:
            out.append(eid)
            eid = self.nodes[eid]["parent"]
        out.reverse()
        return tuple(out), [self.nodes[e]["action"] for e in out[1:]]

    def cur_f(self, eid):
        fh = self.nodes[eid]["fh"]
        return fh[-1][1] if fh else None

    def emit(self, idx, role, extra):
        v = self.view
        if self.frames:
            node_eid, lim = self.frames[-1]["eid"], self.frames[-1]["limit"]
        else:
            node_eid, lim = self.root_eid, infinity
        nd = None if node_eid is None else self.nodes[node_eid]
        best = v["best"]
        c = dict(line=self.code[idx], f_limit=lim, node_f=None if nd is None else self.cur_f(node_eid),
                 depth=0 if nd is None else nd["depth"], is_goal=False, solution=self.solution, n_succ=len(v["succ"]),
                 action=v["act"], best_f=None if best is None else self.cur_f(best), alt=v["alt"], result=None,
                 cost=None, over=False, child_g=None, child_h=None, child_f=None, new_limit=None)
        c.update(extra)
        self.events.append(dict(
            line=idx, cap=rbfs_caption(role, c), dur=DURATION.get(role, 0.6), kind=self.KIND.get(role, "n"),
            node_eid=node_eid, node_state=self.init if nd is None else nd["state"], node_f=c["node_f"], f_limit=lim,
            frames=tuple((f["eid"], f["limit"], f["view"]["succ"]) for f in self.frames),
            stack=tuple(f["eid"] for f in self.frames), succ=v["succ"], best=best, alt=v["alt"], child=v["child"],
            child_eid=v["focus"] if v["child"] is not None else None, act=v["act"], gate=tuple(v["gate"]),
            verdict=v["verdict"], tn=len(self.nodes), calls=self.calls, path=self.path))

    def _enter(self, code, L):
        if code is not RBFS_RECURSIVE.__code__:
            return
        node = L["node"]
        if id(node) not in self._eid:
            self.root_eid = self.node_add(node)
        self.frames.append(dict(eid=self._eid[id(node)], limit=L["f_limit"], view=self.new_view()))
        self.calls += 1

    def _leave(self, code, L, ret):
        if code is not RBFS_RECURSIVE.__code__ or not self.frames:
            return
        top = self.frames.pop()
        nd = self.nodes[top["eid"]]
        nd["ret"] = "goal" if ret is not None and ret[0] is not None else "fail"
        nd["ret_at"] = len(self.events)

    def _start(self, idx, role, L):
        if role == "recurse":
            v = self.view
            v["verdict"] = "call"
            new_limit = min(L["f_limit"], L["alternative"])
            self.emit(idx, "recurse_call", {"new_limit": new_limit})
        elif role == "r_call":
            self.emit(idx, "r_call_start", {})

    def _finish(self, idx, role, next_role, L, ret):
        v = self.view
        if role == "r_root":
            self.root_eid = self.node_add(L["node"])
            self.emit(idx, role, {})
        elif role == "r_rootf":
            self.set_f(self.root_eid, L["node"].f)
            self.emit(idx, role, {})
        elif role == "r_call":
            self.emit(idx, "r_call_end", {"result": L["result"]})
        elif role == "r_return":
            r = L["result"]
            cost = None
            if r is not None and self.path:
                cost = self.nodes[self.path[-1]]["g"]
            self.emit(idx, role, {"result": r, "cost": cost})
        elif role == "goal_test":
            goal = is_goal(self.problem, L["node"].state)
            v["gate"][0] = goal
            if goal:
                v["verdict"] = "goal"
                self.path, self.solution = self.chain(self._eid[id(L["node"])])
            self.emit(idx, role, {"is_goal": goal})
        elif role == "expand":
            v["succ"] = tuple(self.node_add(ch) for ch in L["successors"])
            self.emit(idx, role, {})
        elif role == "for_child":
            if next_role != "set_f":
                return
            eid = self._eid[id(L["child"])]
            v["act"] = self.nodes[eid]["action"]
            self.ckey += 1
            v["child"] = (L["child"].state, self.ckey)
            v["focus"] = eid
            self.emit(idx, role, {})
        elif role == "set_f":
            ch = L["child"]
            eid = self._eid[id(ch)]
            self.set_f(eid, ch.f)
            nd = self.nodes[eid]
            self.emit(idx, role, {"child_g": nd["g"], "child_h": nd["h"], "child_f": ch.f})
        elif role == "loop":
            if next_role != "find_best":
                return
            v.update(best=None, focus=None, alt=None, child=None, act=None, gate=[v["gate"][0], None], verdict=None)
            self.emit(idx, role, {})
        elif role == "find_best":
            b = L["best"]
            eid = self._eid[id(b)]
            v["best"] = v["focus"] = eid
            v["act"] = b.action
            self.ckey += 1
            v["child"] = (b.state, self.ckey)
            self.emit(idx, role, {})
        elif role == "over":
            over = L["best"].f > L["f_limit"]
            v["gate"][1] = over
            v["verdict"] = "over" if over else None
            self.emit(idx, role, {"over": over})
        elif role == "alt":
            v["alt"] = L["alternative"]
            self.emit(idx, role, {})
        elif role == "recurse":
            r = L["result"]
            self.set_f(v["best"], L["best"].f)
            v["verdict"] = "found" if r is not None else "backed"
            self.emit(idx, "recurse_end", {"result": r})
        elif role == "found":
            self.emit(idx, role, {"result": L["result"]})
        else:
            self.emit(idx, role, {})


class _TooBig(Exception):
    pass


def quick_rbfs(problem, cap=None):
    cap = ALGO_INFO["rbfs"]["limit"] if cap is None else cap
    made = 0

    def counting_result(state, action):
        nonlocal made
        made += 1
        if made > cap:
            raise _TooBig
        return problem.result(state, action)

    counted = Problem(problem.initial_state, problem.goal_condition, problem.actions, counting_result,
                      problem.step_cost, problem.heuristic, problem.value)
    try:
        path = RBFS(counted)
    except _TooBig:
        return None
    except RecursionError:
        return None
    if path is None:
        return None
    cost = sum(move_cost(path[i - 1], path[i]) for i in range(1, len(path)))
    return len(path) - 1, cost, made + 1


def quick_sa(problem, seed):
    saved = random.getstate()
    random.seed(seed)
    try:
        current, history = SIMULATED_ANNEALING(problem, schedule)
    finally:
        random.setstate(saved)
    return current, history


def random_initial(algo, current_goal=None, tries=150):
    for _ in range(tries):
        init, goal = random_start(current_goal, algo)
        if init == goal:
            continue
        if algo != "rbfs":
            return init, goal
        st = quick_rbfs(make_problem(init, goal))
        if st is not None and st[0] >= 2:
            return init, goal
    preset = PRESETS[algo][0]
    return preset[1], preset[2]


SPEEDS = [0.25, 0.5, 1, 2, 4, 8, 16, 32, 64]


class Player:
    def __init__(self, events, node_line):
        self.events = events
        self.node_line = node_line
        self.i = 0
        self.t = 0.0
        self.playing = False
        self.one = False
        self.speed_i = 2

    @property
    def last(self):
        return len(self.events) - 1

    @property
    def current(self):
        return self.events[self.i]

    @property
    def progress(self):
        dur = self.current["dur"]
        return min(1.0, self.t / dur) if dur else 1.0

    @property
    def speed(self):
        return SPEEDS[self.speed_i]

    def seek(self, i):
        self.i = max(0, min(self.last, i))
        self.t = 0.0
        self.one = False

    def toggle_play(self):
        if self.i >= self.last:
            self.seek(0)
        self.playing = not self.playing

    def step_next(self):
        self.playing = False
        if self.i < self.last:
            self.i += 1
            self.t, self.one = 0.0, True

    def step_back(self):
        self.playing = False
        self.seek(self.i - 1)

    def next_node(self):
        self.playing = False
        j = self.i + 1
        while j < self.last and self.events[j]["line"] != self.node_line:
            j += 1
        self.i, self.t, self.one = min(j, self.last), 0.0, True

    def reset(self):
        self.playing = False
        self.seek(0)

    def slower(self):
        self.speed_i = max(0, self.speed_i - 1)

    def faster(self):
        self.speed_i = min(len(SPEEDS) - 1, self.speed_i + 1)

    def advance(self, dt):
        if not (self.playing or self.one):
            return
        self.t += dt * self.speed
        while self.t >= self.current["dur"]:
            if self.i >= self.last:
                self.t = self.current["dur"]
                self.playing = self.one = False
                return
            if self.one:
                self.t = self.current["dur"]
                self.one = False
                return
            self.t -= self.current["dur"]
            self.i += 1


class SolutionReplay:
    def __init__(self, states, actions, step, max_speed, hold):
        self.states = states
        self.actions = actions
        self.step = step
        self.max_speed = max_speed
        self.hold = hold
        self.t = 0.0
        self.k = 0
        self.finished = False

    @property
    def n(self):
        return len(self.states) - 1

    @property
    def state(self):
        return self.states[self.k]

    @property
    def action(self):
        return self.actions[self.k - 1] if self.k >= 1 else None

    def advance(self, dt, speed):
        self.t += dt * min(self.max_speed, max(1.0, speed))
        self.k = min(self.n, int(self.t / self.step))
        if self.k >= self.n and self.t > self.n * self.step + self.hold:
            self.finished = True


class Check:
    def __init__(self, ok, level, msg):
        self.ok, self.level, self.msg = ok, level, msg


class SearchSession:
    UNSOLVABLE_MSG = "Bài này không có lời giải."
    PARITY_NOTE = ""
    REPLAY_STEP = 0.8
    REPLAY_MAX_SPEED = 8.0
    REPLAY_HOLD = 1.6

    def __init__(self):
        self.preset = -1
        self.notice = None
        self.player = None
        self.replay = None
        self.seed = 1
        self.select(DEFAULT_ALGO)
        self.load_preset(0)

    def select(self, algo):
        self.algo = algo
        self.info = ALGO_INFO[algo]
        self.code = CODE[algo]
        self.node_line = NODE_LINE[algo]
        self.presets = PRESETS[algo]

    @property
    def kind(self):
        return self.info["kind"]

    def set_algo(self, algo):
        if algo == self.algo:
            return False
        keep = self.preset
        self.select(algo)
        if keep >= 0:
            self.load_preset(min(keep, len(self.presets) - 1))
        elif self.check(self.init, self.goal).ok:
            self.load(self.init, self.goal)
        else:
            self.notice = f"Bài đang dùng quá lớn để {self.info['name']} trình chiếu: chuyển sang bài mẫu đầu tiên."
            self.load_preset(0)
        return True

    def next_algo(self):
        return ALGO_ORDER[(ALGO_ORDER.index(self.algo) + 1) % len(ALGO_ORDER)]

    def load(self, init, goal):
        speed_i = self.player.speed_i if self.player else 2
        self.problem = make_problem(init, goal)
        self.init, self.goal = self.problem.initial_state, self.problem.goal_condition
        if self.kind == "hill":
            self.rec = HillRecorder(self.problem)
        elif self.kind == "sa":
            self.rec = SARecorder(self.problem, self.seed)
        else:
            self.rec = RBFSRecorder(self.problem)
        self.player = Player(self.rec.events, self.node_line)
        self.player.speed_i = speed_i
        self.replay = None

    def load_preset(self, i):
        preset = self.presets[i]
        self.preset = i
        if len(preset) > 3:
            self.seed = preset[3]
        self.load(preset[1], preset[2])

    def load_random(self):
        init, goal = random_initial(self.algo, self.goal)
        if self.kind == "sa":
            self.seed = random.randint(2, 999)
        self.preset = -1
        self.load(init, goal)

    def load_custom(self, init, goal):
        self.preset = -1
        self.load(init, goal)

    @property
    def ev(self):
        return self.player.current

    def node_status(self, eid):
        ev = self.ev
        if self.kind == "hill":
            if eid == ev["node_eid"]:
                return "current"
            if eid in ev["path"]:
                return "path"
            if eid == ev["best"]:
                return "best"
            if eid in ev["succ"]:
                return "cand"
            return "done"
        if ev["path"] and eid in ev["path"]:
            return "path"
        if eid == ev["node_eid"]:
            return "current"
        if eid in ev["stack"]:
            return "stack"
        if eid == ev["best"]:
            return "best"
        if eid in ev["succ"]:
            return "cand"
        for frame in ev["frames"]:
            if eid in frame[2]:
                return "other"
        nd = self.rec.nodes[eid]
        if nd["ret"] == "fail" and nd["ret_at"] is not None and nd["ret_at"] <= self.player.i:
            return "dead"
        return "done"

    def pop_notice(self):
        notice, self.notice = self.notice, None
        return notice

    def update(self, dt):
        self.player.advance(dt)
        if self.replay:
            self.replay.advance(dt, self.player.speed)
            if self.replay.finished:
                self.replay = None

    def toggle_replay(self):
        if self.replay:
            self.replay = None
            return
        states = self.rec.replay_states
        if not states or len(states) < 2:
            if self.kind == "rbfs":
                self.notice = "Chưa có lời giải để chạy: RBFS không tìm thấy lời giải."
            else:
                self.notice = f"{self.info['name']} không rời khỏi trạng thái đầu nên không có đường đi để chạy."
            return
        self.player.playing = False
        self.player.seek(self.player.last)
        actions = [action_between(states[i - 1], states[i]) for i in range(1, len(states))]
        self.replay = SolutionReplay(states, actions, self.REPLAY_STEP, self.REPLAY_MAX_SPEED, self.REPLAY_HOLD)

    def stop_replay(self):
        self.replay = None

    def check(self, init, goal):
        problem = make_problem(init, goal)
        init, goal = problem.initial_state, problem.goal_condition
        name = self.info["name"]
        can_solve = solvable(init, goal)
        if self.kind == "rbfs":
            if not can_solve:
                return Check(False, "error", self.UNSOLVABLE_MSG)
            st = quick_rbfs(problem)
            if st is None:
                return Check(False, "warn", f"Giải được nhưng quá lớn: RBFS phải sinh hơn {self.info['limit']} nút, "
                                            "khó theo dõi. Hãy đặt gần đích hơn.")
            if st[0] == 0:
                return Check(True, "ok", "Trạng thái đầu đã bằng đích: 0 bước.")
            return Check(True, "ok", f"RBFS tìm được lời giải {st[0]} bước, chi phí {st[1]}, sinh {st[2]} nút.")
        if init == goal:
            return Check(True, "ok", "Trạng thái đầu đã bằng đích.")
        note = "" if can_solve else " " + self.PARITY_NOTE
        level = "ok" if can_solve else "warn"
        if self.kind == "hill":
            current, path = HILL_CLIMBING(problem)
            if current == goal:
                return Check(True, "ok", f"Leo đồi tới đích sau {len(path) - 1} bước.")
            return Check(True, level, f"Leo đồi dừng sau {len(path) - 1} bước, kẹt ở cực đại cục bộ "
                                      f"(VALUE = {value_of(problem, current)})." + note)
        current, history = quick_sa(problem, self.seed)
        if current == goal:
            return Check(True, "ok", f"{name} (seed {self.seed}) chạy {len(history)} lần lặp, kết thúc ở ĐÍCH.")
        return Check(True, level, f"{name} (seed {self.seed}) chạy {len(history)} lần lặp, kết thúc ở VALUE = "
                                  f"{value_of(problem, current)}, chưa tới đích." + note)


class VacuumSession(SearchSession):
    REPLAY_STEP = 1.2
    REPLAY_MAX_SPEED = 3.0
    REPLAY_HOLD = 1.4

    @property
    def rooms(self):
        return len(self.init) - 1


class VacuumEditor:
    def __init__(self, session):
        self.session = session
        self.n = session.rooms
        self.pos = room_index(session.init)
        self.dirt = [v == "D" for v in session.init[1:]]
        self.goal_pos = room_index(session.goal)
        self.check = None
        self.recheck()

    def change_rooms(self, delta):
        old = self.n
        n = max(MIN_ROOMS, min(MAX_ROOMS, old + delta))
        if n == old:
            return
        self.dirt = self.dirt[:n] + [True] * max(0, n - len(self.dirt))
        self.pos = min(self.pos, n - 1)
        self.goal_pos = min(self.goal_pos, n - 1) if self.goal_pos < old - 1 else n - 1
        self.n = n
        self.recheck()

    def set_start(self, i):
        self.pos = i
        self.recheck()

    def toggle_dirt(self, i):
        self.dirt[i] = not self.dirt[i]
        self.recheck()

    def set_goal(self, i):
        self.goal_pos = i
        self.recheck()

    def recheck(self):
        self.check = self.session.check(make_state(self.pos, self.dirt), make_goal(self.n, self.goal_pos))

    @property
    def ok(self):
        return self.check.ok

    def state_space_text(self):
        n = self.n
        return (f"Không gian trạng thái: {n} × 2^{n} = {n * 2 ** n} trạng thái. "
                f"Đích: robot ở phòng {letter(self.goal_pos)}, mọi phòng sạch (C).")

    def apply(self):
        if not self.ok:
            return None
        return make_state(self.pos, self.dirt), make_goal(self.n, self.goal_pos)


def print_state_vacuum(state):
    print("[" + ", ".join(state) + "]")
    print()


def in_ket_qua_hill(problem, current, path, print_state):
    for i in range(len(path)):
        print("Bước", i, "- VALUE =", value_of(problem, path[i]))
        print_state(path[i])
    if current == problem.goal_condition:
        print("Dừng tại goal sau", len(path) - 1, "bước")
    else:
        print("Dừng sau", len(path) - 1, "bước, kẹt ở cực đại cục bộ (local maximum), chưa phải goal")
    print()


def in_ket_qua_sa(problem, current, history, print_state, to_text):
    print("Trạng thái ban đầu:")
    print_state(problem.initial_state)

    print("10 lần lặp đầu:")
    for k in range(10):
        t, T, before, after, delta, outcome = history[k]
        print("t =", t, "| T =", round(T, 3), "|", to_text(before), "->", to_text(after), "| delta =", delta, "|", outcome)

    better = 0
    worse = 0
    rejected = 0
    for item in history:
        if item[5] == "nhận (tốt hơn)":
            better = better + 1
        elif item[5] == "nhận (theo xác suất)":
            worse = worse + 1
        else:
            rejected = rejected + 1
    print()
    print("Tổng số lần lặp:", len(history))
    print("Nhận vì tốt hơn:", better, "| Nhận theo xác suất:", worse, "| Từ chối:", rejected)
    print("Trạng thái trả về khi T = 0:")
    print_state(current)
    if current == problem.goal_condition:
        print("Đạt goal")
    else:
        print("Chưa phải goal")
    print()


def in_ket_qua(path, print_state, move_cost):
    if path is None:
        print("Không tìm thấy lời giải")
        return
    total = 0
    for i in range(len(path)):
        if i > 0:
            total = total + move_cost(path[i - 1], path[i])
        print("Bước", i, "- chi phí g =", total)
        print_state(path[i])
    print("Số bước:", len(path) - 1)
    print("Tổng chi phí:", total)


def console_demo():
    print("===== Hill Climbing =====")
    problem = make_problem(INITIAL_STATE, GOAL_STATE)
    current, path = HILL_CLIMBING(problem)
    in_ket_qua_hill(problem, current, path, print_state_vacuum)
    print("===== Simulated Annealing =====")
    random.seed(1)
    current, history = SIMULATED_ANNEALING(problem, schedule)
    in_ket_qua_sa(problem, current, history, print_state_vacuum, to_text_vacuum)
    print("===== RBFS =====")
    path = RBFS(problem)
    in_ket_qua(path, print_state_vacuum, move_cost_vacuum)


if __name__ == "__main__" and "--console" in sys.argv:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    console_demo()
    raise SystemExit(0)


try:
    import pygame
except ImportError:
    _stop("Chưa cài thư viện pygame. Mở cửa sổ dòng lệnh và chạy:\n\n    pip install pygame\n\n"
          "(nếu báo không có pip: python -m pip install pygame), rồi chạy lại.")


BG = (13, 17, 27)
PANEL = (20, 26, 40)
PANEL_L = (34, 43, 64)
TEXT = (228, 234, 246)
MUTED = (126, 140, 166)
CYAN = (86, 214, 230)
BLUE = (100, 156, 255)
ORANGE = (255, 170, 70)
RED = (255, 98, 112)
GREEN = (104, 224, 150)
GOLD = (255, 214, 90)

ACCENT = ALGO_INFO[DEFAULT_ALGO]["color"]
INK_ON_ACCENT = (10, 22, 30)
DIM_BORDER = (70, 82, 112)
LAMP_OFF = (84, 96, 120)

LEVEL_COLOR = {"ok": GREEN, "warn": ORANGE, "error": RED}


def set_accent(color):
    global ACCENT
    ACCENT = color


SC = 1.0
_CACHES = []


def enable_dpi_awareness():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def register_cache(cache):
    _CACHES.append(cache)
    return cache


def set_scale(value):
    global SC
    SC = value
    for cache in _CACHES:
        cache.clear()


def sm(v, target, k, dt):
    return v + (target - v) * (1 - math.exp(-k * dt))


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def _p(a):
    return (a[0] * SC, a[1] * SC)


def _r(r):
    x, y, w, h = r
    return pygame.Rect(round(x * SC), round(y * SC), max(1, round(w * SC)), max(1, round(h * SC)))


def _w(w):
    return 0 if w == 0 else max(1, round(w * SC))


def px_rect(rect):
    return _r(rect)


class _Draw:
    def rect(self, s, c, r, w=0, border_radius=0):
        pygame.draw.rect(s, c, _r(r), _w(w), border_radius=round(border_radius * SC))

    def line(self, s, c, a, b, w=1):
        pygame.draw.line(s, c, _p(a), _p(b), _w(w) or 1)

    def lines(self, s, c, closed, pts, w=1):
        pygame.draw.lines(s, c, closed, [_p(q) for q in pts], _w(w) or 1)

    def circle(self, s, c, center, radius, w=0):
        pygame.draw.circle(s, c, _p(center), max(1, round(radius * SC)), _w(w))

    def polygon(self, s, c, pts, w=0):
        pygame.draw.polygon(s, c, [_p(q) for q in pts], _w(w))

    def ellipse(self, s, c, r, w=0):
        pygame.draw.ellipse(s, c, _r(r), _w(w))


G = _Draw()


def alpha_poly(dst, pts, rgba):
    pp = [_p(q) for q in pts]
    xs, ys = [q[0] for q in pp], [q[1] for q in pp]
    x0, y0 = int(min(xs)) - 2, int(min(ys)) - 2
    w, h = int(max(xs)) - x0 + 4, int(max(ys)) - y0 + 4
    tmp = pygame.Surface((max(2, w), max(2, h)), pygame.SRCALPHA)
    pygame.draw.polygon(tmp, rgba, [(q[0] - x0, q[1] - y0) for q in pp])
    dst.blit(tmp, (x0, y0))


def setclip(dst, rect):
    dst.set_clip(_r(rect))


_FONTS = {}


def font(name, size, bold=False):
    px = max(6, round(size * SC))
    return pfont(name, px, bold)


def pfont(name, px, bold=False):
    key = (name, px, bold)
    if key not in _FONTS:
        _FONTS[key] = pygame.font.SysFont(name, px, bold=bold)
    return _FONTS[key]


def tw(f, s):
    return f.size(s)[0] / SC


def text(dst, s, f, col, pos, anchor="topleft", alpha=1.0):
    t = f.render(s, True, col)
    if alpha < 0.98:
        t.set_alpha(int(255 * max(0, alpha)))
    dst.blit(t, t.get_rect(**{anchor: (round(pos[0] * SC), round(pos[1] * SC))}))


def wrap(s, f, width):
    words, lines, cur = s.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if f.size(t)[0] <= width * SC:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def panel(dst, rect, title=None, accent=CYAN):
    G.rect(dst, PANEL, rect, border_radius=14)
    G.rect(dst, PANEL_L, rect, 1, border_radius=14)
    if title:
        text(dst, title, font("segoeui", 15, True), accent, (rect.x + 14, rect.y + 10))


class Button:
    def __init__(self, rect, label, key):
        self.rect, self.label, self.key = pygame.Rect(rect), label, key
        self.active = False
        self.font_size = 16

    def draw(self, dst, mouse):
        hot = self.rect.collidepoint(mouse)
        col = ACCENT if self.active else ((52, 64, 92) if hot else PANEL_L)
        G.rect(dst, col, self.rect, border_radius=10)
        t = font("segoeui", self.font_size, True).render(self.label, True, INK_ON_ACCENT if self.active else TEXT)
        dst.blit(t, t.get_rect(center=(round(self.rect.centerx * SC), round(self.rect.centery * SC))))


_TOKEN = re.compile(r"(?P<kw>\b(?:def|if|for|while|not|in|return|and|elif|else|is)\b)|(?P<fn>\b[A-Za-z_]\w*(?=\())|"
                    r"(?P<lit>\b(?:False|True|None)\b|\b\d+\b)|(?P<str>\"[^\"]*\")")
_TOKEN_COLOR = {"kw": (255, 130, 170), "fn": (110, 200, 255), "lit": (255, 190, 110), "str": (160, 230, 150)}
_PLAIN = (214, 222, 240)


def _halve_indent(line):
    lead = len(line) - len(line.lstrip())
    return " " * (lead // 2) + line.lstrip()


def render_code_lines(code, avail_w, size):
    shown = [_halve_indent(ln) for ln in code]
    while size > 10 and max(tw(font("consolas", size), ln) for ln in shown) > avail_w:
        size -= 1
    f = font("consolas", size)
    out = []
    for line in shown:
        segs, pos = [], 0
        for m in _TOKEN.finditer(line):
            if m.start() > pos:
                segs.append((line[pos:m.start()], _PLAIN))
            segs.append((m.group(), _TOKEN_COLOR[m.lastgroup]))
            pos = m.end()
        if pos < len(line):
            segs.append((line[pos:], _PLAIN))
        bright = pygame.Surface((round(avail_w * SC), round(24 * SC)), pygame.SRCALPHA)
        dim = pygame.Surface((round(avail_w * SC), round(24 * SC)), pygame.SRCALPHA)
        x = 0
        for s, col in segs:
            bright.blit(f.render(s, True, col), (x, round(2 * SC)))
            dim.blit(f.render(s, True, shade(col, 0.5)), (x, round(2 * SC)))
            x += f.size(s)[0]
        out.append((bright, dim))
    return out, size


VERDICT_COLOR = {None: CYAN, "ok": GREEN, "dup": RED, "added": GREEN, "better": GREEN, "worse": MUTED, "climb": GREEN,
                 "peak": RED, "goal": GOLD, "acc_better": GREEN, "acc_prob": GOLD, "reject": RED, "cold": MUTED,
                 "call": CYAN, "over": RED, "backed": ORANGE, "found": GOLD}
VERDICT_TEXT = {"ok": "Trạng thái mới → giữ", "dup": "Không đổi trạng thái → bỏ", "added": "Thêm vào successors",
                "better": "Tốt hơn best → cập nhật", "worse": "Không hơn best → bỏ qua", "climb": "Leo lên neighbor",
                "peak": "Không leo được → DỪNG", "goal": "ĐÍCH!", "acc_better": "Nhận: tốt hơn",
                "acc_prob": "Nhận theo xác suất", "reject": "Từ chối, giữ current", "cold": "T = 0 → dừng",
                "call": "Gọi đệ quy xuống best", "over": "best.f > f_limit → quay lui",
                "backed": "Nhánh thất bại → cập nhật f", "found": "Có lời giải → trả lên"}
REJECTED = {"dup", "peak", "reject", "over"}

NODE_STYLE = {"path": (GOLD, 3, 1.0), "current": (ORANGE, 3, 1.0), "stack": (BLUE, 2, 1.0), "best": (GREEN, 3, 1.0),
              "cand": (CYAN, 2, 1.0), "dead": (RED, 2, 0.5), "done": (DIM_BORDER, 1, 0.5), "other": (DIM_BORDER, 1, 1.0)}

VERDICT_ROOMY = dict(row_h=28, lamp_o=11, lamp_i=8, label_fs=13, tag_fs=15, label_x=46, tag_dx=18, bw=260, bh=34, bdy=62, banner_fs=17)
VERDICT_COMPACT = dict(row_h=22, lamp_o=9, lamp_i=6, label_fs=12, tag_fs=13, label_x=44, tag_dx=16, bw=240, bh=28, bdy=48, banner_fs=15)

OUT_COLOR = {"better": GREEN, "prob": GOLD, "reject": RED}
OUT_TEXT = {"better": "nhận (tốt hơn)", "prob": "nhận (theo xác suất)", "reject": "từ chối"}


class Layout:
    def __init__(self, **kw):
        self.q_x = 150
        self.preset_label = True
        self.__dict__.update(kw)


class Metrics:
    def __init__(self, cell, q, e):
        self.cell_w, self.cell_h, self.cell_gap, self.section_gap = cell
        self.q_w, self.q_h, self.q_pitch, self.q_max = q
        self.e_w, self.e_h, self.e_pitch, self.e_max = e


class Belt:
    def __init__(self):
        self.anim = {}

    def clear(self):
        self.anim = {}

    def update(self, keys, x0, pitch, y, spawn, max_n, dt, exit_to=None):
        start = max(0, len(keys) - max_n)
        live = set(keys)
        for i, k in enumerate(keys):
            a = self.anim.get(k)
            if a is None:
                a = self.anim[k] = [spawn[0], spawn[1], 0.4, 0.0, False]
            a[4] = False
            idx = i - start
            a[0] = sm(a[0], x0 + idx * pitch, 8, dt)
            a[1] = sm(a[1], y, 8, dt)
            a[2] = sm(a[2], 1.0, 8, dt)
            a[3] = sm(a[3], 1.0 if idx >= 0 else 0.0, 8, dt)
        gone = []
        for k, a in self.anim.items():
            if k in live:
                continue
            a[4] = True
            if exit_to is not None:
                a[0], a[1] = sm(a[0], exit_to[0], 7, dt), sm(a[1], exit_to[1], 7, dt)
            else:
                a[1] = sm(a[1], y - 40, 7, dt)
            a[2], a[3] = sm(a[2], 0.7, 7, dt), sm(a[3], 0.0, 9, dt)
            if a[3] < 0.03:
                gone.append(k)
        for k in gone:
            del self.anim[k]

    def items(self):
        return sorted(self.anim.items(), key=lambda t: t[1][4], reverse=True)


class SearchScreen:
    LAYOUT = None
    CAPTION = ""
    SUBTITLE = ""
    TABLE_TITLES = {}
    VERDICT_STYLE = VERDICT_ROOMY

    def build_metrics(self):
        raise NotImplementedError

    def draw_card(self, s, state, cx, cy, w, h, scale, alpha):
        raise NotImplementedError

    def anchors(self):
        raise NotImplementedError

    def draw_goal(self, s, x):
        raise NotImplementedError

    def draw_side(self, s, ev, p):
        raise NotImplementedError

    def draw_stage(self, s, ev, p):
        pass

    def update_stage(self, dt, ev):
        pass

    def on_loaded(self):
        pass

    def on_rescale(self):
        pass

    def open_editor(self):
        raise NotImplementedError

    def __init__(self, session):
        pygame.init()
        L = self.LAYOUT
        info = pygame.display.get_desktop_sizes()[0]
        sc = 0.82 * min((info[0] - 40) / L.W, (info[1] - 110) / L.H)
        self.win = pygame.display.set_mode((int(L.W * sc), int(L.H * sc)), pygame.RESIZABLE)
        pygame.display.set_caption(self.CAPTION)
        self.session = session
        set_accent(session.info["color"])
        self.canvas = None
        self.fullscreen, self.win_size = False, self.win.get_size()
        self.clock = pygame.time.Clock()
        self.mouse = (0, 0)
        self.toast = ("", 0.0)
        self.dialog = None
        self.cap_text, self.cap_age = "", 0.0
        self.bar_y = L.code.y + 36.0
        self.lh, self.code_size, self.code_lines = L.line_h, L.code_size, []
        self.speed_x = 0
        self.belt_q, self.belt_e = Belt(), Belt()
        self.buttons = self.build_buttons()
        self.apply_scale()
        self.reload_view()
        self.show_notice()

    @property
    def kind(self):
        return self.session.kind

    def tab_rects(self):
        return [(key, pygame.Rect(500 + i * 90, 16, 86, 52)) for i, key in enumerate(ALGO_ORDER)]

    def build_buttons(self):
        L, y, buttons, bx = self.LAYOUT, self.LAYOUT.btn_y, [], 12
        step = "Vòng kế" if self.kind == "sa" else ("Lời gọi kế" if self.kind == "rbfs" else "Bước leo kế")
        for w, label, key in [(80, "Về đầu", "reset"), (70, "Lùi", "back"), (96, "Phát", "play"), (70, "Tiếp", "next"),
                              (100, step, "node"), (38, "−", "slow"), (38, "+", "fast")]:
            b = Button((bx, y, w, 40), label, key)
            if key == "node":
                b.font_size = 15
            buttons.append(b)
            bx += w + 8
            if key == "slow":
                self.speed_x = bx - 8 + 6
                bx += 56
        bx = L.preset_x
        for i, preset in enumerate(self.session.presets):
            b = Button((bx, y, L.preset_w, 40), preset[0], f"p{i}")
            b.font_size = 15
            buttons.append(b)
            bx += L.preset_step
        w_edit, w_rand, w_replay = L.tools
        buttons.append(Button((bx, y, w_edit, 40), "Tự đặt", "edit"))
        buttons.append(Button((bx + w_edit + 8, y, w_rand, 40), "Ngẫu nhiên", "rand"))
        replay = Button((bx + w_edit + w_rand + 16, y, w_replay, 40), self.session.info["replay"], "replay")
        replay.font_size = 15
        buttons.append(replay)
        return buttons

    def render_code(self):
        L, code = self.LAYOUT, self.session.code
        self.lh = min(L.line_h, (L.code.h - 116) / len(code))
        size = min(L.code_size, max(10, round(self.lh * 0.82)))
        self.code_lines, self.code_size = render_code_lines(code, L.code.w - 60, size)

    def apply_scale(self):
        L = self.LAYOUT
        ww, wh = self.win.get_size()
        sc = max(0.3, min(ww / L.W, wh / L.H))
        if self.canvas is not None and abs(sc - SC) < 0.003 and self.canvas.get_size() == (round(L.W * SC), round(L.H * SC)):
            return
        set_scale(sc)
        self.canvas = pygame.Surface((round(L.W * sc), round(L.H * sc)))
        self.render_code()
        self.on_rescale()

    def reload_view(self):
        self.M = self.build_metrics()
        self.anim_tab = {}
        self.belt_q.clear()
        self.belt_e.clear()
        self.scroll = 0.0
        self.lamps = [[70, 80, 100], [70, 80, 100]]
        self.banner_key, self.banner_age = None, 1.0
        self.layout_key = None
        self.tpos, self.theads, self.ttotal = {}, [], 0
        self.on_loaded()

    @property
    def ev(self):
        return self.session.ev

    def switch_algo(self, algo):
        ss = self.session
        ss.stop_replay()
        if not ss.set_algo(algo):
            return
        set_accent(ss.info["color"])
        self.buttons = self.build_buttons()
        self.render_code()
        self.bar_y = self.LAYOUT.code.y + 36.0
        self.reload_view()

    def press(self, key):
        ss, player = self.session, self.session.player
        if key == "play":
            ss.stop_replay()
            player.toggle_play()
        elif key == "next":
            player.step_next()
        elif key == "back":
            player.step_back()
        elif key == "node":
            player.next_node()
        elif key == "reset":
            ss.stop_replay()
            player.reset()
        elif key == "slow":
            player.slower()
        elif key == "fast":
            player.faster()
        elif key.startswith("algo:"):
            self.switch_algo(key[5:])
        elif key == "next_algo":
            self.switch_algo(ss.next_algo())
        elif key.startswith("p") and key[1:].isdigit():
            if int(key[1:]) < len(ss.presets):
                ss.load_preset(int(key[1:]))
                self.reload_view()
        elif key == "rand":
            ss.load_random()
            self.reload_view()
        elif key == "edit":
            ss.stop_replay()
            player.playing = False
            self.open_editor()
        elif key == "replay":
            ss.toggle_replay()
        self.show_notice()

    def apply_custom(self, init, goal):
        self.session.load_custom(init, goal)
        self.reload_view()
        self.show_notice()

    def show_notice(self):
        notice = self.session.pop_notice()
        if notice:
            self.toast = (notice, 3.5)

    def update(self, dt):
        ss, L, M = self.session, self.LAYOUT, self.M
        self.toast = (self.toast[0], max(0.0, self.toast[1] - dt))
        ss.update(dt)
        ev = ss.ev
        self.update_stage(dt, ev)
        cols = ss.info["gate_col"]
        for k in range(2):
            g = ev["gate"][k]
            tgt = LAMP_OFF if g is None else (cols[k][0] if g else cols[k][1])
            self.lamps[k] = [sm(self.lamps[k][j], tgt[j], 12, dt) for j in range(3)]
        key = (ev["verdict"], ev["child"][1] if ev["child"] else None, len(ev.get("stack", ())))
        if key != self.banner_key:
            self.banner_key, self.banner_age = key, 0.0
        self.banner_age += dt
        if ev["cap"] != self.cap_text:
            self.cap_text, self.cap_age = ev["cap"], 0.0
        self.cap_age += dt
        self.bar_y = sm(self.bar_y, L.code.y + 36 + ev["line"] * self.lh, 30, dt)
        anc = self.anchors()
        if self.kind == "hill":
            self.update_table(dt, ev)
            self.belt_q.update(list(ev["succ"]), L.q_x + M.q_w / 2, M.q_pitch, L.q_y + 60, anc["child"], M.q_max, dt)
            self.belt_e.update(list(ev["path"]), L.q_x + M.e_pitch / 2, M.e_pitch, L.e_y + 36, anc["node"], M.e_max, dt)
        elif self.kind == "sa":
            n = ev["ntrail"]
            keys = list(range(max(0, n - M.e_max), n))
            self.belt_e.update(keys, L.q_x + M.e_pitch / 2, M.e_pitch, L.e_y + 36, anc["node"], M.e_max, dt)
        else:
            self.update_table(dt, ev)
            self.belt_q.update(list(ev["stack"]), L.q_x + M.q_w / 2, M.q_pitch, L.q_y + 60, anc["child"], M.q_max, dt)
            self.belt_e.update(list(ev["succ"]), L.q_x + M.e_pitch / 2, M.e_pitch, L.e_y + 36, anc["node"], M.e_max, dt)

    def table_layout(self, tn):
        M, nodes = self.M, self.session.rec.nodes
        cols = max(1, int((self.LAYOUT.tab.w - 28 + M.cell_gap) // (M.cell_w + M.cell_gap)))
        by_depth = {}
        for eid in range(tn):
            by_depth.setdefault(nodes[eid]["depth"], []).append(eid)
        pos, heads, y = {}, [], 0
        for d in sorted(by_depth):
            heads.append((d, y, len(by_depth[d])))
            y += 30
            for k, eid in enumerate(by_depth[d]):
                pos[eid] = (14 + (k % cols) * (M.cell_w + M.cell_gap), y + (k // cols) * (M.cell_h + M.cell_gap))
            y += ((len(by_depth[d]) - 1) // cols + 1) * (M.cell_h + M.cell_gap) + M.section_gap
        return pos, heads, y

    def update_table(self, dt, ev):
        M, tab = self.M, self.LAYOUT.tab
        tn = ev["tn"]
        if tn != self.layout_key:
            self.tpos, self.theads, self.ttotal = self.table_layout(tn)
            self.layout_key = tn
        view_h = tab.h - 48
        focus = ev["node_eid"]
        if ev["child_eid"] is not None and ev["child_eid"] in self.tpos:
            focus = ev["child_eid"]
        if focus is not None and focus in self.tpos:
            tgt = self.tpos[focus][1] - view_h * 0.4
            self.scroll = sm(self.scroll, max(0, min(tgt, max(0, self.ttotal - view_h))), 5, dt)
        elif not self.tpos:
            self.scroll = sm(self.scroll, 0.0, 5, dt)
        cb = self.anchors()["child"]
        for eid in list(self.anim_tab):
            if eid not in self.tpos:
                del self.anim_tab[eid]
        for eid, (x, y) in self.tpos.items():
            a = self.anim_tab.get(eid)
            if a is None:
                a = self.anim_tab[eid] = [cb[0] - tab.x - M.cell_w / 2, cb[1] - tab.y - 36 + self.scroll - M.cell_h / 2, 0.35, 0.0]
            a[0], a[1] = sm(a[0], x, 7, dt), sm(a[1], y, 7, dt)
            a[2], a[3] = sm(a[2], 1.0, 7, dt), sm(a[3], 1.0, 9, dt)

    def draw(self):
        s, L = self.canvas, self.LAYOUT
        s.fill(BG)
        ss = self.session
        ev, p = ss.ev, ss.player.progress
        self.draw_header(s, ev)
        self.draw_stage(s, ev, p)
        self.draw_side(s, ev, p)
        self.draw_code(s, ev)
        if self.kind == "sa":
            self.draw_chart(s, ev)
            self.draw_temperature(s, ev)
            self.draw_trail(s, ev)
        else:
            self.draw_table(s, ev, p)
            if self.kind == "hill":
                self.draw_successors_hill(s, ev)
                self.draw_path(s, ev)
            else:
                self.draw_stack(s, ev)
                self.draw_successors_rbfs(s, ev)
        self.draw_controls(s)
        if self.toast[1] > 0:
            a = min(1.0, self.toast[1] / 0.5)
            f = font("segoeui", 13)
            r = pygame.Rect(0, 0, min(L.tab.w - 24, 600), 34)
            r.midbottom = (L.tab.centerx, L.tab.bottom - 12)
            lines = wrap(self.toast[0], f, r.w - 24)
            if len(lines) > 1:
                r.h, r.bottom = 48, L.tab.bottom - 12
            G.rect(s, (60, 40, 18), r, border_radius=17)
            G.rect(s, ORANGE, r, 2, border_radius=17)
            for k, line in enumerate(lines[:2]):
                text(s, line, f, ORANGE, (r.centerx, r.centery + (k - (min(2, len(lines)) - 1) / 2) * 17), "center", alpha=a)
        if self.dialog:
            self.dialog.draw(s, self.mouse)

    def badge(self, s, r, value, col=None, bottom=False):
        if value is None:
            return
        f = font("segoeui", 11, True)
        label = fmt(value)
        w = max(17, tw(f, label) + 9)
        if bottom:
            box = pygame.Rect(round(r.x - 5), round(r.bottom - 8), round(w), 15)
        else:
            box = pygame.Rect(round(r.right - w + 5), round(r.y - 7), round(w), 15)
        G.rect(s, col or ACCENT, box, border_radius=7)
        text(s, label, f, (16, 14, 30), box.center, "center")

    def node_value(self, eid):
        rec = self.session.rec
        if self.kind == "hill":
            return rec.nodes[eid]["value"]
        return rec.f_at(eid, self.session.player.i)

    def node_badge(self, s, r, eid):
        self.badge(s, r, self.node_value(eid))

    def node_label(self, ev):
        if self.kind == "rbfs":
            return f"f = {fmt(ev['node_f'])} · f_limit = {fmt(ev['f_limit'])}"
        return f"VALUE = {ev['node_val']}"

    def child_label(self, ev):
        if not ev["child"]:
            return None
        if self.kind == "rbfs":
            e = ev["child_eid"]
            return None if e is None else f"f = {fmt(self.node_value(e))}"
        return f"VALUE = {ev['child_val']}"

    def node_title(self):
        return "node" if self.kind == "rbfs" else "current"

    def child_title(self, ev):
        if self.kind == "rbfs":
            return "best" if ev["best"] is not None else "child"
        if self.kind == "sa":
            return "next_state"
        return "neighbor"

    def child_rejected(self, ev):
        return bool(ev["child"]) and ev["verdict"] in REJECTED

    def chips(self, ev):
        if self.kind == "hill":
            return [("Bước leo", ev["step"], ACCENT), ("VALUE current", ev["node_val"], GOLD), ("Nút sinh ra", ev["tn"], CYAN)]
        if self.kind == "sa":
            b, pr, rj = ev["counts"]
            T = "–" if ev["T"] is None else ("0" if ev["T"] == 0 else f"{ev['T']:.3f}")
            return [("t", ev["t"], ACCENT), ("T", T, ORANGE), ("VALUE", ev["node_val"], GOLD),
                    ("Nhận / từ chối", f"{b + pr} / {rj}", CYAN)]
        return [("Lời gọi", len(ev["stack"]), ACCENT), ("f_limit", fmt(ev["f_limit"]), ORANGE),
                ("f node", fmt(ev["node_f"]), GOLD), ("Nút sinh ra", ev["tn"], CYAN)]

    def draw_header(self, s, ev):
        L, ss = self.LAYOUT, self.session
        info = ss.info
        text(s, info["full"], font("segoeui", 28, True), ACCENT, (16, 10))
        text(s, self.SUBTITLE, font("segoeui", 15), MUTED, (18, 50))
        x = L.W - 16
        for name, val, col in reversed(self.chips(ev)):
            f1, f2 = font("segoeui", 13), font("segoeui", 22, True)
            w = max(tw(f1, name), tw(f2, str(val)), 36) + 26
            r = pygame.Rect(x - w, 12, w, 52)
            G.rect(s, PANEL, r, border_radius=10)
            G.rect(s, shade(col, 0.55), r, 1, border_radius=10)
            text(s, name, f1, MUTED, (r.centerx, r.y + 6), "midtop")
            text(s, str(val), f2, col, (r.centerx, r.y + 22), "midtop")
            x = r.x - 8
        self.draw_goal(s, x)
        cont = pygame.Rect(494, 10, 282, 64)
        G.rect(s, (16, 21, 34), cont, border_radius=18)
        G.rect(s, PANEL_L, cont, 1, border_radius=18)
        for key, r in self.tab_rects():
            inf = ALGO_INFO[key]
            col, on = inf["color"], key == ss.algo
            if on:
                G.rect(s, shade(col, 0.35), r.inflate(6, 6), border_radius=16)
                G.rect(s, col, r, border_radius=13)
            elif r.collidepoint(self.mouse):
                G.rect(s, (40, 50, 74), r, border_radius=13)
            ink = INK_ON_ACCENT if on else shade(col, 0.9)
            text(s, inf["name"], font("segoeui", 20, True), ink, (r.centerx, r.y + 18), "center")
            text(s, inf["l1"], font("segoeui", 11, on), INK_ON_ACCENT if on else MUTED, (r.centerx, r.y + 39), "center")

    def draw_code(self, s, ev):
        L, rect, lh = self.LAYOUT, self.LAYOUT.code, self.lh
        code = self.session.code
        title = f"mã nguồn  {code[0].strip()[4:-1]}"
        panel(s, rect, title, ACCENT)
        G.rect(s, shade(ACCENT, 0.6), rect, 2, border_radius=14)
        top = rect.y + 36
        G.rect(s, (24, 32, 52), (rect.x + 8, self.bar_y, rect.w - 16, lh), border_radius=6)
        glow = pygame.Surface((round((rect.w - 16) * SC), max(1, round(lh * SC))), pygame.SRCALPHA)
        glow.fill((*ACCENT, 40))
        s.blit(glow, (round((rect.x + 8) * SC), round(self.bar_y * SC)))
        G.rect(s, ACCENT, (rect.x + 8, self.bar_y, 4, lh), border_radius=2)
        f = font("consolas", min(13, self.code_size))
        dy = (lh - self.code_size * 1.35) / 2
        for i, (bright, dim) in enumerate(self.code_lines):
            y = top + i * lh
            active = i == ev["line"]
            if code[i].strip():
                text(s, str(i + 1), f, ACCENT if active else (70, 82, 110), (rect.x + 34, y + lh / 2), "midright")
            s.blit(bright if active else dim, (round((rect.x + 46) * SC), round((y - 2 + dy) * SC)))
        fm = font("segoeui", 13)
        room = rect.w - 42 - tw(font("segoeui", 15, True), title)
        meta = f"dòng {ev['line'] + 1} · sự kiện {self.session.player.i + 1}/{len(self.session.player.events)}"
        if tw(fm, meta) > room:
            meta = f"{self.session.player.i + 1}/{len(self.session.player.events)}"
        if tw(fm, meta) <= room:
            text(s, meta, fm, MUTED, (rect.right - 14, rect.y + 12), "topright")
        cap = pygame.Rect(rect.x + 10, rect.bottom - 72, rect.w - 20, 62)
        G.rect(s, (14, 20, 34), cap, border_radius=10)
        G.rect(s, PANEL_L, cap, 1, border_radius=10)
        a = min(1.0, self.cap_age / 0.25)
        fc = font("segoeui", 15)
        for k, line in enumerate(wrap(self.cap_text, fc, cap.w - 24)[:3]):
            text(s, line, fc, TEXT, (cap.x + 12, cap.y + 7 + k * 17), alpha=a)

    def row_label(self, d):
        if self.kind == "hill":
            return "Trạng thái đầu" if d == 0 else f"Bước {d}: hàng xóm"
        return f"Độ sâu {d}"

    def draw_table(self, s, ev, p):
        tab, M, ss = self.LAYOUT.tab, self.M, self.session
        panel(s, tab, self.TABLE_TITLES[ss.algo], GOLD)
        view = pygame.Rect(tab.x + 6, tab.y + 36, tab.w - 12, tab.h - 44)
        clip = s.get_clip()
        setclip(s, view)
        oy = tab.y + 36 - self.scroll
        for d, y, n in self.theads:
            yy = oy + y
            if view.y - 30 < yy < view.bottom:
                text(s, self.row_label(d), font("segoeui", 14, True), GOLD, (tab.x + 18, yy + 2))
                text(s, f"{n} nút", font("segoeui", 13), MUTED, (tab.right - 22, yy + 3), "topright")
                G.line(s, PANEL_L, (tab.x + 14, yy + 21), (tab.right - 14, yy + 21))
        nodes = ss.rec.nodes

        def center(e):
            return tab.x + self.anim_tab[e][0] + M.cell_w / 2, oy + self.anim_tab[e][1] + M.cell_h / 2

        if self.kind == "hill":
            ne = ev["node_eid"]
            for e in ev["succ"]:
                if e in self.anim_tab and ne in self.anim_tab:
                    G.line(s, shade(CYAN, 0.45), center(ne), center(e), 1)
            pts = [center(e) for e in ev["path"] if e in self.anim_tab]
            if len(pts) > 1:
                G.lines(s, shade(GOLD, 0.8), False, pts, 3)
        else:
            pts = [center(e) for e in ev["stack"] if e in self.anim_tab]
            if len(pts) > 1:
                G.lines(s, shade(ORANGE, 0.7), False, pts, 2)
        pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 220)
        order = sorted(self.anim_tab, key=lambda e: (e == ev["node_eid"], e in ev["path"]))
        for eid in order:
            x, y, sc, al = self.anim_tab[eid]
            cx, cy = tab.x + x + M.cell_w / 2, oy + y + M.cell_h / 2
            if cy < view.y - M.cell_h or cy > view.bottom + M.cell_h:
                continue
            status = ss.node_status(eid)
            col, bw, dim = NODE_STYLE[status]
            r = self.draw_card(s, nodes[eid]["state"], cx, cy, M.cell_w, M.cell_h, sc, al * (0.5 + 0.5 * dim))
            if status == "current":
                col = mix(ORANGE, (255, 240, 200), pulse * 0.6)
                G.rect(s, shade(ORANGE, 0.45), r.inflate(10, 10), 2, border_radius=10)
            if eid == ev["child_eid"] and status != "current":
                col, bw = CYAN, 3
            G.rect(s, col, r.inflate(2, 2), bw, border_radius=8)
            self.node_badge(s, r, eid)
        if ev["path"] and self.kind == "rbfs":
            pts = [center(e) for e in ev["path"] if e in self.anim_tab]
            if len(pts) > 1:
                t = min(1.0, p * 1.3 if ev["kind"] == "done" else 1.0)
                n = max(1, int(t * (len(pts) - 1)))
                G.lines(s, GOLD, False, pts[:n + 1], 4)
                for q in pts[:n + 1]:
                    G.circle(s, GOLD, q, 5)
        s.set_clip(clip)
        if self.ttotal > view.h:
            th = max(30, view.h * view.h / self.ttotal)
            ty = view.y + (view.h - th) * (self.scroll / max(1, self.ttotal - view.h))
            G.rect(s, PANEL_L, (tab.right - 8, ty, 4, th), border_radius=2)

    def strip(self, s, y, h, title, title_col, sub, count, accent=False):
        rect = pygame.Rect(12, y, self.LAYOUT.W - 24, h)
        panel(s, rect)
        if accent:
            G.rect(s, shade(ACCENT, 0.6), rect, 2, border_radius=14)
        big = h >= 90
        text(s, title, font("segoeui", 15, True), title_col, (26, y + (18 if big else 10)))
        text(s, sub, font("segoeui", 13), MUTED, (26, y + (40 if big else 31)))
        text(s, count, font("segoeui", 13), MUTED, (26, y + (62 if big else 49)))
        return rect

    def draw_belt_cards(self, s, belt, size, state_of, style_of, badge_of, clip_rect, badge2_of=None):
        clip = s.get_clip()
        setclip(s, clip_rect)
        for key, (x, y, sc, al, leaving) in belt.items():
            state = state_of(key)
            if state is None:
                continue
            r = self.draw_card(s, state, x, y, size[0], size[1], sc, al)
            if leaving:
                continue
            col, bw = style_of(key)
            G.rect(s, col, r.inflate(2, 2), bw, border_radius=8)
            self.badge(s, r, badge_of(key))
            if badge2_of is not None:
                b2 = badge2_of(key)
                if b2 is not None:
                    self.badge(s, r, b2[0], b2[1], bottom=True)
        s.set_clip(clip)

    def info_box(self, s, x, y, w, h, title, lines):
        box = pygame.Rect(x, y, w, h)
        G.rect(s, (14, 20, 34), box, border_radius=10)
        G.rect(s, shade(ACCENT, 0.5), box, 1, border_radius=10)
        text(s, title, font("segoeui", 12, True), ACCENT, (box.x + 12, box.y + 7))
        yy = box.y + 26
        for label, size, col in lines:
            text(s, label, font("segoeui", size, size >= 18), col, (box.x + 12, yy))
            yy += size + 5
        return box

    def draw_successors_hill(self, s, ev):
        L, M, nodes = self.LAYOUT, self.M, self.session.rec.nodes
        self.strip(s, L.q_y, 100, "SUCCESSORS", ACCENT, "hàng xóm của current", f"{len(ev['succ'])} trạng thái", True)
        belt = pygame.Rect(L.q_x - 8, L.q_y + 28, M.q_max * M.q_pitch + 2, 64)
        G.rect(s, (14, 20, 34), belt, border_radius=10)
        text(s, "viền xanh lá = best (VALUE lớn nhất)", font("segoeui", 12, True), GREEN, (belt.x + 4, L.q_y + 8))
        text(s, "viền xanh dương nhạt = đang xét", font("segoeui", 12), MUTED, (belt.right - 4, L.q_y + 8), "topright")

        def style(e):
            if e == ev["best"]:
                return GREEN, 3
            if e == ev["child_eid"]:
                return CYAN, 3
            return BLUE, 2

        self.draw_belt_cards(s, self.belt_q, (M.q_w, M.q_h), lambda e: nodes[e]["state"], style,
                             lambda e: nodes[e]["value"], belt.inflate(-4, 8))
        if not ev["succ"]:
            text(s, "chưa sinh hàng xóm", font("segoeui", 13), MUTED, (L.q_x, L.q_y + 60), "midleft")
        bv = "–" if ev["best"] is None else nodes[ev["best"]]["value"]
        self.info_box(s, belt.right + 30, L.q_y + 10, L.W - 12 - belt.right - 44, 80, "SO SÁNH",
                      [(f"best: VALUE = {bv}", 15, GREEN), (f"current: VALUE = {ev['node_val']}", 15, ORANGE)])

    def draw_path(self, s, ev):
        L, M, nodes = self.LAYOUT, self.M, self.session.rec.nodes
        self.strip(s, L.e_y, 72, "PATH", GOLD, "đường leo", f"{len(ev['path'])} trạng thái")
        clip_rect = pygame.Rect(L.q_x - 8, L.e_y + 4, L.W - L.q_x - 12, 64)
        keys = sorted((k for k, a in self.belt_e.items() if not a[4]), key=lambda k: self.belt_e.anim[k][0])
        for a, b in zip(keys, keys[1:]):
            xa, ya = self.belt_e.anim[a][:2]
            xb = self.belt_e.anim[b][0]
            G.line(s, shade(GOLD, 0.6), (xa + M.e_w / 2, ya), (xb - M.e_w / 2, ya), 2)
        last = ev["path"][-1] if ev["path"] else None
        self.draw_belt_cards(s, self.belt_e, (M.e_w, M.e_h), lambda e: nodes[e]["state"],
                             lambda e: (ORANGE, 3) if e == last else (GOLD, 2), lambda e: nodes[e]["value"], clip_rect)

    def draw_stack(self, s, ev):
        L, M, rec = self.LAYOUT, self.M, self.session.rec
        nodes = rec.nodes
        self.strip(s, L.q_y, 100, "CALL STACK", ACCENT, "lời gọi đệ quy", f"{len(ev['stack'])} lời gọi", True)
        belt = pygame.Rect(L.q_x - 8, L.q_y + 28, M.q_max * M.q_pitch + 2, 64)
        G.rect(s, (14, 20, 34), belt, border_radius=10)
        text(s, "ĐÁY: nút gốc  ·  góc trên = f, góc dưới = f_limit", font("segoeui", 12, True), GREEN, (belt.x + 4, L.q_y + 8))
        text(s, "mỗi lời gọi đi xuống nút con tốt nhất", font("segoeui", 12), MUTED, (belt.right - 4, L.q_y + 8), "topright")
        limits = {f[0]: f[1] for f in ev["frames"]}
        top = ev["stack"][-1] if ev["stack"] else None
        self.draw_belt_cards(s, self.belt_q, (M.q_w, M.q_h), lambda e: nodes[e]["state"],
                             lambda e: (ORANGE, 3) if e == top else (BLUE, 2), self.node_value, belt.inflate(-4, 8),
                             lambda e: (limits[e], ORANGE) if e in limits else None)
        if top is not None and top in self.belt_q.anim:
            x = self.belt_q.anim[top][0]
            G.polygon(s, ORANGE, [(x - 7, L.q_y + 22), (x + 7, L.q_y + 22), (x, L.q_y + 30)])
        extra = len(ev["stack"]) - M.q_max
        if extra > 0:
            text(s, f"+{extra}", font("segoeui", 15, True), MUTED, (belt.right + 4, L.q_y + 48))
        self.info_box(s, belt.right + 30, L.q_y + 10, L.W - 12 - belt.right - 44, 80, "GIỚI HẠN f",
                      [(f"f_limit = {fmt(ev['f_limit'])}", 18, TEXT),
                       (f"alternative = {fmt(ev['alt'])}", 12, MUTED)])

    def draw_successors_rbfs(self, s, ev):
        L, M, nodes = self.LAYOUT, self.M, self.session.rec.nodes
        self.strip(s, L.e_y, 72, "SUCCESSORS", CYAN, "con của node", f"{len(ev['succ'])} nút")
        clip_rect = pygame.Rect(L.q_x - 8, L.e_y + 4, L.W - L.q_x - 12, 64)

        def style(e):
            if e == ev["best"]:
                return GREEN, 3
            if e == ev["child_eid"]:
                return CYAN, 3
            return BLUE, 2

        self.draw_belt_cards(s, self.belt_e, (M.e_w, M.e_h), lambda e: nodes[e]["state"], style, self.node_value, clip_rect)
        if not ev["succ"]:
            text(s, "chưa mở rộng node", font("segoeui", 13), MUTED, (L.q_x, L.e_y + 36), "midleft")

    def draw_trail(self, s, ev):
        L, M, rec = self.LAYOUT, self.M, self.session.rec
        n = ev["ntrail"]
        self.strip(s, L.e_y, 72, "TRAIL", GOLD, "các trạng thái current", f"{n - 1} lần đổi")
        clip_rect = pygame.Rect(L.q_x - 8, L.e_y + 4, L.W - L.q_x - 12, 64)
        self.draw_belt_cards(s, self.belt_e, (M.e_w, M.e_h), lambda k: rec.trail[k] if k < len(rec.trail) else None,
                             lambda k: (ORANGE, 3) if k == n - 1 else (GOLD, 1), lambda k: rec.value(rec.trail[k]), clip_rect)

    def gauge(self, s, x, y, w, frac, col, marks=()):
        G.rect(s, (14, 20, 34), (x, y, w, 16), border_radius=8)
        G.rect(s, PANEL_L, (x, y, w, 16), 1, border_radius=8)
        if frac > 0:
            G.rect(s, col, (x, y, max(10, w * min(1.0, frac)), 16), border_radius=8)
        for v, mc, label in marks:
            mx = x + w * min(1.0, max(0.0, v))
            G.line(s, mc, (mx, y - 6), (mx, y + 22), 3)
            if label:
                text(s, label, font("segoeui", 12, True), mc, (mx, y + 24), "midtop")

    def draw_temperature(self, s, ev):
        L = self.LAYOUT
        b, pr, rj = ev["counts"]
        self.strip(s, L.q_y, 100, "NHIỆT ĐỘ", ACCENT, "T = schedule(t)", f"lần lặp t = {ev['t']}", True)
        x0, w = L.q_x, 430
        T = ev["T"]
        text(s, "T = 0.98^t  (dừng khi T < 0.02)", font("segoeui", 13, True), ORANGE, (x0, L.q_y + 10))
        text(s, "–" if T is None else ("0" if T == 0 else f"{T:.3f}"), font("segoeui", 20, True), TEXT, (x0 + w, L.q_y + 6), "topright")
        self.gauge(s, x0, L.q_y + 42, w, T or 0, ORANGE, [(0.02, RED, "0.02")])
        x1 = x0 + w + 50
        text(s, "xác suất nhận bước xấu  p = e^(delta/T)", font("segoeui", 13, True), GOLD, (x1, L.q_y + 10))
        if ev["p"] is not None:
            text(s, f"{ev['p']:.3f}", font("segoeui", 20, True), TEXT, (x1 + w, L.q_y + 6), "topright")
            ok = ev["r"] < ev["p"]
            self.gauge(s, x1, L.q_y + 42, w, ev["p"], GOLD, [(ev["r"], GREEN if ok else RED, f"random() = {ev['r']:.3f}")])
        else:
            self.gauge(s, x1, L.q_y + 42, w, 0, GOLD)
            d = ev["delta"]
            msg = "chưa tính" if d is None else ("delta > 0 → nhận luôn, không cần xác suất" if d > 0 else "chưa tính")
            text(s, msg, font("segoeui", 12), MUTED, (x1, L.q_y + 66))
        bx = x1 + w + 30
        bw = L.W - 12 - bx - 14
        if bw > 120:
            self.info_box(s, bx, L.q_y + 10, bw, 80, "ĐÃ QUYẾT ĐỊNH",
                          [(f"nhận vì tốt hơn: {b}", 13, GREEN), (f"nhận theo xác suất: {pr}", 13, GOLD), (f"từ chối: {rj}", 13, RED)])

    def draw_chart(self, s, ev):
        tab, rec = self.LAYOUT.tab, self.session.rec
        panel(s, tab, self.TABLE_TITLES["sa"], GOLD)
        wide = tab.w > tab.h * 2
        if wide:
            area = pygame.Rect(tab.x + 46, tab.y + 56, int(tab.w * 0.58) - 60, tab.h - 88)
            log = pygame.Rect(area.right + 24, tab.y + 36, tab.right - area.right - 36, tab.h - 46)
        else:
            area = pygame.Rect(tab.x + 46, tab.y + 44, tab.w - 64, int(tab.h * 0.52))
            log = pygame.Rect(tab.x + 12, area.bottom + 34, tab.w - 24, tab.bottom - area.bottom - 44)
        total = max(1, len(rec.series))
        vmin, vmax = rec.vmin, rec.vmax
        span = max(1, vmax - vmin)

        def X(t):
            return area.x + area.w * (t - 1) / max(1, total - 1)

        def Y(v):
            return area.bottom - area.h * (v - vmin) / span

        G.rect(s, (14, 20, 34), area.inflate(8, 8), border_radius=8)
        step = 1 if span <= 8 else 2
        for v in range(int(vmin), int(vmax) + 1, step):
            y = Y(v)
            G.line(s, (30, 38, 58), (area.x, y), (area.right, y), 1)
            text(s, str(v), font("segoeui", 11), MUTED, (area.x - 8, y), "midright")
        text(s, "VALUE", font("segoeui", 11, True), GOLD, (area.x - 40, area.y - 18))
        text(s, "t →", font("segoeui", 11, True), MUTED, (area.right, area.bottom + 6), "topright")
        rows = rec.series[:ev["nh"]]
        if rec.series:
            pts = [(X(r[0]), area.bottom - area.h * r[1]) for r in rec.series]
            alpha_poly(s, [(area.x, area.bottom)] + pts + [(pts[-1][0], area.bottom)], (255, 170, 70, 28))
            done_pts = pts[:len(rows)]
            if len(done_pts) > 1:
                G.lines(s, shade(ORANGE, 0.8), False, done_pts, 1)
        for r in rows:
            if r[5] == "reject":
                G.circle(s, shade(RED, 0.75), (X(r[0]), Y(r[3])), 2)
        line = [(area.x, Y(rec.value(rec.init)))]
        for r in rows:
            line.append((X(r[0]), Y(r[4])))
        if len(line) > 1:
            G.lines(s, GOLD, False, line, 2)
        for r in rows:
            if r[5] == "prob":
                G.circle(s, GOLD, (X(r[0]), Y(r[4])), 3)
        if ev["t"]:
            cx = X(min(ev["t"], total))
            G.line(s, ACCENT, (cx, area.y - 4), (cx, area.bottom + 4), 2)
            G.circle(s, ACCENT, (cx, Y(ev["node_val"])), 5)
        ly = (area.bottom + 8) if wide else (area.bottom + 10)
        lx = area.x
        for label, col in (("VALUE current", GOLD), ("nhận theo xác suất", GOLD), ("đề xuất bị từ chối", RED), ("T", ORANGE)):
            if wide and lx > area.right - 80:
                break
            G.circle(s, col, (lx + 5, ly + 8), 4)
            text(s, label, font("segoeui", 11), MUTED, (lx + 14, ly + 1))
            lx += tw(font("segoeui", 11), label) + 30
        text(s, "history (mới nhất ở dưới)", font("segoeui", 12, True), MUTED, (log.x, log.y))
        rh = 17
        nrows = max(1, (log.h - 22) // rh)
        fm, fo = font("consolas", 12), font("segoeui", 12, True)
        room = log.w - tw(fo, OUT_TEXT["prob"]) - 12
        for k, r in enumerate(rows[-nrows:]):
            y = log.y + 22 + k * rh
            t, T, vb, vn, va, out, before, nxt = r
            last = k == len(rows[-nrows:]) - 1
            col = TEXT if last else (170, 180, 200)
            line = f"t={t:<3} T={T:.3f} Δ={signed(vn - vb):>2}"
            longer = line + f"  {state_text(before)} → {state_text(nxt)}"
            text(s, longer if tw(fm, longer) <= room else line, fm, col, (log.x, y))
            text(s, OUT_TEXT[out], fo, OUT_COLOR[out] if last else shade(OUT_COLOR[out], 0.75), (log.right, y), "topright")

    def draw_controls(self, s):
        L, ss = self.LAYOUT, self.session
        player = ss.player
        bar = pygame.Rect(12, L.bar_y, L.W - 24, 6)
        G.rect(s, PANEL_L, bar, border_radius=3)
        frac = (player.i + player.progress) / max(1, player.last + 1)
        G.rect(s, ACCENT, (bar.x, bar.y, max(6, bar.w * frac), bar.h), border_radius=3)
        for b in self.buttons:
            if b.key == "play":
                b.label = "Dừng" if player.playing else "Phát"
            if b.key == "replay":
                b.label = L.replay_stop if ss.replay else ss.info["replay"]
            b.active = ((b.key == "play" and player.playing) or b.key == f"p{ss.preset}"
                        or (b.key == "replay" and ss.replay is not None))
            b.draw(s, self.mouse)
        text(s, f"x{player.speed:g}", font("segoeui", 17, True), ACCENT, (self.speed_x + 6, L.btn_y + 20), "midleft")
        if L.preset_label:
            first = next(b for b in self.buttons if b.key == "p0")
            text(s, "Bài mẫu:", font("segoeui", 14), MUTED, (first.rect.x - 8, L.btn_y + 20), "midright")

    def draw_verdict(self, s, area, y, ev, p):
        v, info = self.VERDICT_STYLE, self.session.info
        for k, label in enumerate(info["gates"]):
            yy = y + k * v["row_h"]
            col = tuple(int(c) for c in self.lamps[k])
            G.circle(s, shade(col, 0.4), (area.x + 26, yy + v["lamp_o"]), v["lamp_o"])
            G.circle(s, col, (area.x + 26, yy + v["lamp_o"]), v["lamp_i"])
            text(s, label, font("consolas", v["label_fs"]), TEXT, (area.x + v["label_x"], yy + 3))
            g = ev["gate"][k]
            text(s, "?" if g is None else (info["tags"][0] if g else info["tags"][1]), font("segoeui", v["tag_fs"], True),
                 col, (area.right - v["tag_dx"], yy + 1), "topright")
        vb = ev["verdict"]
        if vb:
            col = VERDICT_COLOR[vb]
            label = VERDICT_TEXT[vb]
            ease = 1 - (1 - min(1.0, self.banner_age / 0.3)) ** 3
            r = pygame.Rect(0, 0, int(v["bw"] * (0.6 + 0.4 * ease)), v["bh"])
            r.midtop = (area.centerx, y + v["bdy"])
            G.rect(s, shade(col, 0.28), r, border_radius=v["bh"] // 2)
            G.rect(s, col, r, 2, border_radius=v["bh"] // 2)
            text(s, label, font("segoeui", v["banner_fs"], True), col, r.center, "center", alpha=ease)

    def flash_duplicate(self, s, rect, p):
        flash = pygame.Surface((round(rect.w * SC), round(rect.h * SC)), pygame.SRCALPHA)
        flash.fill((255, 98, 112, int(70 * (0.5 + 0.5 * math.sin(p * 12)))))
        s.blit(flash, (round(rect.x * SC), round(rect.y * SC)))

    def to_canvas(self, pos):
        L = self.LAYOUT
        ww, wh = self.win.get_size()
        sc = min(ww / L.W, wh / L.H)
        ox, oy = (ww - L.W * sc) / 2, (wh - L.H * sc) / 2
        return ((pos[0] - ox) / sc, (pos[1] - oy) / sc)

    def handle_key(self, k):
        keys = {pygame.K_SPACE: "play", pygame.K_RIGHT: "next", pygame.K_LEFT: "back", pygame.K_n: "node", pygame.K_r: "reset",
                pygame.K_UP: "fast", pygame.K_DOWN: "slow", pygame.K_g: "rand", pygame.K_t: "edit", pygame.K_v: "replay",
                pygame.K_TAB: "next_algo", pygame.K_h: "algo:hill", pygame.K_s: "algo:sa", pygame.K_b: "algo:rbfs"}
        if k in keys:
            self.press(keys[k])
        elif k == pygame.K_F11:
            self.fullscreen = not self.fullscreen
            if self.fullscreen:
                self.win = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            else:
                self.win = pygame.display.set_mode(self.win_size, pygame.RESIZABLE)
        elif pygame.K_1 <= k <= pygame.K_9:
            self.press(f"p{k - pygame.K_1}")

    def handle_click(self, m):
        L = self.LAYOUT
        for key, r in self.tab_rects():
            if r.collidepoint(m):
                self.press("algo:" + key)
                return
        for b in self.buttons:
            if b.rect.collidepoint(m):
                self.press(b.key)
                return
        if L.bar_y - 6 <= m[1] <= L.bar_y + 12 and 12 <= m[0] <= L.W - 12:
            self.session.stop_replay()
            self.session.player.seek(int((m[0] - 12) / (L.W - 24) * len(self.session.player.events)))

    def run(self):
        while True:
            dt = min(0.05, self.clock.tick(60) / 1000)
            self.win = pygame.display.get_surface()
            self.mouse = self.to_canvas(pygame.mouse.get_pos())
            for e in pygame.event.get():
                if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE and not self.dialog):
                    pygame.quit()
                    return
                if self.dialog:
                    self.dialog.handle_event(e, self.to_canvas(e.pos) if hasattr(e, "pos") else None)
                    continue
                if e.type == pygame.KEYDOWN:
                    self.handle_key(e.key)
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    self.handle_click(self.to_canvas(e.pos))
            self.apply_scale()
            self.update(dt)
            self.draw()
            self.win.fill((8, 10, 16))
            ww, wh = self.win.get_size()
            cw, ch = self.canvas.get_size()
            self.win.blit(self.canvas, ((ww - cw) // 2, (wh - ch) // 2))
            pygame.display.flip()


ROOM_TYPES = ["living", "kitchen", "bedroom", "bath", "study", "hall"]
ROOM_NAMES = {"living": "Phòng khách", "kitchen": "Bếp", "bedroom": "Phòng ngủ", "bath": "Phòng tắm",
              "study": "Làm việc", "hall": "Hành lang", "storage": "Kho"}
SCENE = pygame.Rect(524, 92, 864, 340)


ISO = {"TW": 100.0, "TH": 50.0, "OX": 0.0, "OY": 0.0, "ZK": 1.0}


def P(r, c, z=0.0):
    return (ISO["OX"] + (c - r) * ISO["TW"] / 2, ISO["OY"] + (c + r) * ISO["TH"] / 2 - z * ISO["ZK"])


def poly(s, pts3, col, edge=None, w=1):
    pts = [P(*p) for p in pts3]
    G.polygon(s, col, pts)
    if edge:
        G.polygon(s, edge, pts, w)


def box(s, r0, c0, r1, c1, z0, z1, col, edge=True):
    ec = shade(col, 0.45) if edge else None
    poly(s, [(r1, c0, z0), (r1, c1, z0), (r1, c1, z1), (r1, c0, z1)], shade(col, 0.78), ec)
    poly(s, [(r0, c1, z0), (r1, c1, z0), (r1, c1, z1), (r0, c1, z1)], shade(col, 0.58), ec)
    poly(s, [(r0, c0, z1), (r0, c1, z1), (r1, c1, z1), (r1, c0, z1)], col, ec)


def flat(s, r0, c0, r1, c1, z, col, edge=None):
    poly(s, [(r0, c0, z), (r0, c1, z), (r1, c1, z), (r1, c0, z)], col, edge)


def cylinder(s, r, c, rad, z0, z1, col, n=28):
    bot = [P(r + rad * math.cos(2 * math.pi * k / n), c + rad * math.sin(2 * math.pi * k / n), z0) for k in range(n)]
    top = [P(r + rad * math.cos(2 * math.pi * k / n), c + rad * math.sin(2 * math.pi * k / n), z1) for k in range(n)]
    for i in range(n):
        j = (i + 1) % n
        a = 2 * math.pi * (i + 0.5) / n
        if math.cos(a) + math.sin(a) > -0.3:
            k = 0.55 + 0.45 * max(0.0, 0.6 * math.cos(a) - 0.4 * math.sin(a) + 0.4)
            G.polygon(s, shade(col, k), [bot[i], bot[j], top[j], top[i]])
    G.polygon(s, col, top)
    G.polygon(s, shade(col, 0.5), top, 1)


def draw_robot(s, rc, cc, th, spin, rad, led):
    zk = ISO["ZK"]
    h = 16
    ct, st = math.cos(th), math.sin(th)

    def loc(u, v, z=0.0):
        return P(rc + u * ct - v * st, cc + u * st + v * ct, z)

    n = 40
    sh = [P(rc + rad * 1.1 * math.cos(2 * math.pi * k / 32) + 0.05, cc + rad * 1.1 * math.sin(2 * math.pi * k / 32) + 0.05)
          for k in range(32)]
    alpha_poly(s, sh, (0, 0, 0, 80))
    bu, bv = rad * 0.62, rad * 0.58
    hx, hy = loc(bu, bv, 2)
    for k in range(3):
        a = math.radians(spin + k * 120)
        e = P(rc + bu * ct - bv * st + 0.2 * math.cos(a), cc + bu * st + bv * ct + 0.2 * math.sin(a), 2)
        G.line(s, (214, 214, 220), (hx, hy), e, 3 * zk + 1)
    cylinder(s, rc, cc, rad, 0, h, (40, 40, 46), n)
    ring = [P(rc + rad * math.cos(2 * math.pi * k / n), cc + rad * math.sin(2 * math.pi * k / n), h) for k in range(n)]
    G.polygon(s, (32, 32, 36), ring)
    G.polygon(s, (86, 86, 96), ring, 3 * zk + 1)
    inner = [P(rc + rad * 0.88 * math.cos(2 * math.pi * k / n), cc + rad * 0.88 * math.sin(2 * math.pi * k / n), h) for k in range(n)]
    G.polygon(s, (22, 22, 26), inner)
    gl = [P(rc + rad * 0.72 * math.cos(a), cc + rad * 0.72 * math.sin(a), h) for a in [3.3 + k * 0.05 for k in range(22)]]
    G.lines(s, (96, 96, 108), False, gl, 3 * zk + 1)
    for v in (-0.12, 0.12):
        x, y = loc(rad * 0.62, v * rad * 1.6, h)
        G.ellipse(s, (70, 70, 78), (x - 6 * zk, y - 3 * zk, 12 * zk, 7 * zk))
    tr = rad * 0.4
    for k in range(n):
        j = (k + 1) % n
        a = 2 * math.pi * (k + 0.5) / n
        if math.cos(a) + math.sin(a) > -0.3:
            b = [P(rc + tr * math.cos(2 * math.pi * q / n), cc + tr * math.sin(2 * math.pi * q / n), z)
                 for q, z in ((k, h), (j, h), (j, h + 10), (k, h + 10))]
            G.polygon(s, (14, 14, 18), b)
    topc = [P(rc + tr * math.cos(2 * math.pi * q / n), cc + tr * math.sin(2 * math.pi * q / n), h + 10) for q in range(n)]
    G.polygon(s, (36, 36, 42), topc)
    G.polygon(s, (92, 92, 102), topc, 2)
    z = rad * 0.13
    zp = [loc(-z, -z, h + 10), loc(-z, z, h + 10), loc(z, -z, h + 10), loc(z, z, h + 10)]
    G.lines(s, (176, 176, 184), False, zp, 2)
    if led:
        x, y = loc(rad * 0.3, 0, h + 10)
        G.circle(s, (90, 230, 150), (x, y), 4 * zk + 1)


class Scene:
    def __init__(self):
        self.cfg(2)

    def cfg(self, n):
        self.n = n
        self.rows = 1 if n <= 3 else 2
        self.cols = n if n <= 3 else (n + 1) // 2
        self.RS = 2.0
        tot = (self.rows + self.cols) * self.RS
        tw_ = max(44.0, min(150.0, 1100 / tot, (SCENE.h - 44) / (0.62 + tot / 4)))
        ISO["TW"], ISO["TH"], ISO["ZK"] = tw_, tw_ / 2, tw_ / 150
        self.wall_h = 100
        total_h = self.wall_h * ISO["ZK"] + tot * ISO["TH"] / 2 + 18
        cx = SCENE.x + 282
        ISO["OX"] = cx - (self.cols - self.rows) * self.RS * tw_ / 4
        ISO["OY"] = SCENE.y + 26 + (SCENE.h - 26 - total_h) / 2 + self.wall_h * ISO["ZK"] + 4
        self.objs = None
        self.bg = None

    def cell_of(self, i):
        if self.rows == 1:
            return (0, i)
        if i < self.cols:
            return (0, i)
        return (1, 2 * self.cols - 1 - i)

    def index_of(self, gr, gc):
        for i in range(self.n):
            if self.cell_of(i) == (gr, gc):
                return i
        return None

    def room_type(self, gr, gc):
        i = self.index_of(gr, gc)
        return "storage" if i is None else ROOM_TYPES[i % len(ROOM_TYPES)]

    def origin(self, gr, gc):
        return gr * self.RS, gc * self.RS

    def center(self, i):
        gr, gc = self.cell_of(i)
        return gr * self.RS + self.RS / 2, gc * self.RS + self.RS / 2

    def pos_at(self, f):
        f = max(0.0, min(self.n - 1.0, f))
        i = min(int(f), self.n - 2) if self.n > 1 else 0
        t = f - i
        a, b = self.center(i), self.center(min(i + 1, self.n - 1))
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t

    def floor(self, s, gr, gc, rnd):
        r0, c0 = self.origin(gr, gc)
        t = self.room_type(gr, gc)
        RS = self.RS
        pts = [(r0, c0, 0), (r0, c0 + RS, 0), (r0 + RS, c0 + RS, 0), (r0 + RS, c0, 0)]
        if t in ("living", "study", "hall"):
            base = {"living": (190, 140, 90), "study": (204, 164, 114), "hall": (150, 108, 72)}[t]
            poly(s, pts, base)
            dark = shade(base, 0.82)
            for k in range(1, 8):
                f = k / 4
                G.line(s, dark, P(r0 + f, c0), P(r0 + f, c0 + RS), 1)
                off = 0.5 + 0.7 * ((k + gr + gc) % 2)
                G.line(s, dark, P(r0 + f, c0 + off), P(r0 + f - 0.25, c0 + off), 1)
        elif t == "kitchen":
            for i in range(4):
                for j in range(4):
                    col = (236, 230, 218) if (i + j) % 2 == 0 else (186, 186, 182)
                    poly(s, [(r0 + i / 2, c0 + j / 2, 0), (r0 + i / 2, c0 + j / 2 + .5, 0),
                             (r0 + i / 2 + .5, c0 + j / 2 + .5, 0), (r0 + i / 2 + .5, c0 + j / 2, 0)], col)
        elif t == "bedroom":
            poly(s, pts, (152, 174, 198))
            for _ in range(60):
                G.circle(s, rnd.choice([(138, 160, 186), (166, 186, 208)]), P(r0 + rnd.random() * RS, c0 + rnd.random() * RS), 2)
        elif t == "bath":
            poly(s, pts, (158, 212, 222))
            for k in range(1, 6):
                G.line(s, (112, 170, 184), P(r0 + k / 3, c0), P(r0 + k / 3, c0 + RS), 1)
                G.line(s, (112, 170, 184), P(r0, c0 + k / 3), P(r0 + RS, c0 + k / 3), 1)
        else:
            poly(s, pts, (150, 150, 152))
            for k in range(1, 4):
                G.line(s, (126, 126, 130), P(r0 + k / 2, c0), P(r0 + k / 2, c0 + RS), 1)
        G.polygon(s, (0, 0, 0), [P(*p) for p in pts], 1)

    def build_bg(self, canvas):
        rnd = random.Random(5)
        s = canvas
        s.fill(BG)
        G.rect(s, PANEL, SCENE, border_radius=14)
        clip = s.get_clip()
        setclip(s, SCENE)
        G.rect(s, (68, 128, 62), SCENE)
        for x in range(SCENE.x, SCENE.right, 56):
            if ((x - SCENE.x) // 56) % 2 == 0:
                G.rect(s, (74, 138, 66), (x, SCENE.y, 56, SCENE.h))
        for _ in range(900):
            x, y = rnd.uniform(SCENE.x, SCENE.right), rnd.uniform(SCENE.y, SCENE.bottom)
            g = rnd.choice([(52, 104, 50), (88, 156, 76), (60, 118, 56)])
            G.line(s, g, (x, y), (x + rnd.randint(-2, 2), y - rnd.randint(3, 7)), 1)
        R, C, RS = self.rows, self.cols, self.RS
        ground = [P(-0.6, -0.6), P(-0.6, C * RS + 0.6), P(R * RS + 0.6, C * RS + 0.6), P(R * RS + 0.6, -0.6)]
        G.polygon(s, (126, 100, 70), ground)
        G.polygon(s, (92, 70, 48), ground, 2)
        SL = 14
        poly(s, [(R * RS, 0, 0), (R * RS, C * RS, 0), (R * RS, C * RS, -SL), (R * RS, 0, -SL)], (176, 170, 158), (90, 84, 74))
        poly(s, [(0, C * RS, 0), (R * RS, C * RS, 0), (R * RS, C * RS, -SL), (0, C * RS, -SL)], (136, 130, 120), (90, 84, 74))
        for gr in range(R):
            for gc in range(C):
                self.floor(s, gr, gc, rnd)
        for tx, ty, sc in [(SCENE.x + 44, SCENE.y + 215, 0.8), (SCENE.x + 540, SCENE.y + 250, 0.7), (SCENE.x + 70, SCENE.y + 120, 0.6)]:
            G.ellipse(s, (30, 80, 30), (tx - 24 * sc, ty - 6 * sc, 48 * sc, 14 * sc))
            G.rect(s, (96, 66, 42), (tx - 5 * sc, ty - 44 * sc, 10 * sc, 48 * sc))
            for dx, dy, rad in [(0, -80, 28), (-18, -62, 22), (18, -62, 22), (0, -58, 24), (-9, -92, 18)]:
                G.circle(s, rnd.choice([(40, 108, 52), (48, 120, 58)]), (tx + dx * sc, ty + dy * sc), rad * sc)
        s.set_clip(clip)
        self.bg = s

    def build_objs(self):
        zk = ISO["ZK"]
        objs = []
        R, C, RS = self.rows, self.cols, self.RS
        wall_c = (238, 230, 214)
        wh = self.wall_h

        def back(s):
            box(s, -0.14, -0.14, R * RS, 0, 0, wh, wall_c)
            box(s, -0.14, -0.14, 0, C * RS, 0, wh, wall_c)
            for gc in range(C):
                a, b = gc * RS + 0.5, gc * RS + RS - 0.5
                poly(s, [(0, a, 44), (0, b, 44), (0, b, 84), (0, a, 84)], (170, 215, 240), (255, 255, 255), 2)
            for gr in range(R):
                a, b = gr * RS + 0.5, gr * RS + RS - 0.5
                poly(s, [(a, 0, 44), (b, 0, 44), (b, 0, 84), (a, 0, 84)], (170, 215, 240), (255, 255, 255), 2)
        objs.append((-9, back))

        T, door = 0.04, 0.9
        g = (RS - door) / 2
        ph = 52
        for gr in range(R):
            for gc in range(C):
                a = self.index_of(gr, gc)
                if gc + 1 < C:
                    b = self.index_of(gr, gc + 1)
                    has = a is not None and b is not None and abs(a - b) == 1
                    r0, c0 = self.origin(gr, gc)
                    x = c0 + RS
                    segs = [(r0, r0 + g), (r0 + RS - g, r0 + RS)] if has else [(r0, r0 + RS)]
                    for u, v in segs:
                        objs.append(((u + v) / 2 + x, lambda s, u=u, v=v, x=x: box(s, u, x - T, v, x + T, 0, ph, wall_c)))
                if gr + 1 < R:
                    b = self.index_of(gr + 1, gc)
                    has = a is not None and b is not None and abs(a - b) == 1
                    r0, c0 = self.origin(gr, gc)
                    y = r0 + RS
                    segs = [(c0, c0 + g), (c0 + RS - g, c0 + RS)] if has else [(c0, c0 + RS)]
                    for u, v in segs:
                        objs.append(((u + v) / 2 + y, lambda s, u=u, v=v, y=y: box(s, y - T, u, y + T, v, 0, ph, wall_c)))

        for gr in range(R):
            for gc in range(C):
                t = self.room_type(gr, gc)
                r0, c0 = self.origin(gr, gc)

                def sr(u0, u1, gr=gr, r0=r0):
                    if gr == 0:
                        return r0 + 0.05 + u0, r0 + 0.05 + u1
                    return r0 + RS - 0.05 - u1, r0 + RS - 0.05 - u0

                def dep(u0, u1, v0, v1, sr=sr, c0=c0):
                    ra, rb = sr(u0, u1)
                    return (ra + rb) / 2 + c0 + (v0 + v1) / 2

                if t == "living":
                    def f(s, r0=r0, c0=c0, sr=sr):
                        flat(s, r0 + 0.7, c0 + 0.5, r0 + 1.3, c0 + 1.5, 0.5, (160, 62, 62), (240, 214, 170))
                        ra, rb = sr(0, 0.18)
                        box(s, ra, c0 + 0.2, rb, c0 + 1.5, 0, 44, (138, 78, 62))
                        ra, rb = sr(0.18, 0.46)
                        box(s, ra, c0 + 0.2, rb, c0 + 1.5, 0, 24, (150, 88, 70))
                    objs.append((dep(0, 0.46, 0.2, 1.5), f))
                elif t == "kitchen":
                    def f(s, r0=r0, c0=c0, sr=sr):
                        ra, rb = sr(0, 0.38)
                        box(s, ra, c0 + 0.15, rb, c0 + 1.85, 0, 36, (196, 196, 202))
                        ra2, rb2 = sr(0.06, 0.32)
                        flat(s, ra2, c0 + 0.25, rb2, c0 + 0.8, 36, (140, 170, 190), (96, 120, 136))
                        for u, v in [(0.1, 1.2), (0.1, 1.5), (0.26, 1.2), (0.26, 1.5)]:
                            rr = sr(u, u)[0]
                            x, y = P(rr, c0 + v, 36)
                            G.ellipse(s, (40, 40, 44), (x - 8 * zk - 1, y - 4 * zk - 1, 16 * zk + 2, 8 * zk + 2))
                    objs.append((dep(0, 0.38, 0.15, 1.85), f))
                elif t == "bedroom":
                    def f(s, r0=r0, c0=c0, sr=sr):
                        ra, rb = sr(0, 0.5)
                        box(s, ra, c0 + 0.15, rb, c0 + 1.55, 0, 14, (150, 110, 80))
                        ra, rb = sr(0.03, 0.47)
                        box(s, ra, c0 + 0.19, rb, c0 + 1.51, 14, 26, (238, 238, 244))
                        box(s, ra, c0 + 0.23, rb, c0 + 0.5, 26, 33, (252, 252, 254))
                        flat(s, ra, c0 + 0.7, rb, c0 + 1.5, 26.5, (84, 118, 170), (58, 86, 130))
                    objs.append((dep(0, 0.5, 0.15, 1.55), f))
                elif t == "bath":
                    def f(s, r0=r0, c0=c0, sr=sr):
                        ra, rb = sr(0, 0.46)
                        box(s, ra, c0 + 0.15, rb, c0 + 1.45, 0, 24, (248, 248, 250))
                        ra2, rb2 = sr(0.07, 0.39)
                        flat(s, ra2, c0 + 0.25, rb2, c0 + 1.35, 24, (120, 190, 226), (170, 176, 184))
                        ra, rb = sr(0, 0.3)
                        box(s, ra, c0 + 1.55, rb, c0 + 1.85, 0, 30, (246, 246, 248))
                    objs.append((dep(0, 0.46, 0.15, 1.85), f))
                elif t == "study":
                    def f(s, r0=r0, c0=c0, sr=sr):
                        ra, rb = sr(0, 0.42)
                        box(s, ra, c0 + 0.3, rb, c0 + 1.7, 0, 32, (126, 86, 54))
                        ra2, rb2 = sr(0.08, 0.3)
                        box(s, ra2, c0 + 0.85, rb2, c0 + 1.25, 32, 35, (150, 152, 160))
                        box(s, sr(0.04, 0.08)[0], c0 + 0.85, sr(0.04, 0.08)[1], c0 + 1.25, 35, 56, (60, 64, 74))
                    objs.append((dep(0, 0.42, 0.3, 1.7), f))
                elif t == "hall":
                    def f(s, r0=r0, c0=c0, sr=sr):
                        flat(s, r0 + 0.8, c0 + 0.3, r0 + 1.2, c0 + 1.7, 0.5, (86, 120, 100), (214, 196, 150))
                        pr = sr(0.25, 0.25)[0]
                        cylinder(s, pr, c0 + 0.3, 0.13, 0, 18, (160, 100, 60))
                        for dr, dc, h in [(0, 0, 40), (-.07, .05, 30), (.07, -.05, 32)]:
                            x, y = P(pr + dr, c0 + 0.3 + dc, h)
                            G.circle(s, (46, 128, 60), (x, y), 12 * zk + 2)
                    objs.append((dep(0.1, 0.4, 0.3, 0.3), f))
                else:
                    def f(s, r0=r0, c0=c0, sr=sr):
                        ra, rb = sr(0, 0.45)
                        box(s, ra, c0 + 0.2, rb, c0 + 0.8, 0, 30, (170, 130, 80))
                        box(s, ra, c0 + 1.0, rb, c0 + 1.5, 0, 22, (150, 110, 70))
                    objs.append((dep(0, 0.45, 0.2, 1.5), f))
        objs.sort(key=lambda t: t[0])


        self.objs = objs


DIRTY = (150, 108, 66)
CLEAN = (80, 184, 116)

_MINI = register_cache({})


def mini_state(state, w, h):
    pw, ph = max(8, round(w * SC)), max(8, round(h * SC))
    key = (state, pw, ph)
    if key in _MINI:
        return _MINI[key]
    s = pygame.Surface((pw, ph), pygame.SRCALPHA)
    pygame.draw.rect(s, (26, 33, 52), (0, 0, pw, ph), border_radius=max(4, ph // 6))
    n = len(state) - 1
    pad, gap = max(3, pw // 20), max(1, pw // 60)
    sw = (pw - 2 * pad - (n - 1) * gap) / n
    sh, top = ph * 0.46, ph * 0.12
    rr = max(2, ph // 12)
    for i in range(n):
        x = pad + i * (sw + gap)
        dirty = state[1 + i] == "D"
        rect = pygame.Rect(round(x), round(top), round(sw), round(sh))
        pygame.draw.rect(s, DIRTY if dirty else CLEAN, rect, border_radius=rr)
        if dirty:
            for dx, dy in ((0.3, 0.35), (0.65, 0.5), (0.42, 0.75)):
                pygame.draw.circle(s, (60, 44, 30), (x + sw * dx, top + sh * dy), max(1, sh * 0.09))
        else:
            pygame.draw.lines(s, (230, 255, 236), False, [(x + sw * 0.28, top + sh * 0.5), (x + sw * 0.45, top + sh * 0.72),
                                                          (x + sw * 0.74, top + sh * 0.28)], max(1, ph // 20))
    cx, cy = pad + room_index(state) * (sw + gap) + sw / 2, top + sh / 2
    rad = min(sw, sh) * 0.38
    pygame.draw.circle(s, (18, 18, 22), (cx, cy), rad)
    pygame.draw.circle(s, (96, 96, 108), (cx, cy), rad, max(1, ph // 24))
    pygame.draw.circle(s, ORANGE, (cx, cy), max(1, rad * 0.32))
    f = pfont("consolas", max(8, int(ph * 0.25)), True)
    t = f.render(state[0] + " " + "".join(state[1:]), True, (190, 200, 222))
    s.blit(t, t.get_rect(midbottom=(pw // 2, ph - max(1, ph // 14))))
    _MINI[key] = s
    return s


def blit_state(dst, state, cx, cy, w, h, scale=1.0, alpha=1.0):
    img = mini_state(state, w, h)
    owned = False
    if abs(scale - 1) > 0.02:
        img = pygame.transform.smoothscale(img, (max(2, int(img.get_width() * scale)), max(2, int(img.get_height() * scale))))
        owned = True
    if alpha < 0.98:
        if not owned:
            img = img.copy()
        img.set_alpha(int(255 * max(0, alpha)))
    dst.blit(img, img.get_rect(center=(round(cx * SC), round(cy * SC))))
    k = scale if owned else 1.0
    return pygame.Rect(round(cx - w * k / 2), round(cy - h * k / 2), round(w * k), round(h * k))


class BigCard:
    def __init__(self, rect):
        self.rect = pygame.Rect(rect)
        self.n = 0
        self.rx = None
        self.dirt = []
        self.alpha = 1.0

    def reset(self):
        self.n, self.rx = 0, None

    def layout(self, n):
        r = self.rect
        sq = min(40, (r.w - 20 - (n - 1) * 6) / n)
        total = n * sq + (n - 1) * 6
        return sq, r.x + (r.w - total) / 2

    def update(self, state, dt, on):
        if state is None:
            return
        n = len(state) - 1
        if n != self.n:
            self.n, self.rx, self.dirt = n, None, [1.0 if v == "D" else 0.0 for v in state[1:]]
        sq, x0 = self.layout(n)
        tx = x0 + room_index(state) * (sq + 6) + sq / 2
        self.rx = tx if self.rx is None else sm(self.rx, tx, 12, dt)
        for i in range(n):
            self.dirt[i] = sm(self.dirt[i], 1.0 if state[1 + i] == "D" else 0.0, 12, dt)
        self.alpha = sm(self.alpha, 1.0 if on else 0.22, 9, dt)

    def draw(self, s, label, border, state):
        r, a = self.rect, self.alpha

        def fd(c):
            return mix(PANEL, c, a)

        G.rect(s, fd((24, 30, 48)), r, border_radius=12)
        G.rect(s, fd(border), r, 2, border_radius=12)
        text(s, label, font("segoeui", 12, True), fd(border), (r.x + 10, r.y + 4))
        if state is None or not self.dirt:
            return
        n = len(state) - 1
        sq, x0 = self.layout(n)
        top = r.y + 20
        for i in range(n):
            x = x0 + i * (sq + 6)
            G.rect(s, fd(mix(CLEAN, DIRTY, self.dirt[i])), (x, top, sq, 30), border_radius=7)
            if self.dirt[i] > 0.5:
                for dx, dy in ((0.28, 0.35), (0.6, 0.55), (0.42, 0.72)):
                    G.circle(s, fd((60, 44, 30)), (x + sq * dx, top + 30 * dy), 2.6)
            else:
                G.lines(s, fd((230, 255, 236)), False, [(x + sq * 0.3, top + 15), (x + sq * 0.45, top + 22), (x + sq * 0.72, top + 8)], 2.5)
            text(s, letter(i), font("segoeui", 12, True), fd(MUTED), (x + sq / 2, top + 33), "midtop")
        cx = self.rx
        G.circle(s, fd((18, 18, 22)), (cx, top + 15), 11)
        G.circle(s, fd((96, 96, 108)), (cx, top + 15), 11, 2)
        G.circle(s, fd(ORANGE), (cx, top + 15), 3.5)


ACTION_LABEL = {"Suck": "↓ Suck (hút bụi)", "Left": "← Left", "Right": "Right →"}


class VacuumScreen(SearchScreen):
    CAPTION = "Robot hút bụi nhiều phòng - Hill Climbing / Simulated Annealing / RBFS"
    TABLE_TITLES = {"hill": "các trạng thái theo bước leo  (mỗi thẻ = [vị trí robot, các phòng], góc thẻ = VALUE)",
                    "sa": "VALUE của current theo t  ·  nền cam = nhiệt độ T",
                    "rbfs": "bảng NODE theo độ sâu  (mỗi thẻ = [vị trí robot, các phòng], góc thẻ = f hiện tại)"}
    VERDICT_STYLE = VERDICT_COMPACT
    LAYOUT = Layout(W=1400, H=940, code=pygame.Rect(12, 92, 500, 580), tab=pygame.Rect(524, 444, 864, 228),
                    side=pygame.Rect(1100, 100, 280, 324), q_y=684, e_y=792, bar_y=872, btn_y=886,
                    preset_x=630, preset_w=86, preset_step=94, tools=(92, 112, 150), replay_stop="Dừng robot",
                    line_h=21, code_size=13, preset_label=False)

    def __init__(self):
        side = self.LAYOUT.side
        self.scene = Scene()
        self.node_card = BigCard((side.x + 12, side.y + 28, side.w - 24, 64))
        self.child_card = BigCard((side.x + 12, side.y + 130, side.w - 24, 64))
        self.child_cache = None
        self.s_pos, self.s_dirt, self.s_theta, self.spin = 0.0, [], 0.0, 0.0
        self.sucking, self.particles = False, []
        super().__init__(VacuumSession())

    @property
    def n(self):
        return self.session.rooms

    @property
    def SUBTITLE(self):
        return f"Robot hút bụi · {self.n} phòng"

    def build_metrics(self):
        L, w = self.LAYOUT, max(76, 16 * self.n + 16)
        room = L.W - 24 - L.q_x - 40
        if self.kind != "sa":
            room -= 300
        return Metrics(cell=(w, 50, 8, 6), q=(w, 50, w + 10, max(4, int(room // (w + 10)))), e=(w - 6, 46, w, max(4, int(room // w))))

    def draw_card(self, s, state, cx, cy, w, h, scale, alpha):
        return blit_state(s, state, cx, cy, w, h, scale, alpha)

    def anchors(self):
        return {"child": self.child_card.rect.center, "node": self.node_card.rect.center}

    def draw_goal(self, s, x):
        text(s, "Đích", font("segoeui", 14, True), GREEN, (x - 8, 30), "midright")
        text(s, f"robot ở {self.session.goal[0]}, sạch hết", font("segoeui", 13), TEXT, (x - 8, 50), "midright")

    def on_loaded(self):
        if self.scene.n != self.n:
            self.scene.cfg(self.n)
        self.node_card.reset()
        self.child_card.reset()
        self.child_cache = None
        init = self.session.init
        self.s_pos = float(room_index(init))
        self.s_dirt = [1.0 if v == "D" else 0.0 for v in init[1:]]
        self.s_theta, self.spin, self.particles = 0.0, 0.0, []

    def on_rescale(self):
        self.scene.bg = None

    def update_stage(self, dt, ev):
        replay = self.session.replay
        self.update_scene(replay.state if replay else ev["node_state"], dt)
        self.node_card.update(ev["node_state"], dt, True)
        ch = ev["child"]
        if ch:
            self.child_cache = ch[0]
        self.child_card.update(self.child_state(ev), dt, bool(ch))

    def child_state(self, ev):
        return ev["child"][0] if ev["child"] else (self.child_cache or ev["node_state"])

    def update_scene(self, state, dt):
        sc = self.scene
        target = float(room_index(state))
        old = self.s_pos
        self.s_pos = sm(self.s_pos, target, 5, dt)
        a, b = sc.pos_at(old), sc.pos_at(self.s_pos)
        dr, dc = b[0] - a[0], b[1] - a[1]
        if math.hypot(dr, dc) > 0.004:
            diff = (math.atan2(dc, dr) - self.s_theta + math.pi) % (2 * math.pi) - math.pi
            self.s_theta += diff * min(1.0, dt * 10)
        sucking = False
        for i in range(self.n):
            tv = 1.0 if state[1 + i] == "D" else 0.0
            if tv == 0.0 and self.s_dirt[i] > 0.04 and abs(self.s_pos - i) < 0.6:
                sucking = True
            self.s_dirt[i] = sm(self.s_dirt[i], tv, 4, dt)
        moving = abs(target - self.s_pos) > 0.05
        self.spin += dt * (720 if (sucking or moving) else 120)
        self.sucking = sucking
        if sucking and random.random() < 0.7:
            rc, cc = sc.pos_at(self.s_pos)
            self.particles.append([rc + random.uniform(-0.5, 0.5), cc + random.uniform(-0.5, 0.5), random.uniform(6, 20), 0.0])
        for p in self.particles[:]:
            p[3] += dt * 2.4
            if p[3] > 0.45:
                self.particles.remove(p)

    def draw_stage(self, s, ev, p):
        sc, n = self.scene, self.n
        if sc.bg is None:
            sc.build_bg(pygame.Surface(s.get_size()))
        if sc.objs is None:
            sc.build_objs()
        rp = px_rect(SCENE)
        s.blit(sc.bg, rp.topleft, rp)
        clip = s.get_clip()
        setclip(s, SCENE)
        for i in range(n):
            gr, gc = sc.cell_of(i)
            r0, c0 = sc.origin(gr, gc)
            cl = 1 - self.s_dirt[i]
            if cl > 0.02:
                alpha_poly(s, [P(r0, c0), P(r0, c0 + sc.RS), P(r0 + sc.RS, c0 + sc.RS), P(r0 + sc.RS, c0)], (255, 255, 255, int(46 * cl)))
        pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 260)
        for i in range(n):
            d = self.s_dirt[i]
            if d < 0.03:
                continue
            rc, cc = sc.center(i)
            rnd = random.Random(i * 31 + 7)
            for _ in range(9):
                dr, dc = rnd.uniform(-0.62, 0.62), rnd.uniform(-0.62, 0.62)
                x, y = P(rc + dr * d, cc + dc * d)
                rw, rh = (6 + rnd.random() * 5) * ISO["ZK"] * 1.5 * d + 1, (4 + rnd.random() * 3) * ISO["ZK"] * 1.5 * d + 1
                G.ellipse(s, (30, 26, 24), (x - rw - 1, y - rh - 1, rw * 2 + 2, rh * 2 + 2))
                G.ellipse(s, (96, 86, 78), (x - rw, y - rh, rw * 2, rh * 2))
                G.ellipse(s, (170, 160, 148), (x - rw * .6, y - rh * .8, rw * 1.1, rh * .8))
            ring = [P(rc + 0.78 * (1 + 0.05 * pulse) * d * math.cos(a), cc + 0.78 * (1 + 0.05 * pulse) * d * math.sin(a))
                    for a in [2 * math.pi * k / 30 for k in range(30)]]
            G.polygon(s, (255, 226, 110), ring, 3)
        rc, cc = sc.pos_at(self.s_pos)
        rd = rc + cc
        drawn = False
        for depth, fn in sc.objs:
            if not drawn and depth >= rd:
                draw_robot(s, rc, cc, self.s_theta, self.spin, 0.44, self.sucking)
                drawn = True
            fn(s)
        if not drawn:
            draw_robot(s, rc, cc, self.s_theta, self.spin, 0.44, self.sucking)
        for i in range(n):
            gr, gc = sc.cell_of(i)
            r0, c0 = sc.origin(gr, gc)
            x, y = P(r0 + sc.RS - 0.28, c0 + 0.36)
            on = abs(self.s_pos - i) < 0.5
            r = pygame.Rect(x - 13, y - 10, 26, 20)
            G.rect(s, ACCENT if on else (30, 38, 58), r, border_radius=6)
            text(s, letter(i), font("segoeui", 14, True), INK_ON_ACCENT if on else TEXT, r.center, "center")
        for pr, pc, z, age in self.particles:
            x0, y0 = P(pr, pc, z)
            x1, y1 = P(rc, cc, 18)
            t = age / 0.45
            G.circle(s, (170, 162, 152), (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t), 3)
        replay = self.session.replay
        if ev["child"] and ev["act"] and not replay:
            self.draw_intent(s, ev)
        s.set_clip(clip)
        G.rect(s, PANEL_L, SCENE, 1, border_radius=14)
        text(s, "ngôi nhà (mỗi phòng là một ô của bài toán)", font("segoeui", 14, True), GOLD, (SCENE.x + 14, SCENE.y + 8))
        if replay:
            chip = pygame.Rect(SCENE.x + 12, SCENE.bottom - 40, 330, 28)
            G.rect(s, (10, 30, 20), chip, border_radius=14)
            G.rect(s, GREEN, chip, 2, border_radius=14)
            text(s, f"{self.session.info['replay']}: bước {replay.k}/{replay.n} · {replay.action or 'bắt đầu'}", font("segoeui", 14, True),
                 GREEN, chip.center, "center")

    def draw_intent(self, s, ev):
        sc = self.scene
        a_idx, b_idx = room_index(ev["node_state"]), room_index(ev["child"][0])
        if a_idx != b_idx:
            a, b = sc.center(a_idx), sc.center(b_idx)
            for k in range(9):
                t0 = k / 9
                t1 = t0 + 0.05
                G.line(s, ACCENT, P(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0, 2),
                       P(a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1, 2), 4)
            hx, hy = P(b[0], b[1], 2)
            G.circle(s, ACCENT, (hx, hy), 7)
        else:
            rc2, cc2 = sc.center(a_idx)
            ring = [P(rc2 + 0.9 * math.cos(a), cc2 + 0.9 * math.sin(a), 2) for a in [2 * math.pi * k / 30 for k in range(30)]]
            G.polygon(s, ACCENT, ring, 3)
        tx, ty = P(*sc.center(b_idx), 70)
        chip = pygame.Rect(tx - 44, ty - 14, 88, 26)
        G.rect(s, shade(ACCENT, 0.3), chip, border_radius=13)
        G.rect(s, ACCENT, chip, 2, border_radius=13)
        text(s, ev["act"], font("segoeui", 14, True), ACCENT, chip.center, "center")

    def draw_side(self, s, ev, p):
        r, nc, cc = self.LAYOUT.side, self.node_card, self.child_card
        panel(s, r, "đang xét", ORANGE)
        text(s, self.node_label(ev), font("segoeui", 12), GOLD, (r.right - 14, r.y + 12), "topright")
        nc.draw(s, self.node_title(), ORANGE, ev["node_state"])
        if ev["act"]:
            chip = pygame.Rect(0, 0, 160, 22)
            chip.midtop = (r.centerx, nc.rect.bottom + 6)
            G.rect(s, shade(ACCENT, 0.3), chip, border_radius=11)
            G.rect(s, ACCENT, chip, 2, border_radius=11)
            text(s, ACTION_LABEL[ev["act"]], font("segoeui", 14, True), ACCENT, chip.center, "center")
        border = VERDICT_COLOR[ev["verdict"]]
        cc.draw(s, self.child_title(ev), border, self.child_state(ev))
        label = self.child_label(ev)
        if label:
            text(s, label, font("segoeui", 12, True), GOLD, (cc.rect.right - 10, cc.rect.y + 4), "topright")
        if self.child_rejected(ev):
            self.flash_duplicate(s, cc.rect, p)
        self.draw_verdict(s, r, cc.rect.bottom + 8, ev, p)

    def open_editor(self):
        self.dialog = VacuumDialog(self)


class VacuumDialog:
    MOD = pygame.Rect(320, 190, 760, 560)

    def __init__(self, screen):
        self.screen = screen
        self.editor = VacuumEditor(screen.session)
        M = self.MOD
        self.buttons = [
            Button((M.x + 40, M.y + 72, 40, 36), "−", "minus"),
            Button((M.x + 200, M.y + 72, 40, 36), "+", "plus"),
            Button((M.right - 40 - 230, M.bottom - 62, 110, 42), "Hủy", "cancel"),
            Button((M.right - 40 - 112, M.bottom - 62, 112, 42), "Áp dụng", "apply"),
        ]

    def column(self, i):
        w = (self.MOD.w - 80) / self.editor.n
        return self.MOD.x + 40 + i * w, w

    def rects(self, i):
        x, w = self.column(i)
        M = self.MOD
        return (pygame.Rect(x + 6, M.y + 150, w - 12, 34), pygame.Rect(x + 6, M.y + 224, w - 12, 84),
                pygame.Rect(x + 6, M.y + 350, w - 12, 34))

    def press(self, key):
        ed = self.editor
        if key == "cancel":
            self.screen.dialog = None
        elif key == "minus":
            ed.change_rooms(-1)
        elif key == "plus":
            ed.change_rooms(+1)
        elif key == "apply":
            result = ed.apply()
            if result:
                self.screen.dialog = None
                self.screen.apply_custom(*result)

    def handle_event(self, e, m):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.press("cancel")
            elif e.key == pygame.K_RETURN:
                self.press("apply")
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for b in self.buttons:
                if b.rect.collidepoint(m):
                    self.press(b.key)
                    return
            for i in range(self.editor.n):
                start, dirt, goal = self.rects(i)
                if start.collidepoint(m):
                    self.editor.set_start(i)
                if dirt.collidepoint(m):
                    self.editor.toggle_dirt(i)
                if goal.collidepoint(m):
                    self.editor.set_goal(i)

    def draw(self, s, mouse):
        ed, M = self.editor, self.MOD
        veil = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        veil.fill((4, 6, 12, 195))
        s.blit(veil, (0, 0))
        G.rect(s, (22, 29, 46), M, border_radius=18)
        G.rect(s, ACCENT, M, 2, border_radius=18)
        text(s, f"Tự đặt phòng, bụi, robot và đích ({self.screen.session.info['name']})", font("segoeui", 22, True), TEXT,
             (M.x + 40, M.y + 16))
        text(s, "Số phòng", font("segoeui", 14, True), MUTED, (M.x + 40, M.y + 52))
        text(s, str(ed.n), font("segoeui", 26, True), ACCENT, (M.x + 160, M.y + 90), "center")
        text(s, "Bấm vào ô để chọn. Hàng giữa: bấm để bật / tắt bụi.", font("segoeui", 14), MUTED, (M.x + 280, M.y + 82))
        for label, y in (("Robot bắt đầu ở phòng", M.y + 128), ("Phòng nào đang bẩn (D)?", M.y + 196),
                         ("Đích: robot phải dừng ở phòng", M.y + 330)):
            text(s, label, font("segoeui", 15, True), TEXT, (M.x + 40, y))
        for i in range(ed.n):
            start, dirt, goal = self.rects(i)
            on = ed.pos == i
            G.rect(s, ORANGE if on else PANEL_L, start, border_radius=8)
            text(s, f"Phòng {letter(i)}", font("segoeui", 14, True), (20, 20, 26) if on else TEXT, start.center, "center")
            G.rect(s, DIRTY if ed.dirt[i] else CLEAN, dirt, border_radius=10)
            if ed.dirt[i]:
                for dx, dy in ((0.25, 0.3), (0.6, 0.5), (0.4, 0.75), (0.75, 0.25)):
                    G.circle(s, (60, 44, 30), (dirt.x + dirt.w * dx, dirt.y + dirt.h * dy), 5)
            text(s, f"{letter(i)}: " + ("D (bẩn)" if ed.dirt[i] else "C (sạch)"), font("segoeui", 14, True), (255, 255, 255),
                 (dirt.centerx, dirt.bottom - 6), "midbottom")
            if on:
                G.circle(s, (18, 18, 22), (dirt.centerx, dirt.y + 28), 15)
                G.circle(s, ORANGE, (dirt.centerx, dirt.y + 28), 5)
            at_goal = ed.goal_pos == i
            G.rect(s, GREEN if at_goal else PANEL_L, goal, border_radius=8)
            text(s, f"Phòng {letter(i)}", font("segoeui", 14, True), (10, 30, 20) if at_goal else TEXT, goal.center, "center")
        text(s, ed.state_space_text(), font("segoeui", 14), MUTED, (M.x + 40, M.y + 402))
        col = LEVEL_COLOR[ed.check.level]
        box = pygame.Rect(M.x + 40, M.y + 430, M.w - 80, 44)
        G.rect(s, shade(col, 0.22), box, border_radius=10)
        G.rect(s, col, box, 2, border_radius=10)
        for k, line in enumerate(wrap(ed.check.msg, font("segoeui", 14), box.w - 24)[:2]):
            text(s, line, font("segoeui", 14), col, (box.x + 12, box.y + 5 + k * 17))
        for b in self.buttons:
            b.active = b.key == "apply" and ed.ok
            b.draw(s, mouse)


def main():
    enable_dpi_awareness()
    VacuumScreen().run()


if __name__ == "__main__":
    main()
