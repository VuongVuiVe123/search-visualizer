"""Ghi lại từng dòng của Hill Climbing và Simulated Annealing (core/algorithms/hill_climbing.py,
core/algorithms/simulated_annealing.py), và phần chung với RBFS (tracing/rbfs_tracer.py).

Cách làm giống tracer.py: chạy hàm thuật toán thật dưới sys.settrace, mỗi dòng code vừa chạy xong thành một sự kiện.
Khác ở chỗ mã nguồn hiển thị gồm nhiều hàm (vd. HILL_CLIMBING, highest_valued_successor, expand), nên mỗi hàm
có bảng vai trò riêng (narration.HC_ROLES, HV_ROLES, ...) và một vị trí bắt đầu trong khung code.

Tìm kiếm cục bộ không có cây nút; để vẽ, mỗi trạng thái được nhìn tới ghi thành một "nút" trong bảng nodes:
    Hill Climbing     nút = trạng thái đầu và các hàng xóm sinh ra ở từng bước leo (depth = số bước leo)
    SA                nút = các trạng thái current lần lượt đi qua (trail), depth = 0
"""
import inspect
import math
import random
import sys

from core.algorithms.hill_climbing import HILL_CLIMBING, highest_valued_successor
from core.algorithms.simulated_annealing import SIMULATED_ANNEALING, schedule
from core.local_search import expand, value_of
from core.problem import is_goal
from problems import PROBLEMS
from tracing import narration


def _source(fn):
    lines, first = inspect.getsourcelines(fn)
    return [ln.rstrip("\n") for ln in lines], first


def build_code(parts):
    """parts: [(hàm, bảng vai trò hoặc None)]. Bảng None: chỉ hiện mã, không theo dõi (vd. hàm schedule).
    Trả về (các dòng code, vai trò từng dòng, {code object: (vị trí dòng đầu trong khung, số dòng thật)})."""
    code, roles, offs = [], [], {}
    for fn, table in parts:
        if code:
            code.append("")
            roles.append(None)
        lines, first = _source(fn)
        if table is not None:
            offs[fn.__code__] = (len(code), first)
        code += lines
        roles += [narration.local_role_of(ln, table) if table else None for ln in lines]
    return code, roles, offs


CODE, ROLES, OFFS, NODE_LINE = {}, {}, {}, {}
CODE["hill"], ROLES["hill"], OFFS["hill"] = build_code([(HILL_CLIMBING, narration.HC_ROLES),
                                                       (highest_valued_successor, narration.HV_ROLES),
                                                       (expand, narration.EX_ROLES)])
CODE["sa"], ROLES["sa"], OFFS["sa"] = build_code([(SIMULATED_ANNEALING, narration.SA_ROLES), (schedule, None)])
NODE_LINE["hill"] = ROLES["hill"].index("hc_call")     # "Node kế" nhảy tới bước leo kế tiếp
NODE_LINE["sa"] = ROLES["sa"].index("sa_tick")         # ... tới lần lặp kế tiếp


def action_between(problem, a, b):
    """Hành động đưa trạng thái a sang b (để hiện mũi tên trên hình), None nếu không có."""
    for action in problem.actions(a):
        if problem.result(a, action) == b:
            return action
    return None


class Recorder:
    """Phần chung: chạy hàm dưới sys.settrace, gọi _start khi một dòng BẮT ĐẦU và _finish khi nó chạy XONG
    (lúc dòng kế tiếp của cùng hàm bắt đầu, hoặc lúc hàm trả về)."""
    KIND = {}

    def __init__(self, problem_id, problem, code, roles, offs):
        self.problem_id, self.problem = problem_id, problem
        self.pmod = PROBLEMS[problem_id]
        self.code, self.roles, self.offs = code, roles, offs
        self.init, self.goal = problem.initial_state, problem.goal_condition
        self.nodes, self.events = [], []
        self.result = None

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

    def _finish(self, idx, role, next_role, L, ret):
        pass


class HillRecording(Recorder):
    """Ghi lại một lần chạy HILL_CLIMBING(problem).

    events: mỗi sự kiện có node_eid (current), succ (các hàng xóm của current), best, child (neighbor đang xét),
            path (đường leo), step (số bước đã leo), gate / verdict cho hai đèn kiểm tra
    nodes:  state, parent, depth, value, action
    """
    KIND = {"hc_return": "done"}

    def __init__(self, problem_id, problem):
        super().__init__(problem_id, problem, CODE["hill"], ROLES["hill"], OFFS["hill"])
        self.cur, self.path, self.succ, self.exp = None, [], [], {}
        self.best, self.nb, self.child, self.act = None, None, None, None
        self.gate, self.verdict = [None, None], None
        self.ckey = 0
        self.trace(lambda: HILL_CLIMBING(self.problem))
        self.solution = [self.nodes[e]["action"] for e in self.path[1:]]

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
                 describe="", value_hint=self.pmod.VALUE_HINT)
        c.update(extra)
        self.events.append(dict(
            line=idx, cap=narration.hill_caption(role, c), dur=narration.LOCAL_DURATION.get(role, 0.6),
            kind=self.KIND.get(role, "n"), node_eid=self.cur, node_state=cur_state, node_val=c["cur_val"],
            child=self.child, child_eid=self.nb, child_val=c["nb_val"], act=self.act, succ=tuple(self.succ),
            best=self.best, path=tuple(self.path), gate=tuple(self.gate), verdict=self.verdict, tn=len(self.nodes),
            step=c["step"]))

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
            self.emit(idx, role, {"describe": self.pmod.describe_action(L["action"])})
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


