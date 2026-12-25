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


class CSP:
    def __init__(self, variables, domains, neighbors, arcs, constraint):
        self.variables = variables
        self.domains = domains
        self.neighbors = neighbors
        self.arcs = arcs
        self.constraint = constraint


def copy_domains(domains):
    new_domains = {}
    for var in domains:
        new_domains[var] = list(domains[var])
    return new_domains


def REMOVE_FIRST(queue):
    arc = queue[0]
    del queue[0]
    return arc


def AC3(csp):
    queue = list(csp.arcs)
    while len(queue) > 0:
        Xi, Xj = REMOVE_FIRST(queue)
        if RM_INCONSISTENT_VALUES(csp, Xi, Xj):
            if len(csp.domains[Xi]) == 0:
                return False
            for Xk in csp.neighbors[Xi]:
                if (Xk, Xi) not in queue:
                    queue.append((Xk, Xi))
    return True


def RM_INCONSISTENT_VALUES(csp, Xi, Xj):
    removed = False
    for x in list(csp.domains[Xi]):
        satisfied = False
        for y in csp.domains[Xj]:
            if csp.constraint(Xi, x, Xj, y):
                satisfied = True
        if not satisfied:
            csp.domains[Xi].remove(x)
            removed = True
    return removed


def is_complete(assignment, csp):
    return len(assignment) == len(csp.variables)


def SELECT_UNASSIGNED_VARIABLE(assignment, csp):
    for var in csp.variables:
        if var not in assignment:
            return var
    return None


def ORDER_DOMAIN_VALUES(var, assignment, csp):
    return list(csp.domains[var])


def add_inferences(csp, inferences):
    for var in inferences:
        for value in inferences[var]:
            csp.domains[var].remove(value)


def remove_inferences(csp, inferences, saved_domains):
    for var in inferences:
        csp.domains[var] = saved_domains[var]


def BACKTRACKING_SEARCH(csp, INFERENCE):
    return BACKTRACK({}, csp, INFERENCE)


def BACKTRACK(assignment, csp, INFERENCE):
    if is_complete(assignment, csp):
        return assignment
    var = SELECT_UNASSIGNED_VARIABLE(assignment, csp)
    for value in ORDER_DOMAIN_VALUES(var, assignment, csp):
        if is_consistent(var, value, assignment, csp):
            assignment[var] = value
            saved_domains = copy_domains(csp.domains)
            inferences = INFERENCE(csp, var, value, assignment)
            if inferences is not None:
                add_inferences(csp, inferences)
                result = BACKTRACK(assignment, csp, INFERENCE)
                if result is not None:
                    return result
                remove_inferences(csp, inferences, saved_domains)
            del assignment[var]
    return None


def is_consistent(var, value, assignment, csp):
    for neighbor in csp.neighbors[var]:
        if neighbor in assignment:
            if not csp.constraint(var, value, neighbor, assignment[neighbor]):
                return False
    return True


def NO_INFERENCE(csp, var, value, assignment):
    return {}


def FORWARD_CHECKING(csp, var, value, assignment):
    inferences = {}
    for neighbor in csp.neighbors[var]:
        if neighbor not in assignment:
            removed = []
            for y in csp.domains[neighbor]:
                if not csp.constraint(var, value, neighbor, y):
                    removed.append(y)
            if len(removed) == len(csp.domains[neighbor]):
                return None
            inferences[neighbor] = removed
    return inferences


VARIABLES = ["WA", "NT", "SA", "Q", "NSW", "V", "T"]
COLORS = ["R", "G", "B"]
EDGES = [("WA", "NT"), ("WA", "SA"), ("NT", "Q"), ("NT", "SA"), ("SA", "Q"),
         ("SA", "NSW"), ("SA", "V"), ("V", "NSW"), ("NSW", "Q")]


def make_neighbors(variables, edges):
    neighbors = {}
    for var in variables:
        neighbors[var] = []
    for x, y in edges:
        neighbors[x].append(y)
        neighbors[y].append(x)
    return neighbors


def different(Xi, x, Xj, y):
    return x != y


def make_map_csp(order, assigned):
    domains = {}
    for var in order:
        domains[var] = list(COLORS)
    for var in assigned:
        domains[var] = [assigned[var]]
    arcs = []
    for x, y in EDGES:
        arcs.append((x, y))
        arcs.append((y, x))
    return CSP(order, domains, make_neighbors(order, EDGES), arcs, different)


def less(x, y):
    return x < y


def greater(x, y):
    return x > y


def not_equal(x, y):
    return x != y


RELATIONS = {
    ("A", "B"): less, ("B", "A"): greater,
    ("B", "K"): less, ("K", "B"): greater,
    ("A", "K"): not_equal, ("K", "A"): not_equal,
}


def constraint_abk(Xi, x, Xj, y):
    return RELATIONS[(Xi, Xj)](x, y)


def make_abk_csp():
    variables = ["A", "B", "K"]
    domains = {"A": [1, 2, 3], "B": [1, 2, 3], "K": [1, 2]}
    neighbors = {"A": ["B", "K"], "B": ["A", "K"], "K": ["B", "A"]}
    arcs = [("A", "B"), ("B", "A"), ("B", "K"), ("K", "B"), ("A", "K"), ("K", "A")]
    return CSP(variables, domains, neighbors, arcs, constraint_abk)


def make_csp(setup):
    if setup["kind"] == "abk":
        return make_abk_csp()
    return make_map_csp(list(setup["order"]), setup["assigned"])


def map_setup(order=None, assigned=None):
    return {"kind": "map", "order": list(order or VARIABLES), "assigned": dict(assigned or {})}


PRESETS = {
    "ac3": [
        ["WA=R, Q=G", map_setup(assigned={"WA": "R", "Q": "G"})],
        ["WA=R, NT=G", map_setup(assigned={"WA": "R", "NT": "G"})],
        ["A < B < K", {"kind": "abk"}],
    ],
    "backtracking": [
        ["Thứ tự 1", map_setup(["WA", "NT", "SA", "V", "Q", "NSW", "T"])],
        ["Thứ tự 2", map_setup(["WA", "NT", "NSW", "Q", "SA", "V", "T"])],
        ["A < B < K", {"kind": "abk"}],
    ],
}


def random_setup(algo):
    if algo == "ac3":
        names = random.sample(VARIABLES, random.randint(1, 3))
        return map_setup(assigned={var: random.choice(COLORS) for var in VARIABLES if var in names})
    return map_setup(random.sample(VARIABLES, len(VARIABLES)))


CSP_INFO = {
    "ac3": {"name": "AC-3", "full": "AC-3", "color": [90, 200, 255], "hotkey": "a", "jump": "Cung kế",
            "sub": "nhất quán cung (arc consistency)"},
    "backtracking": {"name": "Backtracking", "full": "Backtracking Search", "color": [255, 140, 190], "hotkey": "b",
                     "jump": "Giá trị kế", "sub": "gán từng biến, sai thì quay lui"},
}
INFERENCES = {"fc": FORWARD_CHECKING, "none": NO_INFERENCE}
INFERENCE_NAMES = {"fc": "Forward checking", "none": "Không suy diễn"}

