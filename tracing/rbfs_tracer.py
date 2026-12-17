"""Ghi lại từng dòng của RBFS (core/algorithms/rbfs.py): hàm RBFS và hàm đệ quy RBFS_RECURSIVE.

Giống ids_tracer.py ở chỗ theo dõi từng lời gọi đệ quy (NGĂN XẾP LỜI GỌI, mỗi lời gọi có f_limit riêng).
Khác ở chỗ f của một nút THAY ĐỔI theo thời gian: khi một nhánh thất bại, RBFS ghi f mới (best.f) cho nút đó.
Mỗi nút giữ fh = [(chỉ số sự kiện, f)] để giao diện biết f của nút ở mỗi thời điểm.
"""
from core.algorithms.rbfs import RBFS, RBFS_RECURSIVE, infinity
from core.best_first import h_value
from core.problem import is_goal
from tracing import narration
from tracing.local_tracer import Recorder, build_code

CODE, ROLES, OFFS = build_code([(RBFS, narration.RB_ROLES), (RBFS_RECURSIVE, narration.RR_ROLES)])
NODE_LINE = ROLES.index("goal_test")                    # "Node kế" nhảy tới lời gọi kế tiếp


class _TooBig(Exception):
    pass


class RBFSRecording(Recorder):
    """Ghi lại một lần chạy RBFS(problem).

    events: frames = các lời gọi đang chạy (nút, f_limit, các nút con của nó), succ / best / alt của lời gọi
            trên đỉnh ngăn xếp, child (nút con đang xét), calls (số lời gọi đã thực hiện), path khi tìm thấy đích
    nodes:  state, parent, depth, action, g, h, fh (lịch sử f), ret ("goal" / "fail"), ret_at
    cap:    số nút tối đa được sinh, quá thì dừng (raise _TooBig): bài quá lớn để trình chiếu
    """
    KIND = {"r_return": "done"}

    def __init__(self, problem_id, problem, cap=None):
        super().__init__(problem_id, problem, CODE, ROLES, OFFS)
        self.cap = cap
        self._eid, self._keep = {}, []
        self.frames = []
        self.calls = 0
        self.path, self.solution = (), []
        self.root_eid = None
        self.root_view = self.new_view()
        self.ckey = 0
        self.trace(lambda: RBFS(self.problem))

    @staticmethod
    def new_view():
        return dict(best=None, focus=None, alt=None, child=None, act=None, gate=[None, None], verdict=None, succ=())

    @property
    def view(self):
        return self.frames[-1]["view"] if self.frames else self.root_view

    def node_add(self, node):
        if self.cap is not None and len(self.nodes) >= self.cap:
            raise _TooBig
        parent = None if node.parent is None else self._eid[id(node.parent)]
        depth = 0 if parent is None else self.nodes[parent]["depth"] + 1
        eid = self.add_node(node.state, parent, depth, action=node.action, g=node.path_cost,
                            h=h_value(self.problem, node.state), fh=[], ret=None, ret_at=None)
        self._eid[id(node)] = eid
        self._keep.append(node)
        return eid

    def set_f(self, eid, f):
        self.nodes[eid]["fh"].append((len(self.events), f))

    def cur_f(self, eid):
        fh = self.nodes[eid]["fh"]
        return fh[-1][1] if fh else None

    def chain(self, eid):
        out = []
        while eid is not None:
            out.append(eid)
            eid = self.nodes[eid]["parent"]
        out.reverse()
        return tuple(out), [self.nodes[e]["action"] for e in out[1:]]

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
            line=idx, cap=narration.rbfs_caption(role, c), dur=narration.LOCAL_DURATION.get(role, 0.6),
            kind=self.KIND.get(role, "n"), node_eid=node_eid, node_state=self.init if nd is None else nd["state"],
            node_depth=c["depth"], node_f=c["node_f"], f_limit=lim,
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
            self.emit(idx, "recurse_call", {"new_limit": min(L["f_limit"], L["alternative"])})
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
            cost = self.nodes[self.path[-1]]["g"] if r is not None and self.path else None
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
