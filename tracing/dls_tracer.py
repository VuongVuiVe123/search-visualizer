"""Ghi lại từng dòng của DLS đệ quy (core/algorithms/dls.py), giống tracer.py nhưng cho hàm đệ quy.

Khác với BFS / DFS / UCS (một vòng lặp trong một hàm), DLS gọi lại chính nó: mỗi lần recursive_dls được gọi
là một "khung" (frame) mới của Python. Vì vậy ở đây ta theo dõi từng khung riêng và giữ NGĂN XẾP LỜI GỌI:
lời gọi mới đẩy nút của nó lên, lời gọi kết thúc thì lấy ra. Ngăn xếp này đóng vai trò "frontier" của DLS
và được giao diện vẽ ở khung CALL STACK; các nút bị cắt vì hết giới hạn được vẽ ở khung CUTOFF.

Mã nguồn hiển thị = hàm recursive_dls, một dòng trống, rồi hàm DLS (đều lấy thẳng từ core/, không chép lại).
"""
import inspect
import sys

from core.algorithms.dls import DLS, recursive_dls
from core.problem import is_goal
from problems import PROBLEMS
from tracing import narration

KIND = {"start_end": "done"}


def _source(fn):
    lines, first = inspect.getsourcelines(fn)
    return [ln.rstrip("\n") for ln in lines], first


_REC_CODE, REC_FIRST_LINE = _source(recursive_dls)
_DLS_CODE, DLS_FIRST_LINE = _source(DLS)
DLS_OFFSET = len(_REC_CODE) + 1                          # hàm DLS hiển thị ngay dưới, cách một dòng trống
CODE = _REC_CODE + [""] + _DLS_CODE


def code_roles(code):
    """Vai trò của từng dòng. 'return "cutoff"' nằm TRƯỚC dòng "if cutoff_occurred:" là lần cắt vì hết giới hạn."""
    roles, seen_flag = [], False
    for ln in code:
        r = narration.dls_role_of(ln)
        if r == "check_flag":
            seen_flag = True
        elif r == "return_cutoff" and not seen_flag:
            r = "return_limit"
        roles.append(r)
    return roles


ROLES = code_roles(CODE)
NODE_LINE = ROLES.index("goal_test")                    # dòng is_goal: nút "Node kế" nhảy tới đó