ROLES = {
    "AC3": {
        "queue = list(csp.arcs)": "init", "while len(queue) > 0:": "while", "Xi, Xj = REMOVE_FIRST(queue)": "take",
        "if RM_INCONSISTENT_VALUES(csp, Xi, Xj):": "revise", "if len(csp.domains[Xi]) == 0:": "empty",
        "return False": "fail", "for Xk in csp.neighbors[Xi]:": "for_k", "if (Xk, Xi) not in queue:": "in_queue",
        "queue.append((Xk, Xi))": "push", "return True": "success"},
    "RM_INCONSISTENT_VALUES": {
        "removed = False": "removed0", "for x in list(csp.domains[Xi]):": "for_x", "satisfied = False": "sat0",
        "for y in csp.domains[Xj]:": "for_y", "if csp.constraint(Xi, x, Xj, y):": "test", "satisfied = True": "sat1",
        "if not satisfied:": "not_sat", "csp.domains[Xi].remove(x)": "delete", "removed = True": "removed1",
        "return removed": "ret_removed"},
    "BACKTRACK": {
        "if is_complete(assignment, csp):": "complete", "return assignment": "solution",
        "var = SELECT_UNASSIGNED_VARIABLE(assignment, csp)": "select",
        "for value in ORDER_DOMAIN_VALUES(var, assignment, csp):": "for_value",
        "if is_consistent(var, value, assignment, csp):": "consistent", "assignment[var] = value": "assign",
        "saved_domains = copy_domains(csp.domains)": "save",
        "inferences = INFERENCE(csp, var, value, assignment)": "infer", "if inferences is not None:": "infer_ok",
        "add_inferences(csp, inferences)": "add", "result = BACKTRACK(assignment, csp, INFERENCE)": "recurse",
        "if result is not None:": "result_ok", "return result": "ret_result",
        "remove_inferences(csp, inferences, saved_domains)": "restore", "del assignment[var]": "unassign",
        "return None": "exhausted"},
    "is_consistent": {
        "for neighbor in csp.neighbors[var]:": "c_for", "if neighbor in assignment:": "c_in",
        "if not csp.constraint(var, value, neighbor, assignment[neighbor]):": "c_test", "return False": "c_false",
        "return True": "c_true"},
    "FORWARD_CHECKING": {
        "inferences = {}": "f_init", "for neighbor in csp.neighbors[var]:": "f_for",
        "if neighbor not in assignment:": "f_in", "removed = []": "f_removed", "for y in csp.domains[neighbor]:": "f_y",
        "if not csp.constraint(var, value, neighbor, y):": "f_test", "removed.append(y)": "f_append",
        "if len(removed) == len(csp.domains[neighbor]):": "f_empty", "return None": "f_none",
        "inferences[neighbor] = removed": "f_set", "return inferences": "f_ret"},
    "NO_INFERENCE": {"return {}": "no_infer"},
}
BODY = {"while": "take", "revise": "empty", "empty": "fail", "for_k": "in_queue", "in_queue": "push", "for_x": "sat0",
        "for_y": "test", "test": "sat1", "not_sat": "delete", "complete": "solution", "for_value": "consistent",
        "consistent": "assign", "infer_ok": "add", "result_ok": "ret_result", "c_for": "c_in", "c_in": "c_test",
        "c_test": "c_false", "f_for": "f_in", "f_in": "f_removed", "f_y": "f_test", "f_test": "f_append",
        "f_empty": "f_none"}
SHORT = {"removed0", "sat0", "sat1", "removed1", "while", "save", "f_init", "f_removed", "f_append"}
LONG = {"delete", "fail", "success", "solution", "exhausted", "add", "restore", "assign", "f_none", "infer_ok"}


def show_domain(values):
    return "{" + ",".join(str(v) for v in values) + "}"


def csp_functions(algo, inference):
    return [AC3, RM_INCONSISTENT_VALUES] if algo == "ac3" else [BACKTRACK, is_consistent, INFERENCES[inference]]


def csp_code(algo, inference):
    code, where, roles = [], {}, []
    for fn in csp_functions(algo, inference):
        lines, first = inspect.getsourcelines(fn)
        lines = [ln.rstrip("\n") for ln in lines]
        if code:
            code.append("")
            roles.append(None)
        where[fn.__code__] = (first, len(code))
        for ln in lines:
            code.append(ln)
            roles.append(ROLES[fn.__name__].get(ln.strip()))
    return code, where, roles