class SARecording(Recorder):
    """Ghi lại một lần chạy SIMULATED_ANNEALING(problem, schedule) với random.seed(seed).

    events: t, T, delta, p = e^(delta/T), r = random() (lấy trước khi dòng elif chạy để hiện lên hình),
            counts (số lần nhận vì tốt hơn / nhận theo xác suất / từ chối), nh (số dòng history đã ghi)
    series: mỗi lần lặp một dòng (t, T, VALUE before, VALUE next_state, VALUE current sau quyết định, kết quả)
    nodes:  các trạng thái current lần lượt đi qua (trail)
    """
    KIND = {"sa_return": "done"}
    OUT = {"nhận (tốt hơn)": "better", "nhận (theo xác suất)": "prob", "từ chối": "reject"}

    def __init__(self, problem_id, problem, seed):
        super().__init__(problem_id, problem, CODE["sa"], ROLES["sa"], OFFS["sa"])
        self.seed = seed
        self.t, self.T = 0, None
        self.cur = self.add_node(self.init, None, 0, value=self.value(self.init), action=None)
        self.trail = [self.cur]
        self.child, self.act, self.delta, self.p, self.r = None, None, None, None, None
        self.gate, self.verdict = [None, None], None
        self.series = []
        self.counts = {"better": 0, "prob": 0, "reject": 0}
        self.outcome = None
        self.ckey = 0
        saved = random.getstate()
        random.seed(seed)
        try:
            self.trace(lambda: SIMULATED_ANNEALING(self.problem, schedule))
        finally:
            random.setstate(saved)
        self.solution = [self.nodes[e]["action"] for e in self.trail[1:]]
        vals = [self.value(self.init)] + [v for row in self.series for v in (row[2], row[3])]
        self.vmin, self.vmax = min(vals), max(0, max(vals))

    @property
    def cur_state(self):
        return self.nodes[self.cur]["state"]

    def reset_view(self):
        self.child, self.act, self.delta, self.p, self.r = None, None, None, None, None
        self.gate, self.verdict, self.outcome = [None, None], None, None

    def emit(self, idx, role, extra):
        c = dict(line=self.code[idx], t=self.t, T=self.T, delta=self.delta, cur_val=self.value(self.cur_state),
                 nb_val=None if self.child is None else self.value(self.child[0]), action=self.act, p=self.p, r=self.r,
                 is_goal=False, outcome=self.outcome)
        c.update(extra)
        self.events.append(dict(
            line=idx, cap=narration.sa_caption(role, c), dur=narration.LOCAL_DURATION.get(role, 0.5),
            kind=self.KIND.get(role, "n"), node_eid=self.cur, node_state=self.cur_state, node_val=c["cur_val"],
            child=self.child, child_eid=None, child_val=c["nb_val"], act=self.act, t=self.t, T=self.T,
            delta=self.delta, p=self.p, r=self.r, gate=tuple(self.gate), verdict=self.verdict, nh=len(self.series),
            trail=tuple(self.trail), counts=(self.counts["better"], self.counts["prob"], self.counts["reject"]),
            tn=len(self.nodes)))

    def _start(self, idx, role, L):
        if role == "sa_prob":                   # lấy trước số random() mà dòng này sắp dùng (rồi trả lại trạng thái)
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
            goal = is_goal(self.problem, self.cur_state)
            self.verdict = "goal" if goal else "cold"
            self.emit(idx, role, {"is_goal": goal})
        elif role == "sa_next":
            nxt = L["next_state"]
            self.ckey += 1
            self.child = (nxt, self.ckey)
            self.act = action_between(self.problem, L["current"], nxt)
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
            st = L["current"]
            self.cur = self.add_node(st, self.cur, 0, value=self.value(st), action=self.act)
            self.trail.append(self.cur)
            self.emit(idx, role, {})
        elif role in ("sa_out_better", "sa_out_prob", "sa_out_reject"):
            self.outcome = L["outcome"]
            self.emit(idx, role, {})
        elif role == "sa_append":
            t, T, before, nxt, delta, outcome = L["history"][-1]
            code = self.OUT[outcome]
            self.counts[code] += 1
            self.series.append((t, T, self.value(before), self.value(nxt), self.value(self.cur_state), code))
            self.emit(idx, role, {})
        else:
            self.emit(idx, role, {})
