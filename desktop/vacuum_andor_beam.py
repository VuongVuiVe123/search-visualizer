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


class Problem:
    def __init__(self, initial_state, goal_condition, actions, result, results, value, random_state):
        self.initial_state = initial_state
        self.goal_condition = goal_condition
        self.actions = actions
        self.result = result
        self.results = results
        self.value = value
        self.random_state = random_state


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


def value_of(problem, state):
    return problem.value(state, problem.goal_condition)


def expand(problem, state):
    successors = []
    for action in problem.actions(state):
        new_state = problem.result(state, action)
        if new_state != state:
            successors.append(new_state)
    return successors


def is_goal(problem, state):
    return state == problem.goal_condition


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


INITIAL_STATE = ("A", "D", "D")
GOAL_STATE = ("B", "C", "C")

PRESETS = {
    "andor": [
        ("trơn trượt", INITIAL_STATE, GOAL_STATE, "slip"),
        ("Suck lỗi", INITIAL_STATE, GOAL_STATE, "erratic"),
        ("3 phòng", ("A", "D", "D", "D"), ("C", "C", "C", "C"), "erratic"),
    ],
    "beam": [
        ("2 phòng", INITIAL_STATE, GOAL_STATE, 2),
        ("3 phòng", ("A", "D", "D", "D"), ("C", "C", "C", "C"), 7),
        ("4 phòng", ("B", "D", "D", "D", "D"), ("D", "C", "C", "C", "C"), 7),
    ],
}
DEFAULT_ALGO = "andor"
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


def results_vacuum(state, action):
    new_state = result_vacuum(state, action)
    if new_state == state:
        return [state]
    return [state, new_state]


def results_vacuum_2(state, action):
    new_state = result_vacuum(state, action)
    if action == "Suck":
        both = list(new_state)
        k = chi_so_phong(state[0])
        if k > 1:
            both[k - 1] = "C"
        if k < len(state) - 1:
            both[k + 1] = "C"
        both = tuple(both)
        if new_state == state:
            return [state]
        if both == new_state:
            return [new_state]
        return [new_state, both]
    return [new_state]


RESULTS = {"slip": results_vacuum, "erratic": results_vacuum_2}
MODEL_TEXT = {"slip": "hành động có thể không có tác dụng", "erratic": "Suck có khi hút sạch luôn phòng bên cạnh"}


def model_text(model):
    return MODEL_TEXT.get(model, MODEL_TEXT["erratic"])


def value_vacuum(state, goal):
    count = 0
    for k in range(len(state)):
        if state[k] != goal[k]:
            count = count + 1
    return -count


VALUE_HINT = "VALUE = - số vị trí khác đích, tính cả chỗ robot đứng"


def to_text_vacuum(state):
    return "(" + ",".join(state) + ")"


state_text = to_text_vacuum


def random_state_vacuum(n=2):
    return (random.choice([ten_phong(k) for k in range(1, n + 1)]),) + tuple(random.choice(["D", "C"]) for _ in range(n))


def make_problem(initial_state=INITIAL_STATE, goal_state=GOAL_STATE, model=None):
    n = len(goal_state) - 1
    return Problem(tuple(initial_state), tuple(goal_state), actions_vacuum, result_vacuum,
                   RESULTS.get(model, results_vacuum_2), value_vacuum, lambda: random_state_vacuum(n))


def solvable(initial_state, goal_state):
    return len(initial_state) == len(goal_state)


def random_goal(algo):
    n = random.randint(2, 3) if algo == "andor" else random.randint(2, 4)
    return (ten_phong(random.randint(1, n)),) + ("C",) * n


def scramble(goal_state):
    n = len(goal_state) - 1
    dirt = [random.random() < 0.6 for _ in range(n)]
    if not any(dirt):
        dirt[random.randrange(n)] = True
    return (ten_phong(random.randint(1, n)),) + tuple("D" if d else "C" for d in dirt)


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


def random_model(algo):
    return "erratic" if algo == "andor" else None


ALGO_ORDER = ["andor", "beam"]

ALGO_INFO = {
    "andor": dict(key="andor", name="AND-OR", full="AND-OR Search", l1="Kế hoạch", fn=AND_OR_SEARCH, kind="andor",
                  color=(90, 230, 190), replay="Xem kế hoạch", limit=150,
                  gates=("GOAL_TEST(problem, state) ?", "state in path ?"),
                  gate_col=(((255, 214, 90), (126, 140, 166)), ((255, 98, 112), (104, 224, 150))),
                  tags=("ĐÚNG", "SAI")),
    "beam": dict(key="beam", name="Beam", full="Local Beam Search", l1="Chùm k", fn=LOCAL_BEAM_SEARCH, kind="beam",
                 color=(230, 232, 245), replay="Chạy đường đi",
                 gates=("is_goal(problem, state) ?", "VALUE state > VALUE top ?"),
                 gate_col=(((255, 214, 90), (126, 140, 166)), ((104, 224, 150), (126, 140, 166))),
                 tags=("ĐÚNG", "SAI")),
}

BEAM_K = 3
MAX_LOOPS = 50

AO_ROLES = [
    ("ao_call", r"^return OR_SEARCH\(problem\.initial_state, problem, \[\]\)$"),
]

OR_ROLES = [
    ("or_goal", r"^if GOAL_TEST\(problem, state\):$"),
    ("or_empty", r"^return empty_plan$"),
    ("or_cycle", r"^if state in path:$"),
    ("or_fail", r"^return failure$"),
    ("or_for", r"^for action in problem\.actions\(state\):$"),
    ("or_and", r"^plan = AND_SEARCH\(problem\.results\(state, action\), problem, path \+ \[state\]\)$"),
    ("or_check", r"^if plan != failure:$"),
    ("or_return", r"^return \[action, plan\]$"),
]

AND_ROLES = [
    ("and_init", r"^conditional_plan = \{\}$"),
    ("and_for", r"^for state in states:$"),
    ("and_or", r"^plan = OR_SEARCH\(state, problem, path\)$"),
    ("and_check", r"^if plan == failure:$"),
    ("and_fail", r"^return failure$"),
    ("and_set", r"^conditional_plan\[state\] = plan$"),
    ("and_return", r"^return conditional_plan$"),
]

LB_ROLES = [
    ("lb_init", r"^states = \[\]$"),
    ("lb_fill", r"^while len\(states\) < k:$"),
    ("lb_rand", r"^state = problem\.random_state\(\)$"),
    ("lb_new", r"^if state not in states:$"),
    ("lb_add", r"^states\.append\(state\)$"),
    ("lb_hist", r"^history = \[\]$"),
    ("lb_loops0", r"^loops = 0$"),
    ("lb_loop", r"^while loops < max_loops:$"),
    ("lb_record", r"^history\.append\(states\)$"),
    ("lb_for", r"^for state in states:$"),
    ("lb_goal", r"^if is_goal\(problem, state\):$"),
    ("lb_found", r"^return state, history$"),
    ("lb_succ", r"^successors = all_successors\(problem, states\)$"),
    ("lb_empty", r"^if len\(successors\) == 0:$"),
    ("lb_none", r"^return None, history$"),
    ("lb_best", r"^states = k_best\(problem, successors, k\)$"),
    ("lb_inc", r"^loops = loops \+ 1$"),
]