class CSPRecording:
    def __init__(self, algo, setup, inference="fc"):
        self.algo, self.inference, self.csp = algo, inference, make_csp(setup)
        self.code, self.where, self.roles = csp_code(algo, inference)
        self.dom0 = copy_domains(self.csp.domains)
        self.events, self.rows, self.frames = [], [], []
        self.queue, self.assignment = [], {}
        self.focus = dict(a=None, b=None, x=None, y=None, test=None)
        self.marks, self.pushed, self.verdict = {}, None, None
        self.step = self.deleted = self.tries = self.backs = 0
        self.result = self._run()
        self.found = bool(self.result)

    def _run(self):
        def local(frame, event, arg):
            top = self.frames[-1]
            if event == "line":
                first, base = self.where[frame.f_code]
                idx = base + frame.f_lineno - first
                self._finish(top, self.roles[idx], frame.f_locals)
                top[0] = idx
            elif event == "return":
                self._finish(top, None, frame.f_locals, arg)
                self.frames.pop()
            return local

        def on_call(frame, event, arg):
            if frame.f_code not in self.where:
                return None
            if self.frames and self.frames[-1][0] is not None:
                self._emit(self.frames[-1][0], "call_" + self.roles[self.frames[-1][0]], frame.f_back.f_locals, None, None)
            self.frames.append([None])
            return local

        old = sys.gettrace()
        sys.settrace(on_call)
        try:
            if self.algo == "ac3":
                return AC3(self.csp)
            return BACKTRACKING_SEARCH(self.csp, INFERENCES[self.inference])
        finally:
            sys.settrace(old)

    def _finish(self, top, next_role, L, ret=None):
        if top[0] is not None:
            role = self.roles[top[0]]
            self._emit(top[0], role, L, BODY.get(role) == next_role if role in BODY else None, ret)

    def _set(self, **kw):
        self.focus = dict(dict(a=None, b=None, x=None, y=None, test=None), **kw)

    def _emit(self, idx, role, L, yes, ret):
        self.pushed, self.verdict = None, None
        cap = (self._ac3 if self.algo == "ac3" else self._backtrack)(role, L, yes)
        dur = 0.55 if role in SHORT else 1.4 if role in LONG else 0.9
        jump = role == "take" or (role == "for_value" and bool(yes))
        if self.algo == "ac3":
            chips = [["Cung đã xét", self.step], ["Giá trị đã xóa", self.deleted], ["Trong queue", len(self.queue)]]
        else:
            chips = [["Giá trị đã thử", self.tries], ["Quay lui", self.backs], ["Đã gán", len(self.assignment)]]
        self.events.append(dict(
            self.focus, line=idx, cap=cap, dur=dur, jump=jump, dom=copy_domains(self.csp.domains), tn=len(self.rows),
            queue=[list(arc) for arc in self.queue], asg=dict(self.assignment), marks=copy_domains(self.marks),
            pushed=self.pushed, verdict=self.verdict, chips=chips, level=max(0, len(self.frames) - 1)))

    def _ac3(self, role, L, yes):
        D = self.csp.domains
        Xi, Xj, x, y = L.get("Xi"), L.get("Xj"), L.get("x"), L.get("y")
        if "queue" in L:
            self.queue = list(L["queue"])
        if role == "init":
            return f"Đưa cả {len(self.queue)} cung vào queue. Mỗi ràng buộc giữa hai biến cho hai cung ngược chiều nhau."
        if role == "while":
            if not yes:
                self._set()
            return f"Queue còn {len(self.queue)} cung → xét tiếp." if yes else "Queue rỗng → không còn cung nào phải xét."
        if role == "take":
            self.step += 1
            self.before = list(D[Xi])
            self._set(a=Xi, b=Xj)
            return f"Bước {self.step}: lấy cung {Xi}-{Xj} ở đầu queue. Kiểm tra từng giá trị của {Xi} theo {Xj}."
        if role == "call_revise":
            return f"Gọi RM_INCONSISTENT_VALUES: mỗi giá trị trong D({Xi}) phải có ít nhất một giá trị trong D({Xj}) đi cùng được."
        if role == "revise":
            gone = [v for v in self.before if v not in D[Xi]]
            self._set(a=Xi, b=Xj)
            self.rows.append(dict(cells=[str(self.step), f"{Xi}-{Xj}", show_domain(gone) if gone else "không xóa",
                                         f"D({Xi}) = {show_domain(D[Xi])}"],
                                  tone="bad" if not D[Xi] else "warn" if gone else "dim", queue=self.queue, gone=len(gone)))
            if yes:
                return f"D({Xi}) vừa bị xóa {show_domain(gone)}, còn {show_domain(D[Xi])} → phải xem lại các biến kề."
            return f"Không xóa giá trị nào của {Xi} → cung {Xi}-{Xj} đã nhất quán."
        if role == "removed0":
            return "removed = False: chưa xóa giá trị nào."
        if role == "for_x":
            if not yes:
                self._set(a=Xi, b=Xj)
                return f"Đã xét hết các giá trị của {Xi}."
            self._set(a=Xi, b=Xj, x=x)
            return f"Lấy {Xi} = {x}. Tìm trong D({Xj}) = {show_domain(D[Xj])} một giá trị đi cùng được."
        if role == "sat0":
            return f"satisfied = False: chưa thấy giá trị nào của {Xj} hợp với {Xi} = {x}."
        if role == "for_y":
            if not yes:
                self._set(a=Xi, b=Xj, x=x)
                return f"Đã thử hết các giá trị của {Xj} với {Xi} = {x}."
            self._set(a=Xi, b=Xj, x=x, y=y)
            return f"Thử {Xj} = {y}."
        if role == "test":
            self._set(a=Xi, b=Xj, x=x, y=y, test=yes)
            return f"{Xi} = {x} và {Xj} = {y}: " + ("thỏa ràng buộc." if yes else "vi phạm ràng buộc.")
        if role == "sat1":
            return f"satisfied = True: {Xi} = {x} có {Xj} = {y} đi cùng → giữ lại."
        if role == "not_sat":
            self._set(a=Xi, b=Xj, x=x)
            if yes:
                self.marks = {Xi: [x]}
                return f"Không giá trị nào của {Xj} hợp với {Xi} = {x} → phải xóa {x}."
            return f"{Xi} = {x} đã có giá trị đi cùng → giữ."
        if role == "delete":
            self.marks = {}
            self.deleted += 1
            self.verdict = ["bad", f"Xóa {x} khỏi D({Xi})"]
            return f"Xóa {x} → D({Xi}) = {show_domain(D[Xi])}."
        if role == "removed1":
            return f"removed = True: miền của {Xi} đã thay đổi."
        if role == "ret_removed":
            return f"Trả về {L['removed']}: " + (f"D({Xi}) có thay đổi." if L["removed"] else f"D({Xi}) giữ nguyên.")
        if role == "empty":
            return (f"D({Xi}) rỗng → {Xi} không còn giá trị nào để chọn." if yes
                    else f"D({Xi}) = {show_domain(D[Xi])} chưa rỗng → đưa các cung trỏ vào {Xi} trở lại queue.")
        if role == "fail":
            self.verdict = ["bad", "Failure: có miền rỗng"]
            return f"Trả về False: D({Xi}) rỗng nên bài toán vô nghiệm."
        Xk = L.get("Xk")
        if role == "for_k":
            self._set(a=Xk if yes else Xi, b=Xi if yes else None)
            return (f"{Xk} kề với {Xi}: miền của {Xi} đã nhỏ đi nên cung {Xk}-{Xi} có thể không còn nhất quán." if yes
                    else f"Đã xem hết các biến kề của {Xi}.")
        if role == "in_queue":
            return f"Cung {Xk}-{Xi} " + ("chưa có trong queue → thêm vào." if yes else "đang có sẵn trong queue → bỏ qua.")
        if role == "push":
            self.pushed = [Xk, Xi]
            self.rows[-1]["queue"] = self.queue
            return f"Thêm cung {Xk}-{Xi} vào cuối queue."
        self._set()
        self.verdict = ["gold", "Các cung đều nhất quán"]
        if all(len(D[v]) == 1 for v in D):
            return "Trả về True: mọi miền còn đúng một giá trị, đó chính là lời giải."
        return "Trả về True: mọi cung nhất quán. Biến còn nhiều giá trị thì phải tìm tiếp (vd. Backtracking)."

    def _row(self, var, value, fc, result, tone):
        self.rows.append(dict(cells=[var, str(value), fc, result], tone=tone, depth=len(self.frames) - 1))

    def _backtrack(self, role, L, yes):
        D, A = self.csp.domains, self.assignment
        var, value, nb = L.get("var"), L.get("value"), L.get("neighbor")
        if "assignment" in L:
            self.assignment = A = dict(L["assignment"])
        if role == "complete":
            self._set()
            return ("Mọi biến đều đã được gán → xong." if yes
                    else f"Mới gán {len(A)}/{len(self.csp.variables)} biến → chưa xong.")
        if role == "solution":
            self.verdict = ["gold", "Tìm thấy lời giải"]
            return "Trả về assignment: đây là lời giải."
        if role == "select":
            self._set(a=var)
            return f"Chọn biến chưa gán đầu tiên theo thứ tự: {var}, miền {show_domain(D[var])}."
        if role == "for_value":
            if not yes:
                self._set(a=var)
                return f"Đã thử hết các giá trị của {var}."
            self.tries += 1
            self._set(a=var, x=value)
            return f"Thử {var} = {value}."
        if role == "call_consistent":
            return f"Gọi is_consistent: {var} = {value} có vi phạm với biến kề nào đã gán không?"
        if role == "consistent":
            self._set(a=var, x=value)
            if yes:
                return f"{var} = {value} không vi phạm ràng buộc nào."
            self._row(var, value, "-", "Trùng màu" if value in ("R", "G", "B") else "Vi phạm", "warn")
            self.verdict = ["bad", f"Bỏ {var} = {value}"]
            return f"{var} = {value} vi phạm ràng buộc → thử giá trị khác."
        if role == "assign":
            self._set(a=var, x=value)
            self.verdict = ["ok", f"Gán {var} = {value}"]
            return f"Gán {var} = {value}."
        if role == "save":
            return "Lưu lại các miền để khôi phục nếu phải quay lui."
        if role == "call_infer":
            return ("Gọi FORWARD_CHECKING: xem các biến kề chưa gán mất những giá trị nào." if self.inference == "fc"
                    else "Gọi NO_INFERENCE: không suy diễn gì thêm.")
        if role == "infer":
            self._set(a=var, x=value)
            inf = L["inferences"]
            if inf is None:
                return "inferences = None: có biến kề bị rỗng miền."
            cut = [f"{v} mất {show_domain(inf[v])}" for v in inf if inf[v]]
            return "inferences: " + ("; ".join(cut) + "." if cut else "không biến nào mất giá trị.")
        if role == "infer_ok":
            if yes:
                return "Không có biến nào bị rỗng miền → đi tiếp."
            self.marks = {}
            self._row(var, value, "có biến bị rỗng", "Failure", "bad")
            self.verdict = ["bad", "Failure: có biến bị rỗng"]
            return f"Có biến bị rỗng miền → {var} = {value} chắc chắn không đi tới lời giải."
        if role == "add":
            self.marks = {}
            inf = L["inferences"]
            fc = " ".join(f"{v}={show_domain(D[v])}" for v in inf)
            self._row(var, value, fc or "-", "Next", "ok")
            return "Xóa các giá trị đó khỏi miền của biến kề." if any(inf.values()) else "Không có giá trị nào phải xóa."
        if role == "call_recurse":
            return "Gọi đệ quy BACKTRACK để gán biến tiếp theo."
        if role == "recurse":
            self._set(a=var, x=value)
            return ("Lời gọi đệ quy trả về lời giải." if L["result"] is not None
                    else f"Lời gọi đệ quy trả về None: với {var} = {value} không có lời giải.")
        if role == "result_ok":
            if yes:
                return "result khác None → có lời giải."
            self.backs += 1
            self._row(var, value, "-", f"Quay lui, xóa {var}={value}", "bad")
            self.verdict = ["bad", f"Quay lui, xóa {var} = {value}"]
            return f"result là None → quay lui, bỏ {var} = {value}."
        if role == "ret_result":
            self.verdict = ["gold", "Tìm thấy lời giải"]
            return "Trả lời giải lên lời gọi phía trên."
        if role == "restore":
            return "Khôi phục miền của các biến kề như trước khi gán."
        if role == "unassign":
            return f"Xóa {var} = {value} khỏi assignment."
        if role == "exhausted":
            self.verdict = ["bad", "Hết giá trị → trả về None" if A else "Không tìm thấy lời giải"]
            return f"{var} không còn giá trị nào để thử → trả về None" + (", báo cho lời gọi phía trên quay lui." if A else ".")
        if role == "c_for":
            if not yes:
                self._set(a=var, x=value)
                return f"Đã xem hết các biến kề của {var}."
            self._set(a=var, b=nb, x=value)
            return f"Xem biến kề {nb}."
        if role == "c_in":
            if yes:
                self._set(a=var, b=nb, x=value, y=A[nb])
            return f"{nb} đã gán = {A[nb]} → phải so sánh." if yes else f"{nb} chưa gán → bỏ qua."
        if role == "c_test":
            self._set(a=var, b=nb, x=value, y=A[nb], test=not yes)
            return f"{var} = {value} và {nb} = {A[nb]}: " + ("vi phạm ràng buộc." if yes else "không vi phạm.")
        if role == "c_false":
            return "Trả về False: không gán được giá trị này."
        if role == "c_true":
            return "Trả về True: gán được giá trị này."
        y = L.get("y")
        if role == "f_init":
            return "inferences = {}: chưa có giá trị nào bị loại."
        if role == "f_for":
            if not yes:
                self._set(a=var, x=value)
                return f"Đã xem hết các biến kề của {var}."
            self._set(a=var, b=nb, x=value)
            return f"Xem biến kề {nb}."
        if role == "f_in":
            return (f"{nb} chưa gán → kiểm tra miền {show_domain(D[nb])}." if yes else f"{nb} đã gán → bỏ qua.")
        if role == "f_removed":
            return f"removed = []: các giá trị của {nb} sẽ bị loại."
        if role == "f_y":
            self._set(a=var, b=nb, x=value, y=y if yes else None)
            return f"Xét {nb} = {y}." if yes else f"Đã xét hết miền của {nb}."
        if role == "f_test":
            self._set(a=var, b=nb, x=value, y=y, test=not yes)
            return f"{var} = {value} và {nb} = {y}: " + ("vi phạm → loại." if yes else "không vi phạm → giữ.")
        if role == "f_append":
            self.marks = dict(self.marks, **{nb: list(L["removed"])})
            return f"Đánh dấu loại {nb} = {y}."
        if role == "f_empty":
            return (f"Miền của {nb} bị loại hết → {nb} không còn giá trị nào." if yes
                    else f"{nb} vẫn còn {show_domain([v for v in D[nb] if v not in L['removed']])}.")
        if role == "f_none":
            self.verdict = ["bad", f"D({nb}) bị rỗng"]
            return "Trả về None: gán như vậy sẽ thất bại."
        if role == "f_set":
            return f"inferences[{nb}] = {show_domain(L['removed'])}."
        if role == "f_ret":
            self._set(a=var, x=value)
            return "Trả về inferences: các giá trị cần xóa khỏi miền của biến kề."
        return "Trả về {}: không xóa giá trị nào của biến kề."


