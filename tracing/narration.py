"""Lời thuyết minh tiếng Việt cho từng dòng code của thuật toán.

Mỗi dòng code của thuật toán được nhận ra bằng nội dung của nó (ROLES bên dưới),
ví dụ dòng "node = pop(frontier)" có vai trò "take". Nhờ vậy BFS, DFS, UCS và các thuật toán
sau này viết cùng kiểu đều dùng chung bộ lời thuyết minh này.

Hai dòng "if is_goal(problem, node.state):" và "return solution(node)" có hai nghĩa:
trước dòng "take" là kiểm tra nút gốc (BFS, DFS); sau dòng "take" là kiểm tra nút vừa lấy ra (UCS).
tracer.py đổi vai trò của chúng thành "goal_take" / "return_take" trong trường hợp sau.

Thêm thuật toán có dòng code kiểu mới: thêm mẫu vào ROLES và một câu vào caption().
"""
import re

# (vai trò, mẫu nhận dạng nội dung dòng code). Xét lần lượt từ trên xuống.
ROLES = [
    ("make_root",   r"^node = Node\(problem\.initial_state(, path_cost=0)?\)$"),
    ("goal_root",   r"^if is_goal\(problem, node\.state\):$"),
    ("return_root", r"^return solution\(node\)$"),
    ("new_frontier", r"^frontier = \w+\(\)$"),
    ("add_root",    r"^\w+\(frontier, node\)$"),
    ("new_explored", r"^explored = \[\]$"),
    ("loop",        r"^while not is_empty\(frontier\):$"),
    ("take",        r"^node = \w+\(frontier\)$"),
    ("mark",        r"^explored\.append\(node\.state\)$"),
    ("for_action",  r"^for action in .*:$"),
    ("make_child",  r"^child = child_node\(problem, node, action\)$"),
    ("flag_false",  r"^in_frontier = False$"),
    ("scan",        r"^for n in frontier:$"),
    ("compare",     r"^if n\.state == child\.state:$"),
    ("flag_true",   r"^in_frontier = True$"),
    ("check",       r"^if child\.state not in explored and not in_frontier:$"),
    ("find_old",    r"^old = find_in_frontier\(frontier, child\.state\)$"),
    ("check_old",   r"^if child\.state not in explored and old is None:$"),
    ("better",      r"^elif old is not None and old\.path_cost > child\.path_cost:$"),
    ("replace",     r"^frontier\.remove\(old\)$"),
    ("goal_child",  r"^if is_goal\(problem, child\.state\):$"),
    ("return_child", r"^return solution\(child\)$"),
    ("add_child",   r"^\w+\(frontier, child\)$"),
    ("return_none", r"^return None$"),
]


def role_of(code_line):
    text = code_line.strip()
    for role, pattern in ROLES:
        if re.match(pattern, text):
            return role
    return None


# Thời gian (giây, ở tốc độ x1) mỗi loại dòng được giữ trên màn hình.
DURATION = {
    "make_root": 0.9, "goal_root": 0.6, "return_root": 0.8, "new_frontier": 0.5, "add_root": 0.9,
    "new_explored": 0.5, "loop": 0.4, "take": 0.9, "mark": 0.7, "for_action": 0.5, "make_child": 1.0,
    "flag_false": 0.35, "compare": 0.6, "flag_true": 0.4, "check": 1.0, "goal_child": 0.5,
    "return_child": 2.0, "add_child": 0.95, "return_none": 1.0,
    "goal_take": 0.6, "return_take": 2.0, "check_old": 1.0, "better": 1.0, "replace": 0.8,
}


def duration(role, c):
    if role == "goal_root" and c["is_goal"]:
        return 0.8
    if role in ("goal_child", "goal_take") and c["is_goal"]:
        return 0.9
    if role in ("scan", "find_old"):
        return 0.5 + min(c["frontier_len"], 24) * 0.035
    return DURATION.get(role, 0.6)      # dòng code lạ (vd. thêm print để thử): vẫn hiện 0.6 giây


