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
    def __init__(self, state, parent=None, action=None):
        self.state = state
        self.parent = parent
        self.action = action


def is_goal(problem, belief):
    for state in belief:
        if state != problem.goal_condition:
            return False
    return True


def Queue():
    return []


def enqueue(queue, node):
    queue.append(node)


def is_empty(queue):
    return len(queue) == 0


def dequeue(queue):
    if is_empty(queue):
        return None
    node = queue[0]
    del queue[0]
    return node


def Stack():
    return []


def push(stack, node):
    stack.append(node)


def pop(stack):
    if is_empty(stack):
        return None
    node = stack[-1]
    del stack[-1]
    return node


def apply_action(belief, action, result):
    new_states = []
    for state in belief:
        new_state = result(state, action)
        if new_state not in new_states:
            new_states.append(new_state)
    new_states.sort()
    return tuple(new_states)


def child_node(problem, parent, action):
    new_belief = apply_action(parent.state, action, problem.result)
    return Node(state=new_belief, parent=parent, action=action)


def solution(node):
    beliefs = []
    actions = []
    while node is not None:
        beliefs.append(node.state)
        actions.append(node.action)
        node = node.parent
    beliefs.reverse()
    actions.reverse()
    return beliefs, actions


class Problem:
    def __init__(self, initial_state, goal_condition, actions, result):
        self.initial_state = initial_state
        self.goal_condition = goal_condition
        self.actions = actions
        self.result = result


def BFS(problem):
    node = Node(problem.initial_state)
    if is_goal(problem, node.state):
        return solution(node)
    frontier = Queue()
    enqueue(frontier, node)
    explored = []
    while not is_empty(frontier):
        node = dequeue(frontier)
        explored.append(node.state)
        for action in problem.actions(node.state):
            child = child_node(problem, node, action)

            in_frontier = False
            for n in frontier:
                if n.state == child.state:
                    in_frontier = True

            if child.state not in explored and not in_frontier:
                if is_goal(problem, child.state):
                    return solution(child)
                enqueue(frontier, child)
    return None


def DFS(problem):
    node = Node(problem.initial_state)
    if is_goal(problem, node.state):
        return solution(node)
    frontier = Stack()
    push(frontier, node)
    explored = []
    while not is_empty(frontier):
        node = pop(frontier)
        explored.append(node.state)
        for action in reversed(problem.actions(node.state)):
            child = child_node(problem, node, action)

            in_frontier = False
            for n in frontier:
                if n.state == child.state:
                    in_frontier = True

            if child.state not in explored and not in_frontier:
                if is_goal(problem, child.state):
                    return solution(child)
                push(frontier, child)
    return None


def in_ket_qua(result, print_belief):
    if result is None:
        print("Không tìm thấy lời giải")
        return
    beliefs, actions = result
    for i in range(len(beliefs)):
        if i == 0:
            print("Bước 0 - belief ban đầu")
        else:
            print("Bước", i, "- hành động:", actions[i])
        print_belief(beliefs[i])
    print("Số bước:", len(beliefs) - 1)
    print("Kế hoạch:", " -> ".join(actions[1:]))
    print()


def chi_so_phong(vi_tri):
    return ord(vi_tri) - ord("A") + 1


def ten_phong(k):
    return chr(ord("A") + k - 1)


def actions_vacuum(belief):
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


def print_belief_vacuum(belief):
    texts = []
    for state in belief:
        texts.append("(" + ",".join(state) + ")")
    print("{" + ", ".join(texts) + "}")
    print()


GOAL_STATE = ("B", "C", "C")


def all_states(n):
    states = []
    for k in range(1, n + 1):
        for mask in range(2 ** n):
            states.append((ten_phong(k),) + tuple("D" if mask >> (n - 1 - i) & 1 else "C" for i in range(n)))
    return states


PERCEPTS = {
    "dirty": ("Thấy phòng đang đứng BẨN", lambda s: s[chi_so_phong(s[0])] == "D"),
    "clean": ("Thấy phòng đang đứng SẠCH", lambda s: s[chi_so_phong(s[0])] == "C"),
    "at_a": ("Biết robot ở phòng A, không thấy bụi", lambda s: s[0] == "A"),
}


def percept_belief(n, percept):
    return tuple(s for s in all_states(n) if PERCEPTS[percept][1](s))


PRESETS = {
    "sensorless": [
        ("2 phòng", tuple(all_states(2)), GOAL_STATE, "Không biết robot ở đâu, phòng nào bẩn: 8 trạng thái."),
        ("3 phòng", tuple(all_states(3)), ("C", "C", "C", "C"), "Không biết gì: 3 × 2³ = 24 trạng thái."),
    ],
    "partial": [
        ("thấy bẩn", percept_belief(2, "dirty"), GOAL_STATE, PERCEPTS["dirty"][0] + ": 4 trạng thái khớp."),
        ("thấy sạch", percept_belief(2, "clean"), GOAL_STATE, PERCEPTS["clean"][0] + ": 4 trạng thái khớp."),
        ("3 phòng", percept_belief(3, "dirty"), ("C", "C", "C", "C"), PERCEPTS["dirty"][0] + ": 12 trạng thái khớp."),
    ],
}


def make_belief(states):
    out = []
    for s in states:
        s = tuple(s)
        if s not in out:
            out.append(s)
    out.sort()
    return tuple(out)


def make_problem(initial_belief, goal_state=GOAL_STATE):
    return Problem(make_belief(initial_belief), tuple(goal_state), actions_vacuum, result_vacuum)


def random_belief(env):
    n = random.randint(2, 3)
    goal = (ten_phong(random.randint(1, n)),) + ("C",) * n
    if env == "sensorless":
        return tuple(all_states(n)), goal, f"Không biết gì: {n} × 2^{n} = {n * 2 ** n} trạng thái."
    key = random.choice(list(PERCEPTS))
    init = percept_belief(n, key)
    return init, goal, f"{PERCEPTS[key][0]}: {len(init)} trạng thái khớp."


MO_TA = {"Suck": "hút bụi phòng robot đang đứng", "Left": "robot sang phòng bên trái",
         "Right": "robot sang phòng bên phải"}


def describe_action(action):
    return MO_TA[action] + " ở từng trạng thái"


def console_demo():
    for env in ENV_ORDER:
        print("=====", ENV_INFO[env]["name"], "(" + ENV_INFO[env]["en"] + ") =====")
        _, initial, goal, note = PRESETS[env][0]
        print(note)
        problem = make_problem(initial, goal)
        print("Vacuum - BFS")
        in_ket_qua(BFS(problem), print_belief_vacuum)
        print("Vacuum - DFS")
        in_ket_qua(DFS(problem), print_belief_vacuum)


ALGO_ORDER = ["bfs", "dfs"]
DEFAULT_ALGO = "bfs"
ENV_ORDER = ["sensorless", "partial"]

ALGO_INFO = {
    "bfs": dict(key="bfs", name="BFS", full="Breadth-First Search", l1="Theo chiều rộng", fn=BFS, stack=False,
                ds="hàng đợi", color=(90, 200, 255), limit=400),
    "dfs": dict(key="dfs", name="DFS", full="Depth-First Search", l1="Theo chiều sâu", fn=DFS, stack=True,
                ds="ngăn xếp", color=(255, 140, 190), limit=400),
}

ENV_INFO = {
    "sensorless": dict(name="Không cảm biến", en="sensorless", color=(190, 150, 255)),
    "partial": dict(name="Quan sát một phần", en="partially observable", color=(120, 220, 170)),
}

