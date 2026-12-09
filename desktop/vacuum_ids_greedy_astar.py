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
    def __init__(self, state, parent=None, action=None, path_cost=0, priority=0):
        self.state = state
        self.parent = parent
        self.action = action
        self.path_cost = path_cost
        self.priority = priority


class Problem:
    def __init__(self, initial_state, goal_condition, actions, result, step_cost, heuristic):
        self.initial_state = initial_state
        self.goal_condition = goal_condition
        self.actions = actions
        self.result = result
        self.step_cost = step_cost
        self.heuristic = heuristic


def is_goal(problem, state):
    return state == problem.goal_condition


def PriorityQueue():
    return []


def push(queue, node):
    i = 0
    while i < len(queue) and queue[i].priority <= node.priority:
        i += 1
    queue.insert(i, node)


def is_empty(queue):
    return len(queue) == 0


def pop(queue):
    if is_empty(queue):
        return None
    node = queue[0]
    del queue[0]
    return node


def child_node(problem, parent, action):
    new_state = problem.result(parent.state, action)
    new_path_cost = parent.path_cost + problem.step_cost(parent.state, action)
    return Node(state=new_state, parent=parent, action=action, path_cost=new_path_cost)


def solution(node):
    path = []
    while node is not None:
        path.append(node.state)
        node = node.parent
    path.reverse()
    return path


def h_value(problem, state):
    return problem.heuristic(state, problem.goal_condition)


def find_in_frontier(frontier, state):
    for n in frontier:
        if n.state == state:
            return n
    return None


def IDS(problem):
    depth = 0
    while True:
        result = DLS(problem, depth)
        if result != "cutoff":
            return result
        depth = depth + 1


def DLS(problem, limit):
    return Recursive_DLS(Node(problem.initial_state), problem, limit)


def Recursive_DLS(node, problem, limit):
    if is_goal(problem, node.state):
        return solution(node)
    elif limit == 0:
        return "cutoff"
    else:
        cutoff_occurred = False
        for action in problem.actions(node.state):
            child = child_node(problem, node, action)
            result = Recursive_DLS(child, problem, limit - 1)
            if result == "cutoff":
                cutoff_occurred = True
            elif result != "failure":
                return result
        if cutoff_occurred:
            return "cutoff"
        else:
            return "failure"


def GREEDY_BEST_FIRST_SEARCH(problem):
    node = Node(problem.initial_state)
    node.priority = h_value(problem, node.state)
    frontier = PriorityQueue()
    push(frontier, node)
    explored = []
    while not is_empty(frontier):
        node = pop(frontier)
        if is_goal(problem, node.state):
            return solution(node)
        explored.append(node.state)
        for action in problem.actions(node.state):
            child = child_node(problem, node, action)
            child.priority = h_value(problem, child.state)
            existing = find_in_frontier(frontier, child.state)
            if child.state not in explored and existing is None:
                push(frontier, child)
            elif existing is not None:
                if child.priority < existing.priority:
                    frontier.remove(existing)
                    push(frontier, child)
    return None


def A_STAR_SEARCH(problem):
    node = Node(problem.initial_state)
    node.priority = node.path_cost + h_value(problem, node.state)
    frontier = PriorityQueue()
    push(frontier, node)
    explored = []
    while not is_empty(frontier):
        node = pop(frontier)
        if is_goal(problem, node.state):
            return solution(node)
        explored.append(node.state)
        for action in problem.actions(node.state):
            child = child_node(problem, node, action)
            child.priority = child.path_cost + h_value(problem, child.state)
            existing = find_in_frontier(frontier, child.state)
            if child.state not in explored and existing is None:
                push(frontier, child)
            elif existing is not None:
                if child.priority < existing.priority:
                    frontier.remove(existing)
                    push(frontier, child)
    return None


INITIAL_STATE = ("A", "D", "D")
GOAL_STATE = ("B", "C", "C")

PRESETS = {
    "ids": [
        ("2 phòng", INITIAL_STATE, GOAL_STATE),
        ("3 phòng", ("A", "D", "C", "D"), ("C", "C", "C", "C")),
        ("4 phòng", ("B", "C", "D", "D", "C"), ("C", "C", "C", "C", "C")),
    ],
    "greedy": [
        ("2 phòng", INITIAL_STATE, GOAL_STATE),
        ("3 phòng", ("A", "D", "D", "D"), ("C", "C", "C", "C")),
        ("4 phòng", ("B", "D", "C", "D", "D"), ("D", "C", "C", "C", "C")),
        ("6 phòng", ("C", "D", "D", "C", "D", "D", "D"), ("F", "C", "C", "C", "C", "C", "C")),
    ],
    "astar": [
        ("2 phòng", INITIAL_STATE, GOAL_STATE),
        ("3 phòng", ("A", "D", "D", "D"), ("C", "C", "C", "C")),
        ("4 phòng", ("B", "D", "C", "D", "D"), ("D", "C", "C", "C", "C")),
        ("6 phòng", ("C", "D", "D", "C", "D", "D", "D"), ("F", "C", "C", "C", "C", "C", "C")),
    ],
}
DEFAULT_ALGO = "ids"
MIN_ROOMS, MAX_ROOMS = 2, 6


def letter(i):
    return chr(65 + i)


def room_index(state):
    return ord(state[0]) - ord("A")


def make_state(pos, dirt):
    return (letter(pos),) + tuple("D" if d else "C" for d in dirt)


def make_goal(n, pos):
    return (letter(pos),) + ("C",) * n


def chi_so_phong(vi_tri):
    return ord(vi_tri) - ord("A") + 1


def ten_phong(k):
    return chr(ord("A") + k - 1)


def actions_vacuum(state):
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


def step_cost_vacuum(state, action):
    if action == "Suck":
        return 1
    return 2


def h_vacuum(state, goal):
    count = 0
    for i in range(len(state)):
        if state[i] != goal[i]:
            count = count + 1
    return count


def move_cost_vacuum(prev_state, state):
    if prev_state[0] != state[0]:
        return 2
    return 1


def make_problem(initial_state=INITIAL_STATE, goal_state=GOAL_STATE):
    return Problem(tuple(initial_state), tuple(goal_state), actions_vacuum, result_vacuum, step_cost_vacuum, h_vacuum)


def solvable(initial_state, goal_state):
    return len(initial_state) == len(goal_state)


def random_goal(algo):
    n = random.randint(2, 3 if algo == "ids" else 4)
    return (ten_phong(random.randint(1, n)),) + ("C",) * n


def scramble(goal_state):
    n = len(goal_state) - 1
    dirt = [random.random() < 0.6 for _ in range(n)]
    if not any(dirt):
        dirt[random.randrange(n)] = True
    return (ten_phong(random.randint(1, n)),) + tuple("D" if d else "C" for d in dirt)


MO_TA = {
    "Suck": "hút bụi phòng hiện tại → phòng đó thành C",
    "Left": "robot sang phòng bên trái",
    "Right": "robot sang phòng bên phải",
}


def describe_action(action):
    return MO_TA[action]


def random_start(current_goal, algo):
    goal = random_goal(algo)
    return scramble(goal), goal


ALGO_ORDER = ["ids", "greedy", "astar"]

ALGO_INFO = {
    "ids": dict(key="ids", name="IDS", full="Iterative Deepening Search", l1="Sâu dần", fn=IDS, kind="ids",
                color=(200, 225, 80), limit=900, max_depth=8,
                gates=("is_goal(node.state) ?", "limit == 0 ?"), gate_on=((255, 214, 90), (255, 98, 112)),
                tags=("ĐÚNG", "SAI")),
    "greedy": dict(key="greedy", name="Greedy", full="Greedy Best-First Search", l1="Tham lam",
                   fn=GREEDY_BEST_FIRST_SEARCH, kind="best", prio="h", color=(110, 220, 130), limit=600,
                   gates=("child.state in explored ?", "existing is not None ?"),
                   gate_on=((255, 98, 112), (255, 98, 112)), tags=("CÓ", "KHÔNG")),
    "astar": dict(key="astar", name="A*", full="A* Search", l1="A sao", fn=A_STAR_SEARCH, kind="best", prio="f",
                  color=(255, 135, 95), limit=600,
                  gates=("child.state in explored ?", "existing is not None ?"),
                  gate_on=((255, 98, 112), (255, 98, 112)), tags=("CÓ", "KHÔNG")),
}

IDS_LINE_ROLES = [
    ("ids_init", r"^depth = 0$"),
    ("ids_loop", r"^while True:$"),
    ("ids_call", r"^result = DLS\(problem, depth\)$"),
    ("ids_check", r'^if result != "cutoff":$'),
    ("ids_return", r"^return result$"),
    ("ids_next", r"^depth = depth \+ 1$"),
]

DLS_LINE_ROLES = [
    ("goal_test", r"^if is_goal\(problem, node\.state\):$"),
    ("return_solution", r"^return solution\(node\)$"),
    ("limit_test", r"^(el)?if limit == 0:$"),
    ("return_cutoff", r'^return "cutoff"$'),
    ("flag_false", r"^cutoff_occurred = False$"),
    ("for_action", r"^for action in problem\.actions\(node\.state\):$"),
    ("make_child", r"^child = child_node\(problem, node, action\)$"),
    ("recurse", r"^result = Recursive_DLS\(child, problem, limit - 1\)$"),
    ("is_cutoff", r'^if result == "cutoff":$'),
    ("flag_true", r"^cutoff_occurred = True$"),
    ("is_found", r'^elif result != "failure":$'),
    ("return_result", r"^return result$"),
    ("check_flag", r"^if cutoff_occurred:$"),
    ("return_failure", r'^return "failure"$'),
    ("start", r"^return Recursive_DLS\(Node\(problem\.initial_state\), problem, limit\)$"),
]

BEST_LINE_ROLES = [
    ("make_root", r"^node = Node\(problem\.initial_state\)$"),
    ("root_prio", r"^node\.priority = .+$"),
    ("new_frontier", r"^frontier = \w+\(\)$"),
    ("add_root", r"^\w+\(frontier, node\)$"),
    ("new_explored", r"^explored = \[\]$"),
    ("loop", r"^while not is_empty\(frontier\):$"),
    ("take", r"^node = \w+\(frontier\)$"),
    ("goal_take", r"^if is_goal\(problem, node\.state\):$"),
    ("return_take", r"^return solution\(node\)$"),
    ("mark", r"^explored\.append\(node\.state\)$"),
    ("for_action", r"^for action in problem\.actions\(node\.state\):$"),
    ("make_child", r"^child = child_node\(problem, node, action\)$"),
    ("child_prio", r"^child\.priority = .+$"),
    ("find_old", r"^existing = find_in_frontier\(frontier, child\.state\)$"),
    ("check_old", r"^if child\.state not in explored and existing is None:$"),
    ("add_child", r"^\w+\(frontier, child\)$"),
    ("has_old", r"^elif existing is not None:$"),
    ("better_prio", r"^if child\.priority < existing\.priority:$"),
    ("replace", r"^frontier\.remove\(existing\)$"),
    ("return_none", r"^return None$"),
]


def role_of(line, table):
    text = line.strip()
    for role, pattern in table:
        if re.match(pattern, text):
            return role
    return None


def dls_roles(code):
    roles, seen_flag = [], False
    for ln in code:
        r = role_of(ln, DLS_LINE_ROLES)
        if r == "check_flag":
            seen_flag = True
        elif r == "return_cutoff" and not seen_flag:
            r = "return_limit"
        roles.append(r)
    return roles


def source_of(fn):
    lines, first = inspect.getsourcelines(fn)
    return [ln.rstrip("\n") for ln in lines], first


_ids_lines, IDS_FIRST_LINE = source_of(IDS)
_dls_lines, DLS_FIRST_LINE = source_of(DLS)
_rec_lines, REC_FIRST_LINE = source_of(Recursive_DLS)
DLS_OFFSET = len(_ids_lines) + 1
REC_OFFSET = DLS_OFFSET + len(_dls_lines) + 1

CODE, ROLES, FIRST_LINE, NODE_LINE = {}, {}, {}, {}
CODE["ids"] = _ids_lines + [""] + _dls_lines + [""] + _rec_lines
ROLES["ids"] = [role_of(ln, IDS_LINE_ROLES) for ln in _ids_lines] + [None] + dls_roles(_dls_lines) + [None] + dls_roles(_rec_lines)
NODE_LINE["ids"] = ROLES["ids"].index("goal_test")
for _key in ("greedy", "astar"):
    CODE[_key], FIRST_LINE[_key] = source_of(ALGO_INFO[_key]["fn"])
    ROLES[_key] = [role_of(ln, BEST_LINE_ROLES) for ln in CODE[_key]]
    NODE_LINE[_key] = ROLES[_key].index("take")

IDS_DURATION = {"ids_init": 0.7, "ids_loop": 0.5, "ids_call_start": 1.0, "ids_call_end": 1.4, "ids_check": 0.7,
                "ids_return": 2.4, "ids_next": 1.0, "start_call": 1.0, "start_end": 1.2, "goal_test": 0.6,
                "return_solution": 1.2, "limit_test": 0.6, "return_limit": 1.0, "flag_false": 0.4, "for_action": 0.5,
                "make_child": 0.9, "recurse_call": 0.8, "recurse_end": 0.9, "is_cutoff": 0.5, "flag_true": 0.5,
                "is_found": 0.5, "return_result": 0.7, "check_flag": 0.5, "return_cutoff": 0.9, "return_failure": 0.9}

