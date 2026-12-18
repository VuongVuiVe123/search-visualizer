"""Ghi lại từng dòng của AND-OR Search (core/algorithms/and_or.py) và Local Beam Search (core/algorithms/local_beam.py).

Cách làm giống local_tracer.py: chạy hàm thuật toán thật dưới sys.settrace, mỗi dòng code vừa chạy xong thành một sự kiện.

Để vẽ, mỗi trạng thái được nhìn tới ghi thành một "nút" trong bảng nodes:
    AND-OR   nút = trạng thái của một lời gọi OR_SEARCH. Khi AND_SEARCH bắt đầu, mọi kết quả của hành động
             (problem.results) được ghi trước thành nút con; nút nào chưa được OR_SEARCH xét thì vẫn "chờ".
             depth = độ dài path; ret = "goal" / "plan" / "cycle" / "fail" (kết quả OR_SEARCH trả về), ret_at = sự kiện.
    Beam     nút = các trạng thái của từng vòng (depth = số vòng) và các hàng xóm gom được ở vòng đó
             (depth = số vòng + 0.5, giao diện ghi "successors của vòng ..."). Trạng thái của vòng sau có cha là
             hàng xóm cùng trạng thái ở vòng trước, nên lần theo cha từ đích sẽ ra một đường đi thật.
"""
import random

from core.algorithms.and_or import AND_OR_SEARCH, AND_SEARCH, OR_SEARCH, failure
from core.algorithms.local_beam import LOCAL_BEAM_SEARCH, k_best
from core.local_search import expand
from core.problem import is_goal
from tracing import narration
from tracing.local_tracer import Recorder, action_between, build_code


def _rename_second(roles, role, new_role, start=0):
    """Dòng code giống hệt nhau xuất hiện hai lần trong một hàm (vd. "return failure"): lần đầu đổi thành new_role."""
    first = roles.index(role, start)
    roles[first] = new_role


CODE, ROLES, OFFS, NODE_LINE = {}, {}, {}, {}
CODE["andor"], ROLES["andor"], OFFS["andor"] = build_code([(AND_OR_SEARCH, narration.AO_ROLES),
                                                          (OR_SEARCH, narration.OR_ROLES),
                                                          (AND_SEARCH, narration.AND_ROLES)])
_rename_second(ROLES["andor"], "or_fail", "or_fail_cycle")
CODE["beam"], ROLES["beam"], OFFS["beam"] = build_code([(LOCAL_BEAM_SEARCH, narration.LB_ROLES),
                                                       (k_best, narration.KB_ROLES)])
ROLES["beam"][len(ROLES["beam"]) - 1 - ROLES["beam"][::-1].index("lb_none")] = "lb_end"
NODE_LINE["andor"] = ROLES["andor"].index("or_goal")      # "Lời gọi kế": nhảy tới lời gọi OR_SEARCH kế tiếp
NODE_LINE["beam"] = ROLES["beam"].index("lb_record")      # "Vòng kế": nhảy tới vòng kế tiếp

BEAM_K = 3
MAX_LOOPS = 50


class TooBig(Exception):
    pass


def state_text(state):
    """(A,D,D) cho robot hút bụi, 123/4_6/758 cho 8-puzzle."""
    if state and isinstance(state[0], tuple):
        return "/".join("".join("_" if x == 0 else str(x) for x in row) for row in state)
    return "(" + ",".join(state) + ")"


def plan_lines(plan, indent=0):
    """Kế hoạch có điều kiện thành các dòng [lùi đầu dòng, loại, chữ], như hàm in_ke_hoach của notebook.
    loại: "do" (Làm: ...), "if" (Nếu state = ...), "goal" (empty_plan), "fail" (failure)."""
    if plan == failure:
        return [[indent, "fail", "failure"]]
    if len(plan) == 0:
        return [[indent, "goal", "empty_plan (đã tới goal)"]]
    out = [[indent, "do", "Làm: " + str(plan[0])]]
    for state, sub in plan[1].items():
        out.append([indent + 1, "if", "Nếu state = " + state_text(state)])
        out += plan_lines(sub, indent + 2)
    return out


def plan_states(plan, state):
    """Một lần thực hiện kế hoạch (luôn theo kết quả đầu tiên): các trạng thái đi qua, để nút "Xem kế hoạch" có hình."""
    states = [state]
    while plan != failure and len(plan) > 0:
        state = next(iter(plan[1]))
        plan = plan[1][state]
        states.append(state)
    return states


TREE_CAP = 1200


