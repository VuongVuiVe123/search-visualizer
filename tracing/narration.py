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
    ("root_prio",   r"^node\.priority = .+$"),
    ("child_prio",  r"^child\.priority = .+$"),
    ("find_old",    r"^(old|existing) = find_in_frontier\(frontier, child\.state\)$"),
    ("check_old",   r"^if child\.state not in explored and (old|existing) is None:$"),
    ("better",      r"^elif old is not None and old\.path_cost > child\.path_cost:$"),
    ("has_old",     r"^elif existing is not None:$"),
    ("better_prio", r"^if child\.priority < existing\.priority:$"),
    ("replace",     r"^frontier\.remove\((old|existing)\)$"),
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
    "root_prio": 0.9, "child_prio": 0.9, "has_old": 0.7, "better_prio": 1.0,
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

    if prio and c.get("prio_kind"):
        text = _caption_heuristic(role, c, call)
        if text is not None:
            return text
    if prio:
        text = _caption_priority(role, c, call)
        if text is not None:
            return text
    if c.get("belief"):
        text = _caption_belief(role, c)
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


def _caption_belief(role, c):
    """BFS / DFS trên không gian belief (core/belief.py): mỗi nút là một belief = tập trạng thái có thể đang xảy ra."""
    if role == "make_root":
        return "node = Node(initial_state): nút gốc là belief ban đầu (mọi trạng thái tác tử còn cho là có thể)."
    if role in ("goal_root", "goal_child"):
        who = "node.state" if role == "goal_root" else "child.state"
        if c["is_goal"]:
            return f"is_goal(problem, {who}): ĐÚNG, belief chỉ còn đúng trạng thái đích → chắc chắn đã tới đích!"
        return f"is_goal(problem, {who})? Chưa: belief vẫn còn trạng thái khác đích."
    if role == "mark":
        return "explored.append(node.state): đánh dấu belief này đã được mở."
    if role == "compare":
        return "n.state == child.state: TRÙNG với một belief đang chờ!"
    if role == "check":
        head = "if child.state not in explored and not in_frontier: "
        if c["in_explored"]:
            return head + "belief này đã nằm trong explored → BỎ."
        if c["in_frontier"]:
            return head + "belief này đang chờ trong frontier → BỎ."
        return None
    return None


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