def solution_text(rec):
    if rec.algo == "ac3":
        return "Các cung đều nhất quán" if rec.found else "Failure: có miền rỗng, bài toán vô nghiệm"
    if not rec.found:
        return "Không tìm thấy lời giải"
    return "  ".join(f"{var}={rec.result[var]}" for var in rec.csp.variables)


def show_queue(queue):
    return "{" + ", ".join(xi + "-" + xj for xi, xj in queue) + "}"


def print_ac3(setup, show_all):
    csp = make_csp(setup)
    print("Queue ban đầu:", show_queue(csp.arcs))
    print()
    rec = CSPRecording("ac3", setup)
    for row in rec.rows:
        step, arc, gone, domain = row["cells"]
        if row["gone"]:
            print(f"Bước {step}: xét {arc}, xóa {gone} -> {domain}")
            if row["tone"] != "bad":
                print("   Queue:", show_queue(row["queue"]))
        elif show_all:
            print(f"Bước {step}: xét {arc}, không xóa")
            print("   Queue:", show_queue(row["queue"]))
    print()
    for var in rec.csp.variables:
        print(f"D({var}) = {show_domain(rec.csp.domains[var])}")
    print(solution_text(rec))


def print_backtracking(setup, inference):
    rec = CSPRecording("backtracking", setup, inference)
    print(f"{'Var':<5}| {'Value':<6}| {'FC':<34}| Result")
    print("-" * 70)
    for row in rec.rows:
        var, value, fc, result = row["cells"]
        print(f"{var:<5}| {value:<6}| {fc:<34}| {result}")
    print()
    if not rec.found:
        print("Không tìm thấy lời giải")
        return
    print("Lời giải:")
    for var in (VARIABLES if setup["kind"] == "map" else rec.csp.variables):
        print(var, "=", rec.result[var])


def console_demo():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    for title, setup in PRESETS["ac3"]:
        print(f"\n===== AC-3: {title} =====\n")
        print_ac3(setup, setup["kind"] == "abk")
    for title, setup in PRESETS["backtracking"]:
        for inference in INFERENCES:
            print(f"\n===== Backtracking: {title}, {INFERENCE_NAMES[inference]} =====\n")
            print_backtracking(setup, inference)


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

ACCENT = tuple(CSP_INFO["ac3"]["color"])
INK_ON_ACCENT = (10, 22, 30)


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


INK = (12, 16, 26)
FAINT = (70, 82, 112)
LAND = (44, 54, 78)
DARK = (14, 20, 34)
CHIP_OFF = (28, 35, 52)
WHITE = (255, 255, 255)
VALUE_COLOR = {"R": (240, 92, 104), "G": (88, 204, 128), "B": (92, 146, 255),
               1: (255, 190, 90), 2: (120, 214, 220), 3: (190, 150, 255)}
TONE = {"ok": GREEN, "bad": RED, "gold": GOLD, "warn": ORANGE, "dim": MUTED}
SPEEDS = [0.25, 0.5, 1, 2, 4, 8, 16, 32, 64]

REGIONS = {
    "WA": (129, -14.9, 128, -14.8, 127, -13.9, 125.8, -14.3, 124.6, -15.4, 124.4, -16.4, 123.6, -17.3, 122.9,
           -16.6, 122.2, -17.9, 121.5, -19, 119.2, -20, 116.8, -20.6, 115, -21.6, 114.1, -21.9, 113.7, -23, 113.5,
           -24.4, 114.2, -26.2, 114.1, -27.6, 114.8, -29.3, 115.7, -31.7, 115.6, -33.4, 115, -34.2, 116.6, -35,
           118.1, -35, 119.8, -34, 121.9, -33.85, 123.6, -33.85, 124.2, -32.95, 126.1, -32.25, 129, -31.65, 129,
           -26),
    "NT": (129, -14.9, 129.7, -14.9, 129.6, -13.9, 130.3, -13.2, 130.8, -12.4, 132.4, -12.2, 132.6, -11.4, 133.9,
           -11.8, 135.2, -12.2, 136.8, -12.2, 136.4, -13.2, 135.9, -13.7, 135.5, -14.8, 136.7, -15.8, 138, -16.6,
           138, -26, 129, -26),
    "Q": (138, -16.6, 139.2, -17.5, 140.8, -17.5, 141.3, -16.2, 141.6, -14.4, 141.6, -12.8, 142.1, -11.1, 142.6,
          -10.8, 143.2, -12.3, 143.6, -14.2, 144.6, -14.4, 145.3, -15.5, 145.9, -17.1, 146.3, -18.9, 147.8, -19.8,
          149.2, -21.1, 150, -22.2, 150.8, -23.4, 152.1, -24.7, 153.2, -25.8, 153.1, -27.2, 153.5, -28.2, 152,
          -28.7, 149, -29, 141, -29, 141, -26, 138, -26),
    "NSW": (141, -29, 149, -29, 152, -28.7, 153.5, -28.2, 153.1, -30.4, 152.5, -32.2, 151.4, -33.5, 150.8, -34.9,
            150.1, -36.2, 149.95, -37.5, 148.1, -36.8, 147, -36.1, 145, -35.9, 143.4, -34.8, 142, -34.1, 141, -34),
    "V": (141, -34, 142, -34.1, 143.4, -34.8, 145, -35.9, 147, -36.1, 148.1, -36.8, 149.95, -37.5, 148, -37.9,
          146.4, -39.1, 145.5, -38.4, 144.9, -37.9, 144.4, -38.2, 143.5, -38.85, 141.6, -38.35, 141, -38.05),
    "SA": (129, -26, 138, -26, 141, -26, 141, -38.05, 139.8, -37.2, 139.6, -36, 138.5, -35.6, 138.5, -34.8, 138,
           -34.2, 137.8, -35.1, 137, -35.2, 137.5, -34.1, 137.8, -32.8, 136.9, -33.8, 135.9, -34.9, 135.2, -34.5,
           134.2, -32.9, 133.5, -32.1, 131.2, -31.5, 129, -31.65),
    "T": (144.7, -40.7, 146.5, -41.1, 148.2, -40.8, 148.3, -42, 147.9, -43.1, 146.9, -43.6, 146, -43.5, 145.3,
          -42.4),
}
LABEL_AT = {"WA": (121.5, -26), "NT": (133.5, -19.6), "SA": (134.7, -29), "Q": (145, -23), "NSW": (146.6, -32),
            "V": (144.2, -36.95), "T": (151.4, -42)}