def andor_tree(problem, cap=TREE_CAP):
    """Cây AND-OR đầy đủ, như vẽ trên bảng (kiểu hình 4.10 của AIMA): nút OR mở MỌI hành động, nút AND mở MỌI kết quả.
    Lá: "goal" (GOAL_TEST đúng) hoặc "loop" (trạng thái đã có trên đường từ gốc tới nó, đúng phép thử state in path).
    Khác thuật toán: một kết quả loop không làm dừng nút AND, các kết quả khác vẫn được vẽ tiếp.
    Mở rộng lần lượt từng mức tới khi hết nút mở được, hoặc mức kế tiếp làm cây quá cap nút.

    Trả về (nodes, max_depth, complete); mỗi nút [state, parent, depth, action, k, kind] với kind:
    "goal" / "loop" / "or" (đã mở) / "open" (chưa mở vì quá cap)."""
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
    """Nút của cây đầy đủ ứng với từng nút mà thuật toán đã ghi lại (cùng hành động, cùng thứ tự kết quả k), hoặc None."""
    key = {(n[1], n[3], n[4]): i for i, n in enumerate(tree_nodes) if n[1] is not None}
    out = []
    for n in rec_nodes:
        if n["parent"] is None:
            out.append(0)
        else:
            p = out[n["parent"]]
            out.append(None if p is None else key.get((p, n["action"], n["k"])))
    return out


class AndOrRecording(Recorder):
    """Ghi lại một lần chạy AND_OR_SEARCH(problem).

    events: node_eid (trạng thái của OR_SEARCH đang chạy, hoặc của OR_SEARCH đã gọi AND_SEARCH đang chạy),
            stack (các nút OR trên ngăn xếp lời gọi = path + state), outs (các kết quả của hành động đang xét,
            tức danh sách states của AND_SEARCH), outs_st ("ok" / "fail" / None cho từng kết quả), child (kết quả đang xét)
    nodes:  state, parent, depth, action, k (thứ tự trong các kết quả), ret, ret_at
    """
    KIND = {"ao_end": "done"}

    def __init__(self, problem_id, problem, cap=None):
        super().__init__(problem_id, problem, CODE["andor"], ROLES["andor"], OFFS["andor"])
        self.cap, self.ors = cap, 0
        self.frames = []
        self.root_view = self.new_view()
        self.ckey = 0
        self.trace(lambda: AND_OR_SEARCH(self.problem))
        self.plan = self.result
        self.lines = plan_lines(self.result)
        self.solution = []
        self.replay_states = plan_states(self.result, self.init) if self.result != failure else [self.init]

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
            line=idx, cap=narration.andor_caption(role, c), dur=narration.BELIEF_DURATION.get(role, 0.7),
            kind=self.KIND.get(role, "n"), node_eid=eid, node_state=self.init if nd is None else nd["state"],
            node_depth=c["depth"], child=v["child"], child_eid=v["child_eid"], act=v["act"], gate=tuple(v["gate"]),
            verdict=v["verdict"], tn=len(self.nodes), ors=self.ors, node_title="state", child_title="kết quả",
            stack=tuple(f["eid"] for f in self.frames if f["kind"] == "or"),
            outs=() if of is None else tuple(of["outs"]), outs_st=() if of is None else tuple(of["st"]),
            path=()))

    def _enter(self, code, L):
        if code is OR_SEARCH.__code__:
            self.ors += 1
            if self.cap is not None and self.ors > self.cap:
                raise TooBig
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
            goal = is_goal(self.problem, L["state"])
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


class BeamRecording(Recorder):
    """Ghi lại một lần chạy LOCAL_BEAM_SEARCH(problem, k) với random.seed(seed).

    events: beam (k nút của vòng đang chạy), pool (các hàng xóm gom được, tức successors), picked (các nút k_best
            đã chọn), node_eid (state đang xét, hoặc top trong k_best), child (trạng thái đang so với top / vừa sinh)
    nodes:  state, parent, depth (vòng, hoặc vòng + 0.5 với hàng xóm), value, action
    """
    KIND = {"lb_found": "done", "lb_end": "done", "lb_none": "done"}

    def __init__(self, problem_id, problem, seed=1, k=BEAM_K):
        super().__init__(problem_id, problem, CODE["beam"], ROLES["beam"], OFFS["beam"])
        self.seed, self.k = seed, k
        self.round = 0
        self.beam, self.pool, self.picked = [], [], []
        self.pool_of = {}
        self.node, self.child, self.child_eid, self.act = None, None, None, None
        self.last_node = None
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
        self.solution = [self.nodes[e]["action"] for e in self.path[1:]]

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
        self.events.append(dict(
            line=idx, cap=narration.beam_caption(role, c), dur=narration.BELIEF_DURATION.get(role, 0.6),
            kind=self.KIND.get(role, "n"), node_eid=self.node,
            node_state=self.goal if shown is None else shown["state"],
            node_val=None if shown is None else shown["value"], child=self.child, child_eid=self.child_eid,
            child_val=c["child_val"], act=self.act, gate=tuple(self.gate), verdict=self.verdict, tn=len(self.nodes),
            round=self.round, node_title="đích" if shown is None else ("top" if role.startswith("kb_") else "state"),
            child_title=("state" if role.startswith("kb_") else "random_state()" if self.node is None and
                         role.startswith(("lb_rand", "lb_new", "lb_add")) else "state"),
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
                act = None if parent is None else action_between(self.problem, self.nodes[parent]["state"], st)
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