BEST_DURATION = {"make_root": 0.9, "root_prio": 0.8, "new_frontier": 0.5, "add_root": 0.9, "new_explored": 0.5,
                 "loop": 0.4, "take": 0.9, "goal_take": 0.6, "return_take": 2.0, "mark": 0.7, "for_action": 0.5,
                 "make_child": 1.0, "child_prio": 0.8, "check_old": 1.0, "add_child": 0.95, "has_old": 0.8,
                 "better_prio": 1.0, "replace": 0.8, "return_none": 1.0}


def ids_duration(role, c):
    if role == "goal_test" and c["is_goal"]:
        return 1.0
    if role == "limit_test" and c["limit"] == 0:
        return 0.9
    return IDS_DURATION.get(role, 0.6)


def best_duration(role, c):
    if role == "goal_take" and c["is_goal"]:
        return 0.9
    if role == "find_old":
        return 0.5 + min(c["frontier_len"], 24) * 0.035
    return BEST_DURATION.get(role, 0.6)


def describe_result(r):
    if isinstance(r, list):
        return f"LỜI GIẢI {len(r) - 1} bước"
    return f'"{r}"'


def actions_text(acts):
    return " → ".join(acts) if len(acts) <= 12 else " → ".join(acts[:10]) + " → …"


def ids_caption(role, c):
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
                    "(ít bước nhất, giống BFS): " + (actions_text(acts) or "đã ở đích"))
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
    if role == "goal_test":
        if c["is_goal"]:
            return f"is_goal(problem, node.state): ĐÚNG! Nút ở độ sâu {c['depth']} là trạng thái đích."
        return f"is_goal(problem, node.state)? Chưa phải đích (nút ở độ sâu {c['depth']}, còn limit = {lim})."
    if role == "return_solution":
        return f"return solution(node): trả lời giải {len(c['solution'])} bước lên lời gọi phía trên."
    if role == "limit_test":
        if lim == 0:
            return "elif limit == 0: ĐÚNG, đã hết giới hạn độ sâu → không mở rộng nút này nữa."
        return f"elif limit == 0? Còn limit = {lim} → sang nhánh else, mở rộng nút này."
    if role == "return_limit":
        return 'return "cutoff": báo lên trên là nhánh này bị CẮT vì hết giới hạn (chưa chắc là không có lời giải).'
    if role == "flag_false":
        return "cutoff_occurred = False: chưa có nhánh con nào bị cắt."
    if role == "for_action":
        return f"for action in problem.actions(...): thử hành động «{c['action']}»."
    if role == "make_child":
        return f"child_node(problem, node, «{c['action']}»): {c['describe']}; nút con ở độ sâu {c['depth'] + 1}."
    if role == "recurse_call":
        return (f"result = Recursive_DLS(child, problem, limit - 1): gọi đệ quy xuống nút con với limit = {lim - 1} "
                "(thêm một lời gọi lên ngăn xếp).")
    if role == "recurse_end":
        return f"result = Recursive_DLS(...): lời gọi cho nút con kết thúc, trả về {describe_result(c['result'])}."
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
        return 'if cutoff_occurred? Không nhánh nào bị cắt → sang else, trả về "failure".'
    if role == "return_cutoff":
        return 'return "cutoff": đã thử hết hành động, trong nhánh này có chỗ bị cắt vì giới hạn.'
    if role == "return_failure":
        return 'return "failure": đã thử hết hành động, nhánh này chắc chắn không có lời giải.'
    return c["line"].strip()


def best_caption(role, c):
    k, astar, name, call = c["prio"], c["prio"] == "f", c["name"], c["call"]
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
    if role == "new_explored":
        return "explored = []: tập các trạng thái đã mở, ban đầu rỗng."
    if role == "loop":
        return f"while not is_empty(frontier): hàng đợi ưu tiên còn {c['frontier_len']} nút → lặp."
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
        return (f"return solution(node): {name} tìm được lời giải {len(acts)} bước, tổng chi phí g = {c['node_cost']}: "
                + (actions_text(acts) or "đã ở đích"))
    if role == "mark":
        return "explored.append(node.state): đánh dấu trạng thái này đã được mở."
    if role == "for_action":
        return f"for action in problem.actions(...): thử hành động «{c['action']}»."
    if role == "make_child":
        return (f"child_node(problem, node, «{c['action']}»): {c['describe']}; "
                f"g = {c['node_cost']} + {c['child_cost'] - c['node_cost']} = {c['child_cost']}.")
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
    if role == "return_none":
        return "return None: hàng đợi ưu tiên cạn, không có lời giải."
    return c["line"].strip()


class IDSRecorder:
    KIND = {"ids_return": "done"}

    def __init__(self, problem):
        self.problem = problem
        self.init, self.goal = problem.initial_state, problem.goal_condition
        self.code, self.roles = CODE["ids"], ROLES["ids"]
        self.nodes, self.events, self.cutoffs = [], [], []
        self.solution, self.path, self.result = [], (), None
        self._eid, self._keep = {}, []
        self.it = 0
        self.round_cuts = 0
        self.root_eid = None
        self.visited = 0
        self.stack = []
        self.ids_result = None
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
        c = dict(line=self.code[idx], action=v["act"], limit=lim, depth=depth, ids_depth=self.it,
                 solution=self.solution, is_goal=False, result=self.ids_result)
        c.update(extra)
        self.events.append(dict(
            line=idx, cap=ids_caption(role, c), dur=ids_duration(role, c), kind=self.KIND.get(role, "n"),
            act=v["act"], child=v["child"], child_eid=v["child_eid"], gate=tuple(v["gate"]), verdict=v["verdict"],
            stack=tuple(f["eid"] for f in self.stack), tn=len(self.nodes), nv=self.visited, nc=len(self.cutoffs),
            ncr=self.round_cuts, it=self.it, ids_result=self.ids_result, node_eid=node_eid,
            node_state=self.init if node_eid is None else self.nodes[node_eid]["state"],
            node_depth=depth, limit=lim, path=self.path))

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
                role = self.roles[idx]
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
        if role == "recurse":
            self.view["verdict"] = "call"
            self.emit(idx, "recurse_call", {})
        elif role == "start":
            self.emit(idx, "start_call", {})
        elif role == "ids_call":
            self.it = L["depth"]
            self.round_cuts = 0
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
            self.round_cuts += 1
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
            self.emit(idx, role, {"describe": describe_action(L["action"])})
        elif role == "recurse":
            r = L["result"]
            v["verdict"] = "found" if isinstance(r, list) else r
            self.emit(idx, "recurse_end", {"result": r})
        elif role in ("is_cutoff", "is_found"):
            self.emit(idx, role, {"result": L["result"]})
        elif role == "check_flag":
            self.emit(idx, role, {"flag": L["cutoff_occurred"]})
        else:
            self.emit(idx, role, {})


class BestFirstRecorder:
    KIND = {"return_take": "done", "return_none": "done", "find_old": "scan", "check_old": "check"}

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
        self.root_prio = None
        self.ckey = 0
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
        self.nodes.append(dict(state=node.state, parent=parent, action=node.action, depth=depth,
                               cost=node.path_cost, prio=node.priority))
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
        nd = None if self.node_eid is None else self.nodes[self.node_eid]
        node_cost = 0 if nd is None else nd["cost"]
        node_prio = self.root_prio if nd is None else nd["prio"]
        c = dict(line=line, call=m.group(1) if m else "", frontier_len=len(self.frontier), action=self.act,
                 solution=self.solution, is_goal=False, in_explored=False, node_cost=node_cost, node_prio=node_prio,
                 child_cost=None if self.child is None else self.child[3],
                 child_prio=None if self.child is None else self.child[4],
                 old_prio=None, root_prio=self.root_prio, prio=self.info["prio"], name=self.info["name"])
        c.update(extra)
        self.events.append(dict(
            line=idx, cap=best_caption(role, c), dur=best_duration(role, c), kind=self.KIND.get(role, "n"),
            act=self.act, child=self.child, child_eid=self.child_eid,
            frontier=tuple(self.frontier), explored=tuple(self.explored), tn=len(self.nodes),
            gate=tuple(self.gate), verdict=self.verdict, match=self.match, scan_match=self.scan_match,
            node_state=self.node_state, node_eid=self.node_eid, node_depth=self.node_depth,
            node_cost=node_cost, node_prio=node_prio, path=self.path))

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
        if role == "root_prio":
            self.root_prio = L["node"].priority
            self.emit(idx, role, {})
        elif role == "add_root":
            self.add_node(L["node"])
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
        elif role == "goal_take":
            goal = is_goal(self.problem, L["node"].state)
            if goal:
                self.verdict = "goal"
            self.emit(idx, role, {"is_goal": goal})
            if goal:
                self.path, self.solution = self.chain(self._eid[id(L["node"])])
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
            self.child = (L["child"].state, self._eid[id(L["node"])], self.ckey, L["child"].path_cost, None)
            self.emit(idx, role, {"describe": describe_action(L["action"])})
        elif role == "child_prio":
            self.child = self.child[:4] + (L["child"].priority,)
            self.emit(idx, role, {})
        elif role == "find_old":
            existing = L["existing"]
            self.scan_match = self.match = None if existing is None else self._eid[id(existing)]
            self.gate[1] = existing is not None
            self.emit(idx, role, {"old_prio": None if existing is None else existing.priority})
        elif role == "check_old":
            existing = L["existing"]
            in_explored = L["child"].state in L["explored"]
            self.gate[0] = in_explored
            if in_explored:
                self.verdict = "dup"
            elif existing is None:
                self.verdict = "ok"
            self.emit(idx, role, {"in_explored": in_explored,
                                  "old_prio": None if existing is None else existing.priority})
        elif role == "has_old":
            existing = L["existing"]
            if existing is None:
                self.verdict = "dup"
            self.emit(idx, role, {"old_prio": None if existing is None else existing.priority})
        elif role == "better_prio":
            existing = L["existing"]
            better = L["child"].priority < existing.priority
            self.verdict = "replace" if better else "dup"
            self.emit(idx, role, {"old_prio": existing.priority})
        elif role == "replace":
            self._sync_frontier(L)
            self.emit(idx, role, {"old_prio": L["existing"].priority})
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


def quick_ids(problem, cap=ALGO_INFO["ids"]["limit"], max_depth=ALGO_INFO["ids"]["max_depth"]):
    made = 0

    def counting_result(state, action):
        nonlocal made
        made += 1
        if made >= cap:
            raise _TooBig
        return problem.result(state, action)

    counted = Problem(problem.initial_state, problem.goal_condition, problem.actions, counting_result,
                      problem.step_cost, problem.heuristic)
    try:
        r = IDS(counted)
    except _TooBig:
        return None
    if not isinstance(r, list) or len(r) - 1 > max_depth:
        return None
    return len(r) - 1, made + 1


def quick_best(problem, fn, cap=600):
    opened = 0

    def counting_actions(state):
        nonlocal opened
        opened += 1
        if opened > cap:
            raise _TooBig
        return problem.actions(state)

    counted = Problem(problem.initial_state, problem.goal_condition, counting_actions, problem.result,
                      problem.step_cost, problem.heuristic)
    try:
        path = fn(counted)
    except _TooBig:
        return None
    return None if path is None else (len(path) - 1, opened)


def feasible(algo, problem):
    info = ALGO_INFO[algo]
    if info["kind"] == "ids":
        return quick_ids(problem)
    return quick_best(problem, info["fn"], info["limit"])