def _caption_heuristic(role, c, call):
    """Lời thuyết minh riêng cho Greedy (frontier xếp theo h) và A* (frontier xếp theo f = g + h).
    Trả về None thì dùng câu của UCS / câu chung."""
    k, astar, name = c["prio_kind"], c["prio_kind"] == "f", c["algo_name"]
    if role == "make_root":
        return "node = Node(initial_state): tạo nút gốc, chi phí g = 0."
    if role == "root_prio":
        h = c["root_prio"]
        if astar:
            return f"node.priority = g + h = 0 + {h} = {h}: độ ưu tiên f của nút gốc (h ước lượng chi phí còn lại tới đích)."
        return f"node.priority = h = {h}: Greedy chỉ dùng ước lượng h (khoảng cách còn lại tới đích) làm độ ưu tiên."
    if role == "new_frontier":
        return f"frontier = {call}(): tạo hàng đợi ưu tiên rỗng (nút có {k} nhỏ nhất luôn đứng đầu)."
    if role == "add_root":
        return f"{call}(frontier, node): đưa nút gốc ({k} = {c['root_prio']}) vào hàng đợi ưu tiên."
    if role == "take":
        return f"{call}(frontier): lấy nút ở ĐẦU hàng đợi, tức nút có {k} NHỎ NHẤT ({k} = {c['node_prio']}, g = {c['node_cost']})."
    if role == "goal_take":
        if c["is_goal"]:
            if astar:
                return "is_goal(problem, node.state): ĐÚNG! A* kiểm tra đích khi LẤY nút ra, nên đây là đường rẻ nhất."
            return "is_goal(problem, node.state): ĐÚNG! Greedy đã tới đích (nhưng không đảm bảo là đường rẻ nhất)."
        return "is_goal(problem, node.state)? Chưa phải đích → mở rộng nút này."
    if role == "return_take":
        acts = c["solution"]
        lst = " → ".join(acts) if len(acts) <= 12 else " → ".join(acts[:10]) + " → …"
        return f"return solution(node): {name} tìm được lời giải {len(acts)} bước, tổng chi phí g = {c['node_cost']}: " + lst
    if role == "child_prio":
        g, p = c["child_cost"], c["child_prio"]
        if astar:
            return f"child.priority = g + h = {g} + {p - g} = {p}: độ ưu tiên f của nút con."
        return f"child.priority = h = {p}: ước lượng còn lại của nút con (Greedy bỏ qua g = {g})."
    if role == "find_old":
        if c["old_prio"] is None:
            return "existing = find_in_frontier(...): trạng thái này KHÔNG có trong frontier → existing = None."
        return f"existing = find_in_frontier(...): trạng thái này ĐANG chờ trong frontier với {k} = {c['old_prio']}."
    if role == "check_old":
        head = "if child.state not in explored and existing is None: "
        if c["in_explored"]:
            return head + "trạng thái này đã nằm trong explored → không thêm."
        if c["old_prio"] is not None:
            return head + "đã có trong frontier → sang dòng elif."
        return head + "chưa mở, chưa có trong frontier → nút MỚI, đưa vào hàng đợi."
    if role == "has_old":
        if c["old_prio"] is None:
            return "elif existing is not None? Không (trạng thái đã mở) → BỎ nút con."
        return "elif existing is not None: ĐÚNG, có nút cũ cùng trạng thái → so sánh độ ưu tiên."
    if role == "better_prio":
        head = "if child.priority < existing.priority: "
        if c["child_prio"] < c["old_prio"]:
            return head + f"{k} mới {c['child_prio']} < {k} cũ {c['old_prio']} → nút mới tốt hơn, thay nút cũ."
        return head + f"{k} mới {c['child_prio']} ≥ {k} cũ {c['old_prio']} → giữ nút cũ, BỎ nút con."
    if role == "replace":
        return f"frontier.remove(existing): xóa nút cũ ({k} = {c['old_prio']}) khỏi hàng đợi."
    if role == "add_child":
        return f"{call}(frontier, child): chèn nút con ({k} = {c['child_prio']}) vào hàng đợi theo thứ tự {k} tăng dần."
    return None