LINE_ROLES = [
    ("make_root", r"^node = Node\(problem\.initial_state\)$"),
    ("goal_root", r"^if is_goal\(problem, node\.state\):$"),
    ("return_root", r"^return solution\(node\)$"),
    ("new_frontier", r"^frontier = \w+\(\)$"),
    ("add_root", r"^\w+\(frontier, node\)$"),
    ("new_explored", r"^explored = \[\]$"),
    ("loop", r"^while not is_empty\(frontier\):$"),
    ("take", r"^node = \w+\(frontier\)$"),
    ("mark", r"^explored\.append\(node\.state\)$"),
    ("for_action", r"^for action in .*:$"),
    ("make_child", r"^child = child_node\(problem, node, action\)$"),
    ("flag_false", r"^in_frontier = False$"),
    ("scan", r"^for n in frontier:$"),
    ("compare", r"^if n\.state == child\.state:$"),
    ("flag_true", r"^in_frontier = True$"),
    ("check", r"^if child\.state not in explored and not in_frontier:$"),
    ("goal_child", r"^if is_goal\(problem, child\.state\):$"),
    ("return_child", r"^return solution\(child\)$"),
    ("add_child", r"^\w+\(frontier, child\)$"),
    ("return_none", r"^return None$"),
]


def role_of(line):
    text = line.strip()
    for role, pattern in LINE_ROLES:
        if re.match(pattern, text):
            return role
    return None


def source_of(fn):
    lines, first = inspect.getsourcelines(fn)
    return [ln.rstrip("\n") for ln in lines], first


CODE, ROLES, FIRST_LINE, NODE_LINE = {}, {}, {}, {}
for _key in ALGO_ORDER:
    CODE[_key], FIRST_LINE[_key] = source_of(ALGO_INFO[_key]["fn"])
    ROLES[_key] = [role_of(ln) for ln in CODE[_key]]
    NODE_LINE[_key] = ROLES[_key].index("take")

DURATION = {"make_root": 1.0, "goal_root": 0.7, "return_root": 1.5, "new_frontier": 0.5, "add_root": 0.9,
            "new_explored": 0.5, "loop": 0.4, "take": 1.0, "mark": 0.7, "for_action": 0.6, "make_child": 1.3,
            "flag_false": 0.35, "compare": 0.7, "flag_true": 0.5, "check": 1.0, "goal_child": 0.6,
            "return_child": 2.4, "add_child": 0.95, "return_none": 1.2}


def step_duration(role, c):
    if role in ("goal_root", "goal_child") and c["is_goal"]:
        return 1.0
    if role == "scan":
        return 0.5 + min(c["frontier_len"], 24) * 0.035
    return DURATION.get(role, 0.6)


def actions_text(acts):
    return " → ".join(acts) if len(acts) <= 12 else " → ".join(acts[:10]) + " → …"


def belief_caption(role, c):
    stack, ds, call = c["stack"], c["ds"], c["call"]
    if role == "make_root":
        return (f"node = Node(initial_state): nút gốc là belief ban đầu gồm {c['node_size']} trạng thái "
                "(tác tử chưa biết mình đang ở trạng thái nào).")
    if role in ("goal_root", "goal_child"):
        who = "node.state" if role == "goal_root" else "child.state"
        if c["is_goal"]:
            return f"is_goal(problem, {who}): ĐÚNG, mọi trạng thái trong belief đều là đích → chắc chắn đã tới đích!"
        return f"is_goal(problem, {who})? Chưa: belief vẫn còn trạng thái khác đích."
    if role == "return_root":
        return "return solution(node): belief ban đầu đã là đích, kế hoạch rỗng."
    if role == "new_frontier":
        return f"frontier = {call}(): tạo {ds} rỗng ({'vào sau ra trước' if stack else 'vào trước ra trước'})."
    if role == "add_root":
        return f"{call}(frontier, node): {'đặt' if stack else 'bỏ'} belief gốc vào {ds}."
    if role == "new_explored":
        return "explored = []: danh sách các belief đã mở, ban đầu rỗng."
    if role == "loop":
        return f"while not is_empty(frontier): {ds} còn {c['frontier_len']} belief → lặp."
    if role == "take":
        where = "ĐỈNH ngăn xếp (vào sau, ra trước)" if stack else "ĐẦU hàng đợi (vào trước, ra trước)"
        return f"{call}(frontier): lấy belief ở {where}; belief này có {c['node_size']} trạng thái."
    if role == "mark":
        return "explored.append(node.state): đánh dấu belief này đã được mở."
    if role == "for_action":
        loop = "reversed(problem.actions(...))" if stack else "problem.actions(...)"
        return (f"for action in {loop}: thử «{c['action']}». Không biết đang ở trạng thái nào nên "
                "lúc nào cũng thử đủ mọi hành động.")
    if role == "make_child":
        return (f"child_node(problem, node, «{c['action']}»): apply_action {c['describe']}, gộp trạng thái trùng "
                f"→ belief con còn {c['child_size']} trạng thái (trước là {c['node_size']}).")
    if role == "flag_false":
        return f"in_frontier = False: giả sử belief con chưa có trong {ds}."
    if role == "scan":
        if c["frontier_len"] == 0:
            return f"for n in frontier: {ds} đang rỗng, không có gì để so."
        return f"for n in frontier: so belief con với từng belief đang chờ trong {ds}."
    if role == "compare":
        return "n.state == child.state: TRÙNG với một belief đang chờ!"
    if role == "flag_true":
        return "in_frontier = True: belief con đã có trong frontier."
    if role == "check":
        head = "if child.state not in explored and not in_frontier: "
        if c["in_explored"]:
            return head + "belief này đã nằm trong explored → BỎ."
        if c["in_frontier"]:
            return head + "belief này đang chờ trong frontier → BỎ."
        return head + f"chưa mở và chưa có trong {ds} → belief MỚI, xét tiếp."
    if role == "return_child":
        acts = c["solution"]
        return (f"return solution(child): kế hoạch {len(acts)} bước, làm theo thì chắc chắn tới đích "
                "dù ban đầu ở trạng thái nào: " + actions_text(acts))
    if role == "add_child":
        if stack:
            return f"{call}(frontier, child): đặt belief con lên ĐỈNH ngăn xếp (sẽ được mở ngay sau)."
        return f"{call}(frontier, child): bỏ belief con vào CUỐI hàng đợi."
    if role == "return_none":
        return f"return None: {ds} cạn, không có kế hoạch nào chắc chắn tới đích."
    return c["line"].strip()