KB_ROLES = [
    ("kb_copy", r"^remaining = successors\.copy\(\)$"),
    ("kb_best0", r"^best = \[\]$"),
    ("kb_while", r"^while len\(best\) < k and len\(remaining\) > 0:$"),
    ("kb_top", r"^top = remaining\[0\]$"),
    ("kb_for", r"^for state in remaining:$"),
    ("kb_cmp", r"^if value_of\(problem, state\) > value_of\(problem, top\):$"),
    ("kb_set", r"^top = state$"),
    ("kb_pick", r"^best\.append\(top\)$"),
    ("kb_remove", r"^remaining\.remove\(top\)$"),
    ("kb_return", r"^return best$"),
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
CODE["andor"], ROLES["andor"], OFFS["andor"] = build_code([(AND_OR_SEARCH, AO_ROLES), (OR_SEARCH, OR_ROLES),
                                                          (AND_SEARCH, AND_ROLES)])
ROLES["andor"][ROLES["andor"].index("or_fail")] = "or_fail_cycle"
CODE["beam"], ROLES["beam"], OFFS["beam"] = build_code([(LOCAL_BEAM_SEARCH, LB_ROLES), (k_best, KB_ROLES)])
ROLES["beam"][len(ROLES["beam"]) - 1 - ROLES["beam"][::-1].index("lb_none")] = "lb_end"
NODE_LINE["andor"] = ROLES["andor"].index("or_goal")
NODE_LINE["beam"] = ROLES["beam"].index("lb_record")

DURATION = {
    "ao_call_start": 1.0, "ao_end": 2.6, "or_goal": 0.8, "or_empty": 1.0, "or_cycle": 0.8, "or_fail_cycle": 1.0,
    "or_for": 0.7, "or_and_start": 1.1, "or_and_end": 1.0, "or_check": 0.7, "or_return": 1.1, "or_fail": 1.1,
    "and_init": 0.7, "and_for": 0.8, "and_or_start": 0.9, "and_or_end": 1.0, "and_check": 0.7, "and_fail": 1.0,
    "and_set": 0.8, "and_return": 1.0,
    "lb_init": 0.6, "lb_fill": 0.5, "lb_rand": 0.9, "lb_new": 0.6, "lb_add": 0.7, "lb_hist": 0.6, "lb_loops0": 0.5,
    "lb_loop": 0.6, "lb_record": 0.7, "lb_for": 0.6, "lb_goal": 0.6, "lb_found": 2.4, "lb_succ_start": 0.9,
    "lb_succ_end": 1.3, "lb_empty": 0.5, "lb_none": 1.4, "lb_best_start": 0.9, "lb_best_end": 1.3, "lb_inc": 0.6,
    "lb_end": 2.4, "kb_copy": 0.6, "kb_best0": 0.5, "kb_while": 0.5, "kb_top": 0.7, "kb_for": 0.45, "kb_cmp": 0.55,
    "kb_set": 0.6, "kb_pick": 0.9, "kb_remove": 0.5, "kb_return": 0.9,
}


def fmt(v):
    if v is None:
        return "–"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def andor_caption(role, c):
    act, n, i = c["act"], c["n_out"], c["i_out"]
    if role == "ao_call_start":
        return "AND_OR_SEARCH(problem): bắt đầu bằng OR_SEARCH(trạng thái đầu, problem, path = [])."
    if role == "ao_end":
        r = c["result"]
        if r == "failure":
            return "Kết quả: failure. Không có kế hoạch nào CHẮC CHẮN tới đích dù môi trường cho kết quả nào."
        if r == []:
            return "Kết quả: empty_plan. Trạng thái đầu đã là đích, không cần làm gì."
        return f"Kết quả: kế hoạch có điều kiện, bắt đầu bằng «{r[0]}». Bấm \"Xem kế hoạch\" để xem đầy đủ."
    if role == "or_goal":
        if c["is_goal"]:
            return f"GOAL_TEST(problem, state): ĐÚNG, {c['state_text']} là đích."
        return f"GOAL_TEST(problem, state)? Chưa, {c['state_text']} chưa phải đích (độ sâu {c['depth']})."
    if role == "or_empty":
        return "return empty_plan: đã ở đích, nhánh này không cần làm gì thêm."
    if role == "or_cycle":
        if c["in_path"]:
            return "if state in path: ĐÚNG, trạng thái này đã có trên nhánh đang xét → đi vòng, không chắc tới đích."
        return f"if state in path? Không (path có {c['path_len']} trạng thái) → còn thử được."
    if role == "or_fail_cycle":
        return "return failure: lặp lại trạng thái cũ thì không bao giờ CHẮC CHẮN tới đích."
    if role == "or_for":
        if c["exhausted"]:
            return "for action in problem.actions(state): đã thử hết hành động, không hành động nào dùng được."
        return f"for action in problem.actions(state): thử hành động «{act}»."
    if role == "or_and_start":
        return (f"plan = AND_SEARCH(problem.results(state, «{act}»), ...): «{act}» có thể dẫn tới {n} trạng thái, "
                "cần kế hoạch cho TẤT CẢ.")
    if role == "or_and_end":
        if c["ok"]:
            return f"AND_SEARCH(...) trả về kế hoạch cho mọi kết quả của «{act}»."
        return f"AND_SEARCH(...) trả về failure: có kết quả của «{act}» không tới đích được."
    if role == "or_check":
        if c["ok"]:
            return f"if plan != failure: ĐÚNG → «{act}» dùng được."
        return "if plan != failure? SAI → thử hành động khác."
    if role == "or_return":
        return f"return [action, plan]: làm «{act}», rồi tùy trạng thái gặp phải mà làm tiếp kế hoạch con."
    if role == "or_fail":
        return "return failure: không hành động nào cho kế hoạch chắc chắn tới đích."
    if role == "and_init":
        return f"conditional_plan = {{}}: kế hoạch cho từng kết quả của «{act}» ({n} kết quả)."
    if role == "and_for":
        if c["exhausted"]:
            return f"for state in states: cả {n} kết quả đều đã có kế hoạch."
        return f"for state in states: kết quả {i + 1}/{n} của «{act}» là {c['child_text']}."
    if role == "and_or_start":
        return "plan = OR_SEARCH(state, problem, path): tìm kế hoạch cho kết quả này (đệ quy)."
    if role == "and_or_end":
        if c["ok"]:
            return "OR_SEARCH(...) trả về kế hoạch cho kết quả này."
        return "OR_SEARCH(...) trả về failure cho kết quả này."
    if role == "and_check":
        if c["ok"]:
            return "if plan == failure? SAI, kết quả này có kế hoạch."
        return "if plan == failure: ĐÚNG → chỉ cần MỘT kết quả không có kế hoạch là cả hành động hỏng."
    if role == "and_fail":
        return f"return failure: «{act}» không dùng được."
    if role == "and_set":
        return f"conditional_plan[state] = plan: nếu gặp {c['child_text']} thì làm theo kế hoạch này."
    if role == "and_return":
        return f"return conditional_plan: có kế hoạch cho cả {n} kết quả của «{act}»."
    return c["line"].strip()


def beam_caption(role, c):
    k, r, v = c["k"], c["round"], c["node_val"]
    if role == "lb_init":
        return f"states = []: danh sách {k} trạng thái (beam), ban đầu rỗng."
    if role == "lb_fill":
        if c["exhausted"]:
            return f"while len(states) < k: đã đủ {k} trạng thái ban đầu."
        return f"while len(states) < k: mới có {c['n_beam']}/{k} trạng thái."
    if role == "lb_rand":
        return f"state = problem.random_state(): sinh NGẪU NHIÊN một trạng thái, VALUE = {c['child_val']}."
    if role == "lb_new":
        if c["new"]:
            return "if state not in states: ĐÚNG, trạng thái mới."
        return "if state not in states? SAI, trùng trạng thái đã có → bỏ, sinh cái khác."
    if role == "lb_add":
        return f"states.append(state): giờ có {c['n_beam']} trạng thái."
    if role == "lb_hist":
        return "history = []: lưu k trạng thái của từng vòng."
    if role == "lb_loops0":
        return "loops = 0: đếm số vòng."
    if role == "lb_loop":
        if c["exhausted"]:
            return f"while loops < max_loops: đã chạy đủ {c['max_loops']} vòng → dừng."
        return f"while loops < max_loops: vòng {r} (tối đa {c['max_loops']} vòng)."
    if role == "lb_record":
        return f"history.append(states): ghi {k} trạng thái của vòng {r}."
    if role == "lb_for":
        if c["exhausted"]:
            return "for state in states: không trạng thái nào là đích."
        return f"for state in states: xét trạng thái {c['i']}/{k}, VALUE = {v}."
    if role == "lb_goal":
        if c["is_goal"]:
            return "is_goal(problem, state): ĐÚNG! Trạng thái này là đích."
        return "is_goal(problem, state)? Chưa."
    if role == "lb_found":
        return f"return state, history: tìm thấy đích ở vòng {r}."
    if role == "lb_succ_start":
        return f"successors = all_successors(problem, states): gom hàng xóm của cả {k} trạng thái, bỏ trùng."
    if role == "lb_succ_end":
        return f"all_successors(...) trả về {c['n_pool']} trạng thái (VALUE lớn nhất = {fmt(c['pool_best'])})."
    if role == "lb_empty":
        if c["n_pool"] == 0:
            return "if len(successors) == 0: ĐÚNG, không còn hàng xóm."
        return f"if len(successors) == 0? Không, có {c['n_pool']} hàng xóm."
    if role == "lb_none":
        return "return None, history: không còn hàng xóm nào."
    if role == "lb_best_start":
        return f"states = k_best(problem, successors, k): giữ {k} trạng thái có VALUE lớn nhất cho vòng sau."
    if role == "lb_best_end":
        return f"k_best(...) trả về {c['n_beam']} trạng thái mới, VALUE: {c['beam_vals']}."
    if role == "lb_inc":
        return f"loops = loops + 1 = {r}."
    if role == "lb_end":
        return f"return None, history: hết {c['max_loops']} vòng mà chưa tới đích."
    if role == "kb_copy":
        return f"remaining = successors.copy(): {c['n_left']} trạng thái chưa được chọn."
    if role == "kb_best0":
        return "best = []: các trạng thái được chọn."
    if role == "kb_while":
        if c["exhausted"]:
            return f"while len(best) < k and ...: đã chọn đủ {c['n_picked']} trạng thái."
        return f"while len(best) < k and len(remaining) > 0: đã chọn {c['n_picked']}/{k}, còn {c['n_left']}."
    if role == "kb_top":
        return f"top = remaining[0]: tạm coi trạng thái đầu là tốt nhất, VALUE = {v}."
    if role == "kb_for":
        return f"for state in remaining: xét trạng thái VALUE = {c['child_val']}."
    if role == "kb_cmp":
        if c["better"]:
            return f"if VALUE state ({c['child_val']}) > VALUE top ({v}): ĐÚNG → state tốt hơn top."
        return f"if VALUE state ({c['child_val']}) > VALUE top ({v})? SAI → giữ top."
    if role == "kb_set":
        return f"top = state: top mới có VALUE = {v}."
    if role == "kb_pick":
        return f"best.append(top): chọn trạng thái VALUE = {v} ({c['n_picked']}/{k})."
    if role == "kb_remove":
        return "remaining.remove(top): bỏ top khỏi danh sách còn lại."
    if role == "kb_return":
        return f"return best: {c['n_picked']} trạng thái tốt nhất."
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


def plan_lines(plan, indent=0):
    if plan == failure:
        return [(indent, "fail", "failure")]
    if len(plan) == 0:
        return [(indent, "goal", "empty_plan (đã tới goal)")]
    out = [(indent, "do", "Làm: " + str(plan[0]))]
    for state, sub in plan[1].items():
        out.append((indent + 1, "if", "Nếu state = " + state_text(state)))
        out += plan_lines(sub, indent + 2)
    return out


def plan_states(plan, state):
    states, actions = [state], []
    while plan != failure and len(plan) > 0:
        actions.append(plan[0])
        state = next(iter(plan[1]))
        plan = plan[1][state]
        states.append(state)
    return states, actions


def plan_size(plan):
    if plan == failure or len(plan) == 0:
        return 0
    return 1 + sum(plan_size(sub) for sub in plan[1].values())


TREE_CAP = 1200


def andor_tree(problem, cap=TREE_CAP):
    root = problem.initial_state
    nodes = [[root, None, 0, None, 0, "goal" if is_goal(problem, root) else "open"]]
    paths, level, depth = [()], [0] if nodes[0][5] == "open" else [], 0
    while level:
        new = []
        for i in level:
            st = nodes[i][0]
            for action in problem.actions(st):
                for k, nxt in enumerate(problem.results(st, action)):
                    new.append((nxt, i, action, k))
        if not new or len(nodes) + len(new) > cap:
            return nodes, depth, not new
        depth += 1
        nxt_level = []
        for st, i, action, k in new:
            path = paths[i] + (nodes[i][0],)
            kind = "goal" if is_goal(problem, st) else "loop" if st in path else "open"
            nodes[i][5] = "or"
            nodes.append([st, i, depth, action, k, kind])
            paths.append(path)
            if kind == "open":
                nxt_level.append(len(nodes) - 1)
        level = nxt_level
    return nodes, depth, True


def tree_index(tree_nodes, rec_nodes):
    key = {(n[1], n[3], n[4]): i for i, n in enumerate(tree_nodes) if n[1] is not None}
    out = []
    for n in rec_nodes:
        if n["parent"] is None:
            out.append(0)
        else:
            p = out[n["parent"]]
            out.append(None if p is None else key.get((p, n["action"], n["k"])))
    return out


class AndOrRecorder(Recorder):
    KIND = {"ao_end": "done"}

    def __init__(self, problem, model=None, algo="andor"):
        super().__init__(problem, algo)
        self.model = model
        self.ors = 0
        self.frames = []
        self.root_view = self.new_view()
        self.ckey = 0
        self.trace(lambda: AND_OR_SEARCH(self.problem))
        self.plan = self.result
        self.lines = plan_lines(self.result)
        self.replay_states, self.replay_actions = plan_states(self.result, self.init)
        self.tree_nodes, self.tree_max, self.tree_complete = andor_tree(self.problem)
        self.tree_idx = tree_index(self.tree_nodes, self.nodes)

    @staticmethod
    def new_view():
        return dict(act=None, child=None, child_eid=None, gate=[None, None], verdict=None)

    @property
    def view(self):
        return self.frames[-1]["view"] if self.frames else self.root_view

    def outs_frame(self):
        for f in reversed(self.frames):
            if f["kind"] == "and":
                return f
        return None

    def set_ret(self, eid, ret):
        self.nodes[eid]["ret"] = ret
        self.nodes[eid]["ret_at"] = len(self.events)

    def emit(self, idx, role, extra):
        v = self.view
        top = self.frames[-1] if self.frames else None
        eid = None if top is None else top["eid"]
        nd = None if eid is None else self.nodes[eid]
        of = self.outs_frame()
        c = dict(line=self.code[idx], act=v["act"], n_out=0 if of is None else len(of["outs"]),
                 i_out=-1 if of is None else of["i"], state_text=state_text(self.init if nd is None else nd["state"]),
                 depth=0 if nd is None else nd["depth"], is_goal=False, in_path=False, path_len=0, exhausted=False,
                 ok=False, result=None, child_text="" if v["child"] is None else state_text(v["child"][0]))
        c.update(extra)
        self.events.append(dict(
            line=idx, cap=andor_caption(role, c), dur=DURATION.get(role, 0.7), kind=self.KIND.get(role, "n"),
            node_eid=eid, node_state=self.init if nd is None else nd["state"], node_depth=c["depth"], child=v["child"],
            child_eid=v["child_eid"], act=v["act"], gate=tuple(v["gate"]), verdict=v["verdict"], tn=len(self.nodes),
            ors=self.ors, node_title="state", child_title="kết quả",
            stack=tuple(f["eid"] for f in self.frames if f["kind"] == "or"),
            outs=() if of is None else tuple(of["outs"]), outs_st=() if of is None else tuple(of["st"]), path=()))

    def _enter(self, code, L):
        if code is OR_SEARCH.__code__:
            self.ors += 1
            of = self.frames[-1] if self.frames else None
            if of is not None and of["kind"] == "and":
                eid = of["outs"][of["i"]]
            else:
                eid = self.add_node(L["state"], None, 0, action=None, k=0, n=1, ret=None, ret_at=None)
            self.frames.append(dict(kind="or", eid=eid, view=self.new_view()))
        elif code is AND_SEARCH.__code__:
            parent = self.frames[-1]
            act = parent["view"]["act"]
            depth = self.nodes[parent["eid"]]["depth"] + 1
            states = list(L["states"])
            outs = [self.add_node(st, parent["eid"], depth, action=act, k=j, n=len(states), ret=None, ret_at=None)
                    for j, st in enumerate(states)]
            view = self.new_view()
            view["act"] = act
            self.frames.append(dict(kind="and", eid=parent["eid"], outs=outs, st=[None] * len(outs), i=-1, view=view))

    def _leave(self, code, L, ret):
        if code in (OR_SEARCH.__code__, AND_SEARCH.__code__) and self.frames:
            self.frames.pop()

    def _start(self, idx, role, L):
        v = self.view
        if role == "ao_call":
            self.emit(idx, "ao_call_start", {})
        elif role == "or_and":
            n = len(self.problem.results(L["state"], L["action"]))
            self.emit(idx, "or_and_start", {"n_out": n})
        elif role == "and_or":
            v["verdict"] = None
            self.emit(idx, "and_or_start", {})

    def _finish(self, idx, role, next_role, L, ret):
        v = self.view
        top = self.frames[-1] if self.frames else None
        if role == "ao_call":
            v["verdict"] = "or_fail" if ret == failure else ("goal" if len(ret) == 0 else "done_plan")
            self.emit(idx, "ao_end", {"result": ret})
        elif role == "or_goal":
            goal = GOAL_TEST(self.problem, L["state"])
            v["gate"][0] = goal
            v["verdict"] = "goal" if goal else None
            self.emit(idx, role, {"is_goal": goal})
        elif role == "or_empty":
            self.set_ret(top["eid"], "goal")
            self.emit(idx, role, {})
        elif role == "or_cycle":
            inp = L["state"] in L["path"]
            v["gate"][1] = inp
            v["verdict"] = "cycle" if inp else None
            self.emit(idx, role, {"in_path": inp, "path_len": len(L["path"])})
        elif role == "or_fail_cycle":
            self.set_ret(top["eid"], "cycle")
            self.emit(idx, role, {})
        elif role == "or_for":
            done = next_role != "or_and"
            if not done:
                v["act"] = L["action"]
                v["verdict"] = "try"
            self.emit(idx, role, {"exhausted": done})
        elif role == "or_and":
            ok = L["plan"] != failure
            v["verdict"] = "and_ok" if ok else "next"
            self.emit(idx, "or_and_end", {"ok": ok})
        elif role == "or_check":
            ok = L["plan"] != failure
            v["verdict"] = "or_ok" if ok else "next"
            self.emit(idx, role, {"ok": ok})
        elif role == "or_return":
            self.set_ret(top["eid"], "plan")
            v["verdict"] = "or_ok"
            self.emit(idx, role, {})
        elif role == "or_fail":
            self.set_ret(top["eid"], "fail")
            v["verdict"] = "or_fail"
            self.emit(idx, role, {})
        elif role == "and_for":
            done = next_role != "and_or"
            if not done:
                top["i"] += 1
                e = top["outs"][top["i"]]
                self.ckey += 1
                v["child"], v["child_eid"] = (self.nodes[e]["state"], self.ckey), e
                v["gate"], v["verdict"] = [None, None], None
            else:
                v["child"], v["child_eid"], v["verdict"] = None, None, "plan"
            self.emit(idx, role, {"exhausted": done})
        elif role == "and_or":
            ok = L["plan"] != failure
            top["st"][top["i"]] = "ok" if ok else "fail"
            v["verdict"] = "sub_ok" if ok else "sub_fail"
            self.emit(idx, "and_or_end", {"ok": ok})
        elif role == "and_check":
            self.emit(idx, role, {"ok": L["plan"] != failure})
        elif role == "and_fail":
            v["verdict"] = "and_fail"
            self.emit(idx, role, {})
        elif role == "and_return":
            v["child"], v["child_eid"], v["verdict"] = None, None, "plan"
            self.emit(idx, role, {})
        else:
            self.emit(idx, role, {})


class BeamRecorder(Recorder):
    KIND = {"lb_found": "done", "lb_end": "done", "lb_none": "done"}

    def __init__(self, problem, seed=1, k=BEAM_K, algo="beam"):
        super().__init__(problem, algo)
        self.seed, self.k = seed, k
        self.round = 0
        self.beam, self.pool, self.picked = [], [], []
        self.pool_of = {}
        self.node, self.child, self.child_eid, self.last_node = None, None, None, None
        self.gate, self.verdict = [None, None], None
        self.ckey = 0
        self.path = ()
        saved = random.getstate()
        random.seed(seed)
        try:
            self.trace(lambda: LOCAL_BEAM_SEARCH(self.problem, k))
        finally:
            random.setstate(saved)
        self.found = self.result[0]
        self.replay_states = [self.nodes[e]["state"] for e in self.path]
        self.replay_actions = [self.nodes[e]["action"] for e in self.path[1:]]

    def beam_eid(self, state):
        for e in self.beam:
            if self.nodes[e]["state"] == state:
                return e
        return None

    def show(self, eid=None, child=None, child_eid=None):
        self.node = eid
        if eid is not None:
            self.last_node = eid
        if child is not None:
            self.ckey += 1
            self.child = (child, self.ckey)
        else:
            self.child = None
        self.child_eid = child_eid

    def emit(self, idx, role, extra):
        nd = None if self.node is None else self.nodes[self.node]
        shown = self.nodes[self.last_node] if self.last_node is not None else None
        vals = [self.nodes[e]["value"] for e in self.beam]
        c = dict(line=self.code[idx], k=self.k, round=self.round, node_val=None if nd is None else nd["value"],
                 child_val=None if self.child is None else self.value(self.child[0]), n_beam=len(self.beam),
                 n_pool=len(self.pool), n_picked=len(self.picked), n_left=0, exhausted=False, new=False,
                 is_goal=False, better=False, i=0, max_loops=MAX_LOOPS,
                 pool_best=max((self.nodes[e]["value"] for e in self.pool), default=None),
                 beam_vals=", ".join(str(x) for x in vals))
        c.update(extra)
        if shown is None:
            node_title = "đích"
        elif role.startswith("kb_"):
            node_title = "top"
        else:
            node_title = "state"
        rand = self.node is None and role.startswith(("lb_rand", "lb_new", "lb_add"))
        self.events.append(dict(
            line=idx, cap=beam_caption(role, c), dur=DURATION.get(role, 0.6), kind=self.KIND.get(role, "n"),
            node_eid=self.node, node_state=self.goal if shown is None else shown["state"],
            node_val=None if shown is None else shown["value"], child=self.child, child_eid=self.child_eid,
            child_val=c["child_val"], act=None, gate=tuple(self.gate), verdict=self.verdict, tn=len(self.nodes),
            round=self.round, node_title=node_title, child_title="random_state()" if rand else "state",
            beam=tuple(self.beam), pool=tuple(self.pool), picked=tuple(self.picked),
            best_val=max(vals) if vals else None, path=self.path))

    def _start(self, idx, role, L):
        if role == "lb_succ":
            self.show()
            self.gate, self.verdict = [self.gate[0], None], None
            self.emit(idx, "lb_succ_start", {})
        elif role == "lb_best":
            self.show()
            self.emit(idx, "lb_best_start", {})

    def _finish(self, idx, role, next_role, L, ret):
        if role == "lb_fill":
            done = next_role != "lb_rand"
            self.show()
            self.verdict = None
            self.emit(idx, role, {"exhausted": done})
        elif role == "lb_rand":
            self.show(None, L["state"])
            self.emit(idx, role, {})
        elif role == "lb_new":
            new = L["state"] not in L["states"]
            self.verdict = "new" if new else "same"
            self.emit(idx, role, {"new": new})
        elif role == "lb_add":
            st = L["state"]
            e = self.add_node(st, None, 0, value=self.value(st), action=None)
            self.beam.append(e)
            self.show(None, st, e)
            self.emit(idx, role, {})
        elif role == "lb_loop":
            done = next_role != "lb_record"
            if not done:
                self.round = L["loops"]
                self.pool, self.picked, self.pool_of = [], [], {}
                self.show()
                self.gate, self.verdict = [None, None], None
            self.emit(idx, role, {"exhausted": done})
        elif role == "lb_for":
            done = next_role != "lb_goal"
            if not done:
                e = self.beam_eid(L["state"])
                self.show(e)
                self.gate, self.verdict = [None, None], None
                self.emit(idx, role, {"i": self.beam.index(e) + 1})
            else:
                self.show()
                self.emit(idx, role, {"exhausted": True})
        elif role == "lb_goal":
            goal = is_goal(self.problem, L["state"])
            self.gate[0] = goal
            self.verdict = "goal" if goal else None
            if goal:
                chain, e = [], self.node
                while e is not None:
                    if self.nodes[e]["depth"] == int(self.nodes[e]["depth"]):
                        chain.append(e)
                    e = self.nodes[e]["parent"]
                self.path = tuple(reversed(chain))
            self.emit(idx, role, {"is_goal": goal})
        elif role == "lb_succ":
            for st in L["successors"]:
                parent = next((e for e in self.beam if st in expand(self.problem, self.nodes[e]["state"])), None)
                act = None if parent is None else action_between(self.nodes[parent]["state"], st)
                e = self.add_node(st, parent, self.round + 0.5, value=self.value(st), action=act)
                self.pool.append(e)
                self.pool_of[st] = e
            self.emit(idx, "lb_succ_end", {})
        elif role == "lb_best":
            new_beam = []
            for st in L["states"]:
                src = self.pool_of[st]
                new_beam.append(self.add_node(st, src, self.round + 1, value=self.value(st),
                                              action=self.nodes[src]["action"]))
            self.beam = new_beam
            self.show()
            self.gate, self.verdict = [None, None], None
            self.emit(idx, "lb_best_end", {})
        elif role == "lb_inc":
            self.round = L["loops"]
            self.emit(idx, role, {})
        elif role in ("lb_found", "lb_end", "lb_none"):
            self.verdict = "goal" if role == "lb_found" else "stop"
            self.emit(idx, role, {})
        elif role == "kb_copy":
            self.emit(idx, role, {"n_left": len(L["remaining"])})
        elif role == "kb_while":
            done = next_role != "kb_top"
            self.show()
            self.gate[1], self.verdict = None, None
            self.emit(idx, role, {"exhausted": done, "n_left": len(L["remaining"])})
        elif role == "kb_top":
            self.show(self.pool_of[L["top"]])
            self.emit(idx, role, {})
        elif role == "kb_for":
            if next_role != "kb_cmp":
                return
            self.show(self.pool_of[L["top"]], L["state"], self.pool_of[L["state"]])
            self.gate[1], self.verdict = None, None
            self.emit(idx, role, {})
        elif role == "kb_cmp":
            better = self.value(L["state"]) > self.value(L["top"])
            self.gate[1] = better
            self.verdict = "b_better" if better else "b_worse"
            self.emit(idx, role, {"better": better})
        elif role == "kb_set":
            self.show(self.pool_of[L["top"]], L["state"], self.pool_of[L["state"]])
            self.emit(idx, role, {})
        elif role == "kb_pick":
            e = self.pool_of[L["top"]]
            self.picked.append(e)
            self.show(e)
            self.gate[1], self.verdict = None, "pick"
            self.emit(idx, role, {})
        elif role == "kb_return":
            self.show()
            self.verdict = None
            self.emit(idx, role, {})
        else:
            self.emit(idx, role, {})


class _TooBig(Exception):
    pass


def quick_andor(problem, cap=None):
    cap = ALGO_INFO["andor"]["limit"] if cap is None else cap
    calls = 0

    def counting_results(state, action):
        nonlocal calls
        calls += 1
        if calls > cap:
            raise _TooBig
        return problem.results(state, action)

    counted = Problem(problem.initial_state, problem.goal_condition, problem.actions, problem.result,
                      counting_results, problem.value, problem.random_state)
    try:
        plan = AND_OR_SEARCH(counted)
    except (_TooBig, RecursionError):
        return None
    return plan, calls


def quick_beam(problem, seed):
    saved = random.getstate()
    random.seed(seed)
    try:
        found, history = LOCAL_BEAM_SEARCH(problem, BEAM_K)
    finally:
        random.setstate(saved)
    return found, history


def random_initial(algo, current_goal=None, tries=150):
    model = random_model(algo)
    for _ in range(tries):
        init, goal = random_start(current_goal, algo)
        if init == goal:
            continue
        if algo != "andor":
            return init, goal, model
        if quick_andor(make_problem(init, goal, model), ALGO_INFO["andor"]["limit"] // 2) is not None:
            return init, goal, model
    preset = PRESETS[algo][0]
    return preset[1], preset[2], preset[3]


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
    REPLAY_STEP = 0.8
    REPLAY_MAX_SPEED = 8.0
    REPLAY_HOLD = 1.6

    def __init__(self):
        self.preset = -1
        self.notice = None
        self.player = None
        self.replay = None
        self.show_plan = False
        self.select(DEFAULT_ALGO)
        self.param = self.default_param()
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

    def default_param(self):
        return random_model(self.algo) if self.kind == "andor" else 1

    def set_algo(self, algo):
        if algo == self.algo:
            return False
        keep = self.preset
        self.select(algo)
        self.param = self.default_param()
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

    def make(self, init, goal):
        return make_problem(init, goal, self.param if self.kind == "andor" else None)

    def load(self, init, goal):
        speed_i = self.player.speed_i if self.player else 2
        self.problem = self.make(init, goal)
        self.init, self.goal = self.problem.initial_state, self.problem.goal_condition
        if self.kind == "andor":
            self.rec = AndOrRecorder(self.problem, self.param)
        else:
            self.rec = BeamRecorder(self.problem, self.param)
        self.player = Player(self.rec.events, self.node_line)
        self.player.speed_i = speed_i
        self.replay = None
        self.show_plan = False

    def load_preset(self, i):
        preset = self.presets[i]
        self.preset = i
        self.param = preset[3]
        self.load(preset[1], preset[2])

    def load_random(self):
        init, goal, model = random_initial(self.algo, self.goal)
        self.param = random.randint(2, 999) if self.kind == "beam" else model
        self.preset = -1
        self.load(init, goal)

    def load_custom(self, init, goal):
        self.preset = -1
        self.load(init, goal)

    @property
    def ev(self):
        return self.player.current

    def node_status(self, eid):
        ev, nd = self.ev, self.rec.nodes[eid]
        if eid == ev["node_eid"]:
            return "current"
        if self.kind == "andor":
            if eid in ev["stack"]:
                return "stack"
            ret = nd["ret"] if nd["ret_at"] is not None and nd["ret_at"] <= self.player.i else None
            if ret == "goal":
                return "path"
            if ret == "plan":
                return "best"
            if ret:
                return "dead"
            if eid in ev["outs"]:
                return "cand"
            return "other"
        if eid in ev["path"]:
            return "path"
        if eid in ev["picked"]:
            return "best"
        if eid in ev["beam"]:
            return "stack"
        if eid in ev["pool"]:
            return "cand"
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
        if self.kind == "andor":
            self.show_plan = not self.show_plan
            return
        if self.replay:
            self.replay = None
            return
        states = self.rec.replay_states
        if not states:
            self.notice = "Beam chưa tới đích nên không có đường đi để chạy."
            return
        if len(states) < 2:
            self.notice = "Beam gặp đích ngay ở vòng 0 (một trạng thái ngẫu nhiên đã là đích): không có bước nào để chạy."
            return
        self.player.playing = False
        self.player.seek(self.player.last)
        self.replay = SolutionReplay(states, self.rec.replay_actions, self.REPLAY_STEP, self.REPLAY_MAX_SPEED,
                                     self.REPLAY_HOLD)

    def stop_replay(self):
        self.replay = None

    def check(self, init, goal):
        problem = self.make(init, goal)
        if self.kind == "andor":
            st = quick_andor(problem)
            if st is None:
                return Check(False, "warn", f"Quá lớn: AND-OR phải gọi problem.results hơn {self.info['limit']} lần, "
                                            "khó theo dõi. Hãy đặt gần đích hơn hoặc bớt phòng.")
            plan, calls = st
            if plan == failure:
                return Check(True, "warn", "AND-OR trả về failure: không có kế hoạch nào chắc chắn tới đích.")
            if len(plan) == 0:
                return Check(True, "ok", "Trạng thái đầu đã là đích: empty_plan.")
            return Check(True, "ok", f"AND-OR tìm được kế hoạch có điều kiện gồm {plan_size(plan)} hành động, "
                                     f"bắt đầu bằng «{plan[0]}».")
        found, history = quick_beam(problem, self.param)
        head = f"Beam không dùng trạng thái đầu: tự sinh k = {BEAM_K} trạng thái ngẫu nhiên (seed {self.param}), "
        if found is not None:
            return Check(True, "ok", head + f"tới ĐÍCH ở vòng {len(history) - 1}.")
        return Check(True, "warn", head + f"dừng sau {len(history)} vòng, chưa tới đích.")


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


def in_ke_hoach(plan, to_text, indent=""):
    if plan == failure:
        print(indent + "failure")
        return
    if len(plan) == 0:
        print(indent + "empty_plan (đã tới goal)")
        return
    print(indent + "Làm:", plan[0])
    conditional_plan = plan[1]
    for state in conditional_plan:
        print(indent + "  Nếu state =", to_text(state))
        in_ke_hoach(conditional_plan[state], to_text, indent + "    ")


def in_ket_qua(problem, result, history, print_state, to_text):
    for i in range(len(history)):
        print("Vòng", i)
        for state in history[i]:
            line = "    " + to_text(state) + "  VALUE = " + str(value_of(problem, state))
            if is_goal(problem, state):
                line = line + "  <- goal"
            print(line)
    print()
    if result is None:
        print("Không tìm thấy lời giải (failure)")
    else:
        print("Tìm thấy goal ở vòng", len(history) - 1)
        print_state(result)
    print()


def console_demo():
    print("===== AND-OR Search (results_vacuum: hành động có thể không có tác dụng) =====")
    for initial in [("A", "D", "D"), ("B", "C", "D"), ("B", "C", "C")]:
        problem = make_problem(initial, GOAL_STATE, "slip")
        print("State ban đầu:", to_text_vacuum(initial))
        plan = AND_OR_SEARCH(problem)
        in_ke_hoach(plan, to_text_vacuum)
        print()
    print("===== AND-OR Search (results_vacuum_2: Suck có khi hút sạch luôn phòng bên cạnh) =====")
    problem = make_problem(("A", "D", "D"), GOAL_STATE, "erratic")
    print("State ban đầu:", to_text_vacuum(problem.initial_state))
    plan = AND_OR_SEARCH(problem)
    in_ke_hoach(plan, to_text_vacuum)
    print()
    print("===== Local Beam Search =====")
    problem = make_problem(INITIAL_STATE, GOAL_STATE)
    random.seed(2)
    result, history = LOCAL_BEAM_SEARCH(problem, 3)
    in_ket_qua(problem, result, history, print_state_vacuum, to_text_vacuum)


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


TREE_TOP, TREE_MIN, TREE_GAP = 12, 0.6, 14
TREE_OR_R, TREE_OR_DY, TREE_AND_RX, TREE_AND_RY, TREE_AND_DY = 14, 26, 24, 13, 74
TREE_GREY = (96, 110, 142)
TREE_EDGE = {"ok": GREEN, "fail": shade(RED, 0.85), "active": CYAN, "tried": BLUE, "none": TREE_GREY}
TREE_CARD = {"goal": GOLD, "plan": GREEN, "cycle": RED, "fail": RED, "seen": BLUE}
TREE_LEGEND = [("đang xét", ORANGE), ("kết quả đang xét", CYAN), ("có kế hoạch", GREEN), ("failure", RED),
               ("chưa / không xét", TREE_GREY)]


class TreeMixin:
    show_tree = True
    tree_depth = 1
    tree_zoom = 1.0
    tree_cam = None
    tree_manual = None
    tree_drag = None
    tl = None

    def tree_on(self):
        return self.kind == "andor" and self.show_tree

    def tree_area(self):
        L = self.LAYOUT
        return pygame.Rect(L.tab.x, L.code.y, L.W - 12 - L.tab.x, L.code.h)

    def tree_view(self):
        a = self.tree_area()
        return pygame.Rect(a.x + 8, a.y + 42, a.w - 16, a.h - 42 - 34)

    def ret_of(self, n):
        return n["ret"] if n["ret_at"] is not None and n["ret_at"] <= self.session.player.i else None

    def tree_prep(self):
        rec = self.session.rec
        tp = getattr(rec, "tp", None)
        if tp is not None:
            return tp
        nodes = [dict(state=n[0], parent=n[1], depth=n[2], action=n[3], k=n[4], kind=n[5], size=0) for n in rec.tree_nodes]
        groups = [[] for _ in nodes]
        for i, n in enumerate(nodes):
            if n["parent"] is None:
                continue
            gs = groups[n["parent"]]
            if not gs or n["k"] == 0:
                gs.append(dict(act=n["action"], ids=[]))
            gs[-1]["ids"].append(i)
        for i in range(len(nodes) - 1, 0, -1):
            nodes[nodes[i]["parent"]]["size"] += 1 + nodes[i]["size"]
        eid = [None] * len(nodes)
        for e, t in enumerate(rec.tree_idx):
            if t is not None:
                eid[t] = e
        visit = [None] * len(rec.nodes)
        for i, ev in enumerate(rec.events):
            for e in ev["stack"]:
                if visit[e] is None:
                    visit[e] = i
        rec.tp = dict(nodes=nodes, groups=groups, eid=eid, idx=rec.tree_idx, visit=visit, max_d=max(1, rec.tree_max),
                      complete=rec.tree_complete)
        return rec.tp

    def tree_layout(self, lim):
        tp, M = self.tree_prep(), self.M
        nodes, groups, ch = tp["nodes"], tp["groups"], M.cell_h
        lev, slot = ch + 122, max(M.cell_w, 56) + TREE_GAP
        pos, gpos = {}, {}
        box = [0.0, 0.0]

        def place(i):
            y = TREE_TOP + nodes[i]["depth"] * lev + ch / 2
            box[1] = max(box[1], y)
            if nodes[i]["depth"] >= lim or not groups[i]:
                pos[i] = (box[0] + slot / 2, y)
                box[0] += slot
                return
            for gi, g in enumerate(groups[i]):
                for j in g["ids"]:
                    place(j)
                gpos[(i, gi)] = ((pos[g["ids"][0]][0] + pos[g["ids"][-1]][0]) / 2, y + ch / 2 + TREE_AND_DY)
            pos[i] = ((gpos[(i, 0)][0] + gpos[(i, len(groups[i]) - 1)][0]) / 2, y)

        place(0)
        return dict(pos=pos, gpos=gpos, lim=lim, w=max(box[0], slot), h=box[1] + ch / 2 + 34)

    def tree_reset(self):
        self.tree_zoom, self.tree_cam, self.tree_manual, self.tree_drag, self.tl = 1.0, None, None, None, None
        tp, v = self.tree_prep(), self.tree_view()
        d = tp["max_d"]
        while d > 1:
            t = self.tree_layout(d)
            if min(v.w / t["w"], v.h / t["h"]) >= 0.75:
                break
            d -= 1
        self.tree_depth = d

    def change_tree_depth(self, d):
        if not self.tree_on():
            return
        tp = self.tree_prep()
        v = max(1, min(tp["max_d"], self.tree_depth + d))
        if v == self.tree_depth:
            if v == 1:
                msg = "Giới hạn nhỏ nhất là độ sâu 1."
            elif tp["complete"]:
                msg = f"Cây chỉ sâu tới {tp['max_d']}: đang hiện hết."
            else:
                msg = f"Chỉ dựng cây tới độ sâu {tp['max_d']} (sâu hơn thì quá nhiều nút)."
            self.toast = (msg, 3.0)
            return
        self.tree_depth, self.tree_zoom, self.tree_manual = v, 1.0, None

    def toggle_tree(self):
        if self.kind != "andor":
            return
        self.show_tree = not self.show_tree
        if self.show_tree:
            self.session.show_plan = False
            self.tree_manual = None

    def tree_buttons(self):
        if self.kind != "andor":
            return []
        if not self.show_tree:
            tab = self.LAYOUT.tab
            out = [Button((tab.right - 100, tab.y + 6, 90, 28), "Xem cây", "tree")]
        else:
            a = self.tree_area()
            xr = a.right - 10
            out = [Button((xr - 84, a.y + 7, 84, 28), "Ẩn cây", "tree"), Button((xr - 128, a.y + 7, 32, 28), "+", "tree_inc"),
                   Button((xr - 292, a.y + 7, 32, 28), "−", "tree_dec")]
        for b in out:
            b.font_size = 15
        return out

    def trace_status(self, e, ev, tp):
        if e is None or e >= ev["tn"]:
            return "none"
        nodes = self.session.rec.nodes
        n = nodes[e]
        r = self.ret_of(n)
        if r:
            return r
        if tp["visit"][e] is not None and tp["visit"][e] <= self.session.player.i:
            return "seen"
        p = n["parent"]
        if p is None:
            return "wait"
        if self.ret_of(nodes[p]):
            return "skip"
        for c in range(e + 1, ev["tn"]):
            if nodes[c]["parent"] == p and nodes[c]["k"] == 0:
                return "skip"
        for c in range(e - n["k"], e):
            if self.ret_of(nodes[c]) in ("cycle", "fail"):
                return "skip"
        return "wait"

    def group_status(self, g, ev, tp):
        nodes = self.session.rec.nodes
        es = [tp["eid"][i] for i in g["ids"]]
        es = [e for e in es if e is not None and e < ev["tn"]]
        if not es:
            return "none"
        rs = [self.ret_of(nodes[e]) for e in es]
        if any(r in ("cycle", "fail") for r in rs):
            return "fail"
        if len(es) == len(g["ids"]) and all(r in ("goal", "plan") for r in rs):
            return "ok"
        outs = ev["outs"]
        return "active" if outs and outs[0] == es[0] else "tried"

    def tree_focus(self, ev, tp, t):
        f = None
        for e in (ev["child_eid"], ev["node_eid"]):
            if e is not None and tp["idx"][e] is not None:
                f = tp["idx"][e]
                break
        while f is not None and f not in t["pos"]:
            f = tp["nodes"][f]["parent"]
        return f

    def update_tree(self, dt):
        ev, v, tp = self.ev, self.tree_view(), self.tree_prep()
        if self.tl is None or self.tl["lim"] != self.tree_depth:
            self.tl = self.tree_layout(self.tree_depth)
        t = self.tl
        fit = min(1.0, v.w / t["w"], v.h / t["h"])
        sc = max(fit, TREE_MIN) * self.tree_zoom
        i = self.session.player.i
        if self.tree_manual is not None and self.tree_manual[0] == i:
            tx, ty = self.tree_manual[1], self.tree_manual[2]
        else:
            self.tree_manual = None
            f = self.tree_focus(ev, tp, t)
            fx, fy = (t["w"] / 2, 0) if f is None else t["pos"][f]
            sw, sh = t["w"] * sc, t["h"] * sc
            tx = (v.w - sw) / 2 if sw <= v.w else max(v.w - sw, min(0, v.w / 2 - fx * sc))
            ty = 0 if sh <= v.h else max(v.h - sh, min(0, v.h * 0.42 - fy * sc))
        if self.tree_cam is None:
            self.tree_cam = [tx, ty, sc]
        c = self.tree_cam
        c[0], c[1], c[2] = sm(c[0], tx, 8, dt), sm(c[1], ty, 8, dt), sm(c[2], sc, 10, dt)

    def tree_press(self, m):
        if not self.tree_on() or self.tree_cam is None or not self.tree_view().collidepoint(m):
            return False
        self.tree_drag = (m[0], m[1], self.tree_cam[0], self.tree_cam[1])
        return True

    def tree_move(self, m):
        d = self.tree_drag
        if d is None or self.tree_cam is None:
            return
        x, y = d[2] + m[0] - d[0], d[3] + m[1] - d[1]
        self.tree_manual = (self.session.player.i, x, y)
        self.tree_cam[0], self.tree_cam[1] = x, y

    def tree_wheel(self, m, up):
        v = self.tree_view()
        if not self.tree_on() or self.tree_cam is None or not v.collidepoint(m):
            return
        z = max(0.4, min(3.0, self.tree_zoom * (1.12 if up else 1 / 1.12)))
        k = z / self.tree_zoom
        px, py = m[0] - v.x, m[1] - v.y
        c = self.tree_cam
        self.tree_zoom = z
        self.tree_manual = (self.session.player.i, px - (px - c[0]) * k, py - (py - c[1]) * k)

    def draw_tree(self, s, ev):
        a, v, M = self.tree_area(), self.tree_view(), self.M
        panel(s, a, "cây AND-OR", GOLD)
        G.rect(s, shade(GOLD, 0.45), a, 2, border_radius=14)
        text(s, "OR: chọn MỘT hành động  ·  AND: MỌI kết quả phải có kế hoạch", font("segoeui", 13), MUTED, (a.x + 112, a.y + 13))
        G.rect(s, (14, 20, 34), v, border_radius=10)
        if self.tl is None or self.tree_cam is None:
            self.tree_footer(s, ev, a, None)
            return
        tp, t, c = self.tree_prep(), self.tl, self.tree_cam
        nodes, stack = tp["nodes"], set(ev["stack"])
        bx = a.right - 10 - 260
        text(s, f"độ sâu ≤ {self.tree_depth}", font("segoeui", 15, True), TEXT, (bx + 66, a.y + 16), "center")
        text(s, f"{'cả cây' if tp['complete'] else 'dựng tới'} {tp['max_d']}  ·  phím [ ]", font("segoeui", 11), MUTED,
             (bx + 66, a.y + 32), "center")
        ox, oy, k = v.x + c[0], v.y + c[1], c[2]
        kq = max(0.2, round(k * 40) / 40)
        cw, ch = M.cell_w, M.cell_h

        def P(x, y):
            return (ox + x * k, oy + y * k)

        st = {i: self.trace_status(tp["eid"][i], ev, tp) for i in t["pos"]}
        setclip(s, v)
        f_lab, f_and = font("segoeui", 13 * k, True), font("segoeui", 11 * k, True)
        for i, (x, y) in t["pos"].items():
            gs = tp["groups"][i]
            if nodes[i]["depth"] >= t["lim"] or not gs:
                continue
            e, r = tp["eid"][i], st[i]
            ory = y + ch / 2 + TREE_OR_DY
            or_col = GREEN if r == "plan" else RED if r == "fail" else ORANGE if e is not None and e in stack else TREE_GREY
            stat = [self.group_status(g, ev, tp) for g in gs]
            last = max((gi for gi, x_ in enumerate(stat) if x_ != "none"), default=-1)
            for gi, g in enumerate(gs):
                gx, gy = t["gpos"][(i, gi)]
                chosen = r == "plan" and gi == last
                col = GREEN if chosen else TREE_EDGE[stat[gi]]
                lw = 3 if chosen or stat[gi] == "active" else 2
                G.line(s, col, P(x, ory + TREE_OR_R), P(gx, gy - TREE_AND_RY), max(1.0, lw * k))
                for j in g["ids"]:
                    kx, ky = t["pos"][j]
                    quiet = st[j] in ("none", "skip", "wait")
                    jc = GREEN if chosen else shade(TREE_GREY, 0.8) if quiet else col
                    G.line(s, jc, P(gx, gy + TREE_AND_RY), P(kx, ky - ch / 2 - 2), max(1.0, (3 if chosen else 1.5) * k))
                mx = x + (gx - x) * 0.55
                my = ory + TREE_OR_R + (gy - TREE_AND_RY - ory - TREE_OR_R) * 0.55
                lab = str(g["act"])
                pw = tw(f_lab, lab) + 12 * k
                cx, cy = P(mx, my)
                pill = (cx - pw / 2, cy - 10 * k, pw, 20 * k)
                G.rect(s, (14, 20, 34), pill, border_radius=int(10 * k))
                G.rect(s, col, pill, 1, border_radius=int(10 * k))
                tcol = GREEN if chosen else MUTED if stat[gi] == "none" else mix(col, TEXT, 0.4)
                text(s, lab, f_lab, tcol, (cx, cy), "center")
                ax, ay = P(gx, gy)
                ell = (ax - TREE_AND_RX * k, ay - TREE_AND_RY * k, 2 * TREE_AND_RX * k, 2 * TREE_AND_RY * k)
                G.ellipse(s, shade(col, 0.22), ell)
                G.ellipse(s, col, ell, 2)
                text(s, "AND", f_and, col, (ax, ay), "center")
            G.line(s, or_col, P(x, y + ch / 2), P(x, ory - TREE_OR_R), max(1.0, 2 * k))
            ocx, ocy = P(x, ory)
            G.circle(s, or_col, (ocx, ocy), (TREE_OR_R + 1) * k)
            G.circle(s, shade(or_col, 0.22), (ocx, ocy), (TREE_OR_R - 1) * k)
            text(s, "OR", f_and, or_col, (ocx, ocy), "center")
            if r == "fail":
                text(s, "failure", font("segoeui", 12 * k, True), RED, (ocx + (TREE_OR_R + 6) * k, ocy), "midleft")
        pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 220)
        f_small, f_note = font("segoeui", 12 * k, True), font("segoeui", 12 * k)
        for i, (x, y) in t["pos"].items():
            cx, cy = P(x, y)
            if cx < v.x - 90 or cx > v.right + 90 or cy < v.y - 90 or cy > v.bottom + 90:
                continue
            n, sst, e = nodes[i], st[i], tp["eid"][i]
            quiet = sst in ("none", "wait", "skip")
            r = self.draw_card(s, n["state"], cx, cy, cw * kq, ch * kq, 1.0, 0.4 if sst == "skip" else 0.75 if quiet else 1.0)
            col, bw = TREE_CARD.get(sst, TREE_GREY), 1 if quiet else 2
            if e is not None and e in stack:
                col, bw = ORANGE, 2
            if e is not None and e == ev["child_eid"]:
                col, bw = CYAN, 3
            if e is not None and e == ev["node_eid"]:
                col, bw = mix(ORANGE, (255, 240, 200), pulse * 0.6), 3
                G.rect(s, shade(ORANGE, 0.45), r.inflate(10, 10), 2, border_radius=10)
            G.rect(s, col, r.inflate(2, 2), bw, border_radius=8)
            ly = cy + (ch / 2 + 6) * k
            al = 0.6 if quiet else 1.0
            if n["kind"] == "goal":
                text(s, "goal", f_lab, GOLD, (cx, ly), "midtop", alpha=al)
            elif n["kind"] == "loop":
                text(s, "loop", f_lab, RED, (cx, ly), "midtop", alpha=al)
            elif n["depth"] >= t["lim"] and n["kind"] in ("or", "open"):
                lab = "…" if n["kind"] == "open" else f"ẩn {'' if tp['complete'] else '≥'}{n['size']} nút"
                text(s, lab, f_small, GREEN if sst == "plan" else RED if sst == "fail" else MUTED, (cx, ly), "midtop")
            elif sst == "skip":
                if n["depth"] < t["lim"] and tp["groups"][i]:
                    text(s, "không xét", f_note, MUTED, (cx - (TREE_OR_R + 6) * k, cy + (ch / 2 + TREE_OR_DY) * k), "midright")
                else:
                    text(s, "không xét", f_note, MUTED, (cx, ly), "midtop")
        s.set_clip(None)
        sw, sh = t["w"] * k, t["h"] * k
        if sw > v.w + 2:
            p0, ln = self.tree_bar(-c[0] / sw * v.w, v.w * v.w / sw, v.w)
            G.rect(s, PANEL_L, (v.x + p0, v.bottom - 5, ln, 4), border_radius=2)
        if sh > v.h + 2:
            p0, ln = self.tree_bar(-c[1] / sh * v.h, v.h * v.h / sh, v.h)
            G.rect(s, PANEL_L, (v.right - 5, v.y + p0, 4, ln), border_radius=2)
        self.tree_footer(s, ev, a, tp)

    @staticmethod
    def tree_bar(pos, length, view):
        p0 = max(0.0, min(view - 8, pos))
        return p0, max(8.0, min(length, view - p0))

    def tree_footer(self, s, ev, a, tp):
        y, x = a.bottom - 26, a.x + 14
        vb = ev["verdict"]
        if vb:
            col, msg = VERDICT_COLOR[vb], VERDICT_TEXT[vb]
            f = font("segoeui", 13, True)
            w = tw(f, msg) + 22
            G.rect(s, shade(col, 0.28), (x, y - 2, w, 22), border_radius=11)
            G.rect(s, col, (x, y - 2, w, 22), 1, border_radius=11)
            text(s, msg, f, col, (x + w / 2, y + 9), "center")
            x += w + 14
        ne = ev["node_eid"]
        if tp is not None and ne is not None and self.session.rec.nodes[ne]["depth"] > self.tree_depth:
            d = self.session.rec.nodes[ne]["depth"]
            text(s, f"state đang xét ở độ sâu {d}, bị ẩn: bấm + để xem", font("segoeui", 13, True), ORANGE, (x, y + 9), "midleft")
            return
        hint, hf = "kéo: di chuyển · lăn chuột: phóng to", font("segoeui", 12)
        hx = a.right - 14 - tw(hf, hint) - 16
        for lab, col in TREE_LEGEND:
            if x + tw(hf, lab) + 20 > hx:
                break
            G.rect(s, col, (x, y + 2, 14, 14), 2, border_radius=4)
            text(s, lab, hf, MUTED, (x + 20, y + 9), "midleft")
            x += tw(hf, lab) + 34
        text(s, hint, hf, MUTED, (a.right - 14, y + 9), "midright")


VERDICT_COLOR = {None: CYAN, "goal": GOLD, "cycle": RED, "try": CYAN, "and_ok": GREEN, "next": ORANGE, "or_ok": GOLD,
                 "or_fail": RED, "sub_ok": GREEN, "sub_fail": RED, "and_fail": RED, "plan": GREEN, "done_plan": GOLD,
                 "new": GREEN, "same": RED, "b_better": GREEN, "b_worse": MUTED, "pick": GREEN, "stop": RED}
VERDICT_TEXT = {"goal": "ĐÍCH!", "cycle": "Lặp vòng → failure", "try": "Thử hành động này",
                "and_ok": "Mọi kết quả có kế hoạch", "next": "Thất bại → thử hành động khác",
                "or_ok": "Dùng được → [action, plan]", "or_fail": "Hết hành động → failure",
                "sub_ok": "Kết quả này có kế hoạch", "sub_fail": "Kết quả này: failure",
                "and_fail": "Hành động hỏng → failure", "plan": "Đủ kế hoạch cho mọi kết quả",
                "done_plan": "Có kế hoạch có điều kiện", "new": "Trạng thái mới → thêm",
                "same": "Đã có trong states → bỏ", "b_better": "Tốt hơn top → cập nhật",
                "b_worse": "Không hơn top → bỏ qua", "pick": "Chọn vào best", "stop": "Chưa tới đích → dừng"}
REJECTED = {"cycle", "next", "or_fail", "sub_fail", "and_fail", "same", "stop"}

NODE_STYLE = {"path": (GOLD, 3, 1.0), "current": (ORANGE, 3, 1.0), "stack": (BLUE, 2, 1.0), "best": (GREEN, 3, 1.0),
              "cand": (CYAN, 2, 1.0), "dead": (RED, 2, 0.5), "done": (DIM_BORDER, 1, 0.5), "other": (DIM_BORDER, 1, 1.0)}

VERDICT_ROOMY = dict(row_h=28, lamp_o=11, lamp_i=8, label_fs=13, tag_fs=15, label_x=46, tag_dx=18, bw=260, bh=34, bdy=62, banner_fs=17)
VERDICT_COMPACT = dict(row_h=22, lamp_o=9, lamp_i=6, label_fs=12, tag_fs=13, label_x=44, tag_dx=16, bw=240, bh=28, bdy=48, banner_fs=15)

PLAN_COLOR = {"do": CYAN, "if": MUTED, "goal": GOLD, "fail": RED}
OUT_MARK = {"ok": "có", "fail": "hỏng"}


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


class SearchScreen(TreeMixin):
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
        step = "Lời gọi kế" if self.kind == "andor" else "Vòng kế"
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
        if self.kind == "andor":
            self.tree_reset()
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
            if self.kind == "andor" and ss.show_plan:
                self.show_tree = False
        elif key == "tree":
            self.toggle_tree()
        elif key in ("tree_dec", "tree_inc"):
            self.change_tree_depth(1 if key == "tree_inc" else -1)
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
        self.update_table(dt, ev)
        if self.tree_on():
            self.update_tree(dt)
        top, bottom = ("stack", "outs") if self.kind == "andor" else ("beam", "pool")
        self.belt_q.update(list(ev[top]), L.q_x + M.q_w / 2, M.q_pitch, L.q_y + 60, anc["child"], M.q_max, dt)
        self.belt_e.update(list(ev[bottom]), L.q_x + M.e_pitch / 2, M.e_pitch, L.e_y + 36, anc["node"], M.e_max, dt)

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
        tree = self.tree_on()
        if self.kind == "andor" and ss.show_plan:
            self.draw_plan(s)
        elif not tree:
            self.draw_table(s, ev, p)
        if tree:
            self.draw_tree(s, ev)
        if self.kind == "andor":
            self.draw_or_stack(s, ev)
            self.draw_outcomes(s, ev)
        else:
            self.draw_beam_states(s, ev)
            self.draw_pool(s, ev)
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
        nd = self.session.rec.nodes[eid]
        return nd["action"] if self.kind == "andor" else nd["value"]

    def node_badge(self, s, r, eid):
        self.badge(s, r, self.node_value(eid))

    def node_label(self, ev):
        if self.kind == "andor":
            return f"độ sâu {ev['node_depth']}"
        return f"VALUE = {fmt(ev['node_val'])}"

    def child_label(self, ev):
        if not ev["child"]:
            return None
        if self.kind == "andor":
            e = ev["child_eid"]
            if e is None:
                return None
            nd = self.session.rec.nodes[e]
            return f"kết quả {nd['k'] + 1}/{nd['n']}"
        return f"VALUE = {fmt(ev['child_val'])}"

    def node_title(self, ev):
        return ev["node_title"]

    def child_title(self, ev):
        return ev["child_title"]

    def child_rejected(self, ev):
        return bool(ev["child"]) and ev["verdict"] in REJECTED

    def chips(self, ev):
        if self.kind == "andor":
            return [("OR_SEARCH", ev["ors"], ACCENT), ("path", len(ev["stack"]), ORANGE), ("Độ sâu", ev["node_depth"], GOLD),
                    ("Nút sinh ra", ev["tn"], CYAN)]
        return [("Vòng", ev["round"], ACCENT), ("k", self.session.rec.k, ORANGE), ("VALUE tốt nhất", fmt(ev["best_val"]), GOLD),
                ("Nút sinh ra", ev["tn"], CYAN)]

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
        cont = pygame.Rect(494, 10, 90 * len(ALGO_ORDER) + 12, 64)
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
        if self.kind == "beam":
            return f"Vòng {int(d)}: k trạng thái" if d == int(d) else f"Vòng {int(d)}: successors"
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

        if self.kind == "andor":
            for e in self.anim_tab:
                par = nodes[e]["parent"]
                if par is not None and par in self.anim_tab:
                    hot = e in ev["stack"] and par in ev["stack"]
                    G.line(s, shade(ORANGE, 0.8) if hot else DIM_BORDER, center(par), center(e), 2 if hot else 1)
        else:
            for e in ev["pool"]:
                par = nodes[e]["parent"]
                if par is not None and par in self.anim_tab and e in self.anim_tab:
                    G.line(s, shade(CYAN, 0.45), center(par), center(e), 1)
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
        if ev["path"] and self.kind == "beam":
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

    def belt_box(self, y, left, right):
        L, M = self.LAYOUT, self.M
        belt = pygame.Rect(L.q_x - 8, y + 28, M.q_max * M.q_pitch + 2, 64)
        G.rect(self.canvas, (14, 20, 34), belt, border_radius=10)
        text(self.canvas, left, font("segoeui", 12, True), GREEN, (belt.x + 4, y + 8))
        text(self.canvas, right, font("segoeui", 12), MUTED, (belt.right - 4, y + 8), "topright")
        return belt

    def draw_or_stack(self, s, ev):
        L, M, rec = self.LAYOUT, self.M, self.session.rec
        nodes, st = rec.nodes, ev["stack"]
        self.strip(s, L.q_y, 100, "PATH", ACCENT, "OR_SEARCH", f"{len(st)} trạng thái", True)
        belt = self.belt_box(L.q_y, "ĐÁY: trạng thái đầu  ·  góc = hành động dẫn tới", "ĐỈNH: OR_SEARCH đang chạy")
        top = st[-1] if st else None
        self.draw_belt_cards(s, self.belt_q, (M.q_w, M.q_h), lambda e: nodes[e]["state"],
                             lambda e: (ORANGE, 3) if e == top else (BLUE, 2), lambda e: nodes[e]["action"],
                             belt.inflate(-4, 8))
        if not st:
            msg = "trống: AND_OR_SEARCH đã trả về kết quả" if ev["kind"] == "done" else "trống: chưa gọi OR_SEARCH"
            text(s, msg, font("segoeui", 13), MUTED, belt.center, "center")
        extra = len(st) - M.q_max
        if extra > 0:
            text(s, f"+{extra}", font("segoeui", 15, True), MUTED, (belt.right + 4, L.q_y + 48))
        if ev["kind"] == "done":
            plan = rec.plan
            if plan == failure:
                head = ("failure", RED)
            elif len(plan) == 0:
                head = ("empty_plan", GOLD)
            else:
                head = ("kế hoạch có điều kiện", GOLD)
            sub = "bấm \"Xem kế hoạch\" (phím V)" if plan != failure and len(plan) > 0 else model_text(rec.model)
            title, lines = "KẾT QUẢ", [(head[0], 18, head[1]), (sub, 12, MUTED)]
        else:
            title, lines = "MÔI TRƯỜNG", [(f"{ev['ors']} lời gọi OR_SEARCH", 18, TEXT), (model_text(rec.model), 12, MUTED)]
        self.info_box(s, belt.right + 30, L.q_y + 10, L.W - 12 - belt.right - 44, 80, title, lines)

    def draw_outcomes(self, s, ev):
        L, M, nodes = self.LAYOUT, self.M, self.session.rec.nodes
        outs, marks = ev["outs"], ev["outs_st"]
        act = nodes[outs[0]]["action"] if outs else None
        self.strip(s, L.e_y, 72, "KẾT QUẢ", CYAN, f"của «{act}»" if act else "của hành động", f"{len(outs)} trạng thái")
        clip_rect = pygame.Rect(L.q_x - 8, L.e_y + 4, L.W - L.q_x - 12, 64)
        idx = {e: i for i, e in enumerate(outs)}

        def style(e):
            mark = marks[idx[e]] if e in idx else None
            if mark == "ok":
                return GREEN, 3
            if mark == "fail":
                return RED, 3
            if e == ev["child_eid"]:
                return CYAN, 3
            return BLUE, 2

        def badge(e):
            if e not in idx:
                return None
            return OUT_MARK.get(marks[idx[e]], "?")

        self.draw_belt_cards(s, self.belt_e, (M.e_w, M.e_h), lambda e: nodes[e]["state"], style, badge, clip_rect)
        if not outs:
            text(s, "chưa gọi AND_SEARCH (chưa thử hành động nào)", font("segoeui", 13), MUTED, (L.q_x, L.e_y + 36), "midleft")
        else:
            text(s, "AND: cần kế hoạch cho TẤT CẢ kết quả  ·  xanh = có, đỏ = hỏng", font("segoeui", 12, True), MUTED,
                 (L.W - 26, L.e_y + 10), "topright")

    def draw_beam_states(self, s, ev):
        L, M, rec = self.LAYOUT, self.M, self.session.rec
        nodes = rec.nodes
        self.strip(s, L.q_y, 100, "STATES", ACCENT, f"k = {rec.k}", f"vòng {ev['round']}", True)
        belt = self.belt_box(L.q_y, "k trạng thái đang giữ  ·  góc = VALUE", "viền cam = state đang xét")

        def style(e):
            if e == ev["node_eid"]:
                return ORANGE, 3
            if e in ev["path"]:
                return GOLD, 3
            return BLUE, 2

        self.draw_belt_cards(s, self.belt_q, (M.q_w, M.q_h), lambda e: nodes[e]["state"], style,
                             lambda e: nodes[e]["value"], belt.inflate(-4, 8))
        if not ev["beam"]:
            text(s, "chưa có: đang sinh trạng thái ngẫu nhiên", font("segoeui", 13), MUTED, (L.q_x, L.q_y + 60), "midleft")
        if ev["kind"] == "done":
            ok = rec.found is not None
            title = "KẾT QUẢ"
            lines = [(f"tới đích ở vòng {ev['round']}" if ok else "chưa tới đích", 16, GOLD if ok else RED),
                     (f"seed {rec.seed}", 12, MUTED)]
        else:
            title = "VÒNG LẶP"
            lines = [(f"loops = {ev['round']}", 18, TEXT), (f"max_loops = {MAX_LOOPS} · seed {rec.seed}", 12, MUTED)]
        self.info_box(s, belt.right + 30, L.q_y + 10, L.W - 12 - belt.right - 44, 80, title, lines)

    def draw_pool(self, s, ev):
        L, M, rec = self.LAYOUT, self.M, self.session.rec
        nodes, pool, picked = rec.nodes, ev["pool"], ev["picked"]
        self.strip(s, L.e_y, 72, "SUCCESSORS", CYAN, "all_successors", f"{len(pool)} trạng thái")
        clip_rect = pygame.Rect(L.q_x - 8, L.e_y + 4, L.W - L.q_x - 12, 64)

        def style(e):
            if e in picked:
                return GREEN, 3
            if e == ev["child_eid"]:
                return CYAN, 3
            if e == ev["node_eid"]:
                return ORANGE, 3
            return BLUE, 2

        self.draw_belt_cards(s, self.belt_e, (M.e_w, M.e_h), lambda e: nodes[e]["state"], style,
                             lambda e: nodes[e]["value"], clip_rect)
        if not pool:
            text(s, "chưa gom hàng xóm", font("segoeui", 13), MUTED, (L.q_x, L.e_y + 36), "midleft")
        else:
            text(s, f"k_best: đã chọn {len(picked)}/{rec.k} (viền xanh lá)", font("segoeui", 12, True), GREEN,
                 (L.W - 26, L.e_y + 10), "topright")

    def draw_plan(self, s):
        tab, rec = self.LAYOUT.tab, self.session.rec
        panel(s, tab, "kế hoạch có điều kiện  (in như notebook)", GOLD)
        lines = rec.lines
        room = tab.h - 76
        one = room / max(1, len(lines)) >= 15
        lh = min(22, room / max(1, len(lines))) if one else 15
        size = max(12, min(15, int(lh - 4))) if one else 11
        rows = max(1, int(room // lh))
        cols = math.ceil(len(lines) / rows)
        col_w = (tab.w - 24) / cols
        step = 16 if one else 11
        for c in range(1, cols):
            x = tab.x + 12 + c * col_w - 6
            G.line(s, PANEL_L, (x, tab.y + 40), (x, tab.y + 40 + rows * lh))
        for i, (ind, kind, label) in enumerate(lines):
            x = tab.x + 22 + (i // rows) * col_w + ind * step
            y = tab.y + 44 + (i % rows) * lh
            if ind:
                G.line(s, DIM_BORDER, (x - step + 7, y - 2), (x - step + 7, y + lh - 4))
            text(s, label, font("consolas", size, kind == "do"), PLAN_COLOR[kind], (x, y))
        text(s, f"môi trường: {model_text(rec.model)}", font("segoeui", 12), MUTED, (tab.x + 18, tab.bottom - 26))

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
                if self.kind == "andor":
                    b.label = "Ẩn kế hoạch" if ss.show_plan else ss.info["replay"]
                else:
                    b.label = L.replay_stop if ss.replay else ss.info["replay"]
            b.active = ((b.key == "play" and player.playing) or b.key == f"p{ss.preset}"
                        or (b.key == "replay" and (ss.replay is not None or ss.show_plan)))
            b.draw(s, self.mouse)
        for b in self.tree_buttons():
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
                pygame.K_TAB: "next_algo", pygame.K_o: "algo:andor", pygame.K_k: "algo:beam", pygame.K_c: "tree",
                pygame.K_LEFTBRACKET: "tree_dec", pygame.K_RIGHTBRACKET: "tree_inc"}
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
        for b in self.tree_buttons() + self.buttons:
            if b.rect.collidepoint(m):
                self.press(b.key)
                return
        if self.tree_press(m):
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
                elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                    self.tree_drag = None
                elif e.type == pygame.MOUSEMOTION and self.tree_drag is not None:
                    self.tree_move(self.to_canvas(e.pos))
                elif e.type == pygame.MOUSEWHEEL and e.y:
                    self.tree_wheel(self.mouse, e.y > 0)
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
    CAPTION = "Robot hút bụi nhiều phòng - AND-OR Search / Local Beam Search"
    TABLE_TITLES = {"andor": "bảng nút theo độ sâu  (mỗi thẻ = [vị trí robot, các phòng], góc thẻ = hành động dẫn tới)",
                    "beam": "từng vòng: k trạng thái, rồi successors  (mỗi thẻ = [vị trí robot, các phòng], góc thẻ = VALUE)"}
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
        room = L.W - 24 - L.q_x - 40 - 300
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
        nc.draw(s, self.node_title(ev), ORANGE, ev["node_state"])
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