SMALL_LABELS = ("V", "T")
ABK_AT = {"A": (0.2, 0.72), "B": (0.5, 0.2), "K": (0.8, 0.72)}
ABK_EDGES = [("A", "B", "A < B", -46, -10), ("B", "K", "B < K", 46, -10), ("A", "K", "A ≠ K", 0, 22)]

SCREEN_W, SCREEN_H = 1400, 900
CODE_RECT = pygame.Rect(12, 80, 528, 626)
MAP_RECT = pygame.Rect(552, 80, 484, 410)
SIDE_RECT = pygame.Rect(1048, 80, 340, 410)
LOG_RECT = pygame.Rect(552, 502, 836, 204)
BELT_RECT = pygame.Rect(12, 718, 1376, 104)
BAR_Y, BTN_Y = 832, 846
ROW_H = 22


def geo(lon, lat):
    return MAP_RECT.x + 34 + (lon - 113.3) * 0.89 * 11.2, MAP_RECT.y + 36 + (-10.4 - lat) * 11.2


def region_points(var):
    p = REGIONS[var]
    return [geo(p[i], p[i + 1]) for i in range(0, len(p), 2)]


def inside(points, m):
    hit = False
    for i in range(len(points)):
        (xi, yi), (xj, yj) = points[i], points[i - 1]
        if (yi > m[1]) != (yj > m[1]) and m[0] < (xj - xi) * (m[1] - yi) / (yj - yi) + xi:
            hit = not hit
    return hit