class BeliefRecorder:
    KIND = {"return_child": "done", "return_root": "done", "return_none": "done", "scan": "scan"}

    def __init__(self, problem, info):
        self.problem, self.info = problem, info
        key = info["key"]
        self.fn = info["fn"]
        self.code, self.roles, self.first = CODE[key], ROLES[key], FIRST_LINE[key]
        self.init, self.goal = problem.initial_state, problem.goal_condition
        self.nodes, self.events = [], []
        self.solution, self.path, self.result = [], (), None
        self._eid, self._keep = {}, []
        self.frontier, self.explored = [], []
        self.node_state, self.node_eid, self.node_depth = self.init, None, 0
        self.ckey = 0
        self.scanned = None
        self.reset_view()
        self._run()

    def reset_view(self):
        self.act = None
        self.child = None
        self.child_eid = None
        self.gate = [None, None]
        self.verdict = None
        self.match = None
        self.scan_match = None

    def add_node(self, node):
        parent = None if node.parent is None else self._eid[id(node.parent)]
        depth = 0 if parent is None else self.nodes[parent]["depth"] + 1
        self.nodes.append(dict(state=node.state, parent=parent, action=node.action, depth=depth))
        eid = len(self.nodes) - 1
        self._eid[id(node)] = eid
        self._keep.append(node)
        return eid

    def chain(self, eid):
        out = []
        while eid is not None:
            out.append(eid)
            eid = self.nodes[eid]["parent"]
        out.reverse()
        return tuple(out), [self.nodes[e]["action"] for e in out[1:]]

    def emit(self, idx, role, extra):
        line = self.code[idx]
        m = re.search(r"(\w+)\(", line)
        c = dict(line=line, call=m.group(1) if m else "", frontier_len=len(self.frontier), action=self.act,
                 solution=self.solution, is_goal=False, in_explored=False, in_frontier=False,
                 stack=self.info["stack"], ds=self.info["ds"], node_size=len(self.node_state),
                 child_size=None if self.child is None else len(self.child[0]), describe="")
        c.update(extra)
        self.events.append(dict(
            line=idx, cap=belief_caption(role, c), dur=step_duration(role, c), kind=self.KIND.get(role, "n"),
            act=self.act, child=self.child, child_eid=self.child_eid,
            frontier=tuple(self.frontier), explored=tuple(self.explored), tn=len(self.nodes),
            gate=tuple(self.gate), verdict=self.verdict, match=self.match, scan_match=self.scan_match,
            node_state=self.node_state, node_eid=self.node_eid, node_depth=self.node_depth, path=self.path))

    def _run(self):
        target = self.fn.__code__
        pending = [None, None]

        def local(frame, event, arg):
            if event == "line":
                idx = frame.f_lineno - self.first
                role = self.roles[idx]
                if pending[0] is not None:
                    self._finish(pending[0], pending[1], role, frame.f_locals)
                pending[0], pending[1] = idx, role
            elif event == "return" and pending[0] is not None:
                self._finish(pending[0], pending[1], None, frame.f_locals)
                pending[0] = None
            return local

        def on_call(frame, event, arg):
            return local if frame.f_code is target else None

        old = sys.gettrace()
        sys.settrace(on_call)
        try:
            self.result = self.fn(self.problem)
        finally:
            sys.settrace(old)

    def _sync_frontier(self, L):
        if "frontier" in L:
            self.frontier = [self._eid[id(n)] for n in L["frontier"]]

    def _finish(self, idx, role, next_role, L):
        if role == "make_root":
            eid = self.add_node(L["node"])
            self.node_state, self.node_eid, self.node_depth = L["node"].state, eid, 0
            self.emit(idx, role, {})
        elif role == "goal_root":
            goal = is_goal(self.problem, L["node"].state)
            if goal:
                self.verdict = "goal"
                self.path, self.solution = self.chain(self._eid[id(L["node"])])
            self.emit(idx, role, {"is_goal": goal})
        elif role == "add_root":
            self._sync_frontier(L)
            self.emit(idx, role, {})
        elif role == "loop":
            if next_role == "return_none":
                return
            self.reset_view()
            self._sync_frontier(L)
            self.emit(idx, role, {})
        elif role == "take":
            eid = self._eid[id(L["node"])]
            self.node_state, self.node_eid, self.node_depth = L["node"].state, eid, self.nodes[eid]["depth"]
            self._sync_frontier(L)
            self.emit(idx, role, {})
        elif role == "mark":
            self.explored.append(self._eid[id(L["node"])])
            self.emit(idx, role, {})
        elif role == "for_action":
            if next_role != "make_child":
                return
            self.reset_view()
            self.act = L["action"]
            self.emit(idx, role, {})
        elif role == "make_child":
            self.ckey += 1
            self.child = (L["child"].state, self._eid[id(L["node"])], self.ckey)
            self.emit(idx, role, {"describe": describe_action(L["action"])})
        elif role == "scan":
            if self.scanned == self.ckey:
                return
            self.scanned = self.ckey
            self._sync_frontier(L)
            state = L["child"].state
            hit = [e for e in self.frontier if self.nodes[e]["state"] == state]
            self.scan_match = hit[0] if hit else None
            self.emit(idx, role, {})
        elif role == "compare":
            if next_role != "flag_true":
                return
            self.match = self.scan_match
            self.emit(idx, role, {})
        elif role == "flag_true":
            self.gate[1] = True
            self.emit(idx, role, {})
        elif role == "check":
            in_explored = L["child"].state in L["explored"]
            in_frontier = L["in_frontier"]
            self.gate[0], self.gate[1] = in_explored, in_frontier
            self.verdict = "dup" if in_explored or in_frontier else "ok"
            self.emit(idx, role, {"in_explored": in_explored, "in_frontier": in_frontier})
        elif role == "goal_child":
            goal = is_goal(self.problem, L["child"].state)
            if goal:
                self.verdict = "goal"
                self.child_eid = self.add_node(L["child"])
                self.path, self.solution = self.chain(self.child_eid)
            self.emit(idx, role, {"is_goal": goal})
        elif role == "add_child":
            self.child_eid = self.add_node(L["child"])
            self._sync_frontier(L)
            self.verdict = "queued"
            self.emit(idx, role, {})
        elif role == "return_none":
            self.reset_view()
            self.emit(idx, role, {})
        else:
            self.emit(idx, role, {})


class _TooBig(Exception):
    pass


def quick(problem, fn, cap):
    opened = 0

    def counting_actions(belief):
        nonlocal opened
        opened += 1
        if opened > cap:
            raise _TooBig
        return problem.actions(belief)

    counted = Problem(problem.initial_state, problem.goal_condition, counting_actions, problem.result)
    try:
        result = fn(counted)
    except _TooBig:
        return None
    if result is None:
        return None
    return len(result[0]) - 1, opened


def feasible(algo, problem):
    info = ALGO_INFO[algo]
    return quick(problem, info["fn"], info["limit"])


def random_initial(algo, env, tries=80):
    for _ in range(tries):
        init, goal, note = random_belief(env)
        st = feasible(algo, make_problem(init, goal))
        if st is not None and st[0] >= 1:
            return init, goal, note
    _, init, goal, note = PRESETS[env][0]
    return init, goal, note


SPEEDS = [0.25, 0.5, 1, 2, 4, 8, 16]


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
    def __init__(self, beliefs, actions, step, max_speed, hold):
        self.beliefs = beliefs
        self.actions = actions
        self.step = step
        self.max_speed = max_speed
        self.hold = hold
        self.t = 0.0
        self.k = 0
        self.finished = False

    @property
    def n(self):
        return len(self.beliefs) - 1

    @property
    def belief(self):
        return self.beliefs[self.k]

    @property
    def action(self):
        return self.actions[self.k - 1] if self.k >= 1 else None

    def advance(self, dt, speed):
        self.t += dt * min(self.max_speed, max(1.0, speed))
        self.k = min(self.n, int(self.t / self.step))
        if self.k >= self.n and self.t > self.n * self.step + self.hold:
            self.finished = True


