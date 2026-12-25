"""Chạy AC3 / BACKTRACKING_SEARCH thật (core/algorithms) và ghi lại từng dòng code đang chạy.

Như tracer.py: dùng sys.settrace, mỗi dòng chạy xong thành một sự kiện. Ở đây theo dõi nhiều hàm gọi lẫn nhau;
dòng gọi một hàm khác đang hiển thị thì ghi hai sự kiện: lúc gọi và lúc hàm đó trả về.
"""
import inspect
import sys

from core.algorithms.ac3 import AC3, RM_INCONSISTENT_VALUES
from core.algorithms.backtracking import (BACKTRACK, BACKTRACKING_SEARCH, FORWARD_CHECKING, NO_INFERENCE,
                                          is_consistent)
from core.csp import copy_domains
from problems.australia import make_csp

CSP_INFO = {
    "ac3": {"name": "AC-3", "full": "AC-3", "color": [90, 200, 255], "hotkey": "a", "jump": "Cung kế",
            "sub": "nhất quán cung (arc consistency)"},
    "backtracking": {"name": "Backtracking", "full": "Backtracking Search", "color": [255, 140, 190], "hotkey": "b",
                     "jump": "Giá trị kế", "sub": "gán từng biến, sai thì quay lui"},
}
INFERENCES = {"fc": FORWARD_CHECKING, "none": NO_INFERENCE}
INFERENCE_NAMES = {"fc": "Forward checking", "none": "Không suy diễn"}

# Vai trò của từng dòng code (theo nội dung dòng); LOOPS: dòng đầu của thân mỗi vòng lặp / nhánh if.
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
    """Mã nguồn các hàm hiển thị, nối liền nhau; kèm {code object: (dòng đầu trong tệp, vị trí trong khung)}."""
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
    """Kết quả cuối cùng, dùng cho giao diện và cửa sổ dòng lệnh."""
    if rec.algo == "ac3":
        return "Các cung đều nhất quán" if rec.found else "Failure: có miền rỗng, bài toán vô nghiệm"
    if not rec.found:
        return "Không tìm thấy lời giải"
    return "  ".join(f"{var}={rec.result[var]}" for var in rec.csp.variables)