# =====================================================================
# DLS ĐỆ QUY: recursive_dls(problem, node, limit) và DLS(problem, limit)
# =====================================================================
# Dòng 'return "cutoff"' xuất hiện hai lần: lần đầu (sau "if limit == 0") đổi thành "return_limit"
# trong tracing/dls_tracer.py. Dòng gọi đệ quy có hai sự kiện: lúc gọi (..._call) và lúc trả về (..._end).
DLS_ROLES = [
    ("goal_test",       r"^if is_goal\(problem, node\.state\):$"),
    ("return_solution", r"^return solution\(node\)$"),
    ("limit_test",      r"^(el)?if limit == 0:$"),
    ("return_cutoff",   r'^return "cutoff"$'),
    ("flag_false",      r"^cutoff_occurred = False$"),
    ("for_action",      r"^for action in .*:$"),
    ("make_child",      r"^child = child_node\(problem, node, action\)$"),
    ("recurse",         r"^result = (recursive_dls\(problem, child, limit - 1\)|Recursive_DLS\(child, problem, limit - 1\))$"),
    ("is_cutoff",       r'^if result == "cutoff":$'),
    ("flag_true",       r"^cutoff_occurred = True$"),
    ("is_found",        r'^elif result != "failure":$'),
    ("return_result",   r"^return result$"),
    ("check_flag",      r"^if cutoff_occurred:$"),
    ("return_failure",  r'^return "failure"$'),
    ("make_root",       r"^node = Node\(problem\.initial_state\)$"),
    ("start",           r"^return (recursive_dls\(problem, node, limit\)|Recursive_DLS\(Node\(problem\.initial_state\), problem, limit\))$"),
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


# =====================================================================
# IDS: IDS(problem) gọi DLS(problem, limit) với limit = 0, 1, 2, ...; DLS gọi Recursive_DLS(node, problem, limit)
# =====================================================================
# Dòng "return result" có ở cả IDS và Recursive_DLS: tracing/ids_tracer.py nhận vai trò theo từng hàm
# (dòng của hàm IDS dùng IDS_ROLES, dòng của DLS / Recursive_DLS dùng DLS_ROLES ở trên).
IDS_ROLES = [
    ("ids_init",   r"^depth = 0$"),
    ("ids_loop",   r"^while True:$"),
    ("ids_call",   r"^result = DLS\(problem, depth\)$"),
    ("ids_check",  r'^if result != "cutoff":$'),
    ("ids_return", r"^return result$"),
    ("ids_next",   r"^depth = depth \+ 1$"),
]


def ids_role_of(code_line):
    text = code_line.strip()
    for role, pattern in IDS_ROLES:
        if re.match(pattern, text):
            return role
    return None


IDS_DURATION = {"ids_init": 0.7, "ids_loop": 0.5, "ids_call_start": 1.0, "ids_call_end": 1.4, "ids_check": 0.7,
                "ids_return": 2.4, "ids_next": 1.0, "start_call": 1.0, "start_end": 1.2}


def ids_duration(role, c):
    if role in IDS_DURATION:
        return IDS_DURATION[role]
    return dls_duration(role, c)


def ids_caption(role, c):
    """c: thông tin lúc dòng vừa chạy xong (xem IDSRecording.emit trong tracing/ids_tracer.py)."""
    d, lim = c["ids_depth"], c["limit"]
    if role == "ids_init":
        return "depth = 0: IDS bắt đầu với giới hạn độ sâu 0 (chỉ xét nút gốc)."
    if role == "ids_loop":
        return f"while True: vòng lặp của IDS, lần này chạy DLS với giới hạn depth = {d}."
    if role == "ids_call_start":
        return (f"result = DLS(problem, depth): chạy DLS với limit = {d}. Mỗi vòng dựng lại cây tìm kiếm từ nút gốc "
                "(bảng node chỉ hiện các nút của vòng này).")
    if role == "ids_call_end":
        r = c["result"]
        if isinstance(r, list):
            return f"result = DLS(...): trả về LỜI GIẢI {len(r) - 1} bước ở giới hạn depth = {d}."
        if r == "cutoff":
            return f'result = DLS(...): trả về "cutoff", chưa thấy đích trong độ sâu {d} (có nhánh bị cắt).'
        return 'result = DLS(...): trả về "failure", đã thử hết mọi nhánh mà không bị cắt: không có lời giải.'
    if role == "ids_check":
        if c["result"] != "cutoff":
            return 'if result != "cutoff": ĐÚNG → không cần tăng giới hạn nữa, trả kết quả về.'
        return 'if result != "cutoff"? Không, kết quả là "cutoff" → tăng giới hạn rồi thử lại.'
    if role == "ids_return":
        r = c["result"]
        if isinstance(r, list):
            acts = c["solution"]
            return (f"return result: IDS trả về lời giải {len(acts)} bước, tìm thấy ở vòng depth = {d} "
                    "(ít bước nhất, giống BFS): " + (_actions_text(acts) or "đã ở đích"))
        return 'return result: IDS trả về "failure", bài toán không có lời giải.'
    if role == "ids_next":
        return f"depth = depth + 1: tăng giới hạn lên {d + 1}, vòng sau chạy lại DLS từ nút gốc."
    if role == "start_call":
        return (f"return Recursive_DLS(Node(initial_state), problem, limit): tạo nút gốc rồi gọi đệ quy "
                f"với limit = {lim}.")
    if role == "start_end":
        r = c["ret"]
        if isinstance(r, list):
            return f"DLS(problem, {lim}) kết thúc: trả lời giải {len(r) - 1} bước về cho IDS."
        return f'DLS(problem, {lim}) kết thúc: trả "{r}" về cho IDS.'
    if role == "recurse_call":
        return (f"result = Recursive_DLS(child, problem, limit - 1): gọi đệ quy xuống nút con với limit = {lim - 1} "
                "(thêm một lời gọi lên ngăn xếp).")
    if role == "recurse_end":
        return f"result = Recursive_DLS(...): lời gọi cho nút con kết thúc, trả về {_dls_result(c['result'])}."
    if role == "limit_test":
        if lim == 0:
            return "elif limit == 0: ĐÚNG, đã hết giới hạn độ sâu → không mở rộng nút này nữa."
        return f"elif limit == 0? Còn limit = {lim} → sang nhánh else, mở rộng nút này."
    return dls_caption(role, c)


# =====================================================================
# Hill Climbing, Simulated Annealing (tìm kiếm cục bộ) và RBFS
# =====================================================================
# Mỗi thuật toán hiển thị nhiều hàm (vd. HILL_CLIMBING + highest_valued_successor + expand) nên mỗi hàm có
# một bảng vai trò riêng; tracing/local_tracer.py và tracing/rbfs_tracer.py chọn bảng theo hàm đang chạy.
# "VALUE" là problem.value: càng lớn càng tốt, đích có VALUE = 0.
HC_ROLES = [
    ("hc_init", r"^current = problem\.initial_state$"),
    ("hc_path", r"^path = \[current\]$"),
    ("hc_loop", r"^while True:$"),
    ("hc_call", r"^neighbor = highest_valued_successor\(problem, current\)$"),
    ("hc_check", r"^if value_of\(problem, neighbor\) <= value_of\(problem, current\):$"),
    ("hc_return", r"^return current, path$"),
    ("hc_move", r"^current = neighbor$"),
    ("hc_append", r"^path\.append\(current\)$"),
]

HV_ROLES = [
    ("hv_expand", r"^successors = expand\(problem, state\)$"),
    ("hv_empty", r"^if len\(successors\) == 0:$"),
    ("hv_return_state", r"^return state$"),
    ("hv_best0", r"^best = successors\[0\]$"),
    ("hv_for", r"^for neighbor in successors:$"),
    ("hv_cmp", r"^if value_of\(problem, neighbor\) > value_of\(problem, best\):$"),
    ("hv_set", r"^best = neighbor$"),
    ("hv_return", r"^return best$"),
]

EX_ROLES = [
    ("ex_init", r"^successors = \[\]$"),
    ("ex_for", r"^for action in problem\.actions\(state\):$"),
    ("ex_result", r"^new_state = problem\.result\(state, action\)$"),
    ("ex_same", r"^if new_state != state:$"),
    ("ex_add", r"^successors\.append\(new_state\)$"),
    ("ex_return", r"^return successors$"),
]

SA_ROLES = [
    ("sa_init", r"^current = problem\.initial_state$"),
    ("sa_hist", r"^history = \[\]$"),
    ("sa_t0", r"^t = 0$"),
    ("sa_loop", r"^while True:$"),
    ("sa_tick", r"^t = t \+ 1$"),
    ("sa_temp", r"^T = schedule\(t\)$"),
    ("sa_zero", r"^if T == 0:$"),
    ("sa_return", r"^return current, history$"),
    ("sa_next", r"^next_state = random\.choice\(expand\(problem, current\)\)$"),
    ("sa_delta", r"^delta = value_of\(problem, next_state\) - value_of\(problem, current\)$"),
    ("sa_before", r"^before = current$"),
    ("sa_better", r"^if delta > 0:$"),
    ("sa_accept", r"^current = next_state$"),
    ("sa_out_better", r'^outcome = "nhận \(tốt hơn\)"$'),
    ("sa_prob", r"^elif random\.random\(\) < math\.exp\(delta / T\):$"),
    ("sa_out_prob", r'^outcome = "nhận \(theo xác suất\)"$'),
    ("sa_out_reject", r'^outcome = "từ chối"$'),
    ("sa_append", r"^history\.append\(\(t, T, before, next_state, delta, outcome\)\)$"),
]

RB_ROLES = [
    ("r_root", r"^node = Node\(problem\.initial_state\)$"),
    ("r_rootf", r"^node\.f = h_value\(problem, node\.state\)$"),
    ("r_call", r"^result, f = RBFS_RECURSIVE\(node, problem, infinity\)$"),
    ("r_return", r"^return result$"),
]

RR_ROLES = [
    ("goal_test", r"^if is_goal\(problem, node\.state\):$"),
    ("return_solution", r"^return solution\(node\), node\.f$"),
    ("expand", r"^successors = expand_node\(problem, node\)$"),
    ("empty", r"^if len\(successors\) == 0:$"),
    ("return_inf", r"^return None, infinity$"),
    ("for_child", r"^for child in successors:$"),
    ("set_f", r"^child\.f = max\(child\.path_cost \+ h_value\(problem, child\.state\), node\.f\)$"),
    ("loop", r"^while True:$"),
    ("find_best", r"^best = find_best\(successors\)$"),
    ("over", r"^if best\.f > f_limit:$"),
    ("return_fail", r"^return None, best\.f$"),
    ("alt", r"^alternative = second_lowest_f\(successors, best\)$"),
    ("recurse", r"^result, best\.f = RBFS_RECURSIVE\(best, problem, min\(f_limit, alternative\)\)$"),
    ("found", r"^if result is not None:$"),
    ("return_result", r"^return result, best\.f$"),
]

def local_role_of(code_line, table):
    text = code_line.strip()
    for role, pattern in table:
        if re.match(pattern, text):
            return role
    return None


LOCAL_DURATION = {
    "hc_init": 0.9, "hc_path": 0.7, "hc_loop": 0.5, "hc_call_start": 0.9, "hc_call_end": 1.1, "hc_check": 1.2,
    "hc_return": 2.4, "hc_move": 1.0, "hc_append": 0.8,
    "hv_expand_start": 0.8, "hv_expand_end": 0.9, "hv_empty": 0.5, "hv_return_state": 0.9, "hv_best0": 0.9,
    "hv_for": 0.6, "hv_cmp": 0.9, "hv_set": 0.8, "hv_return": 0.9,
    "ex_init": 0.5, "ex_for": 0.5, "ex_result": 0.8, "ex_same": 0.6, "ex_add": 0.7, "ex_return": 0.6,
    "sa_init": 0.9, "sa_hist": 0.6, "sa_t0": 0.6, "sa_loop": 0.25, "sa_tick": 0.4, "sa_temp": 0.55, "sa_zero": 0.3,
    "sa_return": 2.4, "sa_next": 0.75, "sa_delta": 0.65, "sa_before": 0.3, "sa_better": 0.5, "sa_accept": 0.55,
    "sa_out_better": 0.45, "sa_prob": 0.95, "sa_out_prob": 0.45, "sa_out_reject": 0.5, "sa_append": 0.4,
    "r_root": 0.9, "r_rootf": 0.9, "r_call_start": 1.0, "r_call_end": 1.2, "r_return": 2.4,
    "goal_test": 0.7, "return_solution": 1.4, "expand": 1.1, "empty": 0.5, "return_inf": 0.9, "for_child": 0.4,
    "set_f": 0.8, "loop": 0.4, "find_best": 0.9, "over": 0.8, "return_fail": 1.1, "alt": 0.9,
    "recurse_call": 1.0, "recurse_end": 1.1, "found": 0.6, "return_result": 0.8,
}

def fmt(v):
    """Số cho lời thuyết minh: vô cùng thành "∞", số thực nguyên thành số nguyên."""
    if v is None:
        return "–"
    if v == float("inf"):
        return "∞"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def signed(v):
    return f"+{v}" if v > 0 else str(v)


def hill_caption(role, c):
    cv, nv, bv = c["cur_val"], c["nb_val"], c["best_val"]
    if role == "hc_init":
        return f"current = problem.initial_state: bắt đầu leo từ trạng thái đầu, VALUE = {cv} ({c['value_hint']})."
    if role == "hc_path":
        return "path = [current]: ghi lại đường leo, hiện mới có trạng thái đầu."
    if role == "hc_loop":
        return f"while True: vòng leo thứ {c['step'] + 1}, tìm hàng xóm tốt nhất của current."
    if role == "hc_call_start":
        return "neighbor = highest_valued_successor(problem, current): gọi hàm tìm hàng xóm có VALUE lớn nhất."
    if role == "hc_call_end":
        if c["no_succ"]:
            return "highest_valued_successor(...) trả về chính current vì không có hàng xóm nào."
        return f"highest_valued_successor(...) trả về neighbor tốt nhất, VALUE = {nv}."
    if role == "hc_check":
        if c["stop"]:
            if c["is_goal"]:
                return f"if VALUE neighbor ({nv}) <= VALUE current ({cv}): ĐÚNG, current đã là đích (VALUE = 0), không leo cao hơn được."
            return (f"if VALUE neighbor ({nv}) <= VALUE current ({cv}): ĐÚNG, không hàng xóm nào tốt hơn → "
                    "dừng ở cực đại cục bộ.")
        return f"if VALUE neighbor ({nv}) <= VALUE current ({cv})? SAI, neighbor tốt hơn → leo lên."
    if role == "hc_return":
        n = c["step"]
        if c["is_goal"]:
            return f"return current, path: dừng tại ĐÍCH sau {n} bước leo."
        return (f"return current, path: dừng sau {n} bước, kẹt ở cực đại cục bộ (VALUE = {cv}), chưa phải đích. "
                "Leo đồi không lùi lại được.")
    if role == "hc_move":
        return f"current = neighbor: leo lên hàng xóm tốt nhất, VALUE tăng thành {cv}."
    if role == "hc_append":
        return f"path.append(current): đường leo giờ có {c['step'] + 1} trạng thái ({c['step']} bước)."
    if role == "hv_expand_start":
        return "successors = expand(problem, state): sinh mọi trạng thái kề của current."
    if role == "hv_expand_end":
        return f"expand(...) trả về {c['n_succ']} hàng xóm (đã bỏ những hành động không làm đổi trạng thái)."
    if role == "hv_empty":
        if c["n_succ"] == 0:
            return "if len(successors) == 0: ĐÚNG, không có hàng xóm."
        return f"if len(successors) == 0? Không, có {c['n_succ']} hàng xóm."
    if role == "hv_return_state":
        return "return state: không có hàng xóm nên trả về chính trạng thái hiện tại."
    if role == "hv_best0":
        return f"best = successors[0]: tạm coi hàng xóm đầu tiên là tốt nhất (VALUE = {bv})."
    if role == "hv_for":
        return f"for neighbor in successors: xét hàng xóm «{c['action']}», VALUE = {nv}."
    if role == "hv_cmp":
        if nv > bv:
            return f"if VALUE neighbor ({nv}) > VALUE best ({bv}): ĐÚNG → neighbor tốt hơn best."
        return f"if VALUE neighbor ({nv}) > VALUE best ({bv})? SAI → giữ best."
    if role == "hv_set":
        return f"best = neighbor: best mới có VALUE = {bv}."
    if role == "hv_return":
        return f"return best: hàng xóm tốt nhất có VALUE = {bv}."
    if role == "ex_init":
        return "successors = []: danh sách hàng xóm, ban đầu rỗng."
    if role == "ex_for":
        return f"for action in problem.actions(state): thử hành động «{c['action']}»."
    if role == "ex_result":
        return f"new_state = problem.result(state, «{c['action']}»): {c['describe']}, VALUE = {nv}."
    if role == "ex_same":
        if c["changed"]:
            return "if new_state != state: ĐÚNG, trạng thái có thay đổi."
        return "if new_state != state? SAI, hành động không làm đổi trạng thái → bỏ."
    if role == "ex_add":
        return f"successors.append(new_state): thêm vào danh sách, giờ có {c['n_succ']} hàng xóm."
    if role == "ex_return":
        return f"return successors: trả về {c['n_succ']} hàng xóm."
    return c["line"].strip()


def sa_caption(role, c):
    t, T, d = c["t"], c["T"], c["delta"]
    if role == "sa_init":
        return f"current = problem.initial_state: bắt đầu từ trạng thái đầu, VALUE = {c['cur_val']}."
    if role == "sa_hist":
        return "history = []: lưu lại từng lần lặp (t, T, before, next_state, delta, outcome)."
    if role == "sa_t0":
        return "t = 0: đếm số lần lặp."
    if role == "sa_loop":
        return "while True: lặp cho tới khi nhiệt độ T về 0."
    if role == "sa_tick":
        return f"t = t + 1: lần lặp thứ {t}."
    if role == "sa_temp":
        if T == 0:
            return f"T = schedule({t}): 0.98^{t} < 0.02 nên schedule trả về 0 (nguội hẳn)."
        return f"T = schedule({t}) = 0.98^{t} = {T:.3f}: nhiệt độ giảm dần theo t."
    if role == "sa_zero":
        if T == 0:
            return "if T == 0: ĐÚNG → dừng."
        return f"if T == 0? Chưa, T = {T:.3f}."
    if role == "sa_return":
        if c["is_goal"]:
            return f"return current, history: sau {t - 1} lần lặp, current là ĐÍCH (VALUE = 0)."
        return f"return current, history: sau {t - 1} lần lặp, current có VALUE = {c['cur_val']}, chưa phải đích."
    if role == "sa_next":
        return (f"next_state = random.choice(expand(...)): chọn NGẪU NHIÊN một hàng xóm («{c['action']}»), "
                f"VALUE = {c['nb_val']}.")
    if role == "sa_delta":
        return f"delta = VALUE next_state - VALUE current = {c['nb_val']} - ({c['cur_val']}) = {signed(d)}."
    if role == "sa_before":
        return "before = current: nhớ trạng thái trước khi quyết định."
    if role == "sa_better":
        if d > 0:
            return f"if delta > 0: ĐÚNG (delta = {signed(d)}), next_state tốt hơn → nhận luôn."
        return f"if delta > 0? SAI (delta = {signed(d)}) → xét xác suất."
    if role == "sa_accept":
        return f"current = next_state: chuyển sang next_state, VALUE = {c['cur_val']}."
    if role == "sa_out_better":
        return 'outcome = "nhận (tốt hơn)".'
    if role == "sa_prob":
        p, r = c["p"], c["r"]
        head = f"elif random() < e^(delta/T): e^({d}/{T:.3f}) = {p:.3f}, random() = {r:.3f}"
        if r < p:
            return head + " → NHẬN dù không tốt hơn."
        return head + " → không nhận."
    if role == "sa_out_prob":
        return 'outcome = "nhận (theo xác suất)": đôi khi chấp nhận bước xấu để thoát cực đại cục bộ.'
    if role == "sa_out_reject":
        return 'outcome = "từ chối": giữ nguyên current.'
    if role == "sa_append":
        return f"history.append(...): ghi lần lặp t = {t} ({c['outcome']})."
    return c["line"].strip()


def rbfs_caption(role, c):
    lim, f = fmt(c["f_limit"]), fmt(c["node_f"])
    if role == "r_root":
        return "node = Node(initial_state): tạo nút gốc, chi phí g = 0."
    if role == "r_rootf":
        return f"node.f = h(initial_state) = {f}: f của nút gốc chính là ước lượng h."
    if role == "r_call_start":
        return "result, f = RBFS_RECURSIVE(node, problem, infinity): gọi đệ quy với f_limit = ∞."
    if role == "r_call_end":
        if c["result"] is not None:
            return f"RBFS_RECURSIVE(...) trả về lời giải {len(c['result']) - 1} bước."
        return "RBFS_RECURSIVE(...) trả về None: không có lời giải."
    if role == "r_return":
        if c["result"] is not None:
            return (f"return result: RBFS tìm được lời giải {len(c['solution'])} bước, chi phí g = {c['cost']}: "
                    + (_actions_text(c["solution"]) or "đã ở đích"))
        return "return result: không có lời giải."
    if role == "goal_test":
        if c["is_goal"]:
            return f"is_goal(problem, node.state): ĐÚNG! Nút ở độ sâu {c['depth']} là đích."
        return f"is_goal(problem, node.state)? Chưa (độ sâu {c['depth']}, f = {f}, f_limit = {lim})."
    if role == "return_solution":
        return f"return solution(node), node.f: trả lời giải {len(c['solution'])} bước lên trên."
    if role == "expand":
        return f"successors = expand_node(problem, node): sinh {c['n_succ']} nút con."
    if role == "empty":
        if c["n_succ"] == 0:
            return "if len(successors) == 0: ĐÚNG, không có nút con."
        return f"if len(successors) == 0? Không, có {c['n_succ']} nút con."
    if role == "return_inf":
        return "return None, infinity: nhánh cụt."
    if role == "for_child":
        return f"for child in successors: xét nút con «{c['action']}»."
    if role == "set_f":
        g, h = c["child_g"], c["child_h"]
        return (f"child.f = max(g + h, node.f) = max({g} + {h}, {f}) = {fmt(c['child_f'])}: f của con không nhỏ hơn "
                "f của cha.")
    if role == "loop":
        return "while True: chọn lại nút con tốt nhất sau mỗi lần quay lui."
    if role == "find_best":
        return f"best = find_best(successors): nút con có f nhỏ nhất, f = {fmt(c['best_f'])} («{c['action']}»)."
    if role == "over":
        if c["over"]:
            return f"if best.f > f_limit: ĐÚNG ({fmt(c['best_f'])} > {lim}) → nhánh này không còn tốt nhất, quay lui."
        return f"if best.f > f_limit? SAI ({fmt(c['best_f'])} ≤ {lim}) → đi tiếp xuống best."
    if role == "return_fail":
        return f"return None, best.f: báo thất bại, kèm f mới = {fmt(c['best_f'])} để cha cập nhật."
    if role == "alt":
        return f"alternative = second_lowest_f(...): f nhỏ thứ hai trong các con = {fmt(c['alt'])}."
    if role == "recurse_call":
        return (f"RBFS_RECURSIVE(best, problem, min(f_limit, alternative)): gọi đệ quy với f_limit mới = "
                f"min({lim}, {fmt(c['alt'])}) = {fmt(c['new_limit'])}.")
    if role == "recurse_end":
        if c["result"] is not None:
            return "RBFS_RECURSIVE(...) trả về LỜI GIẢI."
        return f"RBFS_RECURSIVE(...) trả về None, best.f được cập nhật thành {fmt(c['best_f'])} (ghi nhớ nhánh đã thử)."
    if role == "found":
        if c["result"] is not None:
            return "if result is not None: ĐÚNG → có lời giải."
        return "if result is not None? Không → quay lại vòng while, chọn best mới."
    if role == "return_result":
        return "return result, best.f: chuyển lời giải lên lời gọi phía trên."
    return c["line"].strip()


# =====================================================================
# AND-OR Search và Local Beam Search (tracing/belief_tracer.py)
# =====================================================================

AO_ROLES = [
    ("ao_call", r"^return OR_SEARCH\(problem\.initial_state, problem, \[\]\)$"),
]

OR_ROLES = [
    ("or_goal", r"^if GOAL_TEST\(problem, state\):$"),
    ("or_empty", r"^return empty_plan$"),
    ("or_cycle", r"^if state in path:$"),
    ("or_fail", r"^return failure$"),          # dòng "return failure" thứ nhất (vòng lặp) đổi thành or_fail_cycle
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
    ("lb_none", r"^return None, history$"),     # dòng "return None, history" cuối hàm đổi thành lb_end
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

BELIEF_DURATION = {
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