def caption(role, c):
    """c: thông tin lúc dòng vừa chạy xong (xem Tracer._context trong tracer.py)."""
    stack = c["frontier_kind"] == "stack"
    prio = c["frontier_kind"] == "priority"
    ds = "ngăn xếp" if stack else ("hàng đợi ưu tiên" if prio else "hàng đợi")
    call = c["call"]        # tên hàm trên dòng đó, vd "push", "enqueue", "Stack"

    if prio:
        text = _caption_priority(role, c, call)
        if text is not None:
            return text
    if role == "make_root":
        return "node = Node(initial_state): tạo nút gốc từ trạng thái đầu."
    if role == "goal_root":
        if c["is_goal"]:
            return "is_goal(node.state) đúng ngay → trả về lời giải rỗng."
        return "is_goal(problem, node.state)? Chưa phải đích → tiếp tục."
    if role == "return_root":
        return "return solution(node)"
    if role == "new_frontier":
        return f"frontier = {call}(): tạo {ds} {'LIFO' if stack else 'FIFO'} rỗng."
    if role == "add_root":
        where = "lên ĐỈNH ngăn xếp" if stack else "vào CUỐI hàng đợi"
        verb = "đặt" if stack else "bỏ"
        return f"{call}(frontier, node): {verb} nút gốc {where}."
    if role == "new_explored":
        return "explored = []: tập các trạng thái đã mở, ban đầu rỗng."
    if role == "loop":
        return f"while not is_empty(frontier): {ds} còn {c['frontier_len']} nút → lặp."
    if role == "take":
        if stack:
            return f"{call}(frontier): lấy nút ở ĐỈNH ngăn xếp (vào sau, ra trước)."
        return f"{call}(frontier): lấy nút ở ĐẦU hàng đợi (vào trước, ra trước)."
    if role == "mark":
        return "explored.append(node.state): đánh dấu trạng thái này đã được mở."
    if role == "for_action":
        rev = "reversed(" in c["line"]
        loop = "reversed(problem.actions(...))" if rev else "problem.actions(...)"
        return f"for action in {loop}: thử hành động «{c['action']}»."
    if role == "make_child":
        return f"child_node(problem, node, «{c['action']}»): {c['describe']}."
    if role == "flag_false":
        return f"in_frontier = False: giả sử nút con chưa có trong {ds}."
    if role == "scan":
        return f"for n in frontier: so sánh nút con với từng nút đang chờ trong {ds}."
    if role == "compare":
        return "n.state == child.state: TRÙNG với một nút đang chờ!"
    if role == "flag_true":
        return "in_frontier = True"
    if role == "check":
        head = "if child.state not in explored and not in_frontier: "
        if c["in_explored"]:
            return head + "trạng thái này đã nằm trong explored → BỎ."
        if c["in_frontier"]:
            return head + "trạng thái này đang chờ trong frontier → BỎ."
        return head + f"chưa mở và chưa có trong {ds} → nút MỚI, xét tiếp."
    if role == "goal_child":
        if c["is_goal"]:
            return "is_goal(problem, child.state): ĐÚNG, đã tới trạng thái đích!"
        return "is_goal(problem, child.state)? Chưa phải đích."
    if role == "return_child":
        acts = c["solution"]
        if not c["optimal"] and len(acts) > 12:
            lst = " → ".join(acts[:10]) + f" → … ({len(acts)} bước, {c['algo_name']} không đảm bảo ngắn nhất)"
        else:
            lst = " → ".join(acts)
        return f"return solution(child): lời giải {len(acts)} bước: " + lst
    if role == "add_child":
        if stack:
            return f"{call}(frontier, child): nút con lên ĐỈNH ngăn xếp, đồng thời thêm vào bảng."
        return f"{call}(frontier, child): nút con vào CUỐI hàng đợi, đồng thời thêm vào bảng."
    if role == "return_none":
        return f"return None: {ds} cạn, không có lời giải."
    return c["line"].strip()