class CSPScreen:
    def __init__(self):
        pygame.init()
        info = pygame.display.get_desktop_sizes()[0]
        sc = 0.82 * min((info[0] - 40) / SCREEN_W, (info[1] - 110) / SCREEN_H)
        self.win = pygame.display.set_mode((int(SCREEN_W * sc), int(SCREEN_H * sc)), pygame.RESIZABLE)
        pygame.display.set_caption("Tô màu bản đồ Úc · AC-3 / Backtracking")
        self.clock = pygame.time.Clock()
        self.fullscreen, self.win_size = False, self.win.get_size()
        self.algo, self.inference, self.speed = "ac3", "fc", 2
        self.mouse, self.toast = (0, 0), ("", 0.0)
        self.canvas = None
        self.code_lines, self.land, self.land_key = [], None, None
        self.load_preset(0)
        self.apply_scale()

    @property
    def presets(self):
        return PRESETS[self.algo]

    @property
    def ev(self):
        return self.rec.events[self.index]

    @property
    def last(self):
        return len(self.rec.events) - 1

    @property
    def is_map(self):
        return self.setup["kind"] == "map"

    def load_preset(self, i):
        self.load(self.presets[i][1], i)

    def load(self, setup, preset=-1):
        self.setup, self.preset = setup, preset
        self.rec = CSPRecording(self.algo, setup, self.inference)
        self.index, self.time, self.playing, self.single = 0, 0.0, False, False
        self.anim, self.colors, self.belt = {}, {}, {}
        self.cap, self.cap_age = "", 0.0
        set_accent(tuple(CSP_INFO[self.algo]["color"]))
        self.line_h = min(22, (CODE_RECT.h - 122) / len(self.rec.code))
        self.bar_at = CODE_RECT.y + 38.0
        self.render_code()
        self.build_buttons()

    def render_code(self):
        size = min(15, max(9, int(self.line_h - 2)))
        self.code_lines, self.code_size = render_code_lines(self.rec.code, CODE_RECT.w - 60, size)

    def apply_scale(self):
        ww, wh = self.win.get_size()
        sc = max(0.3, min(ww / SCREEN_W, wh / SCREEN_H))
        if self.canvas is not None and abs(sc - SC) < 0.003:
            return
        set_scale(sc)
        self.canvas = pygame.Surface((round(SCREEN_W * sc), round(SCREEN_H * sc)))
        self.land_key = None
        self.render_code()

    def build_buttons(self):
        self.buttons, x = [], 12
        for w, label, key in [(80, "Về đầu", "reset"), (70, "Lùi", "back"), (90, "Phát", "play"), (70, "Tiếp", "next"),
                              (112, CSP_INFO[self.algo]["jump"], "jump"), (92, "Về cuối", "end"), (38, "−", "slow"),
                              (38, "+", "fast")]:
            self.buttons.append(Button((x, BTN_Y, w, 40), label, key))
            x += w + 8
            if key == "slow":
                self.speed_x = x + 22
                x += 52
        x += 100
        self.preset_x = x - 8
        for i, (label, _) in enumerate(self.presets):
            self.buttons.append(Button((x, BTN_Y, 122, 40), label, f"p{i}"))
            x += 130
        self.buttons.append(Button((x, BTN_Y, 120, 40), "Ngẫu nhiên", "rand"))
        for b in self.buttons:
            b.font_size = 15
        self.tabs, x = [], 430
        for key in CSP_INFO:
            w = 86 if key == "ac3" else 136
            self.tabs.append((pygame.Rect(x, 16, w, 44), CSP_INFO[key]["name"], "algo:" + key, key == self.algo))
            x += w + 8
        x += 18
        if self.algo == "backtracking":
            for key in INFERENCES:
                w = 156 if key == "fc" else 140
                self.tabs.append((pygame.Rect(x, 16, w, 44), INFERENCE_NAMES[key], "inf:" + key, key == self.inference))
                x += w + 8

    def seek(self, i):
        self.index, self.time, self.single = max(0, min(self.last, i)), 0.0, False

    def press(self, key):
        if key == "play":
            if self.index >= self.last:
                self.seek(0)
            self.playing = not self.playing
        elif key in ("next", "jump"):
            i = self.index + 1
            if key == "next":
                self.playing = False
            else:
                while i < self.last and not self.rec.events[i]["jump"]:
                    i += 1
            self.seek(i)
            self.single = True
        elif key in ("back", "reset", "end"):
            self.playing = False
            self.seek({"back": self.index - 1, "reset": 0, "end": self.last}[key])
        elif key == "slow":
            self.speed = max(0, self.speed - 1)
        elif key == "fast":
            self.speed = min(len(SPEEDS) - 1, self.speed + 1)
        elif key == "rand":
            self.load(random_setup(self.algo))
        elif key == "next_algo":
            self.press("algo:" + ("backtracking" if self.algo == "ac3" else "ac3"))
        elif key == "next_inf":
            self.press("inf:" + ("none" if self.inference == "fc" else "fc"))
        elif key.startswith("algo:"):
            if key[5:] != self.algo:
                self.algo = key[5:]
                self.load_preset(2 if self.preset == 2 else 0)
        elif key.startswith("inf:"):
            if self.algo == "backtracking" and key[4:] != self.inference:
                self.inference = key[4:]
                self.load(self.setup, self.preset)
        elif key[1:].isdigit() and int(key[1:]) < len(self.presets):
            self.load_preset(int(key[1:]))

    def click(self, m):
        for rect, _, key, _ in self.tabs:
            if rect.collidepoint(m):
                self.press(key)
                return
        for b in self.buttons:
            if b.rect.collidepoint(m):
                self.press(b.key)
                return
        if BAR_Y - 6 <= m[1] <= BAR_Y + 10:
            self.playing = False
            self.seek(int((m[0] - 12) / (SCREEN_W - 24) * (self.last + 1)))
            return
        var = self.region_at(m) if self.is_map and MAP_RECT.collidepoint(m) else None
        if var is None:
            return
        if self.algo != "ac3":
            self.toast = ("Cho sẵn màu từng vùng chỉ dùng với AC-3. Backtracking: bấm Ngẫu nhiên để đổi thứ tự biến.", 3.0)
            return
        cycle = [None] + COLORS
        assigned = dict(self.setup["assigned"])
        color = cycle[(cycle.index(assigned.pop(var, None)) + 1) % len(cycle)]
        if color:
            assigned[var] = color
        self.load(map_setup(self.setup["order"], assigned))

    def region_at(self, m):
        for var in REGIONS:
            x, y = self.at(var)
            if abs(m[0] - x) < 27 and abs(m[1] - y) < 17:
                return var
        for var in REGIONS:
            if inside(region_points(var), m):
                return var
        return None

    def ease(self, key, target, k, dt):
        self.anim[key] = sm(self.anim.get(key, target), target, k, dt)

    def value_of(self, var, ev):
        if self.algo == "backtracking":
            return ev["asg"].get(var)
        return ev["dom"][var][0] if len(ev["dom"][var]) == 1 else None

    def slot_x(self, i):
        return BELT_RECT.x + 158 + i * 66

    def update(self, dt):
        self.toast = (self.toast[0], max(0.0, self.toast[1] - dt))
        if self.playing or self.single:
            self.time += dt * SPEEDS[self.speed]
            while self.playing and self.time >= self.ev["dur"]:
                if self.index >= self.last:
                    self.playing, self.time = False, self.ev["dur"]
                    break
                self.time -= self.ev["dur"]
                self.index += 1
            if self.single and self.time >= self.ev["dur"]:
                self.time, self.single = self.ev["dur"], False
        ev = self.ev
        if ev["cap"] != self.cap:
            self.cap, self.cap_age = ev["cap"], 0.0
        self.cap_age += dt
        self.bar_at = sm(self.bar_at, CODE_RECT.y + 38 + ev["line"] * self.line_h, 30, dt)
        for var in self.rec.csp.variables:
            value = self.value_of(var, ev)
            if value is not None:
                self.colors[var] = VALUE_COLOR[value]
            self.ease(("fill", var), 0.0 if value is None else 1.0, 10, dt)
            for d in self.rec.dom0[var]:
                self.ease((var, d), 1.0 if d in ev["dom"][var] else 0.0, 9, dt)
        self.ease("log", max(0, ev["tn"] * ROW_H - (LOG_RECT.h - 66)), 9, dt)
        if self.algo == "ac3":
            for i, arc in enumerate(ev["queue"]):
                a = self.belt.setdefault(tuple(arc), [self.slot_x(i) + 60, 0.0])
                a[0], a[1] = sm(a[0], self.slot_x(i), 9, dt), sm(a[1], 1.0, 9, dt)
            for arc in [a for a in self.belt if list(a) not in ev["queue"]]:
                a = self.belt[arc]
                a[0], a[1] = sm(a[0], self.slot_x(-1), 9, dt), sm(a[1], 0.0, 12, dt)
                if a[1] < 0.03:
                    del self.belt[arc]

    def draw(self):
        s, ev = self.canvas, self.ev
        s.fill(BG)
        self.draw_header(s, ev)
        self.draw_code(s, ev)
        self.draw_map(s, ev)
        self.draw_side(s, ev)
        self.draw_log(s, ev)
        self.draw_belt(s, ev)
        self.draw_controls(s)
        if self.toast[1] > 0:
            f = font("segoeui", 14)
            r = pygame.Rect(0, 0, round(tw(f, self.toast[0])) + 36, 34)
            r.center = (SCREEN_W // 2, 681)
            G.rect(s, (60, 40, 18), r, border_radius=17)
            G.rect(s, ORANGE, r, 2, border_radius=17)
            text(s, self.toast[0], f, ORANGE, r.center, "center", min(1.0, self.toast[1] / 0.4))

    def draw_header(self, s, ev):
        info = CSP_INFO[self.algo]
        text(s, info["full"], font("segoeui", 26, True), ACCENT, (16, 6))
        name = "Tô màu bản đồ Úc" if self.is_map else "A < B < K, A ≠ K"
        text(s, f"{name} · {info['sub']}", font("segoeui", 14), MUTED, (18, 44))
        for rect, label, _, on in self.tabs:
            G.rect(s, ACCENT if on else (52, 64, 92) if rect.collidepoint(self.mouse) else PANEL, rect, border_radius=10)
            if not on:
                G.rect(s, PANEL_L, rect, 1, border_radius=10)
            text(s, label, font("segoeui", 16, True), INK if on else TEXT, rect.center, "center")
        x = SCREEN_W - 12
        for (name, value), col in reversed(list(zip(ev["chips"], (CYAN, RED, GOLD)))):
            f = font("segoeui", 13)
            w = round(tw(f, name)) + 24
            r = pygame.Rect(x - w, 12, w, 54)
            G.rect(s, PANEL, r, border_radius=10)
            G.rect(s, shade(col, 0.55), r, 1, border_radius=10)
            text(s, name, f, MUTED, (r.centerx, r.y + 5), "midtop")
            text(s, str(value), font("segoeui", 22, True), col, (r.centerx, r.y + 21), "midtop")
            x = r.x - 8

    def draw_code(self, s, ev):
        r = CODE_RECT
        panel(s, r, "mã nguồn", ACCENT)
        G.rect(s, shade(ACCENT, 0.6), r, 2, border_radius=14)
        text(s, f"dòng {ev['line'] + 1} · sự kiện {self.index + 1}/{self.last + 1}", font("segoeui", 13), MUTED,
             (r.right - 14, r.y + 11), "topright")
        bar = (r.x + 8, self.bar_at, r.w - 16, self.line_h)
        G.rect(s, mix(PANEL, ACCENT, 0.2), bar, border_radius=5)
        G.rect(s, ACCENT, (r.x + 8, self.bar_at, 4, self.line_h), border_radius=2)
        number = font("consolas", min(12, self.code_size))
        for i, (bright, dim) in enumerate(self.code_lines):
            if not self.rec.code[i].strip():
                continue
            y, on = r.y + 38 + i * self.line_h, i == ev["line"]
            text(s, str(i + 1), number, ACCENT if on else FAINT, (r.x + 36, y + self.line_h / 2), "midright")
            top = y + self.line_h / 2 - font("consolas", self.code_size).get_height() / SC / 2 - 2
            s.blit(bright if on else dim, _p((r.x + 48, top)))
        box = pygame.Rect(r.x + 10, r.bottom - 74, r.w - 20, 64)
        G.rect(s, DARK, box, border_radius=10)
        G.rect(s, PANEL_L, box, 1, border_radius=10)
        f = font("segoeui", 15)
        for k, ln in enumerate(wrap(self.cap, f, box.w - 24)[:3]):
            text(s, ln, f, TEXT, (box.x + 12, box.y + 3 + k * 19), alpha=min(1.0, self.cap_age / 0.2))

    def at(self, var):
        if self.is_map:
            return geo(*LABEL_AT[var])
        u, v = ABK_AT[var]
        return MAP_RECT.x + u * MAP_RECT.w, MAP_RECT.y + 50 + v * (MAP_RECT.h - 70)

    def ring(self, var, ev):
        return ORANGE if var == ev["a"] else CYAN if var == ev["b"] else None

    def draw_land(self, s, ev):
        fills = tuple((var, mix(LAND, shade(self.colors.get(var, LAND), 0.8), self.anim.get(("fill", var), 0.0)),
                       self.ring(var, ev)) for var in self.rec.csp.variables)
        if fills != self.land_key:
            k = 2 * SC
            big = pygame.Surface((round(MAP_RECT.w * k), round(MAP_RECT.h * k)), pygame.SRCALPHA)
            big.fill(PANEL + (0,))
            shapes = {v: [((x - MAP_RECT.x) * k, (y - MAP_RECT.y) * k) for x, y in region_points(v)] for v, _, _ in fills}
            for var, col, _ in fills:
                pygame.draw.polygon(big, col, shapes[var])
                pygame.draw.lines(big, BG, True, shapes[var], max(1, round(2 * k)))
            for var, _, ring in fills:
                if ring:
                    pygame.draw.lines(big, ring, True, shapes[var], max(1, round(3 * k)))
                    for q in shapes[var]:
                        pygame.draw.circle(big, ring, q, 1.5 * k)
            self.land = pygame.transform.smoothscale(big, (round(MAP_RECT.w * SC), round(MAP_RECT.h * SC)))
            self.land_key = fills
        s.blit(self.land, _p(MAP_RECT.topleft))

    def draw_map(self, s, ev):
        r = MAP_RECT
        panel(s, r, "bản đồ" if self.is_map else "đồ thị ràng buộc", GOLD)
        if self.is_map:
            hint = "bấm vào một vùng để cho sẵn màu" if self.algo == "ac3" else "thứ tự: " + " → ".join(self.rec.csp.variables)
            text(s, hint, font("segoeui", 12), MUTED, (r.right - 14, r.y + 12), "topright")
            self.draw_land(s, ev)
            for a, b in EDGES:
                pygame.draw.aaline(s, (150, 160, 184), _p(self.at(a)), _p(self.at(b)))
        else:
            for a, b, label, dx, dy in ABK_EDGES:
                p, q = self.at(a), self.at(b)
                G.line(s, FAINT, p, q, 2)
                text(s, label, font("segoeui", 17, True), MUTED, ((p[0] + q[0]) / 2 + dx, (p[1] + q[1]) / 2 + dy), "center")
        if ev["a"] and ev["b"]:
            self.draw_arrow(s, self.at(ev["a"]), self.at(ev["b"]),
                            ORANGE if ev["test"] is None else GREEN if ev["test"] else RED)
        for var in self.rec.csp.variables:
            self.draw_var(s, var, ev)

    def draw_arrow(self, s, p, q, col):
        d = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
        ux, uy = (q[0] - p[0]) / d, (q[1] - p[1]) / d
        e = max(14, d - (24 if self.is_map else 48))
        x, y = p[0] + ux * e, p[1] + uy * e
        G.line(s, BG, p, (x, y), 8)
        G.line(s, col, p, (x, y), 4)
        G.polygon(s, col, [(x + ux * 10, y + uy * 10), (x - uy * 8, y + ux * 8), (x + uy * 8, y - ux * 8)])

    def draw_var(self, s, var, ev):
        x, y = self.at(var)
        value, ring, big, small = self.value_of(var, ev), self.ring(var, ev), not self.is_map, var in SMALL_LABELS
        w, h, gap, rad, size = (104, 74, 28, 11, 24) if big else (46, 30, 14, 4.5, 13) if small else (54, 38, 14, 4.5, 15)
        box = (x - w / 2, y - h / 2, w, h)
        G.rect(s, BG, box, border_radius=9)
        G.rect(s, ring or (FAINT if value is None else VALUE_COLOR[value]), box, 3 if ring else 1.5, border_radius=9)
        text(s, var, font("segoeui", size, True), TEXT if value is None else mix(VALUE_COLOR[value], WHITE, 0.35),
             (x, y - h * 0.2), "center")
        dom = self.rec.dom0[var]
        for i, d in enumerate(dom):
            c = (x + (i - (len(dom) - 1) / 2) * gap, y + h * 0.26)
            al = self.anim.get((var, d), 1.0)
            G.circle(s, mix((30, 38, 56), VALUE_COLOR[d], al), c, rad)
            if big:
                text(s, str(d), font("segoeui", 14, True), INK if al > 0.5 else FAINT, c, "center")

    def draw_side(self, s, ev):
        r, names = SIDE_RECT, self.rec.csp.variables
        bt, row_h = self.algo == "backtracking", min(35, 250 / len(names))
        panel(s, r, "MIỀN GIÁ TRỊ", GOLD)
        text(s, "khung sáng = đã gán" if bt else "đỏ = sắp bị xóa", font("segoeui", 12), MUTED, (r.right - 14, r.y + 12),
             "topright")
        for i, var in enumerate(names):
            y, ring = r.y + 38 + i * row_h, self.ring(var, ev)
            mid, h = y + row_h / 2, row_h - 9
            if ring:
                G.rect(s, mix(PANEL, ring, 0.14), (r.x + 8, y + 1, r.w - 16, row_h - 2), border_radius=7)
                G.rect(s, ring, (r.x + 8, y + 1, 4, row_h - 2), border_radius=2)
            text(s, var, font("segoeui", 16, True), ring or TEXT, (r.x + 24, mid), "midleft")
            for k, d in enumerate(self.rec.dom0[var]):
                x, al = r.x + 84 + k * 46, self.anim.get((var, d), 1.0)
                marked = d in ev["marks"].get(var, [])
                tried = (var == ev["a"] and d == ev["x"]) or (var == ev["b"] and d == ev["y"])
                G.rect(s, mix(CHIP_OFF, VALUE_COLOR[d], al), (x, mid - h / 2, 38, h), border_radius=7)
                text(s, str(d), font("segoeui", 15, True), INK if al > 0.5 else FAINT, (x + 19, mid), "center")
                edge = RED if marked else WHITE if tried else GOLD if bt and ev["asg"].get(var) == d else None
                if edge:
                    G.rect(s, edge, (x - 3, mid - h / 2 - 3, 44, h + 6), 3, border_radius=9)
                if marked or al < 0.4:
                    G.line(s, RED if marked else FAINT, (x + 6, mid), (x + 32, mid), 2)
            left = len(ev["dom"][var])
            note = f"= {ev['asg'][var]}" if var in ev["asg"] else f"còn {left}" if left else "RỖNG"
            text(s, note, font("segoeui", 14, not left), MUTED if left else RED, (r.right - 18, mid), "midright")
        y = r.y + 296
        G.line(s, PANEL_L, (r.x + 14, y), (r.right - 14, y))
        if ev["a"]:
            self.draw_term(s, r.x + 18, y + 12, ev["a"], ev["x"], ORANGE)
            self.draw_term(s, r.right - 122, y + 12, ev["b"], ev["y"], CYAN)
            cx, cy, test = r.centerx, y + 32, ev["test"]
            col = MUTED if test is None else GREEN if test else RED
            G.circle(s, shade(col, 0.35), (cx, cy), 17)
            if test is None:
                text(s, "?", font("segoeui", 20, True), col, (cx, cy), "center")
            elif test:
                G.lines(s, col, False, [(cx - 7, cy), (cx - 2, cy + 6), (cx + 8, cy - 6)], 3)
            else:
                G.line(s, col, (cx - 6, cy - 6), (cx + 6, cy + 6), 3)
                G.line(s, col, (cx - 6, cy + 6), (cx + 6, cy - 6), 3)
        else:
            text(s, "chưa xét biến nào", font("segoeui", 14), MUTED, (r.centerx, y + 32), "center")
        if ev["verdict"]:
            tone, message = ev["verdict"]
            box = pygame.Rect(r.x + 18, y + 64, r.w - 36, 38)
            G.rect(s, shade(TONE[tone], 0.28), box, border_radius=19)
            G.rect(s, TONE[tone], box, 2, border_radius=19)
            text(s, message, font("segoeui", 16, True), TONE[tone], box.center, "center")

    def draw_term(self, s, x, y, var, value, col):
        box = pygame.Rect(x, y, 104, 40)
        G.rect(s, DARK, box, border_radius=9)
        G.rect(s, col if var else FAINT, box, 2, border_radius=9)
        label = f"{var} = {'?' if value is None else value}" if var else "–"
        text(s, label, font("segoeui", 17, True), VALUE_COLOR.get(value, TEXT) if var else FAINT, box.center, "center")

    def draw_log(self, s, ev):
        r, ac3 = LOG_RECT, self.algo == "ac3"
        heads = ("Bước", "Cung", "Xóa", "Miền còn lại") if ac3 else ("Var", "Value", "FC", "Result")
        xs = (0, 80, 190, 340) if ac3 else (0, 110, 190, 560)
        panel(s, r, "BẢNG TỪNG BƯỚC AC-3" if ac3 else "BẢNG BACKTRACKING", ACCENT)
        text(s, f"{ev['tn']} dòng", font("segoeui", 13), MUTED, (r.right - 16, r.y + 11), "topright")
        for x, head in zip(xs, heads):
            text(s, head, font("segoeui", 13, True), MUTED, (r.x + 24 + x, r.y + 33))
        G.line(s, PANEL_L, (r.x + 14, r.y + 54), (r.right - 14, r.y + 54))
        top, off, f = r.y + 57, self.anim.get("log", 0.0), font("consolas", 14)
        setclip(s, (r.x + 6, top, r.w - 12, r.h - 62))
        for i in range(max(0, int(off // ROW_H) - 1), ev["tn"]):
            row, y = self.rec.rows[i], top + i * ROW_H - off
            tone = TONE[row["tone"]]
            if i == ev["tn"] - 1:
                G.rect(s, mix(PANEL, tone, 0.14), (r.x + 12, y + 1, r.w - 24, 20), border_radius=5)
            for k, cell in enumerate(row["cells"]):
                indent = row["depth"] * 6 if k == 0 and not ac3 else 0
                col = tone if k == (2 if ac3 else 3) else MUTED if row["tone"] == "dim" else TEXT
                text(s, cell, f, col, (r.x + 24 + xs[k] + indent, y + 11), "midleft")
        s.set_clip(None)
        if not ev["tn"]:
            text(s, "chưa có dòng nào", font("segoeui", 14), MUTED, (r.centerx, r.y + 120), "center")

    def draw_belt(self, s, ev):
        r, ac3, names = BELT_RECT, self.algo == "ac3", self.rec.csp.variables
        panel(s, r)
        G.rect(s, shade(ACCENT, 0.6), r, 2, border_radius=14)
        labels = (("QUEUE", "các cung chờ xét", f"{len(ev['queue'])} cung") if ac3 else
                  ("ASSIGNMENT", "theo thứ tự biến", f"đã gán {len(ev['asg'])}/{len(names)}"))
        text(s, labels[0], font("segoeui", 15, True), ACCENT, (28, r.y + 18))
        text(s, labels[1], font("segoeui", 13), MUTED, (28, r.y + 41))
        text(s, labels[2], font("segoeui", 13), MUTED, (28, r.y + 62))
        if ac3:
            self.draw_queue(s, r, ev)
            return
        pitch = min(168, (r.right - 200) / len(names))
        w = pitch - 32
        for i, var in enumerate(names):
            x, value, now = 180 + i * pitch, ev["asg"].get(var), var == ev["a"]
            col, link = (FAINT, FAINT) if value is None else (VALUE_COLOR[value], TEXT)
            if i:
                G.line(s, link, (x - 28, r.y + 54), (x - 9, r.y + 54), 2)
                G.polygon(s, link, [(x - 4, r.y + 54), (x - 11, r.y + 49), (x - 11, r.y + 59)])
            box = pygame.Rect(round(x), r.y + 24, round(w), 60)
            G.rect(s, DARK if value is None else shade(col, 0.32), box, border_radius=10)
            G.rect(s, ORANGE if now else col, box, 3 if now else 1.5, border_radius=10)
            text(s, var, font("segoeui", 17, True), TEXT if now or value is not None else MUTED, (box.centerx, r.y + 42), "center")
            trying = now and ev["x"] is not None
            note = f"= {value}" if value is not None else f"thử {ev['x']}" if trying else "chưa gán"
            text(s, note, font("segoeui", 14, value is not None), col if value is not None else ORANGE if now else FAINT,
                 (box.centerx, r.y + 66), "center")

    def draw_queue(self, s, r, ev):
        f = font("segoeui", 12, True)
        text(s, "ĐẦU  (REMOVE_FIRST)", f, GREEN, (self.slot_x(0), r.y + 9))
        text(s, "CUỐI  (append)", f, ORANGE, (r.right - 16, r.y + 9), "topright")
        setclip(s, (self.slot_x(0) - 6, r.y + 26, r.w - 164, 72))
        for arc, (x, al) in self.belt.items():
            fresh = ev["pushed"] == list(arc)
            box = pygame.Rect(round(x), r.y + 34, 60, 54)
            G.rect(s, mix(PANEL, DARK, al), box, border_radius=9)
            G.rect(s, mix(PANEL, GREEN if fresh else BLUE, al), box, 3 if fresh else 1.5, border_radius=9)
            text(s, arc[0], font("segoeui", 14, True), TEXT, (box.centerx, r.y + 47), "center", al)
            text(s, "↓", font("segoeui", 11), MUTED, (box.centerx, r.y + 60), "center", al)
            text(s, arc[1], font("segoeui", 14, True), TEXT, (box.centerx, r.y + 74), "center", al)
        s.set_clip(None)
        over = len(ev["queue"]) - 18
        if over > 0:
            text(s, f"+{over} cung nữa", font("segoeui", 12), MUTED, (r.right - 130, r.y + 9), "topright")
        if not ev["queue"]:
            text(s, "queue rỗng", font("segoeui", 15), MUTED, (r.centerx, r.y + 60), "center")

    def draw_controls(self, s):
        G.rect(s, PANEL_L, (12, BAR_Y, SCREEN_W - 24, 6), border_radius=3)
        done = (self.index + min(1.0, self.time / self.ev["dur"])) / (self.last + 1)
        G.rect(s, ACCENT, (12, BAR_Y, max(6, (SCREEN_W - 24) * done), 6), border_radius=3)
        for b in self.buttons:
            if b.key == "play":
                b.label, b.active = ("Dừng", True) if self.playing else ("Phát", False)
            elif b.key == f"p{self.preset}":
                b.active = True
            b.draw(s, self.mouse)
        text(s, f"x{SPEEDS[self.speed]}", font("segoeui", 16, True), ACCENT, (self.speed_x, BTN_Y + 20), "center")
        text(s, "Bài mẫu:", font("segoeui", 14), MUTED, (self.preset_x, BTN_Y + 20), "midright")

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.win_size = self.win.get_size()
            self.win = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.win = pygame.display.set_mode(self.win_size, pygame.RESIZABLE)
        self.apply_scale()

    def offset(self):
        (ww, wh), (cw, ch) = self.win.get_size(), self.canvas.get_size()
        return (ww - cw) // 2, (wh - ch) // 2

    def to_canvas(self, pos):
        ox, oy = self.offset()
        return (pos[0] - ox) / SC, (pos[1] - oy) / SC

    KEYS = {pygame.K_SPACE: "play", pygame.K_RIGHT: "next", pygame.K_LEFT: "back", pygame.K_n: "jump",
            pygame.K_r: "reset", pygame.K_END: "end", pygame.K_UP: "fast", pygame.K_DOWN: "slow", pygame.K_g: "rand",
            pygame.K_TAB: "next_algo", pygame.K_a: "algo:ac3", pygame.K_b: "algo:backtracking", pygame.K_m: "next_inf",
            pygame.K_1: "p0", pygame.K_2: "p1", pygame.K_3: "p2"}

    def handle(self, e):
        if e.type == pygame.QUIT:
            return False
        if e.type == pygame.VIDEORESIZE:
            self.apply_scale()
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.click(self.to_canvas(e.pos))
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_F11 or (e.key == pygame.K_ESCAPE and self.fullscreen):
                self.toggle_fullscreen()
            elif e.key == pygame.K_ESCAPE:
                return False
            elif e.key in self.KEYS:
                self.press(self.KEYS[e.key])
        return True

    def run(self):
        while True:
            dt = min(0.05, self.clock.tick(60) / 1000)
            for e in pygame.event.get():
                if not self.handle(e):
                    pygame.quit()
                    return
            self.mouse = self.to_canvas(pygame.mouse.get_pos())
            self.update(dt)
            self.draw()
            self.win.fill(BG)
            self.win.blit(self.canvas, self.offset())
            pygame.display.flip()


if __name__ == "__main__":
    enable_dpi_awareness()
    CSPScreen().run()