class BeliefSession:
    REPLAY_STEP = 1.1
    REPLAY_MAX_SPEED = 8.0
    REPLAY_HOLD = 1.8

    def __init__(self):
        self.preset = -1
        self.notice = None
        self.player = None
        self.replay = None
        self.env = ENV_ORDER[0]
        self.note = ""
        self.select(DEFAULT_ALGO)
        self.load_preset(0)

    def select(self, algo):
        self.algo = algo
        self.info = ALGO_INFO[algo]
        self.code = CODE[algo]
        self.node_line = NODE_LINE[algo]

    @property
    def presets(self):
        return PRESETS[self.env]

    @property
    def env_info(self):
        return ENV_INFO[self.env]

    def set_algo(self, algo):
        if algo == self.algo:
            return False
        self.select(algo)
        if self.preset >= 0:
            self.load_preset(self.preset)
        elif feasible(algo, make_problem(self.init, self.goal)) is not None:
            self.load(self.init, self.goal, self.note)
        else:
            self.notice = f"Belief đang dùng quá lớn để {self.info['name']} trình chiếu: chuyển sang bài mẫu đầu tiên."
            self.load_preset(0)
        return True

    def set_env(self, env):
        if env == self.env:
            return False
        self.env = env
        self.load_preset(0)
        return True

    def next_algo(self):
        return ALGO_ORDER[(ALGO_ORDER.index(self.algo) + 1) % len(ALGO_ORDER)]

    def next_env(self):
        return ENV_ORDER[(ENV_ORDER.index(self.env) + 1) % len(ENV_ORDER)]

    def load(self, init, goal, note):
        speed_i = self.player.speed_i if self.player else 2
        self.problem = make_problem(init, goal)
        self.init, self.goal, self.note = self.problem.initial_state, self.problem.goal_condition, note
        self.rec = BeliefRecorder(self.problem, self.info)
        self.player = Player(self.rec.events, self.node_line)
        self.player.speed_i = speed_i
        self.replay = None

    def load_preset(self, i):
        _, init, goal, note = self.presets[i]
        self.preset = i
        self.load(init, goal, note)

    def load_random(self):
        init, goal, note = random_initial(self.algo, self.env)
        self.preset = -1
        self.load(init, goal, note)

    @property
    def ev(self):
        return self.player.current

    def node_status(self, eid):
        ev = self.ev
        if ev["path"] and eid in ev["path"]:
            return "path"
        if eid == ev["node_eid"]:
            return "current"
        if eid in ev["explored"]:
            return "explored"
        if eid in ev["frontier"]:
            return "frontier"
        return "other"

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
        if self.rec.result is None:
            self.notice = f"Chưa có kế hoạch để chạy: {self.info['name']} không tìm thấy lời giải."
            return
        self.player.playing = False
        self.player.seek(self.player.last)
        beliefs, actions = self.rec.result
        self.replay = SolutionReplay(beliefs, actions[1:], self.REPLAY_STEP, self.REPLAY_MAX_SPEED, self.REPLAY_HOLD)

    def stop_replay(self):
        self.replay = None


if __name__ == "__main__" and "--console" in sys.argv:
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



VERDICT_COLOR = {None: CYAN, "goal": GOLD, "ok": GREEN, "dup": RED, "queued": GREEN}
NODE_STYLE = {"path": (GOLD, 3, 1.0), "current": (ORANGE, 3, 1.0), "explored": (DIM_BORDER, 1, 0.55),
              "frontier": (BLUE, 2, 1.0), "other": (DIM_BORDER, 1, 1.0)}
GATES = ("child.state in explored ?", "in_frontier ?")
CARD_BG = (16, 21, 34)
VERDICT_STYLE = dict(row_h=22, lamp_o=9, lamp_i=6, label_fs=12, tag_fs=13, label_x=44, tag_dx=16, bw=250, bh=28, bdy=50,
                     banner_fs=15)

_GRID = {}


def grid_fit(n, w, h, aspect, gap):
    key = (n, round(w), round(h), aspect, gap)
    if key in _GRID:
        return _GRID[key]
    best = (1, 1, 1.0, 1.0)
    for cols in range(1, n + 1):
        rows = (n + cols - 1) // cols
        cw = (w - gap * (cols - 1)) / cols
        ch = (h - gap * (rows - 1)) / rows
        if cw <= 0 or ch <= 0:
            continue
        sw = min(cw, ch * aspect)
        if sw > best[2] + 0.01:
            best = (cols, rows, sw, sw / aspect)
    _GRID[key] = best
    return best


class Layout:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class Metrics:
    def __init__(self, cell, q, e):
        self.cell_w, self.cell_h, self.cell_gap, self.section_gap = cell
        self.q_w, self.q_h, self.q_pitch, self.q_max = q
        self.e_w, self.e_h, self.e_pitch, self.e_max = e


_CARDS = register_cache({})