def _caption_priority(role, c, call):
    """Lời thuyết minh riêng cho thuật toán dùng hàng đợi ưu tiên theo chi phí g (UCS).
    Trả về None thì dùng câu chung ở caption()."""
    if role == "make_root":
        return "node = Node(initial_state, path_cost=0): tạo nút gốc, chi phí g = 0."
    if role == "new_frontier":
        return f"frontier = {call}(): tạo hàng đợi ưu tiên rỗng (nút có g nhỏ nhất luôn đứng đầu)."
    if role == "add_root":
        return f"{call}(frontier, node): đưa nút gốc (g = 0) vào hàng đợi ưu tiên."
    if role == "take":
        return f"{call}(frontier): lấy nút ở ĐẦU hàng đợi ưu tiên, tức nút có chi phí NHỎ NHẤT (g = {c['node_cost']})."
    if role == "goal_take":
        if c["is_goal"]:
            return "is_goal(problem, node.state): ĐÚNG! UCS kiểm tra đích khi LẤY nút ra, nên đây là đường rẻ nhất."
        return "is_goal(problem, node.state)? Chưa phải đích → mở rộng nút này."
    if role == "return_take":
        acts = c["solution"]
        lst = " → ".join(acts) if len(acts) <= 12 else " → ".join(acts[:10]) + " → …"
        return f"return solution(node): lời giải {len(acts)} bước, tổng chi phí g = {c['node_cost']}: " + lst
    if role == "make_child":
        return (f"child_node(problem, node, «{c['action']}»): {c['describe']}; "
                f"g = {c['node_cost']} + {c['child_cost'] - c['node_cost']} = {c['child_cost']}.")
    if role == "find_old":
        if c["old_cost"] is None:
            return "old = find_in_frontier(...): trạng thái này KHÔNG có trong frontier → old = None."
        return f"old = find_in_frontier(...): trạng thái này ĐANG chờ trong frontier với g = {c['old_cost']}."
    if role == "check_old":
        head = "if child.state not in explored and old is None: "
        if c["in_explored"]:
            return head + "trạng thái này đã nằm trong explored → BỎ."
        if c["old_cost"] is not None:
            return head + "đã có trong frontier → sang dòng elif so sánh chi phí."
        return head + "chưa mở, chưa có trong frontier → nút MỚI, đưa vào hàng đợi."
    if role == "better":
        head = "elif old is not None and old.path_cost > child.path_cost: "
        if c["old_cost"] is None:
            return head + "không có nút cũ để so → BỎ nút con."
        if c["old_cost"] > c["child_cost"]:
            return head + f"g cũ {c['old_cost']} > g mới {c['child_cost']} → đường mới RẺ HƠN, thay nút cũ."
        return head + f"g cũ {c['old_cost']} ≤ g mới {c['child_cost']} → giữ nút cũ, BỎ nút con."
    if role == "replace":
        return f"frontier.remove(old): xóa nút cũ (g = {c['old_cost']}) khỏi hàng đợi."
    if role == "add_child":
        return f"{call}(frontier, child): chèn nút con (g = {c['child_cost']}) vào hàng đợi theo thứ tự g tăng dần."
    return None


# =====================================================================
# DLS ĐỆ QUY: recursive_dls(problem, node, limit) và DLS(problem, limit)
# =====================================================================
# Dòng 'return "cutoff"' xuất hiện hai lần: lần đầu (sau "if limit == 0") đổi thành "return_limit"
# trong tracing/dls_tracer.py. Dòng gọi đệ quy có hai sự kiện: lúc gọi (..._call) và lúc trả về (..._end).
DLS_ROLES = [
    ("goal_test",       r"^if is_goal\(problem, node\.state\):$"),
    ("return_solution", r"^return solution\(node\)$"),
    ("limit_test",      r"^if limit == 0:$"),
    ("return_cutoff",   r'^return "cutoff"$'),
    ("flag_false",      r"^cutoff_occurred = False$"),
    ("for_action",      r"^for action in .*:$"),
    ("make_child",      r"^child = child_node\(problem, node, action\)$"),
    ("recurse",         r"^result = recursive_dls\(problem, child, limit - 1\)$"),
    ("is_cutoff",       r'^if result == "cutoff":$'),
    ("flag_true",       r"^cutoff_occurred = True$"),
    ("is_found",        r'^elif result != "failure":$'),
    ("return_result",   r"^return result$"),
    ("check_flag",      r"^if cutoff_occurred:$"),
    ("return_failure",  r'^return "failure"$'),
    ("make_root",       r"^node = Node\(problem\.initial_state\)$"),
    ("start",           r"^return recursive_dls\(problem, node, limit\)$"),
]


def dls_role_of(code_line):
    text = code_line.strip()
    for role, pattern in DLS_ROLES:
        if re.match(pattern, text):
            return role
    return None


DLS_DURATION = {
    "make_root": 0.9, "start_call": 0.9, "start_end": 2.2, "goal_test": 0.6, "return_solution": 1.2,
    "limit_test": 0.6, "return_limit": 1.0, "flag_false": 0.4, "for_action": 0.5, "make_child": 0.9,
    "recurse_call": 0.8, "recurse_end": 0.9, "is_cutoff": 0.5, "flag_true": 0.5, "is_found": 0.5,
    "return_result": 0.7, "check_flag": 0.5, "return_cutoff": 0.9, "return_failure": 0.9,
}


