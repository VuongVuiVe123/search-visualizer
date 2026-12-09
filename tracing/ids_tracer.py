"""Ghi lại từng dòng của IDS (core/algorithms/ids.py): giống dls_tracer.py nhưng có thêm vòng lặp ngoài.

IDS(problem) gọi DLS(problem, depth) với depth = 0, 1, 2, ...; mỗi lần DLS dựng lại cây tìm kiếm từ nút gốc
bằng Recursive_DLS(node, problem, limit). Ta theo dõi cả ba hàm:
  - mỗi lời gọi Recursive_DLS là một khung (frame) mới: đẩy lên / lấy ra khỏi NGĂN XẾP LỜI GỌI;
  - mỗi nút ghi thêm `it` = giá trị depth của vòng IDS đã sinh ra nó, để giao diện chỉ vẽ cây của vòng đang chạy;
  - các nút bị cắt vì hết giới hạn (limit == 0) ghi vào cutoffs, cũng kèm `it`.

Mã nguồn hiển thị = hàm IDS, một dòng trống, hàm DLS, một dòng trống, hàm Recursive_DLS (lấy thẳng từ core/).
Dòng "return result" có ở cả IDS và Recursive_DLS nên vai trò được nhận theo từng hàm.
"""
import inspect
import sys

from core.algorithms.ids import DLS, IDS, Recursive_DLS
from core.problem import is_goal
from problems import PROBLEMS
from tracing import narration

KIND = {"ids_return": "done"}


def _source(fn):
    lines, first = inspect.getsourcelines(fn)
    return [ln.rstrip("\n") for ln in lines], first


_IDS_CODE, IDS_FIRST_LINE = _source(IDS)
_DLS_CODE, DLS_FIRST_LINE = _source(DLS)
_REC_CODE, REC_FIRST_LINE = _source(Recursive_DLS)
DLS_OFFSET = len(_IDS_CODE) + 1
REC_OFFSET = DLS_OFFSET + len(_DLS_CODE) + 1
CODE = _IDS_CODE + [""] + _DLS_CODE + [""] + _REC_CODE


def _dls_roles(code):
    """'return "cutoff"' nằm TRƯỚC dòng "if cutoff_occurred:" là lần cắt vì hết giới hạn."""
    roles, seen_flag = [], False
    for ln in code:
        r = narration.dls_role_of(ln)
        if r == "check_flag":
            seen_flag = True
        elif r == "return_cutoff" and not seen_flag:
            r = "return_limit"
        roles.append(r)
    return roles


ROLES = [narration.ids_role_of(ln) for ln in _IDS_CODE] + [None] + _dls_roles(_DLS_CODE) + [None] + _dls_roles(_REC_CODE)
NODE_LINE = ROLES.index("goal_test")                    # dòng is_goal: nút "Node kế" nhảy tới đó