class BeliefScreen:
    CAPTION = ""
    PROBLEM = ""
    METRICS = None
    LAYOUT = Layout(W=1400, H=900, code=pygame.Rect(12, 92, 528, 540), tab=pygame.Rect(552, 92, 468, 540),
                    side=pygame.Rect(1032, 92, 356, 540), q_x=150, q_y=644, e_y=752, bar_y=832, btn_y=846,
                    preset_x=716, preset_w=104, preset_step=112, line_h=20, code_size=14)

    @property
    def aspect(self):
        return 1.0

    def draw_state(self, s, state, cx, cy, w, h):
        raise NotImplementedError

    def act_label(self, act):
        return act

    def draw_goal(self, s, x):
        raise NotImplementedError

    def __init__(self):
        pygame.init()
        L = self.LAYOUT
        info = pygame.display.get_desktop_sizes()[0]
        sc = 0.82 * min((info[0] - 40) / L.W, (info[1] - 110) / L.H)
        self.win = pygame.display.set_mode((int(L.W * sc), int(L.H * sc)), pygame.RESIZABLE)
        pygame.display.set_caption(self.CAPTION)
        self.session = BeliefSession()
        set_accent(self.session.info["color"])
        self.M = self.METRICS
        side = L.side
        self.node_rect = pygame.Rect(side.x + 16, side.y + 58, side.w - 32, 130)
        self.child_rect = pygame.Rect(side.x + 16, side.y + 256, side.w - 32, 130)
        self.replay_rect = pygame.Rect(side.x + 16, side.y + 66, side.w - 32, 200)
        self.canvas = None
        self.fullscreen, self.win_size = False, self.win.get_size()
        self.clock = pygame.time.Clock()
        self.mouse = (0, 0)
        self.toast = ("", 0.0)
        self.cap_text, self.cap_age = "", 0.0
        self.bar_y = L.code.y + 36.0
        self.lh, self.code_size, self.code_lines = L.line_h, L.code_size, []
        self.speed_x = 0
        self.buttons = self.build_buttons()
        self.apply_scale()
        self.reload_view()
        self.show_notice()

    @property
    def stack(self):
        return self.session.info["stack"]

    def card_surface(self, belief, w, h, pad):
        key = (belief, round(w * SC), round(h * SC), pad, self.aspect)
        if key in _CARDS:
            return _CARDS[key]
        s = pygame.Surface((max(2, round(w * SC)), max(2, round(h * SC))), pygame.SRCALPHA)
        G.rect(s, CARD_BG, (0, 0, w, h), border_radius=8)
        gap = max(2.0, min(6.0, h / 14))
        n = len(belief)
        cols, rows, sw, sh = grid_fit(n, w - 2 * pad, h - 2 * pad, self.aspect, gap)
        gh = rows * sh + (rows - 1) * gap
        y0 = (h - gh) / 2
        for k, state in enumerate(belief):
            r, c = divmod(k, cols)
            cnt = min(cols, n - r * cols)
            x0 = (w - (cnt * sw + (cnt - 1) * gap)) / 2
            self.draw_state(s, state, x0 + c * (sw + gap) + sw / 2, y0 + r * (sh + gap) + sh / 2, sw, sh)
        _CARDS[key] = s
        return s

    def draw_card(self, s, belief, cx, cy, w, h, alpha=1.0, pad=3):
        img = self.card_surface(belief, w, h, pad)
        if alpha < 0.98:
            img = img.copy()
            img.set_alpha(int(255 * max(0, alpha)))
        s.blit(img, img.get_rect(center=(round(cx * SC), round(cy * SC))))
        return pygame.Rect(round(cx - w / 2), round(cy - h / 2), round(w), round(h))

    def tab_rects(self):
        return [(key, pygame.Rect(322 + i * 92, 16, 86, 52)) for i, key in enumerate(ALGO_ORDER)]

    def env_rects(self):
        return [(key, pygame.Rect(526 + i * 160, 16, 154, 52)) for i, key in enumerate(ENV_ORDER)]

    def build_buttons(self):
        L, y, buttons, bx = self.LAYOUT, self.LAYOUT.btn_y, [], 12
        for w, label, key in [(80, "Về đầu", "reset"), (70, "Lùi", "back"), (96, "Phát", "play"), (70, "Tiếp", "next"),
                              (100, "Node kế", "node"), (38, "−", "slow"), (38, "+", "fast")]:
            buttons.append(Button((bx, y, w, 40), label, key))
            bx += w + 8
            if key == "slow":
                self.speed_x = bx - 8 + 6
                bx += 56
        bx = L.preset_x
        for i, preset in enumerate(self.session.presets):
            buttons.append(Button((bx, y, L.preset_w, 40), preset[0], f"p{i}"))
            bx += L.preset_step
        buttons.append(Button((bx, y, 120, 40), "Ngẫu nhiên", "rand"))
        replay = Button((bx + 128, y, 140, 40), "Chạy kế hoạch", "replay")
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

    def reload_view(self):
        self.anim_tab, self.anim_q, self.anim_e = {}, {}, {}
        self.scroll = 0.0
        self.lamps = [[70, 80, 100], [70, 80, 100]]
        self.banner_key, self.banner_age = None, 1.0
        self.layout_key = None
        self.child_alpha = 0.0
        _CARDS.clear()

    @property
    def ev(self):
        return self.session.ev

    def refresh(self):
        set_accent(self.session.info["color"])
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
            ss.stop_replay()
            if ss.set_algo(key[5:]):
                self.refresh()
        elif key == "next_algo":
            self.press("algo:" + ss.next_algo())
            return
        elif key.startswith("env:"):
            ss.stop_replay()
            if ss.set_env(key[4:]):
                self.refresh()
        elif key == "next_env":
            self.press("env:" + ss.next_env())
            return
        elif key.startswith("p") and key[1:].isdigit():
            if int(key[1:]) < len(ss.presets):
                ss.load_preset(int(key[1:]))
                self.reload_view()
        elif key == "rand":
            ss.load_random()
            self.reload_view()
        elif key == "replay":
            ss.toggle_replay()
        self.show_notice()

    def show_notice(self):
        notice = self.session.pop_notice()
        if notice:
            self.toast = (notice, 3.5)

    def anchors(self):
        return {"child": self.child_rect.center, "node": self.node_rect.center}

    def update(self, dt):
        ss, L = self.session, self.LAYOUT
        self.toast = (self.toast[0], max(0.0, self.toast[1] - dt))
        ss.update(dt)
        ev = ss.ev
        for k in range(2):
            g = ev["gate"][k]
            tgt = LAMP_OFF if g is None else (RED if g else GREEN)
            self.lamps[k] = [sm(self.lamps[k][j], tgt[j], 12, dt) for j in range(3)]
        key = (ev["verdict"], ev["child"][2] if ev["child"] else None)
        if key != self.banner_key:
            self.banner_key, self.banner_age = key, 0.0
        self.banner_age += dt
        if ev["cap"] != self.cap_text:
            self.cap_text, self.cap_age = ev["cap"], 0.0
        self.cap_age += dt
        self.child_alpha = sm(self.child_alpha, 1.0 if ev["child"] else 0.0, 8, dt)
        self.bar_y = sm(self.bar_y, L.code.y + 36 + ev["line"] * self.lh, 30, dt)
        self.update_table(dt, ev)
        self.update_queue(dt, ev)
        self.update_explored(dt, ev)

    def table_layout(self, tn):
        M, nodes = self.M, self.session.rec.nodes
        cols = max(1, int((self.LAYOUT.tab.w - 28 + M.cell_gap) // (M.cell_w + M.cell_gap)))
        by_depth = {}
        for eid in range(tn):
            by_depth.setdefault(nodes[eid]["depth"], []).append(eid)
        pos, heads, y = {}, [], 0
        for d in sorted(by_depth):
            heads.append((d, y, len(by_depth[d])))
            y += 24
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
                a = self.anim_tab[eid] = [cb[0] - tab.x - M.cell_w / 2, cb[1] - tab.y - 36 + self.scroll - M.cell_h / 2, 0.0]
            a[0], a[1] = sm(a[0], x, 7, dt), sm(a[1], y, 7, dt)
            a[2] = sm(a[2], 1.0, 9, dt)

    def queue_start(self, n):
        return max(0, n - self.M.q_max) if self.stack else 0

    def update_queue(self, dt, ev):
        L, M = self.LAYOUT, self.M
        fr, anc = ev["frontier"], self.anchors()
        cb, nb = anc["child"], anc["node"]
        start = self.queue_start(len(fr))
        for eid in list(self.anim_q):
            if eid >= ev["tn"]:
                del self.anim_q[eid]
        for i, eid in enumerate(fr):
            a = self.anim_q.get(eid)
            if a is None:
                a = self.anim_q[eid] = [cb[0], cb[1], 0.0, False]
            a[3] = False
            idx = i - start
            a[0] = sm(a[0], L.q_x + idx * M.q_pitch + M.q_w / 2, 8, dt)
            a[1] = sm(a[1], L.q_y + 60, 8, dt)
            a[2] = sm(a[2], 1.0 if 0 <= idx < M.q_max else 0.0, 8, dt)
        gone = []
        for eid, a in self.anim_q.items():
            if eid not in fr:
                a[3] = True
                a[0], a[1] = sm(a[0], nb[0], 7, dt), sm(a[1], nb[1], 7, dt)
                a[2] = sm(a[2], 0.0, 9, dt)
                if a[2] < 0.03:
                    gone.append(eid)
        for eid in gone:
            del self.anim_q[eid]

    def update_explored(self, dt, ev):
        L, M = self.LAYOUT, self.M
        ex, nb = ev["explored"], self.anchors()["node"]
        start = max(0, len(ex) - M.e_max)
        for eid in list(self.anim_e):
            if eid not in ex:
                del self.anim_e[eid]
        for i, eid in enumerate(ex):
            a = self.anim_e.get(eid)
            if a is None:
                a = self.anim_e[eid] = [nb[0], nb[1], 0.0]
            idx = i - start
            a[0] = sm(a[0], L.q_x + idx * M.e_pitch + M.e_pitch / 2, 8, dt)
            a[1] = sm(a[1], L.e_y + 36, 8, dt)
            a[2] = sm(a[2], 1.0 if idx >= 0 else 0.0, 8, dt)

    def draw(self):
        s, L = self.canvas, self.LAYOUT
        s.fill(BG)
        ss = self.session
        ev, p = ss.ev, ss.player.progress
        self.draw_header(s, ev)
        if ss.replay:
            self.draw_replay(s)
        else:
            self.draw_side(s, ev, p)
        self.draw_code(s, ev)
        self.draw_table(s, ev, p)
        self.draw_queue(s, ev, p)
        self.draw_explored(s, ev)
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

    def badge(self, s, r, value, col):
        f = font("segoeui", 11, True)
        w = max(17, tw(f, str(value)) + 9)
        box = pygame.Rect(round(r.right - w + 5), round(r.y - 7), round(w), 15)
        G.rect(s, col, box, border_radius=7)
        text(s, str(value), f, (16, 14, 30), box.center, "center")

    def draw_header(self, s, ev):
        L, ss = self.LAYOUT, self.session
        info, env = ss.info, ss.env_info
        text(s, info["full"], font("segoeui", 26, True), ACCENT, (16, 10))
        text(s, f"{self.PROBLEM} · belief = tập trạng thái", font("segoeui", 14), MUTED, (18, 48))
        chips = [("Đã mở", len(ev["explored"]), ORANGE), ("Frontier", len(ev["frontier"]), BLUE),
                 ("Nút sinh ra", ev["tn"], CYAN)]
        x = L.W - 16
        for name, val, col in reversed(chips):
            f1, f2 = font("segoeui", 13), font("segoeui", 22, True)
            w = max(tw(f1, name), 36) + 26
            r = pygame.Rect(x - w, 12, w, 52)
            G.rect(s, PANEL, r, border_radius=10)
            G.rect(s, shade(col, 0.55), r, 1, border_radius=10)
            text(s, name, f1, MUTED, (r.centerx, r.y + 6), "midtop")
            text(s, str(val), f2, col, (r.centerx, r.y + 22), "midtop")
            x = r.x - 8
        self.draw_goal(s, x)
        for rects, current, table in ((self.tab_rects(), ss.algo, ALGO_INFO), (self.env_rects(), ss.env, ENV_INFO)):
            first, last = rects[0][1], rects[-1][1]
            cont = pygame.Rect(first.x - 6, 10, last.right - first.x + 12, 64)
            G.rect(s, (16, 21, 34), cont, border_radius=18)
            G.rect(s, PANEL_L, cont, 1, border_radius=18)
            for key, r in rects:
                inf = table[key]
                col, on = inf["color"], key == current
                if on:
                    G.rect(s, shade(col, 0.35), r.inflate(6, 6), border_radius=16)
                    G.rect(s, col, r, border_radius=13)
                elif r.collidepoint(self.mouse):
                    G.rect(s, (40, 50, 74), r, border_radius=13)
                ink = INK_ON_ACCENT if on else shade(col, 0.9)
                big = 20 if table is ALGO_INFO else 16
                sub = inf["l1"] if table is ALGO_INFO else inf["en"]
                text(s, inf["name"], font("segoeui", big, True), ink, (r.centerx, r.y + 18), "center")
                text(s, sub, font("segoeui", 11, on), INK_ON_ACCENT if on else MUTED, (r.centerx, r.y + 39), "center")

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

    def draw_table(self, s, ev, p):
        tab, M, ss = self.LAYOUT.tab, self.M, self.session
        panel(s, tab, "bảng belief theo độ sâu  (góc thẻ = số trạng thái)", GOLD)
        view = pygame.Rect(tab.x + 6, tab.y + 36, tab.w - 12, tab.h - 44)
        clip = s.get_clip()
        setclip(s, view)
        oy = tab.y + 36 - self.scroll
        for d, y, n in self.theads:
            yy = oy + y
            if view.y - 30 < yy < view.bottom:
                text(s, f"Độ sâu {d}", font("segoeui", 14, True), GOLD, (tab.x + 18, yy + 2))
                text(s, f"{n} belief", font("segoeui", 13), MUTED, (tab.right - 22, yy + 3), "topright")
                G.line(s, PANEL_L, (tab.x + 14, yy + 21), (tab.right - 14, yy + 21))
        nodes = ss.rec.nodes
        pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 220)
        order = sorted(self.anim_tab, key=lambda e: (e == ev["node_eid"], e in ev["path"]))
        for eid in order:
            x, y, al = self.anim_tab[eid]
            cx, cy = tab.x + x + M.cell_w / 2, oy + y + M.cell_h / 2
            if cy < view.y - M.cell_h or cy > view.bottom + M.cell_h:
                continue
            status = ss.node_status(eid)
            col, bw, dim = NODE_STYLE[status]
            r = self.draw_card(s, nodes[eid]["state"], cx, cy, M.cell_w, M.cell_h, al * (0.5 + 0.5 * dim))
            if status == "current":
                col = mix(ORANGE, (255, 240, 200), pulse * 0.6)
                G.rect(s, shade(ORANGE, 0.45), r.inflate(10, 10), 2, border_radius=10)
            if eid == ev["match"]:
                col = RED
            G.rect(s, col, r.inflate(2, 2), bw, border_radius=8)
            self.badge(s, r, len(nodes[eid]["state"]), ACCENT)

        def center(e):
            return tab.x + self.anim_tab[e][0] + M.cell_w / 2, oy + self.anim_tab[e][1] + M.cell_h / 2

        ne = ev["node_eid"]
        if ne is not None and ne in self.anim_tab and nodes[ne]["parent"] in self.anim_tab:
            G.line(s, shade(ORANGE, 0.7), center(ne), center(nodes[ne]["parent"]), 2)
        if ev["path"]:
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

    def draw_queue(self, s, ev, p):
        L, M, nodes = self.LAYOUT, self.M, self.session.rec.nodes
        rect = pygame.Rect(12, L.q_y, L.W - 24, 100)
        panel(s, rect)
        G.rect(s, shade(ACCENT, 0.6), rect, 2, border_radius=14)
        text(s, "FRONTIER", font("segoeui", 15, True), ACCENT, (26, L.q_y + 18))
        text(s, "ngăn xếp LIFO" if self.stack else "hàng đợi FIFO", font("segoeui", 13), MUTED, (26, L.q_y + 40))
        text(s, f"{len(ev['frontier'])} belief", font("segoeui", 13), MUTED, (26, L.q_y + 62))
        belt = pygame.Rect(L.q_x - 8, L.q_y + 28, M.q_max * M.q_pitch + 2, 64)
        G.rect(s, (14, 20, 34), belt, border_radius=10)
        fs = font("segoeui", 12, True)
        if self.stack:
            text(s, "ĐÁY: vào sớm nhất", fs, MUTED, (belt.x + 4, L.q_y + 8), "topleft")
            text(s, "ĐỈNH: push vào, pop ra", fs, GREEN, (belt.right - 4, L.q_y + 8), "topright")
        else:
            text(s, "ĐẦU: dequeue lấy ra", fs, GREEN, (belt.x + 4, L.q_y + 8), "topleft")
            text(s, "CUỐI: enqueue thêm vào", fs, ORANGE, (belt.right - 4, L.q_y + 8), "topright")
        clip = s.get_clip()
        setclip(s, belt.inflate(-4, 8))
        top = ev["frontier"][-1] if self.stack and ev["frontier"] else None
        for eid, (x, y, al, leaving) in sorted(self.anim_q.items(), key=lambda t: t[1][3]):
            r = self.draw_card(s, nodes[eid]["state"], x, y, M.q_w, M.q_h, al)
            if not leaving and al > 0.05:
                hot = eid == ev["match"]
                col = RED if hot else (ORANGE if eid == top else BLUE)
                G.rect(s, col, r.inflate(2, 2), 3 if hot or eid == top else 2, border_radius=8)
                self.badge(s, r, len(nodes[eid]["state"]), ACCENT)
        fr = ev["frontier"]
        if ev["kind"] == "scan" and fr:
            start = self.queue_start(len(fr))
            lim = fr.index(ev["scan_match"]) if ev["scan_match"] in fr else len(fr) - 1
            ci = min(lim, int(min(1.0, p * 1.15) * lim + 0.5)) if lim else 0
            idx = ci - start
            if 0 <= idx < M.q_max:
                cx = L.q_x + idx * M.q_pitch + M.q_w / 2
                hit = ev["scan_match"] is not None and ci == lim and p > 0.6
                col = RED if hit else CYAN
                G.rect(s, col, (cx - M.q_w / 2 - 4, L.q_y + 28, M.q_w + 8, 64), 3, border_radius=10)
                G.polygon(s, col, [(cx - 7, L.q_y + 21), (cx + 7, L.q_y + 21), (cx, L.q_y + 30)])
        s.set_clip(clip)
        extra = len(fr) - M.q_max
        if extra > 0:
            text(s, f"+{extra}", font("segoeui", 15, True), MUTED, (belt.right + 4, L.q_y + 48))

    def draw_explored(self, s, ev):
        L, M, nodes = self.LAYOUT, self.M, self.session.rec.nodes
        rect = pygame.Rect(12, L.e_y, L.W - 24, 72)
        panel(s, rect)
        text(s, "EXPLORED", font("segoeui", 15, True), ORANGE, (26, L.e_y + 10))
        text(s, "belief đã mở", font("segoeui", 13), MUTED, (26, L.e_y + 31))
        text(s, f"{len(ev['explored'])} belief", font("segoeui", 13), MUTED, (26, L.e_y + 49))
        clip = s.get_clip()
        setclip(s, pygame.Rect(L.q_x - 8, L.e_y + 4, L.W - L.q_x - 12, 64))
        for eid, (x, y, al) in self.anim_e.items():
            r = self.draw_card(s, nodes[eid]["state"], x, y, M.e_w, M.e_h, al * 0.9)
            G.rect(s, RED if eid == ev["match"] else DIM_BORDER, r, 1, border_radius=6)
        s.set_clip(clip)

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
                b.label = "Dừng chạy" if ss.replay else "Chạy kế hoạch"
            b.active = ((b.key == "play" and player.playing) or b.key == f"p{ss.preset}"
                        or (b.key == "replay" and ss.replay is not None))
            b.draw(s, self.mouse)
        text(s, f"x{player.speed:g}", font("segoeui", 17, True), ACCENT, (self.speed_x + 6, L.btn_y + 20), "midleft")
        first = next(b for b in self.buttons if b.key == "p0")
        text(s, "Bài mẫu:", font("segoeui", 14), MUTED, (first.rect.x - 8, L.btn_y + 20), "midright")

    def draw_verdict(self, s, area, y, ev):
        v = VERDICT_STYLE
        for k, label in enumerate(GATES):
            yy = y + k * v["row_h"]
            col = tuple(int(c) for c in self.lamps[k])
            G.circle(s, shade(col, 0.4), (area.x + 26, yy + v["lamp_o"]), v["lamp_o"])
            G.circle(s, col, (area.x + 26, yy + v["lamp_o"]), v["lamp_i"])
            text(s, label, font("consolas", v["label_fs"]), TEXT, (area.x + v["label_x"], yy + 3))
            g = ev["gate"][k]
            text(s, "?" if g is None else ("CÓ" if g else "KHÔNG"), font("segoeui", v["tag_fs"], True),
                 col, (area.right - v["tag_dx"], yy + 1), "topright")
        vb = ev["verdict"]
        if vb:
            col = VERDICT_COLOR[vb]
            label = {"goal": "ĐÍCH! mọi trạng thái = đích", "ok": "Belief mới → xét tiếp", "dup": "Đã gặp → BỎ",
                     "queued": "Lên đỉnh ngăn xếp" if self.stack else "Vào cuối hàng đợi"}[vb]
            ease = 1 - (1 - min(1.0, self.banner_age / 0.3)) ** 3
            r = pygame.Rect(0, 0, int(v["bw"] * (0.6 + 0.4 * ease)), v["bh"])
            r.midtop = (area.centerx, y + v["bdy"])
            G.rect(s, shade(col, 0.28), r, border_radius=v["bh"] // 2)
            G.rect(s, col, r, 2, border_radius=v["bh"] // 2)
            text(s, label, font("segoeui", v["banner_fs"], True), col, r.center, "center", alpha=ease)

    def pill(self, s, label, col, y, fill):
        f = font("segoeui", 17, True)
        r = pygame.Rect(0, 0, max(150, tw(f, label) + 36), 30)
        r.midtop = (self.LAYOUT.side.centerx, y)
        G.rect(s, fill, r, border_radius=15)
        G.rect(s, col, r, 2, border_radius=15)
        text(s, label, f, col, r.center, "center")
        return r

    def draw_side(self, s, ev, p):
        side, nr, cr = self.LAYOUT.side, self.node_rect, self.child_rect
        panel(s, side, "belief đang xét", ORANGE)
        fl, fr = font("segoeui", 15, True), font("segoeui", 13)
        text(s, "node", fl, ORANGE, (nr.x, nr.y - 21))
        text(s, f"{len(ev['node_state'])} trạng thái · độ sâu {ev['node_depth']}", fr, GOLD, (nr.right, nr.y - 19), "topright")
        self.draw_card(s, ev["node_state"], nr.centerx, nr.centery, nr.w, nr.h, pad=6)
        G.rect(s, ORANGE if ev["node_eid"] is not None else PANEL_L, nr.inflate(2, 2), 2, border_radius=9)
        if ev["act"]:
            self.pill(s, self.act_label(ev["act"]), CYAN, nr.bottom + 12, (32, 42, 66))
        border = VERDICT_COLOR[ev["verdict"]]
        text(s, "child", fl, border, (cr.x, cr.y - 21))
        ch = ev["child"]
        if ch:
            text(s, f"{len(ch[0])} trạng thái", fr, GOLD, (cr.right, cr.y - 19), "topright")
            self.draw_card(s, ch[0], cr.centerx, cr.centery, cr.w, cr.h, self.child_alpha, pad=6)
            G.rect(s, border, cr.inflate(2, 2), 2, border_radius=9)
            if ev["verdict"] == "dup":
                flash = pygame.Surface((round(cr.w * SC), round(cr.h * SC)), pygame.SRCALPHA)
                flash.fill((255, 98, 112, int(70 * (0.5 + 0.5 * math.sin(p * 12)))))
                s.blit(flash, (round(cr.x * SC), round(cr.y * SC)))
        else:
            G.rect(s, (16, 21, 34), cr, border_radius=9)
            G.rect(s, PANEL_L, cr, 1, border_radius=9)
            text(s, "chưa sinh belief con", font("segoeui", 13), MUTED, cr.center, "center")
        self.draw_verdict(s, side, cr.bottom + 12, ev)
        self.draw_note(s)

    def draw_note(self, s):
        side = self.LAYOUT.side
        f = font("segoeui", 13)
        lines = wrap(self.session.note, f, side.w - 36)[:2]
        for k, line in enumerate(lines):
            text(s, line, f, MUTED, (side.x + 18, side.bottom - 14 - (len(lines) - k) * 17))

    def draw_replay(self, s):
        side, rr, rp = self.LAYOUT.side, self.replay_rect, self.session.replay
        panel(s, side, "chạy kế hoạch", GOLD)
        done = rp.k == rp.n
        text(s, "ĐÃ CHẮC CHẮN TỚI ĐÍCH" if done else f"bước {rp.k} / {rp.n}", font("segoeui", 15, True),
             GREEN if done else GOLD, (rr.x, rr.y - 22))
        text(s, f"{len(rp.belief)} trạng thái", font("segoeui", 13), GOLD, (rr.right, rr.y - 20), "topright")
        self.draw_card(s, rp.belief, rr.centerx, rr.centery, rr.w, rr.h, pad=8)
        G.rect(s, GREEN if done else GOLD, rr.inflate(2, 2), 3, border_radius=9)
        act = rp.action
        r = self.pill(s, self.act_label(act) if act else "belief ban đầu", GOLD, rr.bottom + 14, shade(GOLD, 0.3))
        by, bw = r.bottom + 20, side.w - 48
        G.rect(s, PANEL_L, (side.x + 24, by, bw, 8), border_radius=4)
        G.rect(s, GOLD, (side.x + 24, by, max(8, bw * rp.k / max(1, rp.n)), 8), border_radius=4)
        text(s, "kế hoạch (đúng cho mọi trạng thái trong belief)", font("segoeui", 13, True), MUTED, (side.x + 24, by + 20))
        f = font("segoeui", 14, True)
        x, y = side.x + 24, by + 44
        for i, a in enumerate(rp.actions):
            label = f"{i + 1}. {a}"
            w = tw(f, label) + 16
            if x + w > side.right - 20:
                x, y = side.x + 24, y + 28
            col = GREEN if i < rp.k else (GOLD if i == rp.k else MUTED)
            G.rect(s, shade(col, 0.25), (x, y, w, 24), border_radius=12)
            text(s, label, f, col, (x + w / 2, y + 12), "center")
            x += w + 6
        text(s, "bấm \"Dừng chạy\" hoặc phím V để thoát", font("segoeui", 12), MUTED, (side.centerx, side.bottom - 26), "midtop")

    def to_canvas(self, pos):
        L = self.LAYOUT
        ww, wh = self.win.get_size()
        sc = min(ww / L.W, wh / L.H)
        ox, oy = (ww - L.W * sc) / 2, (wh - L.H * sc) / 2
        return ((pos[0] - ox) / sc, (pos[1] - oy) / sc)

    def handle_key(self, k):
        keys = {pygame.K_SPACE: "play", pygame.K_RIGHT: "next", pygame.K_LEFT: "back", pygame.K_n: "node", pygame.K_r: "reset",
                pygame.K_UP: "fast", pygame.K_DOWN: "slow", pygame.K_g: "rand", pygame.K_v: "replay",
                pygame.K_TAB: "next_algo", pygame.K_b: "algo:bfs", pygame.K_d: "algo:dfs", pygame.K_m: "next_env"}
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
        for key, r in self.env_rects():
            if r.collidepoint(m):
                self.press("env:" + key)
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
                if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                    pygame.quit()
                    return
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


DIRTY = (150, 108, 66)
CLEAN = (80, 184, 116)

_MINI = register_cache({})


def mini_state(state, w, h):
    pw, ph = max(6, round(w * SC)), max(4, round(h * SC))
    key = (state, pw, ph)
    if key in _MINI:
        return _MINI[key]
    s = pygame.Surface((pw, ph), pygame.SRCALPHA)
    pygame.draw.rect(s, (30, 38, 60), (0, 0, pw, ph), border_radius=max(2, ph // 6))
    n = len(state) - 1
    label = ph >= 30
    pad, gap = max(1, min(pw, ph) // 10), max(1, pw // 50)
    sw = (pw - 2 * pad - (n - 1) * gap) / n
    if label:
        sh, top = ph * 0.5, ph * 0.1
    else:
        sh, top = ph - 2 * pad, pad
    rr = max(1, int(min(sw, sh)) // 6)
    for i in range(n):
        x = pad + i * (sw + gap)
        dirty = state[1 + i] == "D"
        rect = pygame.Rect(round(x), round(top), max(1, round(sw)), max(1, round(sh)))
        pygame.draw.rect(s, DIRTY if dirty else CLEAN, rect, border_radius=rr)
        if sh >= 12:
            if dirty:
                for dx, dy in ((0.25, 0.3), (0.72, 0.45), (0.4, 0.78)):
                    pygame.draw.circle(s, (60, 44, 30), (x + sw * dx, top + sh * dy), max(1, sh * 0.08))
            else:
                pygame.draw.lines(s, (230, 255, 236), False, [(x + sw * 0.72, top + sh * 0.55), (x + sw * 0.8, top + sh * 0.72),
                                                              (x + sw * 0.92, top + sh * 0.3)], max(1, ph // 22))
    cx, cy = pad + (chi_so_phong(state[0]) - 1) * (sw + gap) + sw / 2, top + sh / 2
    rad = max(1.5, min(sw, sh) * 0.34)
    pygame.draw.circle(s, (18, 18, 22), (cx, cy), rad)
    if rad >= 4:
        pygame.draw.circle(s, (120, 120, 132), (cx, cy), rad, max(1, ph // 26))
    pygame.draw.circle(s, ORANGE, (cx, cy), max(1, rad * 0.4))
    if label:
        f = pfont("consolas", max(8, int(ph * 0.26)), True)
        t = f.render(state[0] + " " + "".join(state[1:]), True, (190, 200, 222))
        s.blit(t, t.get_rect(midbottom=(pw // 2, ph - max(1, ph // 14))))
    _MINI[key] = s
    return s


def blit_state(dst, state, cx, cy, w, h):
    img = mini_state(state, w, h)
    dst.blit(img, img.get_rect(center=(round(cx * SC), round(cy * SC))))


ACT_LABEL = {"Suck": "↓  Suck (hút bụi)", "Left": "←  Left", "Right": "Right  →"}


class VacuumBeliefScreen(BeliefScreen):
    CAPTION = "BFS / DFS máy hút bụi trên belief - không cảm biến và quan sát một phần"
    PROBLEM = "Máy hút bụi"
    METRICS = Metrics(cell=(215, 66, 8, 8), q=(150, 56, 158, 7), e=(130, 56, 138, 8))

    @property
    def aspect(self):
        return 0.3 + 0.75 * (len(self.session.goal) - 1)

    def draw_state(self, s, state, cx, cy, w, h):
        blit_state(s, state, cx, cy, w, h)

    def act_label(self, act):
        return ACT_LABEL[act]

    def draw_goal(self, s, x):
        goal = self.session.goal
        w = 30 + 34 * (len(goal) - 1)
        text(s, "Đích", font("segoeui", 14, True), GREEN, (x - w - 14, 38), "midright")
        blit_state(s, goal, x - 6 - w / 2, 38, w, 44)


def main():
    enable_dpi_awareness()
    VacuumBeliefScreen().run()


if __name__ == "__main__":
    main()