def dls_duration(role, c):
    if role == "goal_test" and c["is_goal"]:
        return 1.0
    if role == "limit_test" and c["limit"] == 0:
        return 0.9
    return DLS_DURATION.get(role, 0.6)


def _dls_result(r):
    """Kết quả một lần gọi recursive_dls, viết thành chữ."""
    if isinstance(r, list):
        return f"LỜI GIẢI {len(r) - 1} bước"
    return f'"{r}"'


def _actions_text(acts):
    return " → ".join(acts) if len(acts) <= 12 else " → ".join(acts[:10]) + " → …"


def dls_caption(role, c):
    """c: thông tin lúc dòng vừa chạy xong (xem DLSRecording.emit trong tracing/dls_tracer.py)."""
    lim, d = c["limit"], c["depth"]
    if role == "make_root":
        return "node = Node(initial_state): tạo nút gốc từ trạng thái đầu."
    if role == "start_call":
        return f"return recursive_dls(problem, node, limit): gọi đệ quy cho nút gốc với giới hạn limit = {lim}."
    if role == "start_end":
        r = c["ret"]
        if isinstance(r, list):
            acts = c["solution"]
            return f"DLS trả về lời giải {len(acts)} bước (giới hạn {lim}): " + (_actions_text(acts) or "đã ở đích")
        if r == "cutoff":
            return (f'DLS trả về "cutoff": không có lời giải trong giới hạn độ sâu {lim}. '
                    "Tăng giới hạn (nút + ở khung CALL STACK) để tìm sâu hơn.")
        return 'DLS trả về "failure": đã thử hết mọi nhánh, bài toán không có lời giải.'
    if role == "goal_test":
        if c["is_goal"]:
            return f"is_goal(problem, node.state): ĐÚNG! Nút ở độ sâu {d} là trạng thái đích."
        return f"is_goal(problem, node.state)? Chưa phải đích (nút ở độ sâu {d}, còn limit = {lim})."
    if role == "return_solution":
        return f"return solution(node): trả lời giải {len(c['solution'])} bước lên lời gọi phía trên."
    if role == "limit_test":
        if lim == 0:
            return "if limit == 0: ĐÚNG, đã hết giới hạn độ sâu → không mở rộng nút này nữa."
        return f"if limit == 0? Còn limit = {lim} → được mở rộng nút này."
    if role == "return_limit":
        return 'return "cutoff": báo lên trên là nhánh này bị CẮT vì hết giới hạn (chưa chắc là không có lời giải).'
    if role == "flag_false":
        return "cutoff_occurred = False: chưa có nhánh con nào bị cắt."
    if role == "for_action":
        return f"for action in problem.actions(...): thử hành động «{c['action']}»."
    if role == "make_child":
        return f"child_node(problem, node, «{c['action']}»): {c['describe']}; nút con ở độ sâu {d + 1}."
    if role == "recurse_call":
        return (f"result = recursive_dls(problem, child, limit - 1): gọi đệ quy xuống nút con với limit = {lim - 1} "
                "(thêm một lời gọi lên ngăn xếp).")
    if role == "recurse_end":
        return f"result = recursive_dls(...): lời gọi cho nút con kết thúc, trả về {_dls_result(c['result'])}."
    if role == "is_cutoff":
        if c["result"] == "cutoff":
            return 'if result == "cutoff": ĐÚNG, nhánh con bị cắt vì hết giới hạn.'
        return 'if result == "cutoff"? Không.'
    if role == "flag_true":
        return 'cutoff_occurred = True: ghi nhớ có nhánh bị cắt (để cuối cùng báo "cutoff" chứ không phải "failure").'
    if role == "is_found":
        if c["result"] != "failure":
            return 'elif result != "failure": nhánh con trả về LỜI GIẢI → chuyển ngay lên trên.'
        return 'elif result != "failure"? Không: nhánh con thất bại hẳn → thử hành động khác.'
    if role == "return_result":
        return "return result: chuyển lời giải lên lời gọi phía trên."
    if role == "check_flag":
        if c["flag"]:
            return 'if cutoff_occurred: ĐÚNG, có nhánh con bị cắt → trả về "cutoff".'
        return 'if cutoff_occurred? Không nhánh nào bị cắt → trả về "failure".'
    if role == "return_cutoff":
        return 'return "cutoff": đã thử hết hành động, trong nhánh này có chỗ bị cắt vì giới hạn.'
    if role == "return_failure":
        return 'return "failure": đã thử hết hành động, nhánh này chắc chắn không có lời giải.'
    return c["line"].strip()