class IDSRecording:
    """Ghi lại một lần chạy IDS(problem).

    events    mỗi sự kiện ứng với một dòng code vừa chạy (dòng gọi hàm có hai sự kiện: lúc gọi, lúc trả về)
    nodes     bảng các nút đã sinh (của mọi vòng): state, parent, action, depth, it (vòng IDS sinh ra nút),
              limit (limit của lời gọi cho nút đó), ret ("goal" / "limit" / "cutoff" / "failure"), ret_at
    cutoffs   các nút bị cắt vì hết giới hạn, theo thứ tự (mỗi sự kiện chỉ ghi số lượng nc)
    path      chỉ số các nút trên đường đi lời giải;  solution  danh sách hành động của lời giải
    result    kết quả cuối cùng của IDS: danh sách trạng thái hoặc "failure"
    """

    def __init__(self, problem_id, problem):
        self.problem_id, self.problem = problem_id, problem
        self.init = problem.initial_state
        self.nodes, self.events, self.cutoffs = [], [], []
        self.solution, self.path, self.result = [], (), None
        self._eid, self._keep = {}, []
        self.it = 0                                         # giá trị depth của vòng IDS đang chạy
        self.root_eid = None                                # nút gốc của vòng đang chạy
        self.visited = 0
        self.stack = []
        self.ids_result = None                              # biến result của hàm IDS
        self.root_view = self.new_view()
        self.ckey = 0
        self._run()

    @staticmethod
    def new_view():
        return dict(act=None, child=None, child_eid=None, gate=[None, None], verdict=None)

    @property
    def view(self):
        return self.stack[-1]["view"] if self.stack else self.root_view

    def add_node(self, node, limit):
        parent = None if node.parent is None else self._eid[id(node.parent)]
        depth = 0 if parent is None else self.nodes[parent]["depth"] + 1
        self.nodes.append(dict(state=node.state, parent=parent, action=node.action, depth=depth, it=self.it,
                               limit=limit, ret=None, ret_at=None))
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
            node_eid, lim = self.root_eid, self.it
        depth = 0 if node_eid is None else self.nodes[node_eid]["depth"]
        c = dict(line=CODE[idx], action=v["act"], limit=lim, depth=depth, ids_depth=self.it, solution=self.solution,
                 is_goal=False, result=self.ids_result)
        c.update(extra)
        self.events.append(dict(
            line=idx, cap=narration.ids_caption(role, c), dur=narration.ids_duration(role, c),
            kind=KIND.get(role, "n"), act=v["act"], child=v["child"], child_eid=v["child_eid"],
            gate=tuple(v["gate"]), verdict=v["verdict"], stack=tuple(f["eid"] for f in self.stack),
            tn=len(self.nodes), nv=self.visited, nc=len(self.cutoffs), it=self.it,
            node_eid=node_eid, node_state=self.init if node_eid is None else self.nodes[node_eid]["state"],
            node_depth=depth, limit=lim, path=self.path))

    # ---------------- chạy IDS dưới sys.settrace ----------------

    def _run(self):
        ids_code, dls_code, rec_code = IDS.__code__, DLS.__code__, Recursive_DLS.__code__
        pending = {}

        def index_of(frame):
            if frame.f_code is rec_code:
                return REC_OFFSET + frame.f_lineno - REC_FIRST_LINE
            if frame.f_code is dls_code:
                return DLS_OFFSET + frame.f_lineno - DLS_FIRST_LINE
            return frame.f_lineno - IDS_FIRST_LINE

        def local(frame, event, arg):
            key = id(frame)
            if event == "line":
                idx = index_of(frame)
                role = ROLES[idx]
                if key in pending:
                    self._finish(*pending[key], role, frame.f_locals, None)
                pending[key] = (idx, role)
                self._start(idx, role, frame.f_locals)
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
            return local if frame.f_code in (ids_code, dls_code) else None

        old = sys.gettrace()
        sys.settrace(on_call)
        try:
            self.result = IDS(self.problem)
        finally:
            sys.settrace(old)

    def _enter(self, L):
        """Một lời gọi Recursive_DLS mới bắt đầu. Nút chưa có trong bảng là nút gốc của vòng IDS này."""
        node = L["node"]
        if id(node) not in self._eid:
            self.root_eid = self.add_node(node, L["limit"])
        self.stack.append(dict(eid=self._eid[id(node)], limit=L["limit"], view=self.new_view()))
        self.visited += 1

    def _leave(self, ret):
        top = self.stack.pop()
        nd = self.nodes[top["eid"]]
        if isinstance(ret, list):
            nd["ret"] = "goal"
        elif ret == "cutoff" and top["limit"] == 0:
            nd["ret"] = "limit"
        else:
            nd["ret"] = ret
        nd["ret_at"] = len(self.events)

    def _start(self, idx, role, L):
        """Dòng `idx` vừa BẮT ĐẦU chạy: các dòng gọi hàm cần một sự kiện ngay lúc này (trước khi vào hàm con)."""
        if role == "recurse":
            self.view["verdict"] = "call"
            self.emit(idx, "recurse_call", {})
        elif role == "start":
            self.emit(idx, "start_call", {})
        elif role == "ids_call":
            self.it = L["depth"]                            # vòng mới: cây tìm kiếm dựng lại từ đầu
            self.root_eid = None
            self.root_view = self.new_view()
            self.emit(idx, "ids_call_start", {})

    def _finish(self, idx, role, next_role, L, ret):
        v = self.view
        if role == "start":
            self.emit(idx, "start_end", {"ret": ret})
        elif role == "ids_call":
            self.ids_result = L["result"]
            self.emit(idx, "ids_call_end", {})
        elif role == "ids_loop":
            self.it = L["depth"]
            self.emit(idx, role, {})
        elif role == "ids_next":
            self.ids_result = None
            self.emit(idx, role, {"ids_depth": L["depth"] - 1})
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
            if next_role != "make_child":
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
            self.emit(idx, role, {})                        # ids_init, ids_check, ids_return, return_*, flag_*, dòng lạ