def random_initial(algo, current_goal=None, tries=150):
    for _ in range(tries):
        init, goal = random_start(current_goal, algo)
        st = feasible(algo, make_problem(init, goal))
        if st is not None and st[0] >= 1 and (algo != "ids" or st[1] <= ALGO_INFO["ids"]["limit"] // 2):
            return init, goal
    _, init, goal = PRESETS[algo][0]
    return init, goal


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
    def __init__(self, states, actions, step, max_speed, hold):
        self.states = states
        self.actions = actions
        self.step = step
        self.max_speed = max_speed
        self.hold = hold
        self.t = 0.0
        self.k = 0
        self.finished = False

    @property
    def n(self):
        return len(self.states) - 1

    @property
    def state(self):
        return self.states[self.k]

    @property
    def action(self):
        return self.actions[self.k - 1] if self.k >= 1 else None

    def advance(self, dt, speed):
        self.t += dt * min(self.max_speed, max(1.0, speed))
        self.k = min(self.n, int(self.t / self.step))
        if self.k >= self.n and self.t > self.n * self.step + self.hold:
            self.finished = True


class Check:
    def __init__(self, ok, level, msg):
        self.ok, self.level, self.msg = ok, level, msg


class SearchSession:
    UNSOLVABLE_MSG = "Bài này không có lời giải."
    REPLAY_STEP = 0.8
    REPLAY_MAX_SPEED = 8.0
    REPLAY_HOLD = 1.6

    def __init__(self):
        self.preset = -1
        self.notice = None
        self.player = None
        self.replay = None
        self.select(DEFAULT_ALGO)
        self.load_preset(0)

    def select(self, algo):
        self.algo = algo
        self.info = ALGO_INFO[algo]
        self.code = CODE[algo]
        self.node_line = NODE_LINE[algo]
        self.presets = PRESETS[algo]

    @property
    def ids(self):
        return self.info["kind"] == "ids"

    def set_algo(self, algo):
        if algo == self.algo:
            return False
        keep = self.preset
        self.select(algo)
        if keep >= 0:
            self.load_preset(min(keep, len(self.presets) - 1))
        elif feasible(algo, make_problem(self.init, self.goal)) is not None:
            self.load(self.init, self.goal)
        else:
            self.notice = f"Bài đang dùng quá lớn để {self.info['name']} trình chiếu: chuyển sang bài mẫu đầu tiên."
            self.load_preset(0)
        return True

    def next_algo(self):
        return ALGO_ORDER[(ALGO_ORDER.index(self.algo) + 1) % len(ALGO_ORDER)]

    def load(self, init, goal):
        speed_i = self.player.speed_i if self.player else 2
        self.problem = make_problem(init, goal)
        self.init, self.goal = self.problem.initial_state, self.problem.goal_condition
        self.rec = IDSRecorder(self.problem) if self.ids else BestFirstRecorder(self.problem, self.info)
        self.player = Player(self.rec.events, self.node_line)
        self.player.speed_i = speed_i
        self.replay = None

    def load_preset(self, i):
        _, init, goal = self.presets[i]
        self.preset = i
        self.load(init, goal)

    def load_random(self):
        init, goal = random_initial(self.algo, self.goal)
        self.preset = -1
        self.load(init, goal)

    def load_custom(self, init, goal):
        self.preset = -1
        self.load(init, goal)

    @property
    def ev(self):
        return self.player.current

    def node_status(self, eid):
        ev = self.ev
        if ev["path"] and eid in ev["path"]:
            return "path"
        if eid == ev["node_eid"]:
            return "current"
        if self.ids:
            if eid in ev["stack"]:
                return "stack"
            nd = self.rec.nodes[eid]
            if nd["ret_at"] is not None and nd["ret_at"] <= self.player.i:
                return "limit" if nd["ret"] == "limit" else "done"
            return "other"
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
        if not isinstance(self.rec.result, list):
            self.notice = f"Chưa có lời giải để chạy: {self.info['name']} không tìm thấy lời giải."
            return
        self.player.playing = False
        self.player.seek(self.player.last)
        states = [self.rec.nodes[e]["state"] for e in self.rec.path]
        self.replay = SolutionReplay(states, self.rec.solution, self.REPLAY_STEP, self.REPLAY_MAX_SPEED, self.REPLAY_HOLD)

    def stop_replay(self):
        self.replay = None

    def check(self, init, goal):
        if not solvable(init, goal):
            return Check(False, "error", self.UNSOLVABLE_MSG)
        info, name = self.info, self.info["name"]
        st = feasible(self.algo, make_problem(init, goal))
        if st is None:
            if self.ids:
                return Check(False, "warn", f"Lời giải quá sâu: IDS cần độ sâu lớn hơn {info['max_depth']} "
                                            f"hoặc phải sinh hơn {info['limit']} nút. Hãy đặt gần đích hơn.")
            return Check(False, "warn", f"Giải được nhưng quá lớn: {name} phải mở hơn {info['limit']} nút, "
                                        "khó theo dõi. Hãy đặt gần đích hơn.")
        if st[0] == 0:
            return Check(True, "ok", "Trạng thái đầu đã bằng đích: 0 bước.")
        if self.ids:
            return Check(True, "ok", f"IDS tìm được lời giải {st[0]} bước ở vòng depth = {st[0]}, "
                                     f"sinh {st[1]} nút (cộng mọi vòng).")
        return Check(True, "ok", f"{name} tìm được lời giải {st[0]} bước, mở {st[1]} nút.")


class VacuumSession(SearchSession):
    REPLAY_STEP = 1.2
    REPLAY_MAX_SPEED = 3.0
    REPLAY_HOLD = 1.4

    @property
    def rooms(self):
        return len(self.init) - 1


class VacuumEditor:
    def __init__(self, session):
        self.session = session
        self.n = session.rooms
        self.pos = room_index(session.init)
        self.dirt = [v == "D" for v in session.init[1:]]
        self.goal_pos = room_index(session.goal)
        self.check = None
        self.recheck()

    def change_rooms(self, delta):
        old = self.n
        n = max(MIN_ROOMS, min(MAX_ROOMS, old + delta))
        if n == old:
            return
        self.dirt = self.dirt[:n] + [True] * max(0, n - len(self.dirt))
        self.pos = min(self.pos, n - 1)
        self.goal_pos = min(self.goal_pos, n - 1) if self.goal_pos < old - 1 else n - 1
        self.n = n
        self.recheck()

    def set_start(self, i):
        self.pos = i
        self.recheck()

    def toggle_dirt(self, i):
        self.dirt[i] = not self.dirt[i]
        self.recheck()

    def set_goal(self, i):
        self.goal_pos = i
        self.recheck()

    def recheck(self):
        self.check = self.session.check(make_state(self.pos, self.dirt), make_goal(self.n, self.goal_pos))

    @property
    def ok(self):
        return self.check.ok

    def state_space_text(self):
        n = self.n
        return (f"Không gian trạng thái: {n} × 2^{n} = {n * 2 ** n} trạng thái. "
                f"Đích: robot ở phòng {letter(self.goal_pos)}, mọi phòng sạch (C).")

    def apply(self):
        if not self.ok:
            return None
        return make_state(self.pos, self.dirt), make_goal(self.n, self.goal_pos)


def print_state_vacuum(state):
    print("[" + ", ".join(state) + "]")
    print()


def in_ket_qua_ids(result, print_state):
    if result == "failure":
        print("Failure: không có lời giải")
        return
    for i in range(len(result)):
        print("Bước", i)
        print_state(result[i])
    print("Số bước:", len(result) - 1)


def in_ket_qua(path, print_state, move_cost):
    if path is None:
        print("Không tìm thấy lời giải")
        return
    total = 0
    for i in range(len(path)):
        if i > 0:
            total = total + move_cost(path[i - 1], path[i])
        print("Bước", i, "- chi phí g =", total)
        print_state(path[i])
    print("Số bước:", len(path) - 1)
    print("Tổng chi phí:", total)


def console_demo():
    problem = make_problem(INITIAL_STATE, GOAL_STATE)
    print("===== IDS =====")
    result = IDS(problem)
    in_ket_qua_ids(result, print_state_vacuum)
    print()
    print("===== Greedy Best-First Search =====")
    path = GREEDY_BEST_FIRST_SEARCH(problem)
    in_ket_qua(path, print_state_vacuum, move_cost_vacuum)
    print()
    print("===== A* Search =====")
    path = A_STAR_SEARCH(problem)
    in_ket_qua(path, print_state_vacuum, move_cost_vacuum)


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


VERDICT_COLOR = {None: CYAN, "goal": GOLD, "limit": RED, "call": CYAN, "cutoff": ORANGE, "failure": MUTED,
                 "found": GOLD, "ok": GREEN, "dup": RED, "queued": GREEN, "replace": GOLD}
VERDICT_TEXT = {"goal": "ĐÍCH!", "limit": "Hết giới hạn → cutoff", "call": "Gọi đệ quy xuống nút con",
                "cutoff": "Nhánh con: cutoff", "failure": "Nhánh con: failure", "found": "Có lời giải → trả lên",
                "ok": "Nút mới → xét tiếp", "dup": "Không thêm → BỎ", "queued": "Vào hàng đợi ưu tiên"}

NODE_STYLE = {"path": (GOLD, 3, 1.0), "current": (ORANGE, 3, 1.0), "stack": (BLUE, 2, 1.0), "limit": (RED, 2, 0.55),
              "done": (DIM_BORDER, 1, 0.55), "explored": (DIM_BORDER, 1, 0.55), "frontier": (BLUE, 2, 1.0),
              "other": (DIM_BORDER, 1, 1.0)}

VERDICT_ROOMY = dict(row_h=28, lamp_o=11, lamp_i=8, label_fs=13, tag_fs=15, label_x=46, tag_dx=18, bw=260, bh=34, bdy=62, banner_fs=17)
VERDICT_COMPACT = dict(row_h=22, lamp_o=9, lamp_i=6, label_fs=12, tag_fs=13, label_x=44, tag_dx=16, bw=240, bh=28, bdy=48, banner_fs=15)


class Layout:
    def __init__(self, **kw):
        self.q_x = 150
        self.preset_label = True
        self.__dict__.update(kw)


class Metrics:
    def __init__(self, cell, q, e):
        self.cell_w, self.cell_h, self.cell_gap, self.section_gap = cell
        self.q_w, self.q_h, self.q_pitch, self.q_max = q
        self.e_w, self.e_h, self.e_pitch, self.e_max = e


class SearchScreen:
    LAYOUT = None
    CAPTION = ""
    SUBTITLE = ""
    TABLE_TITLES = {}
    VERDICT_STYLE = VERDICT_ROOMY

    def build_metrics(self):
        raise NotImplementedError

    def draw_card(self, s, state, cx, cy, w, h, scale, alpha):
        raise NotImplementedError

    def anchors(self):
        raise NotImplementedError

    def draw_goal(self, s, x):
        raise NotImplementedError

    def draw_side(self, s, ev, p):
        raise NotImplementedError

    def draw_stage(self, s, ev, p):
        pass

    def update_stage(self, dt, ev):
        pass

    def on_loaded(self):
        pass

    def on_rescale(self):
        pass

    def open_editor(self):
        raise NotImplementedError

    def __init__(self, session):
        pygame.init()
        L = self.LAYOUT
        info = pygame.display.get_desktop_sizes()[0]
        sc = 0.82 * min((info[0] - 40) / L.W, (info[1] - 110) / L.H)
        self.win = pygame.display.set_mode((int(L.W * sc), int(L.H * sc)), pygame.RESIZABLE)
        pygame.display.set_caption(self.CAPTION)
        self.session = session
        set_accent(session.info["color"])
        self.canvas = None
        self.fullscreen, self.win_size = False, self.win.get_size()
        self.clock = pygame.time.Clock()
        self.mouse = (0, 0)
        self.toast = ("", 0.0)
        self.dialog = None
        self.cap_text, self.cap_age = "", 0.0
        self.bar_y = L.code.y + 36.0
        self.lh, self.code_size, self.code_lines = L.line_h, L.code_size, []
        self.speed_x = 0
        self.buttons = self.build_buttons()
        self.apply_scale()
        self.reload_view()
        self.show_notice()

    @property
    def ids(self):
        return self.session.ids

    @property
    def prio(self):
        return self.session.info.get("prio")

    def tab_rects(self):
        return [(key, pygame.Rect(500 + i * 90, 16, 86, 52)) for i, key in enumerate(ALGO_ORDER)]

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
        w_edit, w_rand, w_replay = L.tools
        buttons.append(Button((bx, y, w_edit, 40), "Tự đặt", "edit"))
        buttons.append(Button((bx + w_edit + 8, y, w_rand, 40), "Ngẫu nhiên", "rand"))
        replay = Button((bx + w_edit + w_rand + 16, y, w_replay, 40), "Chạy lời giải", "replay")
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
        self.on_rescale()

    def reload_view(self):
        self.M = self.build_metrics()
        self.anim_tab, self.anim_q, self.anim_e = {}, {}, {}
        self.scroll = 0.0
        self.lamps = [[70, 80, 100], [70, 80, 100]]
        self.banner_key, self.banner_age = None, 1.0
        self.layout_key = None
        self.on_loaded()

    @property
    def ev(self):
        return self.session.ev

    def switch_algo(self, algo):
        ss = self.session
        ss.stop_replay()
        if not ss.set_algo(algo):
            return
        set_accent(ss.info["color"])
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
            self.switch_algo(key[5:])
        elif key == "next_algo":
            self.switch_algo(ss.next_algo())
        elif key.startswith("p") and key[1:].isdigit():
            if int(key[1:]) < len(ss.presets):
                ss.load_preset(int(key[1:]))
                self.reload_view()
        elif key == "rand":
            ss.load_random()
            self.reload_view()
        elif key == "edit":
            ss.stop_replay()
            player.playing = False
            self.open_editor()
        elif key == "replay":
            ss.toggle_replay()
        self.show_notice()

    def apply_custom(self, init, goal):
        self.session.load_custom(init, goal)
        self.reload_view()
        self.show_notice()

    def show_notice(self):
        notice = self.session.pop_notice()
        if notice:
            self.toast = (notice, 3.5)

    def update(self, dt):
        ss, L = self.session, self.LAYOUT
        self.toast = (self.toast[0], max(0.0, self.toast[1] - dt))
        ss.update(dt)
        ev = ss.ev
        self.update_stage(dt, ev)
        gate_on = ss.info["gate_on"]
        for k in range(2):
            g = ev["gate"][k]
            tgt = LAMP_OFF if g is None else (gate_on[k] if g else GREEN)
            self.lamps[k] = [sm(self.lamps[k][j], tgt[j], 12, dt) for j in range(3)]
        key = (ev["verdict"], ev["child"][2] if ev["child"] else None, len(ev.get("stack", ())))
        if key != self.banner_key:
            self.banner_key, self.banner_age = key, 0.0
        self.banner_age += dt
        if ev["cap"] != self.cap_text:
            self.cap_text, self.cap_age = ev["cap"], 0.0
        self.cap_age += dt
        self.bar_y = sm(self.bar_y, L.code.y + 36 + ev["line"] * self.lh, 30, dt)
        self.update_table(dt, ev)
        if self.ids:
            self.update_stack(dt, ev)
            self.update_cutoffs(dt, ev)
        else:
            self.update_queue(dt, ev)
            self.update_explored(dt, ev)

    def table_layout(self, tn, it):
        M, nodes = self.M, self.session.rec.nodes
        cols = max(1, int((self.LAYOUT.tab.w - 28 + M.cell_gap) // (M.cell_w + M.cell_gap)))
        by_depth = {}
        for eid in range(tn):
            if it is None or nodes[eid]["it"] == it:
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
        tn, it = ev["tn"], ev.get("it")
        if (tn, it) != self.layout_key:
            self.tpos, self.theads, self.ttotal = self.table_layout(tn, it)
            self.layout_key = (tn, it)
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
                a = self.anim_tab[eid] = [cb[0] - tab.x - M.cell_w / 2, cb[1] - tab.y - 36 + self.scroll - M.cell_h / 2, 0.35, 0.0]
            a[0], a[1] = sm(a[0], x, 7, dt), sm(a[1], y, 7, dt)
            a[2], a[3] = sm(a[2], 1.0, 7, dt), sm(a[3], 1.0, 9, dt)

    def update_stack(self, dt, ev):
        L, M = self.LAYOUT, self.M
        st, cb = ev["stack"], self.anchors()["child"]
        start = max(0, len(st) - M.q_max)
        for eid in list(self.anim_q):
            if eid >= ev["tn"]:
                del self.anim_q[eid]
        for i, eid in enumerate(st):
            a = self.anim_q.get(eid)
            if a is None:
                a = self.anim_q[eid] = [cb[0], cb[1], 0.4, 0.0, False]
            a[4] = False
            idx = i - start
            a[0] = sm(a[0], L.q_x + idx * M.q_pitch + M.q_w / 2, 8, dt)
            a[1] = sm(a[1], L.q_y + 60, 8, dt)
            a[2] = sm(a[2], 1.0, 8, dt)
            a[3] = sm(a[3], 1.0 if idx >= 0 else 0.0, 8, dt)
        gone = []
        for eid, a in self.anim_q.items():
            if eid not in st:
                a[4] = True
                a[1] = sm(a[1], L.q_y + 20, 7, dt)
                a[2], a[3] = sm(a[2], 0.7, 7, dt), sm(a[3], 0.0, 9, dt)
                if a[3] < 0.03:
                    gone.append(eid)
        for eid in gone:
            del self.anim_q[eid]

    def round_cutoffs(self, ev):
        nodes = self.session.rec.nodes
        return [e for e in self.session.rec.cutoffs[:ev["nc"]] if nodes[e]["it"] == ev["it"]]

    def update_cutoffs(self, dt, ev):
        L, M = self.LAYOUT, self.M
        cut, nb = self.round_cutoffs(ev), self.anchors()["node"]
        start = max(0, len(cut) - M.e_max)
        keep = set(cut)
        for eid in list(self.anim_e):
            if eid not in keep:
                del self.anim_e[eid]
        for i, eid in enumerate(cut):
            a = self.anim_e.get(eid)
            if a is None:
                a = self.anim_e[eid] = [nb[0], nb[1], 0.5, 0.0]
            idx = i - start
            a[0] = sm(a[0], L.q_x + idx * M.e_pitch + M.e_pitch / 2, 8, dt)
            a[1] = sm(a[1], L.e_y + 36, 8, dt)
            a[2] = sm(a[2], 1.0, 8, dt)
            a[3] = sm(a[3], 1.0 if idx >= 0 else 0.0, 8, dt)

    def update_queue(self, dt, ev):
        L, M = self.LAYOUT, self.M
        fr, anc = ev["frontier"], self.anchors()
        cb, nb = anc["child"], anc["node"]
        for eid in list(self.anim_q):
            if eid >= ev["tn"]:
                del self.anim_q[eid]
        for i, eid in enumerate(fr):
            a = self.anim_q.get(eid)
            if a is None:
                a = self.anim_q[eid] = [cb[0], cb[1], 0.4, 0.0, False]
            a[4] = False
            a[0] = sm(a[0], L.q_x + i * M.q_pitch + M.q_w / 2, 8, dt)
            a[1] = sm(a[1], L.q_y + 60, 8, dt)
            a[2] = sm(a[2], 1.0, 8, dt)
            a[3] = sm(a[3], 1.0 if i < M.q_max else 0.0, 8, dt)
        gone = []
        for eid, a in self.anim_q.items():
            if eid not in fr:
                a[4] = True
                a[0], a[1] = sm(a[0], nb[0], 7, dt), sm(a[1], nb[1], 7, dt)
                a[2], a[3] = sm(a[2], 0.7, 7, dt), sm(a[3], 0.0, 9, dt)
                if a[3] < 0.03:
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
                a = self.anim_e[eid] = [nb[0], nb[1], 0.5, 0.0]
            idx = i - start
            a[0] = sm(a[0], L.q_x + idx * M.e_pitch + M.e_pitch / 2, 8, dt)
            a[1] = sm(a[1], L.e_y + 36, 8, dt)
            a[2] = sm(a[2], 1.0, 8, dt)
            a[3] = sm(a[3], 1.0 if idx >= 0 else 0.0, 8, dt)

    def draw(self):
        s, L = self.canvas, self.LAYOUT
        s.fill(BG)
        ss = self.session
        ev, p = ss.ev, ss.player.progress
        self.draw_header(s, ev)
        self.draw_stage(s, ev, p)
        self.draw_side(s, ev, p)
        self.draw_code(s, ev)
        self.draw_table(s, ev, p)
        if self.ids:
            self.draw_stack(s, ev, p)
            self.draw_cutoffs(s, ev)
        else:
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
        if self.dialog:
            self.dialog.draw(s, self.mouse)

    def badge(self, s, r, value, warn=False):
        if value is None:
            return
        f = font("segoeui", 11, True)
        w = max(17, tw(f, str(value)) + 9)
        box = pygame.Rect(round(r.right - w + 5), round(r.y - 7), round(w), 15)
        G.rect(s, RED if warn else ACCENT, box, border_radius=7)
        text(s, str(value), f, (16, 14, 30), box.center, "center")

    def node_badge(self, s, r, eid):
        nd = self.session.rec.nodes[eid]
        if self.ids:
            self.badge(s, r, nd["limit"], nd["limit"] == 0)
        else:
            self.badge(s, r, nd["prio"])

    def prio_text(self, g, p):
        if p is None:
            return f"g = {g}"
        if self.prio == "f":
            return f"f = {g} + {p - g} = {p}"
        return f"h = {p}"

    def node_label(self, ev):
        if self.ids:
            return f"limit = {ev['limit']}"
        return self.prio_text(ev["node_cost"], ev["node_prio"])

    def child_label(self, ev):
        ch = ev["child"]
        if not ch:
            return None
        if self.ids:
            return f"limit = {ch[3]}"
        return self.prio_text(ch[3], ch[4])

    def child_rejected(self, ev):
        if not ev["child"]:
            return False
        if self.ids:
            return ev["verdict"] in ("cutoff", "failure")
        return ev["verdict"] == "dup"

    def draw_header(self, s, ev):
        L, ss = self.LAYOUT, self.session
        info = ss.info
        text(s, info["full"], font("segoeui", 28, True), ACCENT, (16, 10))
        text(s, self.SUBTITLE, font("segoeui", 15), MUTED, (18, 50))
        if self.ids:
            chips = [("Vòng depth", ev["it"], ACCENT), ("Đã thăm", ev["nv"], ORANGE), ("Cutoff", ev["ncr"], RED),
                     ("Nút sinh ra", ev["tn"], CYAN)]
        else:
            prio = "–" if ev["node_prio"] is None else ev["node_prio"]
            chips = [("Đã mở", len(ev["explored"]), ORANGE), ("Frontier", len(ev["frontier"]), BLUE),
                     ("Nút sinh ra", ev["tn"], CYAN), ("f = g + h" if self.prio == "f" else "h", prio, GOLD)]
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
        cont = pygame.Rect(494, 10, 282, 64)
        G.rect(s, (16, 21, 34), cont, border_radius=18)
        G.rect(s, PANEL_L, cont, 1, border_radius=18)
        for key, r in self.tab_rects():
            inf = ALGO_INFO[key]
            col, on = inf["color"], key == ss.algo
            if on:
                G.rect(s, shade(col, 0.35), r.inflate(6, 6), border_radius=16)
                G.rect(s, col, r, border_radius=13)
            elif r.collidepoint(self.mouse):
                G.rect(s, (40, 50, 74), r, border_radius=13)
            ink = INK_ON_ACCENT if on else shade(col, 0.9)
            text(s, inf["name"], font("segoeui", 20, True), ink, (r.centerx, r.y + 18), "center")
            text(s, inf["l1"], font("segoeui", 11, on), INK_ON_ACCENT if on else MUTED, (r.centerx, r.y + 39), "center")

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
        panel(s, tab, self.TABLE_TITLES[ss.algo], GOLD)
        if self.ids:
            text(s, f"vòng depth = {ev['it']}", font("segoeui", 13, True), ACCENT, (tab.right - 16, tab.y + 12), "topright")
        view = pygame.Rect(tab.x + 6, tab.y + 36, tab.w - 12, tab.h - 44)
        clip = s.get_clip()
        setclip(s, view)
        oy = tab.y + 36 - self.scroll
        for d, y, n in self.theads:
            yy = oy + y
            if view.y - 30 < yy < view.bottom:
                text(s, f"Độ sâu {d}", font("segoeui", 14, True), GOLD, (tab.x + 18, yy + 2))
                text(s, f"{n} nút", font("segoeui", 13), MUTED, (tab.right - 22, yy + 3), "topright")
                G.line(s, PANEL_L, (tab.x + 14, yy + 21), (tab.right - 14, yy + 21))
        nodes = ss.rec.nodes
        pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 220)
        order = sorted(self.anim_tab, key=lambda e: (e == ev["node_eid"], e in ev["path"]))
        for eid in order:
            x, y, sc, al = self.anim_tab[eid]
            cx, cy = tab.x + x + M.cell_w / 2, oy + y + M.cell_h / 2
            if cy < view.y - M.cell_h or cy > view.bottom + M.cell_h:
                continue
            status = ss.node_status(eid)
            col, bw, dim = NODE_STYLE[status]
            r = self.draw_card(s, nodes[eid]["state"], cx, cy, M.cell_w, M.cell_h, sc, al * (0.5 + 0.5 * dim))
            if status == "current":
                col = mix(ORANGE, (255, 240, 200), pulse * 0.6)
                G.rect(s, shade(ORANGE, 0.45), r.inflate(10, 10), 2, border_radius=10)
            if not self.ids and eid == ev["match"]:
                col = RED
            G.rect(s, col, r.inflate(2, 2), bw, border_radius=8)
            self.node_badge(s, r, eid)

        def center(e):
            return tab.x + self.anim_tab[e][0] + M.cell_w / 2, oy + self.anim_tab[e][1] + M.cell_h / 2

        if self.ids:
            pts = [center(e) for e in ev["stack"] if e in self.anim_tab]
            if len(pts) > 1:
                G.lines(s, shade(ORANGE, 0.7), False, pts, 2)
        else:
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

    def draw_stack(self, s, ev, p):
        L, M, ss = self.LAYOUT, self.M, self.session
        nodes = ss.rec.nodes
        rect = pygame.Rect(12, L.q_y, L.W - 24, 100)
        panel(s, rect)
        G.rect(s, shade(ACCENT, 0.6), rect, 2, border_radius=14)
        text(s, "CALL STACK", font("segoeui", 15, True), ACCENT, (26, L.q_y + 18))
        text(s, "lời gọi đệ quy", font("segoeui", 13), MUTED, (26, L.q_y + 40))
        text(s, f"{len(ev['stack'])} lời gọi", font("segoeui", 13), MUTED, (26, L.q_y + 62))
        belt = pygame.Rect(L.q_x - 8, L.q_y + 28, M.q_max * M.q_pitch + 2, 64)
        G.rect(s, (14, 20, 34), belt, border_radius=10)
        text(s, "ĐÁY: nút gốc (DLS gọi)", font("segoeui", 12, True), GREEN, (belt.x + 4, L.q_y + 8), "topleft")
        text(s, "mỗi lời gọi xuống sâu một bậc, limit giảm 1", font("segoeui", 12), MUTED,
             (belt.right - 4, L.q_y + 8), "topright")
        clip = s.get_clip()
        setclip(s, belt.inflate(-4, 8))
        top = ev["stack"][-1] if ev["stack"] else None
        for eid, (x, y, sc, al, leaving) in sorted(self.anim_q.items(), key=lambda t: t[1][4]):
            r = self.draw_card(s, nodes[eid]["state"], x, y, M.q_w, M.q_h, sc, al)
            if not leaving:
                G.rect(s, ORANGE if eid == top else BLUE, r.inflate(2, 2), 3 if eid == top else 2, border_radius=8)
                self.node_badge(s, r, eid)
        s.set_clip(clip)
        if top is not None and top in self.anim_q:
            x = self.anim_q[top][0]
            G.polygon(s, ORANGE, [(x - 7, L.q_y + 22), (x + 7, L.q_y + 22), (x, L.q_y + 30)])
        extra = len(ev["stack"]) - M.q_max
        if extra > 0:
            text(s, f"+{extra}", font("segoeui", 15, True), MUTED, (belt.right + 4, L.q_y + 48))
        box = pygame.Rect(belt.right + 30, L.q_y + 10, rect.right - belt.right - 44, 80)
        G.rect(s, (14, 20, 34), box, border_radius=10)
        G.rect(s, shade(ACCENT, 0.5), box, 1, border_radius=10)
        text(s, "VÒNG LẶP IDS", font("segoeui", 12, True), ACCENT, (box.x + 12, box.y + 7))
        text(s, f"tối đa {ss.info['max_depth']}", font("segoeui", 11), MUTED, (box.right - 10, box.y + 8), "topright")
        text(s, f"depth = {ev['it']}", font("segoeui", 22, True), TEXT, (box.x + 12, box.y + 26))
        res = ev["ids_result"]
        if res is None:
            line, col = "lần lượt depth = 0, 1, 2, …", MUTED
        elif isinstance(res, list):
            line, col = f"result = lời giải {len(res) - 1} bước", GOLD
        else:
            line, col = f'result = "{res}"', ORANGE if res == "cutoff" else MUTED
        text(s, line, font("segoeui", 12, True), col, (box.x + 12, box.y + 58))

    def draw_cutoffs(self, s, ev):
        L, M, nodes = self.LAYOUT, self.M, self.session.rec.nodes
        rect = pygame.Rect(12, L.e_y, L.W - 24, 72)
        panel(s, rect)
        text(s, "CUTOFF", font("segoeui", 15, True), RED, (26, L.e_y + 10))
        text(s, "cắt ở vòng này", font("segoeui", 13), MUTED, (26, L.e_y + 31))
        text(s, f"{ev['ncr']} nút", font("segoeui", 13), MUTED, (26, L.e_y + 49))
        clip = s.get_clip()
        setclip(s, pygame.Rect(L.q_x - 8, L.e_y + 4, L.W - L.q_x - 12, 64))
        if not self.anim_e:
            text(s, "chưa có nút nào bị cắt ở vòng này", font("segoeui", 13), MUTED, (L.q_x, L.e_y + 36), "midleft")
        for eid, (x, y, sc, al) in self.anim_e.items():
            r = self.draw_card(s, nodes[eid]["state"], x, y, M.e_w, M.e_h, sc, al * 0.9)
            G.rect(s, shade(RED, 0.7), r, 1, border_radius=6)
        s.set_clip(clip)

    def draw_queue(self, s, ev, p):
        L, M, nodes = self.LAYOUT, self.M, self.session.rec.nodes
        k = self.prio
        rect = pygame.Rect(12, L.q_y, L.W - 24, 100)
        panel(s, rect)
        G.rect(s, shade(ACCENT, 0.6), rect, 2, border_radius=14)
        text(s, "FRONTIER", font("segoeui", 15, True), ACCENT, (26, L.q_y + 18))
        text(s, f"ưu tiên theo {k}", font("segoeui", 13), MUTED, (26, L.q_y + 40))
        text(s, f"{len(ev['frontier'])} nút", font("segoeui", 13), MUTED, (26, L.q_y + 62))
        belt = pygame.Rect(L.q_x - 8, L.q_y + 28, M.q_max * M.q_pitch + 2, 64)
        G.rect(s, (14, 20, 34), belt, border_radius=10)
        off = (pygame.time.get_ticks() / 60) % 16 if self.session.player.playing else 0
        for x in range(int(belt.x + 8 - off), belt.right - 8, 16):
            if x > belt.x + 4:
                G.line(s, (26, 34, 54), (x, belt.bottom - 5), (x + 8, belt.bottom - 5), 2)
        text(s, f"ĐẦU: {k} nhỏ nhất  (pop)", font("segoeui", 12, True), GREEN, (belt.x + 4, L.q_y + 8), "topleft")
        text(s, f"{k} lớn nhất  (push chèn theo {k})", font("segoeui", 12, True), ORANGE, (belt.right - 4, L.q_y + 8), "topright")
        clip = s.get_clip()
        setclip(s, belt.inflate(-4, 8))
        for eid, (x, y, sc, al, leaving) in sorted(self.anim_q.items(), key=lambda t: t[1][4]):
            r = self.draw_card(s, nodes[eid]["state"], x, y, M.q_w, M.q_h, sc, al)
            if not leaving:
                G.rect(s, RED if eid == ev["match"] else BLUE, r.inflate(2, 2), 3 if eid == ev["match"] else 2, border_radius=8)
                self.node_badge(s, r, eid)
        if ev["kind"] == "scan" and ev["frontier"]:
            fr = ev["frontier"]
            lim = fr.index(ev["scan_match"]) if ev["scan_match"] in fr else len(fr) - 1
            ci = min(lim, int(min(1.0, p * 1.15) * lim + 0.5)) if lim else 0
            if 0 <= ci < M.q_max:
                cx = L.q_x + ci * M.q_pitch + M.q_w / 2
                hit = ev["scan_match"] is not None and ci == lim and p > 0.6
                col = RED if hit else CYAN
                G.rect(s, col, (cx - M.q_w / 2 - 4, L.q_y + 28, M.q_w + 8, 64), 3, border_radius=10)
                G.polygon(s, col, [(cx - 7, L.q_y + 21), (cx + 7, L.q_y + 21), (cx, L.q_y + 30)])
        s.set_clip(clip)
        extra = len(ev["frontier"]) - M.q_max
        if extra > 0:
            text(s, f"+{extra}", font("segoeui", 15, True), MUTED, (belt.right + 4, L.q_y + 48))

    def draw_explored(self, s, ev):
        L, M, nodes = self.LAYOUT, self.M, self.session.rec.nodes
        rect = pygame.Rect(12, L.e_y, L.W - 24, 72)
        panel(s, rect)
        text(s, "EXPLORED", font("segoeui", 15, True), ORANGE, (26, L.e_y + 10))
        text(s, "đã mở", font("segoeui", 13), MUTED, (26, L.e_y + 31))
        text(s, f"{len(ev['explored'])} nút", font("segoeui", 13), MUTED, (26, L.e_y + 49))
        clip = s.get_clip()
        setclip(s, pygame.Rect(L.q_x - 8, L.e_y + 4, L.W - L.q_x - 12, 64))
        for eid, (x, y, sc, al) in self.anim_e.items():
            r = self.draw_card(s, nodes[eid]["state"], x, y, M.e_w, M.e_h, sc, al * 0.9)
            G.rect(s, DIM_BORDER, r, 1, border_radius=6)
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
                b.label = L.replay_stop if ss.replay else "Chạy lời giải"
            b.active = ((b.key == "play" and player.playing) or b.key == f"p{ss.preset}"
                        or (b.key == "replay" and ss.replay is not None))
            b.draw(s, self.mouse)
        text(s, f"x{player.speed:g}", font("segoeui", 17, True), ACCENT, (self.speed_x + 6, L.btn_y + 20), "midleft")
        if L.preset_label:
            first = next(b for b in self.buttons if b.key == "p0")
            text(s, "Bài mẫu:", font("segoeui", 14), MUTED, (first.rect.x - 8, L.btn_y + 20), "midright")

    def draw_verdict(self, s, area, y, ev, p):
        v, info = self.VERDICT_STYLE, self.session.info
        for k, label in enumerate(info["gates"]):
            yy = y + k * v["row_h"]
            col = tuple(int(c) for c in self.lamps[k])
            G.circle(s, shade(col, 0.4), (area.x + 26, yy + v["lamp_o"]), v["lamp_o"])
            G.circle(s, col, (area.x + 26, yy + v["lamp_o"]), v["lamp_i"])
            text(s, label, font("consolas", v["label_fs"]), TEXT, (area.x + v["label_x"], yy + 3))
            g = ev["gate"][k]
            text(s, "?" if g is None else (info["tags"][0] if g else info["tags"][1]), font("segoeui", v["tag_fs"], True),
                 col, (area.right - v["tag_dx"], yy + 1), "topright")
        vb = ev["verdict"]
        if vb:
            col = VERDICT_COLOR[vb]
            label = f"{self.prio} nhỏ hơn → thay nút cũ" if vb == "replace" else VERDICT_TEXT[vb]
            ease = 1 - (1 - min(1.0, self.banner_age / 0.3)) ** 3
            r = pygame.Rect(0, 0, int(v["bw"] * (0.6 + 0.4 * ease)), v["bh"])
            r.midtop = (area.centerx, y + v["bdy"])
            G.rect(s, shade(col, 0.28), r, border_radius=v["bh"] // 2)
            G.rect(s, col, r, 2, border_radius=v["bh"] // 2)
            text(s, label, font("segoeui", v["banner_fs"], True), col, r.center, "center", alpha=ease)

    def flash_duplicate(self, s, rect, p):
        flash = pygame.Surface((round(rect.w * SC), round(rect.h * SC)), pygame.SRCALPHA)
        flash.fill((255, 98, 112, int(70 * (0.5 + 0.5 * math.sin(p * 12)))))
        s.blit(flash, (round(rect.x * SC), round(rect.y * SC)))

    def to_canvas(self, pos):
        L = self.LAYOUT
        ww, wh = self.win.get_size()
        sc = min(ww / L.W, wh / L.H)
        ox, oy = (ww - L.W * sc) / 2, (wh - L.H * sc) / 2
        return ((pos[0] - ox) / sc, (pos[1] - oy) / sc)

    def handle_key(self, k):
        keys = {pygame.K_SPACE: "play", pygame.K_RIGHT: "next", pygame.K_LEFT: "back", pygame.K_n: "node", pygame.K_r: "reset",
                pygame.K_UP: "fast", pygame.K_DOWN: "slow", pygame.K_g: "rand", pygame.K_t: "edit", pygame.K_v: "replay",
                pygame.K_TAB: "next_algo", pygame.K_i: "algo:ids", pygame.K_e: "algo:greedy", pygame.K_a: "algo:astar"}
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
                if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE and not self.dialog):
                    pygame.quit()
                    return
                if self.dialog:
                    self.dialog.handle_event(e, self.to_canvas(e.pos) if hasattr(e, "pos") else None)
                    continue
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


ROOM_TYPES = ["living", "kitchen", "bedroom", "bath", "study", "hall"]
ROOM_NAMES = {"living": "Phòng khách", "kitchen": "Bếp", "bedroom": "Phòng ngủ", "bath": "Phòng tắm",
              "study": "Làm việc", "hall": "Hành lang", "storage": "Kho"}
SCENE = pygame.Rect(524, 92, 864, 340)


ISO = {"TW": 100.0, "TH": 50.0, "OX": 0.0, "OY": 0.0, "ZK": 1.0}


def P(r, c, z=0.0):
    return (ISO["OX"] + (c - r) * ISO["TW"] / 2, ISO["OY"] + (c + r) * ISO["TH"] / 2 - z * ISO["ZK"])


def poly(s, pts3, col, edge=None, w=1):
    pts = [P(*p) for p in pts3]
    G.polygon(s, col, pts)
    if edge:
        G.polygon(s, edge, pts, w)


def box(s, r0, c0, r1, c1, z0, z1, col, edge=True):
    ec = shade(col, 0.45) if edge else None
    poly(s, [(r1, c0, z0), (r1, c1, z0), (r1, c1, z1), (r1, c0, z1)], shade(col, 0.78), ec)
    poly(s, [(r0, c1, z0), (r1, c1, z0), (r1, c1, z1), (r0, c1, z1)], shade(col, 0.58), ec)
    poly(s, [(r0, c0, z1), (r0, c1, z1), (r1, c1, z1), (r1, c0, z1)], col, ec)


def flat(s, r0, c0, r1, c1, z, col, edge=None):
    poly(s, [(r0, c0, z), (r0, c1, z), (r1, c1, z), (r1, c0, z)], col, edge)


def cylinder(s, r, c, rad, z0, z1, col, n=28):
    bot = [P(r + rad * math.cos(2 * math.pi * k / n), c + rad * math.sin(2 * math.pi * k / n), z0) for k in range(n)]
    top = [P(r + rad * math.cos(2 * math.pi * k / n), c + rad * math.sin(2 * math.pi * k / n), z1) for k in range(n)]
    for i in range(n):
        j = (i + 1) % n
        a = 2 * math.pi * (i + 0.5) / n
        if math.cos(a) + math.sin(a) > -0.3:
            k = 0.55 + 0.45 * max(0.0, 0.6 * math.cos(a) - 0.4 * math.sin(a) + 0.4)
            G.polygon(s, shade(col, k), [bot[i], bot[j], top[j], top[i]])
    G.polygon(s, col, top)
    G.polygon(s, shade(col, 0.5), top, 1)


def draw_robot(s, rc, cc, th, spin, rad, led):
    zk = ISO["ZK"]
    h = 16
    ct, st = math.cos(th), math.sin(th)

    def loc(u, v, z=0.0):
        return P(rc + u * ct - v * st, cc + u * st + v * ct, z)

    n = 40
    sh = [P(rc + rad * 1.1 * math.cos(2 * math.pi * k / 32) + 0.05, cc + rad * 1.1 * math.sin(2 * math.pi * k / 32) + 0.05)
          for k in range(32)]
    alpha_poly(s, sh, (0, 0, 0, 80))
    bu, bv = rad * 0.62, rad * 0.58
    hx, hy = loc(bu, bv, 2)
    for k in range(3):
        a = math.radians(spin + k * 120)
        e = P(rc + bu * ct - bv * st + 0.2 * math.cos(a), cc + bu * st + bv * ct + 0.2 * math.sin(a), 2)
        G.line(s, (214, 214, 220), (hx, hy), e, 3 * zk + 1)
    cylinder(s, rc, cc, rad, 0, h, (40, 40, 46), n)
    ring = [P(rc + rad * math.cos(2 * math.pi * k / n), cc + rad * math.sin(2 * math.pi * k / n), h) for k in range(n)]
    G.polygon(s, (32, 32, 36), ring)
    G.polygon(s, (86, 86, 96), ring, 3 * zk + 1)
    inner = [P(rc + rad * 0.88 * math.cos(2 * math.pi * k / n), cc + rad * 0.88 * math.sin(2 * math.pi * k / n), h) for k in range(n)]
    G.polygon(s, (22, 22, 26), inner)
    gl = [P(rc + rad * 0.72 * math.cos(a), cc + rad * 0.72 * math.sin(a), h) for a in [3.3 + k * 0.05 for k in range(22)]]
    G.lines(s, (96, 96, 108), False, gl, 3 * zk + 1)
    for v in (-0.12, 0.12):
        x, y = loc(rad * 0.62, v * rad * 1.6, h)
        G.ellipse(s, (70, 70, 78), (x - 6 * zk, y - 3 * zk, 12 * zk, 7 * zk))
    tr = rad * 0.4
    for k in range(n):
        j = (k + 1) % n
        a = 2 * math.pi * (k + 0.5) / n
        if math.cos(a) + math.sin(a) > -0.3:
            b = [P(rc + tr * math.cos(2 * math.pi * q / n), cc + tr * math.sin(2 * math.pi * q / n), z)
                 for q, z in ((k, h), (j, h), (j, h + 10), (k, h + 10))]
            G.polygon(s, (14, 14, 18), b)
    topc = [P(rc + tr * math.cos(2 * math.pi * q / n), cc + tr * math.sin(2 * math.pi * q / n), h + 10) for q in range(n)]
    G.polygon(s, (36, 36, 42), topc)
    G.polygon(s, (92, 92, 102), topc, 2)
    z = rad * 0.13
    zp = [loc(-z, -z, h + 10), loc(-z, z, h + 10), loc(z, -z, h + 10), loc(z, z, h + 10)]
    G.lines(s, (176, 176, 184), False, zp, 2)
    if led:
        x, y = loc(rad * 0.3, 0, h + 10)
        G.circle(s, (90, 230, 150), (x, y), 4 * zk + 1)


class Scene:
    def __init__(self):
        self.cfg(2)

    def cfg(self, n):
        self.n = n
        self.rows = 1 if n <= 3 else 2
        self.cols = n if n <= 3 else (n + 1) // 2
        self.RS = 2.0
        tot = (self.rows + self.cols) * self.RS
        tw_ = max(44.0, min(150.0, 1100 / tot, (SCENE.h - 44) / (0.62 + tot / 4)))
        ISO["TW"], ISO["TH"], ISO["ZK"] = tw_, tw_ / 2, tw_ / 150
        self.wall_h = 100
        total_h = self.wall_h * ISO["ZK"] + tot * ISO["TH"] / 2 + 18
        cx = SCENE.x + 282
        ISO["OX"] = cx - (self.cols - self.rows) * self.RS * tw_ / 4
        ISO["OY"] = SCENE.y + 26 + (SCENE.h - 26 - total_h) / 2 + self.wall_h * ISO["ZK"] + 4
        self.objs = None
        self.bg = None

    def cell_of(self, i):
        if self.rows == 1:
            return (0, i)
        if i < self.cols:
            return (0, i)
        return (1, 2 * self.cols - 1 - i)

    def index_of(self, gr, gc):
        for i in range(self.n):
            if self.cell_of(i) == (gr, gc):
                return i
        return None

    def room_type(self, gr, gc):
        i = self.index_of(gr, gc)
        return "storage" if i is None else ROOM_TYPES[i % len(ROOM_TYPES)]

    def origin(self, gr, gc):
        return gr * self.RS, gc * self.RS

    def center(self, i):
        gr, gc = self.cell_of(i)
        return gr * self.RS + self.RS / 2, gc * self.RS + self.RS / 2

    def pos_at(self, f):
        f = max(0.0, min(self.n - 1.0, f))
        i = min(int(f), self.n - 2) if self.n > 1 else 0
        t = f - i
        a, b = self.center(i), self.center(min(i + 1, self.n - 1))
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t

    def floor(self, s, gr, gc, rnd):
        r0, c0 = self.origin(gr, gc)
        t = self.room_type(gr, gc)
        RS = self.RS
        pts = [(r0, c0, 0), (r0, c0 + RS, 0), (r0 + RS, c0 + RS, 0), (r0 + RS, c0, 0)]
        if t in ("living", "study", "hall"):
            base = {"living": (190, 140, 90), "study": (204, 164, 114), "hall": (150, 108, 72)}[t]
            poly(s, pts, base)
            dark = shade(base, 0.82)
            for k in range(1, 8):
                f = k / 4
                G.line(s, dark, P(r0 + f, c0), P(r0 + f, c0 + RS), 1)
                off = 0.5 + 0.7 * ((k + gr + gc) % 2)
                G.line(s, dark, P(r0 + f, c0 + off), P(r0 + f - 0.25, c0 + off), 1)
        elif t == "kitchen":
            for i in range(4):
                for j in range(4):
                    col = (236, 230, 218) if (i + j) % 2 == 0 else (186, 186, 182)
                    poly(s, [(r0 + i / 2, c0 + j / 2, 0), (r0 + i / 2, c0 + j / 2 + .5, 0),
                             (r0 + i / 2 + .5, c0 + j / 2 + .5, 0), (r0 + i / 2 + .5, c0 + j / 2, 0)], col)
        elif t == "bedroom":
            poly(s, pts, (152, 174, 198))
            for _ in range(60):
                G.circle(s, rnd.choice([(138, 160, 186), (166, 186, 208)]), P(r0 + rnd.random() * RS, c0 + rnd.random() * RS), 2)
        elif t == "bath":
            poly(s, pts, (158, 212, 222))
            for k in range(1, 6):
                G.line(s, (112, 170, 184), P(r0 + k / 3, c0), P(r0 + k / 3, c0 + RS), 1)
                G.line(s, (112, 170, 184), P(r0, c0 + k / 3), P(r0 + RS, c0 + k / 3), 1)
        else:
            poly(s, pts, (150, 150, 152))
            for k in range(1, 4):
                G.line(s, (126, 126, 130), P(r0 + k / 2, c0), P(r0 + k / 2, c0 + RS), 1)
        G.polygon(s, (0, 0, 0), [P(*p) for p in pts], 1)

    def build_bg(self, canvas):
        rnd = random.Random(5)
        s = canvas
        s.fill(BG)
        G.rect(s, PANEL, SCENE, border_radius=14)
        clip = s.get_clip()
        setclip(s, SCENE)
        G.rect(s, (68, 128, 62), SCENE)
        for x in range(SCENE.x, SCENE.right, 56):
            if ((x - SCENE.x) // 56) % 2 == 0:
                G.rect(s, (74, 138, 66), (x, SCENE.y, 56, SCENE.h))
        for _ in range(900):
            x, y = rnd.uniform(SCENE.x, SCENE.right), rnd.uniform(SCENE.y, SCENE.bottom)
            g = rnd.choice([(52, 104, 50), (88, 156, 76), (60, 118, 56)])
            G.line(s, g, (x, y), (x + rnd.randint(-2, 2), y - rnd.randint(3, 7)), 1)
        R, C, RS = self.rows, self.cols, self.RS
        ground = [P(-0.6, -0.6), P(-0.6, C * RS + 0.6), P(R * RS + 0.6, C * RS + 0.6), P(R * RS + 0.6, -0.6)]
        G.polygon(s, (126, 100, 70), ground)
        G.polygon(s, (92, 70, 48), ground, 2)
        SL = 14
        poly(s, [(R * RS, 0, 0), (R * RS, C * RS, 0), (R * RS, C * RS, -SL), (R * RS, 0, -SL)], (176, 170, 158), (90, 84, 74))
        poly(s, [(0, C * RS, 0), (R * RS, C * RS, 0), (R * RS, C * RS, -SL), (0, C * RS, -SL)], (136, 130, 120), (90, 84, 74))
        for gr in range(R):
            for gc in range(C):
                self.floor(s, gr, gc, rnd)
        for tx, ty, sc in [(SCENE.x + 44, SCENE.y + 215, 0.8), (SCENE.x + 540, SCENE.y + 250, 0.7), (SCENE.x + 70, SCENE.y + 120, 0.6)]:
            G.ellipse(s, (30, 80, 30), (tx - 24 * sc, ty - 6 * sc, 48 * sc, 14 * sc))
            G.rect(s, (96, 66, 42), (tx - 5 * sc, ty - 44 * sc, 10 * sc, 48 * sc))
            for dx, dy, rad in [(0, -80, 28), (-18, -62, 22), (18, -62, 22), (0, -58, 24), (-9, -92, 18)]:
                G.circle(s, rnd.choice([(40, 108, 52), (48, 120, 58)]), (tx + dx * sc, ty + dy * sc), rad * sc)
        s.set_clip(clip)
        self.bg = s

    def build_objs(self):
        zk = ISO["ZK"]
        objs = []
        R, C, RS = self.rows, self.cols, self.RS
        wall_c = (238, 230, 214)
        wh = self.wall_h

        def back(s):
            box(s, -0.14, -0.14, R * RS, 0, 0, wh, wall_c)
            box(s, -0.14, -0.14, 0, C * RS, 0, wh, wall_c)
            for gc in range(C):
                a, b = gc * RS + 0.5, gc * RS + RS - 0.5
                poly(s, [(0, a, 44), (0, b, 44), (0, b, 84), (0, a, 84)], (170, 215, 240), (255, 255, 255), 2)
            for gr in range(R):
                a, b = gr * RS + 0.5, gr * RS + RS - 0.5
                poly(s, [(a, 0, 44), (b, 0, 44), (b, 0, 84), (a, 0, 84)], (170, 215, 240), (255, 255, 255), 2)
        objs.append((-9, back))

        T, door = 0.04, 0.9
        g = (RS - door) / 2
        ph = 52
        for gr in range(R):
            for gc in range(C):
                a = self.index_of(gr, gc)
                if gc + 1 < C:
                    b = self.index_of(gr, gc + 1)
                    has = a is not None and b is not None and abs(a - b) == 1
                    r0, c0 = self.origin(gr, gc)
                    x = c0 + RS
                    segs = [(r0, r0 + g), (r0 + RS - g, r0 + RS)] if has else [(r0, r0 + RS)]
                    for u, v in segs:
                        objs.append(((u + v) / 2 + x, lambda s, u=u, v=v, x=x: box(s, u, x - T, v, x + T, 0, ph, wall_c)))
                if gr + 1 < R:
                    b = self.index_of(gr + 1, gc)
                    has = a is not None and b is not None and abs(a - b) == 1
                    r0, c0 = self.origin(gr, gc)
                    y = r0 + RS
                    segs = [(c0, c0 + g), (c0 + RS - g, c0 + RS)] if has else [(c0, c0 + RS)]
                    for u, v in segs:
                        objs.append(((u + v) / 2 + y, lambda s, u=u, v=v, y=y: box(s, y - T, u, y + T, v, 0, ph, wall_c)))

        for gr in range(R):
            for gc in range(C):
                t = self.room_type(gr, gc)
                r0, c0 = self.origin(gr, gc)

                def sr(u0, u1, gr=gr, r0=r0):
                    if gr == 0:
                        return r0 + 0.05 + u0, r0 + 0.05 + u1
                    return r0 + RS - 0.05 - u1, r0 + RS - 0.05 - u0

                def dep(u0, u1, v0, v1, sr=sr, c0=c0):
                    ra, rb = sr(u0, u1)
                    return (ra + rb) / 2 + c0 + (v0 + v1) / 2

                if t == "living":
                    def f(s, r0=r0, c0=c0, sr=sr):
                        flat(s, r0 + 0.7, c0 + 0.5, r0 + 1.3, c0 + 1.5, 0.5, (160, 62, 62), (240, 214, 170))
                        ra, rb = sr(0, 0.18)
                        box(s, ra, c0 + 0.2, rb, c0 + 1.5, 0, 44, (138, 78, 62))
                        ra, rb = sr(0.18, 0.46)
                        box(s, ra, c0 + 0.2, rb, c0 + 1.5, 0, 24, (150, 88, 70))
                    objs.append((dep(0, 0.46, 0.2, 1.5), f))
                elif t == "kitchen":
                    def f(s, r0=r0, c0=c0, sr=sr):
                        ra, rb = sr(0, 0.38)
                        box(s, ra, c0 + 0.15, rb, c0 + 1.85, 0, 36, (196, 196, 202))
                        ra2, rb2 = sr(0.06, 0.32)
                        flat(s, ra2, c0 + 0.25, rb2, c0 + 0.8, 36, (140, 170, 190), (96, 120, 136))
                        for u, v in [(0.1, 1.2), (0.1, 1.5), (0.26, 1.2), (0.26, 1.5)]:
                            rr = sr(u, u)[0]
                            x, y = P(rr, c0 + v, 36)
                            G.ellipse(s, (40, 40, 44), (x - 8 * zk - 1, y - 4 * zk - 1, 16 * zk + 2, 8 * zk + 2))
                    objs.append((dep(0, 0.38, 0.15, 1.85), f))
                elif t == "bedroom":
                    def f(s, r0=r0, c0=c0, sr=sr):
                        ra, rb = sr(0, 0.5)
                        box(s, ra, c0 + 0.15, rb, c0 + 1.55, 0, 14, (150, 110, 80))
                        ra, rb = sr(0.03, 0.47)
                        box(s, ra, c0 + 0.19, rb, c0 + 1.51, 14, 26, (238, 238, 244))
                        box(s, ra, c0 + 0.23, rb, c0 + 0.5, 26, 33, (252, 252, 254))
                        flat(s, ra, c0 + 0.7, rb, c0 + 1.5, 26.5, (84, 118, 170), (58, 86, 130))
                    objs.append((dep(0, 0.5, 0.15, 1.55), f))
                elif t == "bath":
                    def f(s, r0=r0, c0=c0, sr=sr):
                        ra, rb = sr(0, 0.46)
                        box(s, ra, c0 + 0.15, rb, c0 + 1.45, 0, 24, (248, 248, 250))
                        ra2, rb2 = sr(0.07, 0.39)
                        flat(s, ra2, c0 + 0.25, rb2, c0 + 1.35, 24, (120, 190, 226), (170, 176, 184))
                        ra, rb = sr(0, 0.3)
                        box(s, ra, c0 + 1.55, rb, c0 + 1.85, 0, 30, (246, 246, 248))
                    objs.append((dep(0, 0.46, 0.15, 1.85), f))
                elif t == "study":
                    def f(s, r0=r0, c0=c0, sr=sr):
                        ra, rb = sr(0, 0.42)
                        box(s, ra, c0 + 0.3, rb, c0 + 1.7, 0, 32, (126, 86, 54))
                        ra2, rb2 = sr(0.08, 0.3)
                        box(s, ra2, c0 + 0.85, rb2, c0 + 1.25, 32, 35, (150, 152, 160))
                        box(s, sr(0.04, 0.08)[0], c0 + 0.85, sr(0.04, 0.08)[1], c0 + 1.25, 35, 56, (60, 64, 74))
                    objs.append((dep(0, 0.42, 0.3, 1.7), f))
                elif t == "hall":
                    def f(s, r0=r0, c0=c0, sr=sr):
                        flat(s, r0 + 0.8, c0 + 0.3, r0 + 1.2, c0 + 1.7, 0.5, (86, 120, 100), (214, 196, 150))
                        pr = sr(0.25, 0.25)[0]
                        cylinder(s, pr, c0 + 0.3, 0.13, 0, 18, (160, 100, 60))
                        for dr, dc, h in [(0, 0, 40), (-.07, .05, 30), (.07, -.05, 32)]:
                            x, y = P(pr + dr, c0 + 0.3 + dc, h)
                            G.circle(s, (46, 128, 60), (x, y), 12 * zk + 2)
                    objs.append((dep(0.1, 0.4, 0.3, 0.3), f))
                else:
                    def f(s, r0=r0, c0=c0, sr=sr):
                        ra, rb = sr(0, 0.45)
                        box(s, ra, c0 + 0.2, rb, c0 + 0.8, 0, 30, (170, 130, 80))
                        box(s, ra, c0 + 1.0, rb, c0 + 1.5, 0, 22, (150, 110, 70))
                    objs.append((dep(0, 0.45, 0.2, 1.5), f))
        objs.sort(key=lambda t: t[0])
        self.objs = objs


DIRTY = (150, 108, 66)
CLEAN = (80, 184, 116)

_MINI = register_cache({})


def mini_state(state, w, h):
    pw, ph = max(8, round(w * SC)), max(8, round(h * SC))
    key = (state, pw, ph)
    if key in _MINI:
        return _MINI[key]
    s = pygame.Surface((pw, ph), pygame.SRCALPHA)
    pygame.draw.rect(s, (26, 33, 52), (0, 0, pw, ph), border_radius=max(4, ph // 6))
    n = len(state) - 1
    pad, gap = max(3, pw // 20), max(1, pw // 60)
    sw = (pw - 2 * pad - (n - 1) * gap) / n
    sh, top = ph * 0.46, ph * 0.12
    rr = max(2, ph // 12)
    for i in range(n):
        x = pad + i * (sw + gap)
        dirty = state[1 + i] == "D"
        rect = pygame.Rect(round(x), round(top), round(sw), round(sh))
        pygame.draw.rect(s, DIRTY if dirty else CLEAN, rect, border_radius=rr)
        if dirty:
            for dx, dy in ((0.3, 0.35), (0.65, 0.5), (0.42, 0.75)):
                pygame.draw.circle(s, (60, 44, 30), (x + sw * dx, top + sh * dy), max(1, sh * 0.09))
        else:
            pygame.draw.lines(s, (230, 255, 236), False, [(x + sw * 0.28, top + sh * 0.5), (x + sw * 0.45, top + sh * 0.72),
                                                          (x + sw * 0.74, top + sh * 0.28)], max(1, ph // 20))
    cx, cy = pad + room_index(state) * (sw + gap) + sw / 2, top + sh / 2
    rad = min(sw, sh) * 0.38
    pygame.draw.circle(s, (18, 18, 22), (cx, cy), rad)
    pygame.draw.circle(s, (96, 96, 108), (cx, cy), rad, max(1, ph // 24))
    pygame.draw.circle(s, ORANGE, (cx, cy), max(1, rad * 0.32))
    f = pfont("consolas", max(8, int(ph * 0.25)), True)
    t = f.render(state[0] + " " + "".join(state[1:]), True, (190, 200, 222))
    s.blit(t, t.get_rect(midbottom=(pw // 2, ph - max(1, ph // 14))))
    _MINI[key] = s
    return s


def blit_state(dst, state, cx, cy, w, h, scale=1.0, alpha=1.0):
    img = mini_state(state, w, h)
    owned = False
    if abs(scale - 1) > 0.02:
        img = pygame.transform.smoothscale(img, (max(2, int(img.get_width() * scale)), max(2, int(img.get_height() * scale))))
        owned = True
    if alpha < 0.98:
        if not owned:
            img = img.copy()
        img.set_alpha(int(255 * max(0, alpha)))
    dst.blit(img, img.get_rect(center=(round(cx * SC), round(cy * SC))))
    k = scale if owned else 1.0
    return pygame.Rect(round(cx - w * k / 2), round(cy - h * k / 2), round(w * k), round(h * k))


class BigCard:
    def __init__(self, rect):
        self.rect = pygame.Rect(rect)
        self.n = 0
        self.rx = None
        self.dirt = []
        self.alpha = 1.0

    def reset(self):
        self.n, self.rx = 0, None

    def layout(self, n):
        r = self.rect
        sq = min(40, (r.w - 20 - (n - 1) * 6) / n)
        total = n * sq + (n - 1) * 6
        return sq, r.x + (r.w - total) / 2

    def update(self, state, dt, on):
        if state is None:
            return
        n = len(state) - 1
        if n != self.n:
            self.n, self.rx, self.dirt = n, None, [1.0 if v == "D" else 0.0 for v in state[1:]]
        sq, x0 = self.layout(n)
        tx = x0 + room_index(state) * (sq + 6) + sq / 2
        self.rx = tx if self.rx is None else sm(self.rx, tx, 12, dt)
        for i in range(n):
            self.dirt[i] = sm(self.dirt[i], 1.0 if state[1 + i] == "D" else 0.0, 12, dt)
        self.alpha = sm(self.alpha, 1.0 if on else 0.22, 9, dt)

    def draw(self, s, label, border, state):
        r, a = self.rect, self.alpha

        def fd(c):
            return mix(PANEL, c, a)

        G.rect(s, fd((24, 30, 48)), r, border_radius=12)
        G.rect(s, fd(border), r, 2, border_radius=12)
        text(s, label, font("segoeui", 12, True), fd(border), (r.x + 10, r.y + 4))
        if state is None or not self.dirt:
            return
        n = len(state) - 1
        sq, x0 = self.layout(n)
        top = r.y + 20
        for i in range(n):
            x = x0 + i * (sq + 6)
            G.rect(s, fd(mix(CLEAN, DIRTY, self.dirt[i])), (x, top, sq, 30), border_radius=7)
            if self.dirt[i] > 0.5:
                for dx, dy in ((0.28, 0.35), (0.6, 0.55), (0.42, 0.72)):
                    G.circle(s, fd((60, 44, 30)), (x + sq * dx, top + 30 * dy), 2.6)
            else:
                G.lines(s, fd((230, 255, 236)), False, [(x + sq * 0.3, top + 15), (x + sq * 0.45, top + 22), (x + sq * 0.72, top + 8)], 2.5)
            text(s, letter(i), font("segoeui", 12, True), fd(MUTED), (x + sq / 2, top + 33), "midtop")
        cx = self.rx
        G.circle(s, fd((18, 18, 22)), (cx, top + 15), 11)
        G.circle(s, fd((96, 96, 108)), (cx, top + 15), 11, 2)
        G.circle(s, fd(ORANGE), (cx, top + 15), 3.5)


ACTION_LABEL = {"Suck": "↓ Suck (hút bụi)", "Left": "← Left", "Right": "Right →"}


class VacuumScreen(SearchScreen):
    CAPTION = "Robot hút bụi nhiều phòng - IDS / Greedy / A*"
    TABLE_TITLES = {"ids": "bảng NODE của vòng IDS đang chạy  (mỗi thẻ = [vị trí robot, các phòng], góc thẻ = limit còn lại)",
                    "greedy": "bảng NODE theo độ sâu  (mỗi thẻ = một trạng thái [vị trí robot, các phòng], góc thẻ = h)",
                    "astar": "bảng NODE theo độ sâu  (mỗi thẻ = một trạng thái [vị trí robot, các phòng], góc thẻ = f = g + h)"}
    VERDICT_STYLE = VERDICT_COMPACT
    LAYOUT = Layout(W=1400, H=940, code=pygame.Rect(12, 92, 500, 580), tab=pygame.Rect(524, 444, 864, 228),
                    side=pygame.Rect(1100, 100, 280, 324), q_y=684, e_y=792, bar_y=872, btn_y=886,
                    preset_x=640, preset_w=82, preset_step=90, tools=(92, 112, 150), replay_stop="Dừng robot",
                    line_h=21, code_size=13, preset_label=False)

    def __init__(self):
        side = self.LAYOUT.side
        self.scene = Scene()
        self.node_card = BigCard((side.x + 12, side.y + 28, side.w - 24, 64))
        self.child_card = BigCard((side.x + 12, side.y + 130, side.w - 24, 64))
        self.child_cache = None
        self.s_pos, self.s_dirt, self.s_theta, self.spin = 0.0, [], 0.0, 0.0
        self.sucking, self.particles = False, []
        super().__init__(VacuumSession())

    @property
    def n(self):
        return self.session.rooms

    @property
    def SUBTITLE(self):
        return f"Robot hút bụi · {self.n} phòng"

    def build_metrics(self):
        L, w = self.LAYOUT, max(76, 16 * self.n + 16)
        room = L.W - 24 - L.q_x - 40
        if self.ids:
            room -= 300
        return Metrics(cell=(w, 50, 8, 6), q=(w, 50, w + 10, max(4, int(room // (w + 10)))), e=(w - 6, 46, w, max(4, int(room // w))))

    def draw_card(self, s, state, cx, cy, w, h, scale, alpha):
        return blit_state(s, state, cx, cy, w, h, scale, alpha)

    def anchors(self):
        return {"child": self.child_card.rect.center, "node": self.node_card.rect.center}

    def draw_goal(self, s, x):
        text(s, "Đích", font("segoeui", 14, True), GREEN, (x - 8, 30), "midright")
        text(s, f"robot ở {self.session.goal[0]}, sạch hết", font("segoeui", 13), TEXT, (x - 8, 50), "midright")

    def on_loaded(self):
        if self.scene.n != self.n:
            self.scene.cfg(self.n)
        self.node_card.reset()
        self.child_card.reset()
        self.child_cache = None
        init = self.session.init
        self.s_pos = float(room_index(init))
        self.s_dirt = [1.0 if v == "D" else 0.0 for v in init[1:]]
        self.s_theta, self.spin, self.particles = 0.0, 0.0, []

    def on_rescale(self):
        self.scene.bg = None

    def update_stage(self, dt, ev):
        replay = self.session.replay
        self.update_scene(replay.state if replay else ev["node_state"], dt)
        self.node_card.update(ev["node_state"], dt, True)
        ch = ev["child"]
        if ch:
            self.child_cache = ch[0]
        self.child_card.update(self.child_state(ev), dt, bool(ch))

    def child_state(self, ev):
        return ev["child"][0] if ev["child"] else (self.child_cache or ev["node_state"])

    def update_scene(self, state, dt):
        sc = self.scene
        target = float(room_index(state))
        old = self.s_pos
        self.s_pos = sm(self.s_pos, target, 5, dt)
        a, b = sc.pos_at(old), sc.pos_at(self.s_pos)
        dr, dc = b[0] - a[0], b[1] - a[1]
        if math.hypot(dr, dc) > 0.004:
            diff = (math.atan2(dc, dr) - self.s_theta + math.pi) % (2 * math.pi) - math.pi
            self.s_theta += diff * min(1.0, dt * 10)
        sucking = False
        for i in range(self.n):
            tv = 1.0 if state[1 + i] == "D" else 0.0
            if tv == 0.0 and self.s_dirt[i] > 0.04 and abs(self.s_pos - i) < 0.6:
                sucking = True
            self.s_dirt[i] = sm(self.s_dirt[i], tv, 4, dt)
        moving = abs(target - self.s_pos) > 0.05
        self.spin += dt * (720 if (sucking or moving) else 120)
        self.sucking = sucking
        if sucking and random.random() < 0.7:
            rc, cc = sc.pos_at(self.s_pos)
            self.particles.append([rc + random.uniform(-0.5, 0.5), cc + random.uniform(-0.5, 0.5), random.uniform(6, 20), 0.0])
        for p in self.particles[:]:
            p[3] += dt * 2.4
            if p[3] > 0.45:
                self.particles.remove(p)

    def draw_stage(self, s, ev, p):
        sc, n = self.scene, self.n
        if sc.bg is None:
            sc.build_bg(pygame.Surface(s.get_size()))
        if sc.objs is None:
            sc.build_objs()
        rp = px_rect(SCENE)
        s.blit(sc.bg, rp.topleft, rp)
        clip = s.get_clip()
        setclip(s, SCENE)
        for i in range(n):
            gr, gc = sc.cell_of(i)
            r0, c0 = sc.origin(gr, gc)
            cl = 1 - self.s_dirt[i]
            if cl > 0.02:
                alpha_poly(s, [P(r0, c0), P(r0, c0 + sc.RS), P(r0 + sc.RS, c0 + sc.RS), P(r0 + sc.RS, c0)], (255, 255, 255, int(46 * cl)))
        pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 260)
        for i in range(n):
            d = self.s_dirt[i]
            if d < 0.03:
                continue
            rc, cc = sc.center(i)
            rnd = random.Random(i * 31 + 7)
            for _ in range(9):
                dr, dc = rnd.uniform(-0.62, 0.62), rnd.uniform(-0.62, 0.62)
                x, y = P(rc + dr * d, cc + dc * d)
                rw, rh = (6 + rnd.random() * 5) * ISO["ZK"] * 1.5 * d + 1, (4 + rnd.random() * 3) * ISO["ZK"] * 1.5 * d + 1
                G.ellipse(s, (30, 26, 24), (x - rw - 1, y - rh - 1, rw * 2 + 2, rh * 2 + 2))
                G.ellipse(s, (96, 86, 78), (x - rw, y - rh, rw * 2, rh * 2))
                G.ellipse(s, (170, 160, 148), (x - rw * .6, y - rh * .8, rw * 1.1, rh * .8))
            ring = [P(rc + 0.78 * (1 + 0.05 * pulse) * d * math.cos(a), cc + 0.78 * (1 + 0.05 * pulse) * d * math.sin(a))
                    for a in [2 * math.pi * k / 30 for k in range(30)]]
            G.polygon(s, (255, 226, 110), ring, 3)
        rc, cc = sc.pos_at(self.s_pos)
        rd = rc + cc
        drawn = False
        for depth, fn in sc.objs:
            if not drawn and depth >= rd:
                draw_robot(s, rc, cc, self.s_theta, self.spin, 0.44, self.sucking)
                drawn = True
            fn(s)
        if not drawn:
            draw_robot(s, rc, cc, self.s_theta, self.spin, 0.44, self.sucking)
        for i in range(n):
            gr, gc = sc.cell_of(i)
            r0, c0 = sc.origin(gr, gc)
            x, y = P(r0 + sc.RS - 0.28, c0 + 0.36)
            on = abs(self.s_pos - i) < 0.5
            r = pygame.Rect(x - 13, y - 10, 26, 20)
            G.rect(s, ACCENT if on else (30, 38, 58), r, border_radius=6)
            text(s, letter(i), font("segoeui", 14, True), INK_ON_ACCENT if on else TEXT, r.center, "center")
        for pr, pc, z, age in self.particles:
            x0, y0 = P(pr, pc, z)
            x1, y1 = P(rc, cc, 18)
            t = age / 0.45
            G.circle(s, (170, 162, 152), (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t), 3)
        replay = self.session.replay
        if ev["child"] and not replay:
            self.draw_intent(s, ev)
        s.set_clip(clip)
        G.rect(s, PANEL_L, SCENE, 1, border_radius=14)
        text(s, "ngôi nhà (mỗi phòng là một ô của bài toán)", font("segoeui", 14, True), GOLD, (SCENE.x + 14, SCENE.y + 8))
        if replay:
            chip = pygame.Rect(SCENE.x + 12, SCENE.bottom - 40, 330, 28)
            G.rect(s, (10, 30, 20), chip, border_radius=14)
            G.rect(s, GREEN, chip, 2, border_radius=14)
            text(s, f"Robot chạy lời giải: bước {replay.k}/{replay.n} · {replay.action or 'bắt đầu'}", font("segoeui", 14, True),
                 GREEN, chip.center, "center")

    def draw_intent(self, s, ev):
        sc = self.scene
        a_idx, b_idx = room_index(ev["node_state"]), room_index(ev["child"][0])
        if a_idx != b_idx:
            a, b = sc.center(a_idx), sc.center(b_idx)
            for k in range(9):
                t0 = k / 9
                t1 = t0 + 0.05
                G.line(s, ACCENT, P(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0, 2),
                       P(a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1, 2), 4)
            hx, hy = P(b[0], b[1], 2)
            G.circle(s, ACCENT, (hx, hy), 7)
        else:
            rc2, cc2 = sc.center(a_idx)
            ring = [P(rc2 + 0.9 * math.cos(a), cc2 + 0.9 * math.sin(a), 2) for a in [2 * math.pi * k / 30 for k in range(30)]]
            G.polygon(s, ACCENT, ring, 3)
        tx, ty = P(*sc.center(b_idx), 70)
        chip = pygame.Rect(tx - 44, ty - 14, 88, 26)
        G.rect(s, shade(ACCENT, 0.3), chip, border_radius=13)
        G.rect(s, ACCENT, chip, 2, border_radius=13)
        text(s, ev["act"], font("segoeui", 14, True), ACCENT, chip.center, "center")

    def draw_side(self, s, ev, p):
        r, nc, cc = self.LAYOUT.side, self.node_card, self.child_card
        panel(s, r, "nút đang xét", ORANGE)
        text(s, self.node_label(ev), font("segoeui", 12), GOLD, (r.right - 14, r.y + 12), "topright")
        nc.draw(s, "node", ORANGE, ev["node_state"])
        if ev["act"]:
            chip = pygame.Rect(0, 0, 160, 22)
            chip.midtop = (r.centerx, nc.rect.bottom + 6)
            G.rect(s, shade(ACCENT, 0.3), chip, border_radius=11)
            G.rect(s, ACCENT, chip, 2, border_radius=11)
            text(s, ACTION_LABEL[ev["act"]], font("segoeui", 14, True), ACCENT, chip.center, "center")
        border = VERDICT_COLOR[ev["verdict"]]
        cc.draw(s, "child", border, self.child_state(ev))
        label = self.child_label(ev)
        if label:
            text(s, label, font("segoeui", 12, True), GOLD, (cc.rect.right - 10, cc.rect.y + 4), "topright")
        if self.child_rejected(ev):
            self.flash_duplicate(s, cc.rect, p)
        self.draw_verdict(s, r, cc.rect.bottom + 8, ev, p)

    def open_editor(self):
        self.dialog = VacuumDialog(self)


class VacuumDialog:
    MOD = pygame.Rect(320, 190, 760, 560)

    def __init__(self, screen):
        self.screen = screen
        self.editor = VacuumEditor(screen.session)
        M = self.MOD
        self.buttons = [
            Button((M.x + 40, M.y + 72, 40, 36), "−", "minus"),
            Button((M.x + 200, M.y + 72, 40, 36), "+", "plus"),
            Button((M.right - 40 - 230, M.bottom - 62, 110, 42), "Hủy", "cancel"),
            Button((M.right - 40 - 112, M.bottom - 62, 112, 42), "Áp dụng", "apply"),
        ]

    def column(self, i):
        w = (self.MOD.w - 80) / self.editor.n
        return self.MOD.x + 40 + i * w, w

    def rects(self, i):
        x, w = self.column(i)
        M = self.MOD
        return (pygame.Rect(x + 6, M.y + 150, w - 12, 34), pygame.Rect(x + 6, M.y + 224, w - 12, 84),
                pygame.Rect(x + 6, M.y + 350, w - 12, 34))

    def press(self, key):
        ed = self.editor
        if key == "cancel":
            self.screen.dialog = None
        elif key == "minus":
            ed.change_rooms(-1)
        elif key == "plus":
            ed.change_rooms(+1)
        elif key == "apply":
            result = ed.apply()
            if result:
                self.screen.dialog = None
                self.screen.apply_custom(*result)

    def handle_event(self, e, m):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.press("cancel")
            elif e.key == pygame.K_RETURN:
                self.press("apply")
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for b in self.buttons:
                if b.rect.collidepoint(m):
                    self.press(b.key)
                    return
            for i in range(self.editor.n):
                start, dirt, goal = self.rects(i)
                if start.collidepoint(m):
                    self.editor.set_start(i)
                if dirt.collidepoint(m):
                    self.editor.toggle_dirt(i)
                if goal.collidepoint(m):
                    self.editor.set_goal(i)

    def draw(self, s, mouse):
        ed, M = self.editor, self.MOD
        veil = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        veil.fill((4, 6, 12, 195))
        s.blit(veil, (0, 0))
        G.rect(s, (22, 29, 46), M, border_radius=18)
        G.rect(s, ACCENT, M, 2, border_radius=18)
        text(s, f"Tự đặt phòng, bụi, robot và đích ({self.screen.session.info['name']})", font("segoeui", 22, True), TEXT,
             (M.x + 40, M.y + 16))
        text(s, "Số phòng", font("segoeui", 14, True), MUTED, (M.x + 40, M.y + 52))
        text(s, str(ed.n), font("segoeui", 26, True), ACCENT, (M.x + 160, M.y + 90), "center")
        text(s, "Bấm vào ô để chọn. Hàng giữa: bấm để bật / tắt bụi.", font("segoeui", 14), MUTED, (M.x + 280, M.y + 82))
        for label, y in (("Robot bắt đầu ở phòng", M.y + 128), ("Phòng nào đang bẩn (D)?", M.y + 196),
                         ("Đích: robot phải dừng ở phòng", M.y + 330)):
            text(s, label, font("segoeui", 15, True), TEXT, (M.x + 40, y))
        for i in range(ed.n):
            start, dirt, goal = self.rects(i)
            on = ed.pos == i
            G.rect(s, ORANGE if on else PANEL_L, start, border_radius=8)
            text(s, f"Phòng {letter(i)}", font("segoeui", 14, True), (20, 20, 26) if on else TEXT, start.center, "center")
            G.rect(s, DIRTY if ed.dirt[i] else CLEAN, dirt, border_radius=10)
            if ed.dirt[i]:
                for dx, dy in ((0.25, 0.3), (0.6, 0.5), (0.4, 0.75), (0.75, 0.25)):
                    G.circle(s, (60, 44, 30), (dirt.x + dirt.w * dx, dirt.y + dirt.h * dy), 5)
            text(s, f"{letter(i)}: " + ("D (bẩn)" if ed.dirt[i] else "C (sạch)"), font("segoeui", 14, True), (255, 255, 255),
                 (dirt.centerx, dirt.bottom - 6), "midbottom")
            if on:
                G.circle(s, (18, 18, 22), (dirt.centerx, dirt.y + 28), 15)
                G.circle(s, ORANGE, (dirt.centerx, dirt.y + 28), 5)
            at_goal = ed.goal_pos == i
            G.rect(s, GREEN if at_goal else PANEL_L, goal, border_radius=8)
            text(s, f"Phòng {letter(i)}", font("segoeui", 14, True), (10, 30, 20) if at_goal else TEXT, goal.center, "center")
        text(s, ed.state_space_text(), font("segoeui", 14), MUTED, (M.x + 40, M.y + 402))
        col = LEVEL_COLOR[ed.check.level]
        box = pygame.Rect(M.x + 40, M.y + 430, M.w - 80, 44)
        G.rect(s, shade(col, 0.22), box, border_radius=10)
        G.rect(s, col, box, 2, border_radius=10)
        for k, line in enumerate(wrap(ed.check.msg, font("segoeui", 14), box.w - 24)[:2]):
            text(s, line, font("segoeui", 14), col, (box.x + 12, box.y + 5 + k * 17))
        for b in self.buttons:
            b.active = b.key == "apply" and ed.ok
            b.draw(s, mouse)


def main():
    enable_dpi_awareness()
    VacuumScreen().run()


if __name__ == "__main__":
    main()