class DLSRecording:
    """Ghi lại một lần chạy DLS(problem, limit).

    events    mỗi sự kiện ứng với một dòng code vừa chạy (dòng gọi đệ quy có hai sự kiện: lúc gọi, lúc trả về)
    nodes     bảng các nút đã sinh: state, parent, action, depth, limit (limit của lời gọi cho nút đó),
              ret (nút đó trả về gì: "goal" / "limit" / "cutoff" / "failure"), ret_at (từ sự kiện số mấy thì đã trả về)
    cutoffs   các nút bị cắt vì hết giới hạn, theo thứ tự (mỗi sự kiện chỉ ghi số lượng nc)
    path      chỉ số các nút trên đường đi lời giải;  solution  danh sách hành động của lời giải
    result    kết quả cuối cùng của DLS: danh sách trạng thái, "cutoff" hoặc "failure"
    """

    def __init__(self, problem_id, problem, limit):
        self.problem_id, self.problem, self.limit = problem_id, problem, limit
        self.init = problem.initial_state
        self.nodes, self.events, self.cutoffs = [], [], []
        self.solution, self.path, self.result = [], (), None
        self._eid, self._keep = {}, []                      # id(Node) -> chỉ số trong bảng nút
        self.root_eid = None
        self.visited = 0                                    # số lần gọi recursive_dls (số nút đã thăm)
        self.stack = []                                     # ngăn xếp lời gọi: dict(eid, limit, view)
        self.root_view = self.new_view()                    # phần hình khi đang ở trong hàm DLS
        self.ckey = 0
        self._run()

    @staticmethod
    def new_view():
        return dict(act=None, child=None, child_eid=None,
                    gate=[None, None],                      # [is_goal?, limit == 0?]
                    verdict=None)                           # goal / limit / call / cutoff / failure / found

    @property
    def view(self):
        return self.stack[-1]["view"] if self.stack else self.root_view

    def add_node(self, node, limit):
        parent = None if node.parent is None else self._eid[id(node.parent)]
        depth = 0 if parent is None else self.nodes[parent]["depth"] + 1
        self.nodes.append(dict(state=node.state, parent=parent, action=node.action, depth=depth, limit=limit,
                               ret=None, ret_at=None))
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
        v = self.view
        if self.stack:
            node_eid, lim = self.stack[-1]["eid"], self.stack[-1]["limit"]
        else:
            node_eid, lim = self.root_eid, self.limit
        depth = 0 if node_eid is None else self.nodes[node_eid]["depth"]
        c = dict(line=CODE[idx], action=v["act"], limit=lim, depth=depth, solution=self.solution, is_goal=False)
        c.update(extra)
        self.events.append(dict(
            line=idx, cap=narration.dls_caption(role, c), dur=narration.dls_duration(role, c),
            kind=KIND.get(role, "n"), act=v["act"], child=v["child"], child_eid=v["child_eid"],
            gate=tuple(v["gate"]), verdict=v["verdict"], stack=tuple(f["eid"] for f in self.stack),
            tn=len(self.nodes), nv=self.visited, nc=len(self.cutoffs),
            node_eid=node_eid, node_state=self.init if node_eid is None else self.nodes[node_eid]["state"],
            node_depth=depth, limit=lim, path=self.path))

    # ---------------- chạy DLS dưới sys.settrace ----------------

    def _run(self):
        rec_code, dls_code = recursive_dls.__code__, DLS.__code__
        pending = {}                    # mỗi khung: dòng vừa bắt đầu chạy (chỉ số dòng, vai trò)

        def index_of(frame):
            if frame.f_code is rec_code:
                return frame.f_lineno - REC_FIRST_LINE
            return DLS_OFFSET + frame.f_lineno - DLS_FIRST_LINE

        def local(frame, event, arg):
            key = id(frame)
            if event == "line":
                idx = index_of(frame)
                role = ROLES[idx]
                if key in pending:                          # dòng trước đó của khung này vừa chạy xong
                    self._finish(*pending[key], role, frame.f_locals, None)
                pending[key] = (idx, role)
                self._start(idx, role)
            elif event == "return":
                if key in pending:
                    self._finish(*pending.pop(key), None, frame.f_locals, arg)
                if frame.f_code is rec_code:
                    self._leave(arg)
            return local

        def on_call(frame, event, arg):
            if frame.f_code is rec_code:
                self._enter(frame.f_locals)
                return local
            return local if frame.f_code is dls_code else None

        old = sys.gettrace()
        sys.settrace(on_call)
        try:
            DLS(self.problem, self.limit)
        finally:
            sys.settrace(old)

    def _enter(self, L):
        """Một lời gọi recursive_dls mới bắt đầu: đẩy nút của nó lên ngăn xếp."""
        self.stack.append(dict(eid=self._eid[id(L["node"])], limit=L["limit"], view=self.new_view()))
        self.visited += 1

    def _leave(self, ret):
        """Lời gọi trên cùng kết thúc với kết quả `ret`: lấy ra khỏi ngăn xếp, ghi kết quả vào bảng nút."""
        top = self.stack.pop()
        nd = self.nodes[top["eid"]]
        if isinstance(ret, list):
            nd["ret"] = "goal"
        elif ret == "cutoff" and top["limit"] == 0:
            nd["ret"] = "limit"
        else:
            nd["ret"] = ret
        nd["ret_at"] = len(self.events)

    def _start(self, idx, role):
        """Dòng `idx` vừa BẮT ĐẦU chạy. Hai dòng gọi đệ quy cần một sự kiện ngay lúc này (trước khi vào lời gọi con)."""
        if role == "recurse":
            self.view["verdict"] = "call"
            self.emit(idx, "recurse_call", {})
        elif role == "start":
            self.emit(idx, "start_call", {})

    def _finish(self, idx, role, next_role, L, ret):
        """Dòng `idx` vừa chạy xong; L là các biến của khung đó; ret là giá trị trả về nếu khung vừa kết thúc."""
        v = self.view
        if role == "make_root":
            self.root_eid = self.add_node(L["node"], self.limit)
            self.emit(idx, role, {})
        elif role == "start":
            self.result = ret
            self.emit(idx, "start_end", {"ret": ret})
        elif role == "goal_test":
            goal = is_goal(self.problem, L["node"].state)
            v["gate"][0] = goal
            if goal:
                v["verdict"] = "goal"
                self.path, self.solution = self.chain(self._eid[id(L["node"])])
            self.emit(idx, role, {"is_goal": goal})
        elif role == "limit_test":
            v["gate"][1] = L["limit"] == 0
            if L["limit"] == 0:
                v["verdict"] = "limit"
            self.emit(idx, role, {})
        elif role == "return_limit":
            self.cutoffs.append(self.stack[-1]["eid"])
            self.emit(idx, role, {})
        elif role == "for_action":
            if next_role != "make_child":                   # hết hành động: thoát vòng for
                return
            v.update(act=L["action"], child=None, child_eid=None, verdict=None)
            self.emit(idx, role, {})
        elif role == "make_child":
            self.ckey += 1
            child_limit = L["limit"] - 1
            v["child_eid"] = self.add_node(L["child"], child_limit)
            v["child"] = (L["child"].state, self._eid[id(L["node"])], self.ckey, child_limit)
            describe = PROBLEMS[self.problem_id].describe_action(L["action"])
            self.emit(idx, role, {"describe": describe})
        elif role == "recurse":
            r = L["result"]
            v["verdict"] = "found" if isinstance(r, list) else r
            self.emit(idx, "recurse_end", {"result": r})
        elif role in ("is_cutoff", "is_found"):
            self.emit(idx, role, {"result": L["result"]})
        elif role == "check_flag":
            self.emit(idx, role, {"flag": L["cutoff_occurred"]})
        else:
            self.emit(idx, role, {})                        # return_solution, flag_false, flag_true, return_*, dòng lạ
