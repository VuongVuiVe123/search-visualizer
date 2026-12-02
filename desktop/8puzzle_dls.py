"""DLS (Depth-Limited Search) cho bài 8-PUZZLE: MỘT TỆP, chạy độc lập (không cần thư mục nào khác).

Chạy:
    pip install pygame
    python 8puzzle_dls.py                 mở cửa sổ trực quan hóa từng dòng code
    python 8puzzle_dls.py --console       chỉ chạy phần LOGIC và in kết quả ra màn hình (không cần pygame)

Tệp chia làm hai phần, ngăn cách bằng một dòng kẻ lớn. Phần 1 không dùng pygame; phần 2 chỉ vẽ.

  PHẦN 1  LOGIC (thuật toán, bài toán, điều khiển), không dùng pygame
      1.1  Thuật toán DLS               Node, Problem, child_node, solution, recursive_dls, DLS
      1.2  Bài toán 8-puzzle             trạng thái đầu / đích, actions, result, bài mẫu (kèm giới hạn độ sâu)
      1.3  Ghi lại từng dòng của DLS    Recorder: chạy chính hàm DLS (cả các lần gọi đệ quy), ghi một "sự kiện" sau mỗi dòng
      1.4  Phát lại và phiên làm việc   Player, SolutionReplay, DLSSession, hộp thoại "Tự đặt" (mô hình)
  PHẦN 2  GIAO DIỆN (pygame), chỉ vẽ và nhận phím / chuột, gọi sang phần 1 để làm việc
      2.1  Bảng màu    2.2  Bộ vẽ nhỏ    2.3  Khung màn hình chung    2.4  Hình vẽ riêng    2.5  Màn hình và hộp thoại    2.6  main

Phím tắt: Space phát / dừng · Phải / Trái tiếp / lùi một dòng · N nhảy tới nút kế · R về đầu · Lên / Xuống đổi tốc độ
          [ / ] giảm / tăng giới hạn độ sâu · G bài ngẫu nhiên · T tự đặt · V chạy lời giải · 1-9 chọn bài mẫu
          F11 toàn màn hình · Esc thoát
"""
import ctypes
import inspect
import math
import random
import re
import sys

if sys.version_info < (3, 8):
    raise SystemExit("Cần Python 3.8 trở lên (máy này đang là " + sys.version.split()[0] + ").")


def _stop(message):
    """Báo lỗi bằng tiếng Việt và giữ cửa sổ lại (khi bấm đúp để chạy), thay vì in một đống traceback."""
    print("\n" + message + "\n")
    try:
        input("Bấm Enter để đóng...")
    except EOFError:
        pass
    raise SystemExit(1)


# ======================================================================================================
# PHẦN 1  LOGIC (không dùng pygame)
# ======================================================================================================

# ------------------------------------------------------------------------------------------------------
# 1.1  THUẬT TOÁN DLS
# ------------------------------------------------------------------------------------------------------
# DLS (Depth-Limited Search, tìm kiếm giới hạn độ sâu) là DFS viết bằng ĐỆ QUY nhưng không đi sâu quá `limit` bước:
#   - mỗi lần gọi đệ quy xuống nút con thì limit giảm 1; tới limit == 0 thì dừng nhánh đó, trả về "cutoff" (bị cắt);
#   - kết quả có 3 loại: lời giải (danh sách trạng thái), "cutoff" (chưa thấy trong giới hạn này, tăng limit có thể thấy),
#     "failure" (đã thử hết, chắc chắn không có lời giải);
#   - không có frontier hay explored: "ngăn xếp" chính là ngăn xếp lời gọi đệ quy (call stack) của Python.


class Node:
    def __init__(self, state, parent=None, action=None):
        self.state = state              # trạng thái mà nút này đại diện
        self.parent = parent            # nút cha (None nếu là nút gốc)
        self.action = action            # hành động đã làm để đi từ cha tới nút này


class Problem:
    def __init__(self, initial_state, goal_condition, actions, result):
        self.initial_state = initial_state      # trạng thái ban đầu
        self.goal_condition = goal_condition    # trạng thái đích
        self.actions = actions                  # actions(state)            -> danh sách hành động làm được
        self.result = result                    # result(state, action)     -> trạng thái mới sau hành động


def is_goal(problem, state):
    return state == problem.goal_condition


def child_node(problem, parent, action):
    """Sinh nút con: áp dụng hành động lên trạng thái của nút cha."""
    new_state = problem.result(parent.state, action)
    return Node(state=new_state, parent=parent, action=action)


def solution(node):
    """Lần ngược từ nút đích về nút gốc, trả về danh sách trạng thái từ đầu tới đích."""
    path = []
    while node is not None:
        path.append(node.state)
        node = node.parent
    path.reverse()
    return path


# Hai hàm dưới đây chính là hai hàm giao diện chạy và hiển thị từng dòng: sửa ở đây thì giao diện đổi theo.
def recursive_dls(problem, node, limit):
    if is_goal(problem, node.state):
        return solution(node)
    if limit == 0:
        return "cutoff"
    cutoff_occurred = False
    for action in problem.actions(node.state):
        child = child_node(problem, node, action)
        result = recursive_dls(problem, child, limit - 1)
        if result == "cutoff":
            cutoff_occurred = True
        elif result != "failure":
            return result
    if cutoff_occurred:
        return "cutoff"
    return "failure"


def DLS(problem, limit):
    node = Node(problem.initial_state)
    return recursive_dls(problem, node, limit)



# ------------------------------------------------------------------------------------------------------
# 1.2  BÀI TOÁN 8-PUZZLE
# ------------------------------------------------------------------------------------------------------
# Bàn 3x3, 8 ô số và 1 ô trống (số 0). Trượt ô trống để về trạng thái đích. Mỗi bước ô trống đi một trong 4 hướng
# Lên / Xuống / Trái / Phải. DLS không dùng chi phí, chỉ đếm độ sâu (số bước đã đi từ trạng thái đầu).
# Trạng thái là bàn cờ 3x3 viết bằng tuple (không sửa được) để giao diện dùng làm khóa khi lưu hình đã vẽ.

INITIAL_STATE = ((1, 2, 3),
                 (4, 0, 6),
                 (7, 5, 8))

GOAL_STATE = ((1, 2, 3),
              (4, 5, 6),
              (7, 8, 0))

# Các bài mẫu hiện trên giao diện (nút "Bài mẫu"): (nhãn, trạng thái đầu, trạng thái đích, giới hạn độ sâu mở sẵn).
# Tên theo độ sâu của lời giải ngắn nhất. Bài đầu giống bài trong notebook: giới hạn 1 bị cutoff, giới hạn 2 tìm được lời giải
# (bấm nút − / + cạnh chữ "Giới hạn" để thử).
PRESETS = [
    ("độ sâu 2", INITIAL_STATE, GOAL_STATE, 2),
    ("độ sâu 3", ((1, 2, 3), (0, 4, 6), (7, 5, 8)), GOAL_STATE, 3),
    ("độ sâu 4", ((0, 2, 3), (1, 4, 6), (7, 5, 8)), GOAL_STATE, 4),
]
DEFAULT_PRESET = 0      # bài mẫu được mở sẵn khi vào app (đếm từ 0)


def find_blank(state):
    """Tìm vị trí (hàng i, cột j) của ô trống."""
    for i in range(3):
        for j in range(3):
            if state[i][j] == 0:
                return i, j


def actions_8puzzle(state):
    i, j = find_blank(state)
    moves = []
    if i > 0:
        moves.append("Lên")
    if i < 2:
        moves.append("Xuống")
    if j > 0:
        moves.append("Trái")
    if j < 2:
        moves.append("Phải")
    return moves


def result_8puzzle(state, action):
    i, j = find_blank(state)
    if action == "Lên":
        new_i, new_j = i - 1, j
    elif action == "Xuống":
        new_i, new_j = i + 1, j
    elif action == "Trái":
        new_i, new_j = i, j - 1
    elif action == "Phải":
        new_i, new_j = i, j + 1

    board = []
    for row in state:
        board.append(list(row))       # chép từng hàng để không sửa trạng thái cũ

    temp = board[i][j]
    board[i][j] = board[new_i][new_j]
    board[new_i][new_j] = temp
    return tuple(tuple(row) for row in board)


def make_problem(initial_state=INITIAL_STATE, goal_state=GOAL_STATE):
    initial_state = tuple(tuple(row) for row in initial_state)
    goal_state = tuple(tuple(row) for row in goal_state)
    return Problem(initial_state, goal_state, actions_8puzzle, result_8puzzle)


# ---------- tiện ích cho giao diện (không thuộc thuật toán) ----------

def _inversions(state):
    t = [v for row in state for v in row if v]
    return sum(1 for i in range(len(t)) for j in range(i + 1, len(t)) if t[i] > t[j])


def solvable(initial_state, goal_state):
    """Bàn 3x3: giải được khi hai trạng thái có cùng tính chẵn lẻ của số cặp nghịch thế."""
    return _inversions(initial_state) % 2 == _inversions(goal_state) % 2


def scramble(goal_state):
    """Xáo ngẫu nhiên vài nước từ đích (nên luôn giải được). DLS không loại trạng thái lặp nên số nút tăng rất nhanh
    theo độ sâu: chỉ xáo 2 đến 4 nước để cây tìm kiếm còn đủ nhỏ mà theo dõi."""
    s, prev = tuple(tuple(row) for row in goal_state), None
    for _ in range(random.randint(2, 4)):
        opts = [o for o in (result_8puzzle(s, a) for a in actions_8puzzle(s)) if o != prev]
        prev, s = s, random.choice(opts)
    return s


def describe_action(action):
    """Câu mô tả ngắn hành động, dùng trong lời thuyết minh dòng child_node."""
    return "trượt ô trống để sinh nút con"


def random_start(current_goal=None):
    """Bài ngẫu nhiên: giữ nguyên đích đang dùng, xáo ngẫu nhiên trạng thái đầu bằng vài nước đi từ đích."""
    goal = current_goal or GOAL_STATE
    return scramble(goal), goal


def flat(state):
    """Bàn 3x3 ((1, 2, 3), ...) -> 9 ô (1, 2, 3, ...)."""
    return tuple(v for row in state for v in row)


def grid(cells):
    """9 ô -> bàn 3x3."""
    cells = tuple(cells)
    return (cells[0:3], cells[3:6], cells[6:9])


# ------------------------------------------------------------------------------------------------------
# 1.3  GHI LẠI TỪNG DÒNG CỦA DLS (cầu nối giữa thuật toán và giao diện)
# ------------------------------------------------------------------------------------------------------
# Giao diện cần biết: dòng nào đang chạy, đang ở lần gọi đệ quy nào (ngăn xếp lời gọi), nút nào đang xét, nút con là gì...
# Cách làm: chạy ĐÚNG hai hàm DLS / recursive_dls ở mục 1.1 dưới sys.settrace. Mỗi lần recursive_dls được gọi là một "khung"
# (frame) mới của Python: Recorder theo dõi từng khung riêng, ghi lại ngăn xếp lời gọi, và sau mỗi dòng nhìn các biến
# (node, limit, child, result, cutoff_occurred) rồi ghi một "sự kiện". Giao diện chỉ việc phát lại danh sách sự kiện này,
# nên hàm DLS không bị chen thêm dòng nào của giao diện, và dòng sáng trên màn hình chính là dòng code thật đang chạy.

DLS_INFO = dict(name="DLS", full="Depth-Limited Search", l1="Giới hạn độ sâu", l2="đệ quy",
                limit=900,          # số nút tối đa được sinh trước khi coi bài là quá lớn để trình chiếu
                max_depth=8,        # giới hạn độ sâu lớn nhất được chọn trên giao diện
                gates=("is_goal(node.state) ?", "limit == 0 ?"))      # nhãn hai đèn kiểm tra trên màn hình

# Mỗi dòng code được nhận ra bằng nội dung của nó (không dựa vào số dòng), nên chèn thêm dòng vẫn chạy được.
# Dòng 'return "cutoff"' xuất hiện hai lần: lần đầu (sau "if limit == 0") đổi thành "return_limit" trong code_roles().
DLS_LINE_ROLES = [
    ("goal_test", r"^if is_goal\(problem, node\.state\):$"),
    ("return_solution", r"^return solution\(node\)$"),
    ("limit_test", r"^if limit == 0:$"),
    ("return_cutoff", r'^return "cutoff"$'),
    ("flag_false", r"^cutoff_occurred = False$"),
    ("for_action", r"^for action in problem\.actions\(node\.state\):$"),
    ("make_child", r"^child = child_node\(problem, node, action\)$"),
    ("recurse", r"^result = recursive_dls\(problem, child, limit - 1\)$"),
    ("is_cutoff", r'^if result == "cutoff":$'),
    ("flag_true", r"^cutoff_occurred = True$"),
    ("is_found", r'^elif result != "failure":$'),
    ("return_result", r"^return result$"),
    ("check_flag", r"^if cutoff_occurred:$"),
    ("return_failure", r'^return "failure"$'),
    ("make_root", r"^node = Node\(problem\.initial_state\)$"),
    ("start", r"^return recursive_dls\(problem, node, limit\)$"),
]


def role_of(line):
    text = line.strip()
    for role, pattern in DLS_LINE_ROLES:
        if re.match(pattern, text):
            return role
    return None


def code_roles(code):
    """Vai trò của từng dòng. 'return "cutoff"' nằm TRƯỚC dòng "if cutoff_occurred:" là lần cắt vì hết giới hạn."""
    roles, seen_flag = [], False
    for ln in code:
        r = role_of(ln)
        if r == "check_flag":
            seen_flag = True
        elif r == "return_cutoff" and not seen_flag:
            r = "return_limit"
        roles.append(r)
    return roles


_rec_lines, REC_FIRST_LINE = inspect.getsourcelines(recursive_dls)
_dls_lines, DLS_FIRST_LINE = inspect.getsourcelines(DLS)
REC_CODE = [ln.rstrip("\n") for ln in _rec_lines]
DLS_OFFSET = len(REC_CODE) + 1                                     # hàm DLS hiển thị ngay dưới, cách một dòng trống
DLS_CODE = REC_CODE + [""] + [ln.rstrip("\n") for ln in _dls_lines]  # mã nguồn thật của hai hàm, để hiển thị
DLS_ROLES = code_roles(DLS_CODE)
DLS_NODE_LINE = DLS_ROLES.index("goal_test")                       # dòng is_goal: nút "Node kế" nhảy tới đó

# Thời gian (giây, ở tốc độ x1) mỗi loại dòng được giữ trên màn hình.
DURATION = {"make_root": 0.9, "start_call": 0.9, "start_end": 2.2, "goal_test": 0.6, "return_solution": 1.2,
            "limit_test": 0.6, "return_limit": 1.0, "flag_false": 0.4, "for_action": 0.5, "make_child": 0.9,
            "recurse_call": 0.8, "recurse_end": 0.9, "is_cutoff": 0.5, "flag_true": 0.5, "is_found": 0.5,
            "return_result": 0.7, "check_flag": 0.5, "return_cutoff": 0.9, "return_failure": 0.9}


def duration(role, c):
    if role == "goal_test" and c["is_goal"]:
        return 1.0
    if role == "limit_test" and c["limit"] == 0:
        return 0.9
    return DURATION.get(role, 0.6)          # dòng code lạ (vd. thêm print để thử): vẫn hiện 0.6 giây


def describe_result(r):
    """Kết quả một lần gọi recursive_dls, viết thành chữ."""
    if isinstance(r, list):
        return f"LỜI GIẢI {len(r) - 1} bước"
    return f'"{r}"'


def actions_text(acts):
    return " → ".join(acts) if len(acts) <= 12 else " → ".join(acts[:10]) + " → …"


def caption(role, c):
    """Câu giải thích hiện dưới khung code. c: thông tin lúc dòng vừa chạy xong."""
    lim, d = c["limit"], c["depth"]
    if role == "make_root":
        return "node = Node(initial_state): tạo nút gốc từ trạng thái đầu."
    if role == "start_call":
        return f"return recursive_dls(problem, node, limit): gọi đệ quy cho nút gốc với giới hạn limit = {lim}."
    if role == "start_end":
        r = c["ret"]
        if isinstance(r, list):
            acts = c["solution"]
            return f"DLS trả về lời giải {len(acts)} bước (giới hạn {lim}): " + (actions_text(acts) or "đã ở đích")
        if r == "cutoff":
            return (f'DLS trả về "cutoff": không có lời giải trong giới hạn độ sâu {lim}. '
                    "Tăng giới hạn (nút + cạnh chữ Giới hạn) để tìm sâu hơn.")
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
        return f"result = recursive_dls(...): lời gọi cho nút con kết thúc, trả về {describe_result(c['result'])}."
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


class Recorder:
    """Ghi lại một lần chạy DLS(problem, limit).

    events    danh sách sự kiện, mỗi sự kiện ứng với một dòng code vừa chạy (dòng gọi đệ quy có hai sự kiện: lúc gọi, lúc trả về)
    nodes     bảng các nút đã sinh: state, parent (chỉ số nút cha), action, depth, limit (limit còn lại của lời gọi cho nút đó),
              ret (nút đó trả về gì: "goal" / "limit" / "cutoff" / "failure"), ret_at (từ sự kiện số mấy thì đã trả về)
    cutoffs   các nút bị cắt vì hết giới hạn, theo thứ tự (mỗi sự kiện chỉ ghi số lượng nc, giao diện lấy cutoffs[:nc])
    path      chỉ số các nút trên đường đi lời giải (từ gốc tới đích)
    solution  danh sách hành động của lời giải
    result    kết quả cuối cùng của DLS: danh sách trạng thái, "cutoff" hoặc "failure"
    """
    KIND = {"start_end": "done"}

    def __init__(self, problem, limit):
        self.problem, self.limit = problem, limit
        self.init, self.goal = problem.initial_state, problem.goal_condition
        self.nodes, self.events, self.cutoffs = [], [], []
        self.solution, self.path, self.result = [], (), None
        self._eid, self._keep = {}, []                      # id(Node) -> chỉ số trong bảng nút
        self.root_eid = None
        self.visited = 0                                    # số lần gọi recursive_dls (số nút đã thăm)
        self.stack = []                                     # ngăn xếp lời gọi: mỗi lời gọi một dict(eid, limit, view)
        self.root_view = self.new_view()                    # phần hình khi đang ở trong hàm DLS (chưa vào đệ quy)
        self.ckey = 0
        self._run()

    # ---------- trạng thái phụ cho phần hình (mỗi lời gọi đệ quy giữ một bộ riêng) ----------
    @staticmethod
    def new_view():
        return dict(act=None, child=None, child_eid=None,
                    gate=[None, None],                      # [is_goal?, limit == 0?]  (hai đèn trên màn hình)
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
        line = DLS_CODE[idx]
        v = self.view
        if self.stack:
            node_eid, lim = self.stack[-1]["eid"], self.stack[-1]["limit"]
        else:
            node_eid, lim = self.root_eid, self.limit
        depth = 0 if node_eid is None else self.nodes[node_eid]["depth"]
        c = dict(line=line, action=v["act"], limit=lim, depth=depth, solution=self.solution, is_goal=False)
        c.update(extra)
        self.events.append(dict(
            line=idx, cap=caption(role, c), dur=duration(role, c), kind=self.KIND.get(role, "n"),
            act=v["act"], child=v["child"], child_eid=v["child_eid"], gate=tuple(v["gate"]), verdict=v["verdict"],
            stack=tuple(f["eid"] for f in self.stack), tn=len(self.nodes), nv=self.visited, nc=len(self.cutoffs),
            node_eid=node_eid, node_state=self.init if node_eid is None else self.nodes[node_eid]["state"],
            node_depth=depth, limit=lim, path=self.path))

    # ---------- chạy DLS dưới sys.settrace ----------
    def _run(self):
        rec_code, dls_code = recursive_dls.__code__, DLS.__code__
        pending = {}                    # mỗi khung (mỗi lần gọi hàm): dòng vừa bắt đầu chạy [chỉ số dòng, vai trò]

        def index_of(frame):
            if frame.f_code is rec_code:
                return frame.f_lineno - REC_FIRST_LINE
            return DLS_OFFSET + frame.f_lineno - DLS_FIRST_LINE

        def local(frame, event, arg):
            key = id(frame)
            if event == "line":
                idx = index_of(frame)
                role = DLS_ROLES[idx]
                if key in pending:                          # dòng trước đó của khung này vừa chạy xong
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
        """Lời gọi recursive_dls trên cùng kết thúc với kết quả `ret`: lấy ra khỏi ngăn xếp, ghi kết quả vào bảng nút."""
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
        """Dòng `idx` vừa BẮT ĐẦU chạy. Chỉ hai dòng gọi đệ quy cần một sự kiện ngay lúc này (trước khi vào lời gọi con)."""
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
            self.emit(idx, role, {})                        # return_solution, flag_false, flag_true, return_*, dòng lạ


class _TooBig(Exception):
    pass


def quick(problem, limit, cap=DLS_INFO["limit"]):
    """Chạy chính hàm DLS nhưng không ghi từng dòng. Trả về (kết quả, số bước, số nút đã sinh):
    kết quả là "found" / "cutoff" / "failure", số bước là None nếu không tìm thấy lời giải.
    Trả về None nếu phải sinh quá `cap` nút (đếm số lần DLS gọi problem.result(...), cộng thêm nút gốc)."""
    made = 0

    def counting_result(state, action):
        nonlocal made
        made += 1
        if made >= cap:
            raise _TooBig
        return problem.result(state, action)

    counted = Problem(problem.initial_state, problem.goal_condition, problem.actions, counting_result)
    try:
        r = DLS(counted, limit)
    except _TooBig:
        return None
    if isinstance(r, list):
        return "found", len(r) - 1, made + 1
    return r, None, made + 1


def shallowest(problem, max_depth=DLS_INFO["max_depth"]):
    """Giới hạn nhỏ nhất để DLS tìm thấy lời giải: thử limit = 0, 1, 2, ... (giống tìm kiếm sâu dần IDS).
    Trả về (giới hạn, số bước, số nút đã sinh); None nếu không có lời giải, quá max_depth hoặc phải sinh quá nhiều nút."""
    for limit in range(max_depth + 1):
        r = quick(problem, limit)
        if r is None or r[0] == "failure":
            return None
        if r[0] == "found":
            return limit, r[1], r[2]
    return None


def random_initial(current_goal=None, tries=150):
    """Bài ngẫu nhiên: xáo trạng thái đầu tới khi DLS giải được với giới hạn vừa đủ nhỏ.
    Trả về (trạng thái đầu, đích, giới hạn nhỏ nhất tìm được lời giải)."""
    for _ in range(tries):
        init, goal = random_start(current_goal)
        best = shallowest(make_problem(init, goal))
        if best is not None and best[0] >= 1 and best[2] <= DLS_INFO["limit"] // 3:     # bài vừa sức theo dõi
            return init, goal, best[0]
    _, init, goal, limit = PRESETS[0]
    return init, goal, limit


# ------------------------------------------------------------------------------------------------------
# 1.4  PHÁT LẠI VÀ PHIÊN LÀM VIỆC
# ------------------------------------------------------------------------------------------------------
# Player quản lý "đang xem sự kiện số mấy" như một trình phát video. SolutionReplay đi lần lượt qua các trạng thái của lời giải.
# DLSSession gom mọi thứ không thuộc về việc vẽ: bài đang chạy, giới hạn độ sâu, bản ghi DLS, con trỏ phát lại, kiểm tra bài tự đặt.

SPEEDS = [0.25, 0.5, 1, 2, 4, 8, 16]


class Player:
    def __init__(self, events, node_line):
        self.events = events
        self.node_line = node_line      # dòng code "kiểm tra đích của nút vừa vào" (nút "Node kế" nhảy tới đó)
        self.i = 0                      # đang ở sự kiện số mấy
        self.t = 0.0                    # đã ở sự kiện này bao nhiêu giây
        self.playing = False
        self.one = False                # đang chạy đúng một sự kiện (nút "Tiếp" / "Node kế")
        self.speed_i = 2

    # ---------- thông tin hiện tại ----------
    @property
    def last(self):
        return len(self.events) - 1

    @property
    def current(self):
        return self.events[self.i]

    @property
    def progress(self):
        """0..1: đã đi được bao nhiêu phần của sự kiện hiện tại (để vẽ hiệu ứng)."""
        dur = self.current["dur"]
        return min(1.0, self.t / dur) if dur else 1.0

    @property
    def speed(self):
        return SPEEDS[self.speed_i]

    # ---------- các nút điều khiển ----------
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
        """Nhảy tới lần vào nút kế tiếp (dòng is_goal ở đầu recursive_dls)."""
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

    # ---------- chạy theo thời gian ----------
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
    """Đi qua từng trạng thái của lời giải (từ trạng thái đầu tới đích), mỗi trạng thái giữ `step` giây."""

    def __init__(self, states, actions, step, max_speed, hold):
        self.states = states            # các trạng thái trên đường đi, đầu tiên là trạng thái đầu
        self.actions = actions          # actions[k - 1] là hành động để tới trạng thái k
        self.step = step
        self.max_speed = max_speed      # trần tốc độ (để không chạy quá nhanh khi bấm "+")
        self.hold = hold                # đứng yên ở đích thêm bao lâu rồi tự kết thúc
        self.t = 0.0
        self.k = 0
        self.finished = False

    @property
    def n(self):
        """Số bước của lời giải."""
        return len(self.states) - 1

    @property
    def state(self):
        return self.states[self.k]

    @property
    def action(self):
        """Hành động vừa làm để tới trạng thái hiện tại (None nếu đang ở trạng thái đầu)."""
        return self.actions[self.k - 1] if self.k >= 1 else None

    def advance(self, dt, speed):
        self.t += dt * min(self.max_speed, max(1.0, speed))
        self.k = min(self.n, int(self.t / self.step))
        if self.k >= self.n and self.t > self.n * self.step + self.hold:
            self.finished = True


class Check:
    """Kết quả kiểm tra một bài: ok (được dùng không), level ("ok" / "warn" / "error"), msg (câu báo cho người dùng)."""

    def __init__(self, ok, level, msg):
        self.ok, self.level, self.msg = ok, level, msg


class DLSSession:
    UNSOLVABLE_MSG = "Bài này không có lời giải."
    REPLAY_STEP = 0.8               # mỗi trạng thái của lời giải hiện bao nhiêu giây
    REPLAY_MAX_SPEED = 8.0
    REPLAY_HOLD = 1.6               # đứng ở đích thêm bao lâu rồi tự tắt

    def __init__(self):
        self.info = DLS_INFO                        # tên, giới hạn số nút, nhãn hai đèn kiểm tra
        self.code = DLS_CODE                        # mã nguồn thật của hai hàm recursive_dls và DLS để hiển thị
        self.node_line = DLS_NODE_LINE              # dòng is_goal ở đầu recursive_dls
        self.presets = PRESETS                      # [(nhãn, trạng thái đầu, trạng thái đích, giới hạn), ...]
        self.preset = -1                            # đang dùng bài mẫu số mấy (-1: bài ngẫu nhiên / tự đặt)
        self.notice = None                          # câu cần báo cho người dùng (giao diện lấy ra bằng pop_notice)
        self.player = None
        self.replay = None
        self.limit = 0                              # giới hạn độ sâu đang dùng
        self.load_preset(min(DEFAULT_PRESET, len(self.presets) - 1))

    # ---------- nạp bài ----------
    def load(self, init, goal, limit):
        """Nạp một bài mới: tạo Problem, chạy DLS(problem, limit) và ghi lại từng dòng."""
        speed_i = self.player.speed_i if self.player else 2
        self.problem = make_problem(init, goal)
        self.init, self.goal = self.problem.initial_state, self.problem.goal_condition
        self.limit = self.fit_limit(limit)
        self.rec = Recorder(self.problem, self.limit)
        self.player = Player(self.rec.events, self.node_line)
        self.player.speed_i = speed_i
        self.replay = None

    def fit_limit(self, limit):
        """Giới hạn được dùng thật: không vượt max_depth; nếu cây tìm kiếm quá lớn để trình chiếu thì hạ dần."""
        wanted = limit = max(0, min(self.info["max_depth"], limit))
        while limit > 0 and quick(self.problem, limit) is None:
            limit -= 1
        if limit < wanted:
            self.notice = (f"Giới hạn {wanted} quá lớn: DLS phải sinh hơn {self.info['limit']} nút. "
                           f"Dùng giới hạn {limit}.")
        return limit

    def change_limit(self, delta):
        """Nút − / + cạnh chữ "Giới hạn": chạy lại cùng bài với giới hạn mới. Trả về True nếu đã đổi."""
        new = self.limit + delta
        if not 0 <= new <= self.info["max_depth"]:
            self.notice = f"Giới hạn độ sâu chỉ chọn từ 0 đến {self.info['max_depth']}."
            return False
        if quick(self.problem, new) is None:
            self.notice = (f"Giới hạn {new} quá lớn: DLS phải sinh hơn {self.info['limit']} nút, khó theo dõi. "
                           "Hãy chọn bài gần đích hơn.")
            return False
        self.load(self.init, self.goal, new)
        return True

    def load_preset(self, i):
        _, init, goal, limit = self.presets[i]
        self.preset = i
        self.load(init, goal, limit)

    def load_random(self):
        init, goal, limit = random_initial(self.goal)
        self.preset = -1
        self.load(init, goal, limit)

    def load_custom(self, init, goal):
        """Nạp bài do người dùng tự đặt, với giới hạn nhỏ nhất đủ để tìm thấy lời giải."""
        best = shallowest(make_problem(init, goal))
        self.preset = -1
        if best is None:
            self.notice = f"Không tìm thấy lời giải với giới hạn ≤ {self.info['max_depth']}: DLS sẽ trả về cutoff."
        self.load(init, goal, best[0] if best else self.limit)

    # ---------- thông tin hiện tại ----------
    @property
    def ev(self):
        return self.player.current

    def node_status(self, eid):
        """Một nút trong bảng đang ở trạng thái nào: "path" (trên đường lời giải), "current" (lời gọi đang chạy),
        "stack" (đang chờ trên ngăn xếp lời gọi), "limit" (bị cắt vì hết giới hạn), "done" (lời gọi đã kết thúc) hay "other"."""
        ev = self.ev
        if ev["path"] and eid in ev["path"]:
            return "path"
        if eid == ev["node_eid"]:
            return "current"
        if eid in ev["stack"]:
            return "stack"
        nd = self.rec.nodes[eid]
        if nd["ret_at"] is not None and nd["ret_at"] <= self.player.i:
            return "limit" if nd["ret"] == "limit" else "done"
        return "other"

    def pop_notice(self):
        notice, self.notice = self.notice, None
        return notice

    # ---------- chạy theo thời gian ----------
    def update(self, dt):
        self.player.advance(dt)
        if self.replay:
            self.replay.advance(dt, self.player.speed)
            if self.replay.finished:
                self.replay = None

    # ---------- chạy lời giải ----------
    def toggle_replay(self):
        if self.replay:
            self.replay = None
            return
        if not isinstance(self.rec.result, list):
            self.notice = f'Chưa có lời giải để chạy: DLS trả về "{self.rec.result}". Thử tăng giới hạn.'
            return
        self.player.playing = False
        self.player.seek(self.player.last)
        states = [self.rec.nodes[e]["state"] for e in self.rec.path]
        self.replay = SolutionReplay(states, self.rec.solution, self.REPLAY_STEP, self.REPLAY_MAX_SPEED, self.REPLAY_HOLD)

    def stop_replay(self):
        self.replay = None

    # ---------- kiểm tra một bài tự đặt ----------
    def check(self, init, goal):
        if not solvable(init, goal):
            return Check(False, "error", self.UNSOLVABLE_MSG)
        best = shallowest(make_problem(init, goal))
        if best is None:
            return Check(False, "warn", f"Lời giải quá sâu: DLS cần giới hạn lớn hơn {self.info['max_depth']} "
                                        f"hoặc phải sinh hơn {self.info['limit']} nút. Hãy đặt gần đích hơn.")
        limit, steps, made = best
        if steps == 0:
            return Check(True, "ok", "Trạng thái đầu đã bằng đích: 0 bước.")
        return Check(True, "ok", f"Sẽ chạy với giới hạn {limit}: DLS tìm được lời giải {steps} bước, sinh {made} nút.")


def in_ket_qua(result, limit, print_state):
    """In kết quả một lần chạy DLS (giống notebook): "cutoff", "failure" hoặc từng bước của lời giải."""
    print("===== Giới hạn độ sâu =", limit, "=====")
    if result == "cutoff":
        print("Cutoff: chưa tìm thấy lời giải trong giới hạn độ sâu này")
    elif result == "failure":
        print("Failure: không có lời giải")
    else:
        for i in range(len(result)):
            print("Bước", i)
            print_state(result[i])
        print("Số bước:", len(result) - 1)
    print()


def console_demo():
    """Chạy DLS không cần giao diện: bài mẫu đầu tiên với giới hạn nhỏ hơn 1 (bị cutoff) rồi giới hạn đủ (có lời giải)."""
    _, init, goal, limit = PRESETS[0]
    problem = make_problem(init, goal)
    for lim in [limit - 1, limit]:
        result = DLS(problem, lim)
        in_ket_qua(result, lim, print_state)


class Puzzle8Session(DLSSession):
    UNSOLVABLE_MSG = "Không giải được: hai bàn cờ khác tính chẵn lẻ. Hãy đổi chỗ thêm một cặp ô."


class Puzzle8Editor:
    """Hộp thoại tự đặt trạng thái đầu và đích. Hai bàn cờ được giữ dưới dạng 9 ô để dễ bấm đổi chỗ."""

    def __init__(self, session):
        self.session = session
        self.init = list(flat(session.init))
        self.goal = list(flat(session.goal))
        self.selected = None            # (bàn nào, ô nào) đang chọn, hoặc None
        self.check = None
        self.recheck()

    def boards(self):
        return {"init": self.init, "goal": self.goal}

    def click_cell(self, which, i):
        """Bấm một ô: chọn ô đó; bấm ô thứ hai cùng bàn thì đổi chỗ; bấm lại ô đang chọn thì bỏ chọn."""
        sel = self.selected
        if sel is None or sel[0] != which:
            self.selected = (which, i)
        elif sel[1] == i:
            self.selected = None
        else:
            cells = self.boards()[which]
            cells[sel[1]], cells[i] = cells[i], cells[sel[1]]
            self.selected = None
            self.recheck()

    def use_standard_goal(self):
        self.goal = list(flat(GOAL_STATE))
        self.selected = None
        self.recheck()

    def shuffle(self):
        init = random_initial(grid(self.goal))[0]
        self.init = list(flat(init))
        self.selected = None
        self.recheck()

    def recheck(self):
        self.check = self.session.check(grid(self.init), grid(self.goal))

    @property
    def ok(self):
        return self.check.ok

    def apply(self):
        """Trả về (trạng thái đầu, đích) để nạp, hoặc None nếu bài chưa dùng được."""
        if not self.ok:
            return None
        return grid(self.init), grid(self.goal)


def print_state(state):
    """In bàn cờ 3x3 từng hàng (dùng cho --console)."""
    for row in state:
        print(list(row))
    print()


# ======================================================================================================
# Ranh giới: mọi thứ phía trên KHÔNG dùng pygame. `python <tệp> --console` dừng ngay tại đây.
# ======================================================================================================
if __name__ == "__main__" and "--console" in sys.argv:
    console_demo()
    raise SystemExit(0)


# ======================================================================================================
# PHẦN 2  GIAO DIỆN (pygame): chỉ vẽ và nhận phím / chuột. Mọi việc "làm gì" gọi sang PHẦN 1.
# ======================================================================================================
try:
    import pygame
except ImportError:
    _stop("Chưa cài thư viện pygame. Mở cửa sổ dòng lệnh và chạy:\n\n    pip install pygame\n\n"
          "(nếu báo không có pip: python -m pip install pygame), rồi chạy lại.")


# ------------------------------------------------------------------------------------------------------
# 2.1  BẢNG MÀU
# ------------------------------------------------------------------------------------------------------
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

ACCENT = (240, 140, 230)        # màu chủ đạo của DLS (hồng tím)
INK_ON_ACCENT = (10, 22, 30)    # màu chữ đặt trên nền ACCENT
DIM_BORDER = (70, 82, 112)      # viền của thẻ không nổi bật
LAMP_OFF = (84, 96, 120)

LEVEL_COLOR = {"ok": GREEN, "warn": ORANGE, "error": RED}      # mức của một lời kiểm tra -> màu


# ------------------------------------------------------------------------------------------------------
# 2.2  BỘ VẼ NHỎ (chữ, khung, nút, tô màu mã nguồn)
# ------------------------------------------------------------------------------------------------------
SC = 1.0                # tỉ lệ cửa sổ hiện tại so với hệ thiết kế
_CACHES = []


def enable_dpi_awareness():
    """Windows: tắt co giãn tự động của hệ điều hành để chữ không bị mờ."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def register_cache(cache):
    """Đăng ký một dict lưu hình đã vẽ sẵn; kit sẽ xóa nó mỗi khi đổi tỉ lệ cửa sổ."""
    _CACHES.append(cache)
    return cache


def set_scale(value):
    global SC
    SC = value
    for cache in _CACHES:
        cache.clear()


# ---------- toán màu và chuyển động mượt ----------

def sm(v, target, k, dt):
    """Đưa v tới gần target một cách mượt (k càng lớn càng nhanh)."""
    return v + (target - v) * (1 - math.exp(-k * dt))


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


# ---------- vẽ hình ----------

def _p(a):
    return (a[0] * SC, a[1] * SC)


def _r(r):
    x, y, w, h = r
    return pygame.Rect(round(x * SC), round(y * SC), max(1, round(w * SC)), max(1, round(h * SC)))


def _w(w):
    return 0 if w == 0 else max(1, round(w * SC))


def px_rect(rect):
    """Rect trong hệ thiết kế -> Rect theo pixel thật của canvas."""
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
    """Đa giác nửa trong suốt."""
    pp = [_p(q) for q in pts]
    xs, ys = [q[0] for q in pp], [q[1] for q in pp]
    x0, y0 = int(min(xs)) - 2, int(min(ys)) - 2
    w, h = int(max(xs)) - x0 + 4, int(max(ys)) - y0 + 4
    tmp = pygame.Surface((max(2, w), max(2, h)), pygame.SRCALPHA)
    pygame.draw.polygon(tmp, rgba, [(q[0] - x0, q[1] - y0) for q in pp])
    dst.blit(tmp, (x0, y0))


def setclip(dst, rect):
    dst.set_clip(_r(rect))


# ---------- chữ ----------

_FONTS = {}


def font(name, size, bold=False):
    px = max(6, round(size * SC))
    return pfont(name, px, bold)


def pfont(name, px, bold=False):
    """Phông theo cỡ pixel thật (không nhân với SC)."""
    key = (name, px, bold)
    if key not in _FONTS:
        _FONTS[key] = pygame.font.SysFont(name, px, bold=bold)
    return _FONTS[key]


def tw(f, s):
    """Chiều rộng của chuỗi s, tính theo hệ thiết kế."""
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


# ---------- khung và nút ----------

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


# ---------- khung mã nguồn: tô màu từ khóa ----------

_TOKEN = re.compile(r"(?P<kw>\b(?:def|if|for|while|not|in|return|and|elif|is)\b)|(?P<fn>\b[A-Za-z_]\w*(?=\())|"
                    r"(?P<lit>\b(?:False|True|None)\b)|(?P<str>\"[^\"]*\")")
_TOKEN_COLOR = {"kw": (255, 130, 170), "fn": (110, 200, 255), "lit": (255, 190, 110), "str": (160, 230, 150)}
_PLAIN = (214, 222, 240)


def _halve_indent(line):
    """Dòng code hiển thị thụt lề bằng một nửa cho gọn."""
    lead = len(line) - len(line.lstrip())
    return " " * (lead // 2) + line.lstrip()


def render_code_lines(code, avail_w, size):
    """Vẽ sẵn từng dòng code thành hai hình: sáng (dòng đang chạy) và tối. Chữ tự thu nhỏ nếu dòng dài nhất không vừa."""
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
    return out


# ------------------------------------------------------------------------------------------------------
# 2.3  KHUNG MÀN HÌNH CHUNG
# ------------------------------------------------------------------------------------------------------
# DLSScreen vẽ phần khung giống nhau của mọi bài toán:
#   đầu trang         tên thuật toán + giới hạn đang dùng, các ô số liệu (Đã thăm, Cutoff, Độ sâu, Nút sinh ra), đích
#   khung mã nguồn    mã nguồn thật của recursive_dls và DLS, dòng đang chạy sáng lên, lời giải thích bên dưới
#   bảng node         mỗi nút một thẻ, xếp theo độ sâu, góc thẻ ghi limit còn lại của lời gọi cho nút đó
#   CALL STACK        ngăn xếp lời gọi đệ quy: nút gốc ở đáy (trái), lời gọi đang chạy ở đỉnh (phải)
#   CUTOFF            các nút bị cắt vì hết giới hạn (limit == 0)
#   thanh điều khiển  Phát / Tiếp / Lùi / Giới hạn − + / bài mẫu / Tự đặt / Ngẫu nhiên / Chạy lời giải
# Mọi việc "làm gì" nằm ở self.session (DLSSession, phần 1.4). Lớp này chỉ gọi session rồi vẽ kết quả.
# Lớp con (mục 2.5) bổ sung phần vẽ riêng của bài toán qua các hàm "HOOK".

# ----- màu và chữ theo "phán quyết" của lời gọi đang chạy -----
VERDICT_COLOR = {None: CYAN, "goal": GOLD, "limit": RED, "call": CYAN, "cutoff": ORANGE, "failure": MUTED, "found": GOLD}
VERDICT_TEXT = {"goal": "ĐÍCH!", "limit": "Hết giới hạn → cutoff", "call": "Gọi đệ quy xuống nút con",
                "cutoff": "Nhánh con: cutoff", "failure": "Nhánh con: failure", "found": "Có lời giải → trả lên"}
GATE_ON = (GOLD, RED)           # màu đèn khi điều kiện ĐÚNG: is_goal (vàng), limit == 0 (đỏ); SAI thì xanh lá

# ----- kiểu thẻ trong bảng node theo trạng thái của nút (xem DLSSession.node_status): (màu viền, độ dày, độ đậm) -----
NODE_STYLE = {"path": (GOLD, 3, 1.0), "current": (ORANGE, 3, 1.0), "stack": (BLUE, 2, 1.0), "limit": (RED, 2, 0.55),
              "done": (DIM_BORDER, 1, 0.55), "other": (DIM_BORDER, 1, 1.0)}

# ----- hai cỡ của khối "hai đèn + biểu ngữ phán quyết" -----
VERDICT_ROOMY = dict(row_h=28, lamp_o=11, lamp_i=8, label_fs=13, tag_fs=15, label_x=46, tag_dx=18, bw=260, bh=34, bdy=62, banner_fs=17)
VERDICT_COMPACT = dict(row_h=22, lamp_o=9, lamp_i=6, label_fs=12, tag_fs=13, label_x=44, tag_dx=16, bw=240, bh=28, bdy=48, banner_fs=15)


class Layout:
    """Vị trí các khung trên màn hình (toạ độ hệ thiết kế). Mỗi app tự khai báo một bộ."""

    def __init__(self, **kw):
        self.q_x = 150              # x bắt đầu của hàng thẻ trong CALL STACK và CUTOFF
        self.__dict__.update(kw)


class Metrics:
    """Kích thước thẻ trong từng khung. Cố định với 8-puzzle, đổi theo số phòng với robot hút bụi."""

    def __init__(self, cell, q, e):
        self.cell_w, self.cell_h, self.cell_gap, self.section_gap = cell    # thẻ trong bảng node
        self.q_w, self.q_h, self.q_pitch, self.q_max = q                    # thẻ trong CALL STACK (rộng, cao, bước, tối đa)
        self.e_w, self.e_h, self.e_pitch, self.e_max = e                    # thẻ trong CUTOFF


class DLSScreen:
    LAYOUT = None
    CAPTION = ""
    SUBTITLE = ""
    TABLE_TITLE = ""
    VERDICT_STYLE = VERDICT_ROOMY

    # =====================================================================
    # HOOK: mỗi app bài toán ghi đè các hàm này
    # =====================================================================
    def build_metrics(self):
        """Trả về Metrics theo bài đang nạp."""
        raise NotImplementedError

    def draw_card(self, s, state, cx, cy, w, h, scale, alpha):
        """Vẽ một trạng thái thành thẻ nhỏ (dùng trong bảng node, CALL STACK, CUTOFF). Trả về Rect đã vẽ."""
        raise NotImplementedError

    def anchors(self):
        """Hai điểm mà thẻ bay tới / bay ra: {"child": (x, y), "node": (x, y)}."""
        raise NotImplementedError

    def draw_goal(self, s, x):
        """Vẽ đích ở đầu trang, bên trái ô số liệu đầu tiên (x là mép trái của dải ô số liệu)."""
        raise NotImplementedError

    def draw_side(self, s, ev, p):
        """Vẽ khung bên phải: nút đang xét, nút con, hai đèn kiểm tra."""
        raise NotImplementedError

    def draw_stage(self, s, ev, p):
        """Vẽ phần minh họa lớn (ngôi nhà của robot). 8-puzzle không dùng."""

    def update_stage(self, dt, ev):
        """Cập nhật hiệu ứng chuyển động của bàn cờ / ngôi nhà theo sự kiện hiện tại."""

    def on_loaded(self):
        """Gọi sau mỗi lần nạp bài mới."""

    def on_rescale(self):
        """Gọi khi đổi kích thước cửa sổ (xóa các hình đã vẽ sẵn)."""

    def open_editor(self):
        """Mở hộp thoại tự đặt: tạo một dialog và gán vào self.dialog."""
        raise NotImplementedError

    # =====================================================================
    # Khởi tạo
    # =====================================================================
    def __init__(self, session):
        pygame.init()
        L = self.LAYOUT
        info = pygame.display.get_desktop_sizes()[0]
        sc = 0.82 * min((info[0] - 40) / L.W, (info[1] - 110) / L.H)
        self.win = pygame.display.set_mode((int(L.W * sc), int(L.H * sc)), pygame.RESIZABLE)
        pygame.display.set_caption(self.CAPTION)
        self.session = session
        self.canvas = None
        self.fullscreen, self.win_size = False, self.win.get_size()
        self.clock = pygame.time.Clock()
        self.mouse = (0, 0)
        self.toast = ("", 0.0)
        self.dialog = None                      # hộp thoại đang mở (nếu có)
        self.cap_text, self.cap_age = "", 0.0
        self.bar_y = L.code.y + 36.0
        self.speed_x = self.limit_label_x = self.limit_x = 0
        self.buttons = self.build_buttons()
        self.apply_scale()
        self.reload_view()
        self.show_notice()

    def build_buttons(self):
        L, y, buttons, bx = self.LAYOUT, self.LAYOUT.btn_y, [], 12
        for w, label, key in [(74, "Về đầu", "reset"), (60, "Lùi", "back"), (86, "Phát", "play"), (64, "Tiếp", "next"),
                              (92, "Node kế", "node"), (36, "−", "slow"), (36, "+", "fast")]:
            buttons.append(Button((bx, y, w, 40), label, key))
            bx += w + 6
            if key == "slow":
                self.speed_x = bx - 4           # chỗ ghi "x1", "x2"... giữa hai nút − và +
                bx += 50
        self.limit_label_x = bx + 10            # chữ "Giới hạn", rồi nút −, con số, nút +
        bx += 72
        buttons.append(Button((bx, y, 36, 40), "−", "lim_down"))
        self.limit_x = bx + 36 + 22
        bx += 36 + 44
        buttons.append(Button((bx, y, 36, 40), "+", "lim_up"))
        bx += 36 + 14
        for i, preset in enumerate(self.session.presets):
            buttons.append(Button((bx, y, L.preset_w, 40), preset[0], f"p{i}"))
            bx += L.preset_w + 6
        bx += 4
        w_edit, w_rand, w_replay = L.tools
        buttons.append(Button((bx, y, w_edit, 40), "Tự đặt", "edit"))
        buttons.append(Button((bx + w_edit + 6, y, w_rand, 40), "Ngẫu nhiên", "rand"))
        replay = Button((bx + w_edit + w_rand + 12, y, w_replay, 40), "Chạy lời giải", "replay")
        replay.font_size = 15
        buttons.append(replay)
        return buttons

    def apply_scale(self):
        L = self.LAYOUT
        ww, wh = self.win.get_size()
        sc = max(0.3, min(ww / L.W, wh / L.H))
        if self.canvas is not None and abs(sc - SC) < 0.003 and self.canvas.get_size() == (round(L.W * SC), round(L.H * SC)):
            return
        set_scale(sc)
        self.canvas = pygame.Surface((round(L.W * sc), round(L.H * sc)))
        self.code_lines = render_code_lines(self.session.code, L.code.w - 60, L.code_size)
        self.on_rescale()

    def reload_view(self):
        """Gọi mỗi khi session nạp bài mới: đặt lại các hiệu ứng."""
        self.M = self.build_metrics()
        self.anim_tab, self.anim_q, self.anim_e = {}, {}, {}      # vị trí đang bay của thẻ trong 3 khung
        self.scroll = 0.0
        self.lamps = [[70, 80, 100], [70, 80, 100]]
        self.banner_key, self.banner_age = None, 1.0
        self.layout_tn = -1
        self.on_loaded()

    @property
    def ev(self):
        return self.session.ev

    # =====================================================================
    # Nhận lệnh từ nút bấm / phím
    # =====================================================================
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
        elif key in ("lim_down", "lim_up"):
            ss.stop_replay()
            if ss.change_limit(-1 if key == "lim_down" else 1):
                self.reload_view()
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
        """Hộp thoại gọi khi bấm Áp dụng."""
        self.session.load_custom(init, goal)
        self.reload_view()
        self.show_notice()

    def show_notice(self):
        notice = self.session.pop_notice()
        if notice:
            self.toast = (notice, 3.5)

    # =====================================================================
    # Cập nhật hiệu ứng mỗi khung hình
    # =====================================================================
    def update(self, dt):
        ss, L = self.session, self.LAYOUT
        self.toast = (self.toast[0], max(0.0, self.toast[1] - dt))
        ss.update(dt)
        ev = ss.ev
        self.update_stage(dt, ev)
        for k in range(2):                                  # hai đèn kiểm tra đổi màu mượt
            g = ev["gate"][k]
            tgt = LAMP_OFF if g is None else (GATE_ON[k] if g else GREEN)
            self.lamps[k] = [sm(self.lamps[k][j], tgt[j], 12, dt) for j in range(3)]
        key = (ev["verdict"], ev["child"][2] if ev["child"] else None, len(ev["stack"]))
        if key != self.banner_key:
            self.banner_key, self.banner_age = key, 0.0
        self.banner_age += dt
        if ev["cap"] != self.cap_text:
            self.cap_text, self.cap_age = ev["cap"], 0.0
        self.cap_age += dt
        self.bar_y = sm(self.bar_y, L.code.y + 36 + ev["line"] * L.line_h, 30, dt)
        self.update_table(dt, ev)
        self.update_stack(dt, ev)
        self.update_cutoffs(dt, ev)

    def table_layout(self, tn):
        """Xếp các nút theo độ sâu: trả về (vị trí từng nút, tiêu đề từng độ sâu, tổng chiều cao)."""
        M, nodes = self.M, self.session.rec.nodes
        cols = max(1, int((self.LAYOUT.tab.w - 28 + M.cell_gap) // (M.cell_w + M.cell_gap)))
        by_depth = {}
        for eid in range(tn):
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
        tn = ev["tn"]
        if tn != self.layout_tn:
            self.tpos, self.theads, self.ttotal = self.table_layout(tn)
            self.layout_tn = tn
        view_h = tab.h - 48
        focus = ev["node_eid"] if ev["node_eid"] is not None else (tn - 1 if tn else None)
        if ev["child_eid"] is not None and ev["child_eid"] < tn:
            focus = ev["child_eid"]
        if focus is not None and focus in self.tpos:                    # cuộn bảng tới nút đang xét
            tgt = self.tpos[focus][1] - view_h * 0.4
            self.scroll = sm(self.scroll, max(0, min(tgt, max(0, self.ttotal - view_h))), 5, dt)
        cb = self.anchors()["child"]
        for eid in list(self.anim_tab):
            if eid >= tn:
                del self.anim_tab[eid]
        for eid, (x, y) in self.tpos.items():
            a = self.anim_tab.get(eid)
            if a is None:                                               # nút mới bay ra từ ô "child"
                a = self.anim_tab[eid] = [cb[0] - tab.x - M.cell_w / 2, cb[1] - tab.y - 36 + self.scroll - M.cell_h / 2, 0.35, 0.0]
            a[0], a[1] = sm(a[0], x, 7, dt), sm(a[1], y, 7, dt)
            a[2], a[3] = sm(a[2], 1.0, 7, dt), sm(a[3], 1.0, 9, dt)

    def update_stack(self, dt, ev):
        L, M = self.LAYOUT, self.M
        st, cb = ev["stack"], self.anchors()["child"]
        start = max(0, len(st) - M.q_max)                               # ngăn xếp dài quá thì chỉ hiện phần đỉnh
        for eid in list(self.anim_q):
            if eid >= ev["tn"]:
                del self.anim_q[eid]
        for i, eid in enumerate(st):                                    # lời gọi mới: thẻ bay từ ô "child" lên đỉnh ngăn xếp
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
        for eid, a in self.anim_q.items():                              # lời gọi kết thúc: thẻ bay lên rồi mờ dần
            if eid not in st:
                a[4] = True
                a[1] = sm(a[1], L.q_y + 20, 7, dt)
                a[2], a[3] = sm(a[2], 0.7, 7, dt), sm(a[3], 0.0, 9, dt)
                if a[3] < 0.03:
                    gone.append(eid)
        for eid in gone:
            del self.anim_q[eid]

    def update_cutoffs(self, dt, ev):
        L, M = self.LAYOUT, self.M
        cut, nb = self.session.rec.cutoffs[:ev["nc"]], self.anchors()["node"]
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

    # =====================================================================
    # Vẽ
    # =====================================================================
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
        self.draw_stack(s, ev, p)
        self.draw_cutoffs(s, ev)
        self.draw_controls(s)
        if self.toast[1] > 0:
            a = min(1.0, self.toast[1] / 0.5)
            f = font("segoeui", 13)
            r = pygame.Rect(0, 0, min(L.tab.w - 24, 600), 34)
            r.midbottom = (L.tab.centerx, L.tab.bottom - 12)
            G.rect(s, (60, 40, 18), r, border_radius=17)
            G.rect(s, ORANGE, r, 2, border_radius=17)
            lines = wrap(self.toast[0], f, r.w - 24)
            if len(lines) > 1:                                          # câu dài: nới khung lên hai dòng
                r.h, r.bottom = 48, L.tab.bottom - 12
                G.rect(s, (60, 40, 18), r, border_radius=17)
                G.rect(s, ORANGE, r, 2, border_radius=17)
            for k, line in enumerate(lines[:2]):
                text(s, line, f, ORANGE, (r.centerx, r.centery + (k - (min(2, len(lines)) - 1) / 2) * 17), "center", alpha=a)
        if self.dialog:
            self.dialog.draw(s, self.mouse)

    def limit_badge(self, s, r, value):
        """Huy hiệu tròn nhỏ ghi limit còn lại ở góc trên bên phải một thẻ."""
        if value is None:
            return
        f = font("segoeui", 11, True)
        w = max(17, tw(f, str(value)) + 9)
        box = pygame.Rect(round(r.right - w + 5), round(r.y - 7), round(w), 15)
        G.rect(s, RED if value == 0 else ACCENT, box, border_radius=7)
        text(s, str(value), f, (16, 14, 30), box.center, "center")

    def draw_header(self, s, ev):
        L, ss = self.LAYOUT, self.session
        info = ss.info
        text(s, info["full"], font("segoeui", 28, True), ACCENT, (16, 10))
        text(s, self.SUBTITLE, font("segoeui", 15), MUTED, (18, 50))
        chips = [("Đã thăm", ev["nv"], ORANGE), ("Cutoff", ev["nc"], RED),
                 ("Độ sâu", ev["node_depth"], BLUE), ("Nút sinh ra", ev["tn"], CYAN)]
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
        cont = pygame.Rect(494, 10, 282, 64)                    # thẻ ghi tên thuật toán đang chạy và giới hạn độ sâu
        G.rect(s, (16, 21, 34), cont, border_radius=18)
        G.rect(s, PANEL_L, cont, 1, border_radius=18)
        pill = pygame.Rect(500, 16, 270, 52)
        G.rect(s, shade(ACCENT, 0.35), pill.inflate(8, 8), border_radius=18)
        G.rect(s, ACCENT, pill, border_radius=14)
        text(s, info["name"], font("segoeui", 26, True), INK_ON_ACCENT, (pill.x + 18, pill.centery), "midleft")
        text(s, info["l1"], font("segoeui", 13, True), INK_ON_ACCENT, (pill.x + 90, pill.centery - 9), "midleft")
        text(s, f"{info['l2']} · limit = {ss.limit}", font("segoeui", 12), INK_ON_ACCENT, (pill.x + 90, pill.centery + 9), "midleft")

    def draw_code(self, s, ev):
        L, rect = self.LAYOUT, self.LAYOUT.code
        panel(s, rect, f"mã nguồn  {self.session.info['name']}(problem, limit)", ACCENT)
        G.rect(s, shade(ACCENT, 0.6), rect, 2, border_radius=14)
        top = rect.y + 36
        G.rect(s, (24, 32, 52), (rect.x + 8, self.bar_y, rect.w - 16, L.line_h), border_radius=6)     # thanh sáng ở dòng đang chạy
        glow = pygame.Surface((round((rect.w - 16) * SC), round(L.line_h * SC)), pygame.SRCALPHA)
        glow.fill((*ACCENT, 40))
        s.blit(glow, (round((rect.x + 8) * SC), round(self.bar_y * SC)))
        G.rect(s, ACCENT, (rect.x + 8, self.bar_y, 4, L.line_h), border_radius=2)
        f = font("consolas", 13)
        code = self.session.code
        for i, (bright, dim) in enumerate(self.code_lines):
            y = top + i * L.line_h
            active = i == ev["line"]
            if code[i].strip():                                         # dòng trống giữa hai hàm: không ghi số
                text(s, str(i + 1), f, ACCENT if active else (70, 82, 110), (rect.x + 34, y + 4), "topright")
            s.blit(bright if active else dim, (round((rect.x + 46) * SC), round((y - 2) * SC)))
        text(s, f"dòng {ev['line'] + 1} · sự kiện {self.session.player.i + 1}/{len(self.session.player.events)}",
             font("segoeui", 13), MUTED, (rect.right - 14, rect.y + 12), "topright")
        cap = pygame.Rect(rect.x + 10, rect.bottom - 72, rect.w - 20, 62)                             # câu giải thích dòng đang chạy
        G.rect(s, (14, 20, 34), cap, border_radius=10)
        G.rect(s, PANEL_L, cap, 1, border_radius=10)
        a = min(1.0, self.cap_age / 0.25)
        fc = font("segoeui", 15)
        for k, line in enumerate(wrap(self.cap_text, fc, cap.w - 24)[:3]):
            text(s, line, fc, TEXT, (cap.x + 12, cap.y + 7 + k * 17), alpha=a)

    def draw_table(self, s, ev, p):
        tab, M, ss = self.LAYOUT.tab, self.M, self.session
        panel(s, tab, self.TABLE_TITLE, GOLD)
        view = pygame.Rect(tab.x + 6, tab.y + 36, tab.w - 12, tab.h - 44)
        clip = s.get_clip()
        setclip(s, view)
        oy = tab.y + 36 - self.scroll
        for d, y, n in self.theads:                                     # tiêu đề từng độ sâu
            yy = oy + y
            if view.y - 30 < yy < view.bottom:
                text(s, f"Độ sâu {d}", font("segoeui", 14, True), GOLD, (tab.x + 18, yy + 2))
                text(s, f"{n} nút", font("segoeui", 13), MUTED, (tab.right - 22, yy + 3), "topright")
                G.line(s, PANEL_L, (tab.x + 14, yy + 21), (tab.right - 14, yy + 21))
        nodes = ss.rec.nodes
        pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 220)
        order = sorted(self.anim_tab, key=lambda e: (e == ev["node_eid"], e in ev["path"]))      # nút đang xét và đường lời giải vẽ sau cùng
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
            G.rect(s, col, r.inflate(2, 2), bw, border_radius=8)
            self.limit_badge(s, r, nodes[eid]["limit"])
        if len(ev["stack"]) > 1:                                        # nối các nút trên ngăn xếp lời gọi (đường đang đi xuống)
            pts = [(tab.x + self.anim_tab[e][0] + M.cell_w / 2, oy + self.anim_tab[e][1] + M.cell_h / 2)
                   for e in ev["stack"] if e in self.anim_tab]
            if len(pts) > 1:
                G.lines(s, shade(ORANGE, 0.7), False, pts, 2)
        if ev["path"]:                                                  # đường lời giải
            pts = [(tab.x + self.anim_tab[e][0] + M.cell_w / 2, oy + self.anim_tab[e][1] + M.cell_h / 2)
                   for e in ev["path"] if e in self.anim_tab]
            if len(pts) > 1:
                t = min(1.0, p * 1.3 if ev["kind"] == "done" else 1.0)
                n = max(1, int(t * (len(pts) - 1)))
                G.lines(s, GOLD, False, pts[:n + 1], 4)
                for q in pts[:n + 1]:
                    G.circle(s, GOLD, q, 5)
        s.set_clip(clip)
        if self.ttotal > view.h:                                        # thanh cuộn
            th = max(30, view.h * view.h / self.ttotal)
            ty = view.y + (view.h - th) * (self.scroll / max(1, self.ttotal - view.h))
            G.rect(s, PANEL_L, (tab.right - 8, ty, 4, th), border_radius=2)

    def draw_stack(self, s, ev, p):
        L, M, nodes = self.LAYOUT, self.M, self.session.rec.nodes
        rect = pygame.Rect(12, L.q_y, L.W - 24, 100)
        panel(s, rect)
        G.rect(s, shade(ACCENT, 0.6), rect, 2, border_radius=14)
        text(s, "CALL STACK", font("segoeui", 15, True), ACCENT, (26, L.q_y + 18))
        text(s, "lời gọi đệ quy", font("segoeui", 13), MUTED, (26, L.q_y + 40))
        text(s, f"{len(ev['stack'])} lời gọi", font("segoeui", 13), MUTED, (26, L.q_y + 62))
        belt = pygame.Rect(L.q_x - 8, L.q_y + 28, M.q_max * M.q_pitch + 2, 64)
        G.rect(s, (14, 20, 34), belt, border_radius=10)
        text(s, "ĐÁY: nút gốc (DLS gọi)", font("segoeui", 12, True), GREEN, (belt.x + 4, L.q_y + 8), "topleft")
        text(s, "mỗi lời gọi xuống sâu một bậc, limit giảm 1 (số ở góc thẻ)", font("segoeui", 12), MUTED,
             (belt.right - 4, L.q_y + 8), "topright")
        clip = s.get_clip()
        setclip(s, belt.inflate(-4, 8))
        top = ev["stack"][-1] if ev["stack"] else None
        for eid, (x, y, sc, al, leaving) in sorted(self.anim_q.items(), key=lambda t: t[1][4]):
            r = self.draw_card(s, nodes[eid]["state"], x, y, M.q_w, M.q_h, sc, al)
            if not leaving:
                G.rect(s, ORANGE if eid == top else BLUE, r.inflate(2, 2), 3 if eid == top else 2, border_radius=8)
                self.limit_badge(s, r, nodes[eid]["limit"])
        s.set_clip(clip)
        if top is not None and top in self.anim_q:                      # mũi tên "ĐỈNH" trên lời gọi đang chạy
            x = self.anim_q[top][0]
            G.polygon(s, ORANGE, [(x - 7, L.q_y + 22), (x + 7, L.q_y + 22), (x, L.q_y + 30)])
        extra = len(ev["stack"]) - M.q_max
        if extra > 0:
            text(s, f"+{extra}", font("segoeui", 15, True), MUTED, (belt.right + 4, L.q_y + 48))

    def draw_cutoffs(self, s, ev):
        L, M, nodes = self.LAYOUT, self.M, self.session.rec.nodes
        rect = pygame.Rect(12, L.e_y, L.W - 24, 72)
        panel(s, rect)
        text(s, "CUTOFF", font("segoeui", 15, True), RED, (26, L.e_y + 10))
        text(s, "hết giới hạn", font("segoeui", 13), MUTED, (26, L.e_y + 31))
        text(s, f"{ev['nc']} nút", font("segoeui", 13), MUTED, (26, L.e_y + 49))
        clip = s.get_clip()
        setclip(s, pygame.Rect(L.q_x - 8, L.e_y + 4, L.W - L.q_x - 12, 64))
        for eid, (x, y, sc, al) in self.anim_e.items():
            r = self.draw_card(s, nodes[eid]["state"], x, y, M.e_w, M.e_h, sc, al * 0.9)
            G.rect(s, shade(RED, 0.7), r, 1, border_radius=6)
        s.set_clip(clip)

    def draw_controls(self, s):
        L, ss = self.LAYOUT, self.session
        player = ss.player
        bar = pygame.Rect(12, L.bar_y, L.W - 24, 6)                     # thanh tiến độ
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
        text(s, f"x{player.speed:g}", font("segoeui", 17, True), ACCENT, (self.speed_x + 4, L.btn_y + 20), "midleft")
        text(s, "Giới hạn", font("segoeui", 14, True), MUTED, (self.limit_label_x, L.btn_y + 20), "midleft")
        text(s, str(ss.limit), font("segoeui", 22, True), ACCENT, (self.limit_x, L.btn_y + 20), "center")

    # ---------- khối dùng chung cho khung bên phải ----------
    def draw_verdict(self, s, area, y, ev, p):
        """Hai đèn kiểm tra (nhãn lấy từ DLS_INFO ở mục 1.3) và biểu ngữ kết luận ("ĐÍCH!", "Hết giới hạn → cutoff", ...)."""
        v = self.VERDICT_STYLE
        for k, label in enumerate(self.session.info["gates"]):
            yy = y + k * v["row_h"]
            col = tuple(int(c) for c in self.lamps[k])
            G.circle(s, shade(col, 0.4), (area.x + 26, yy + v["lamp_o"]), v["lamp_o"])
            G.circle(s, col, (area.x + 26, yy + v["lamp_o"]), v["lamp_i"])
            text(s, label, font("consolas", v["label_fs"]), TEXT, (area.x + v["label_x"], yy + 3))
            g = ev["gate"][k]
            text(s, "?" if g is None else ("ĐÚNG" if g else "SAI"), font("segoeui", v["tag_fs"], True), col,
                 (area.right - v["tag_dx"], yy + 1), "topright")
        vb = ev["verdict"]
        if vb:
            col = VERDICT_COLOR[vb]
            ease = 1 - (1 - min(1.0, self.banner_age / 0.3)) ** 3
            r = pygame.Rect(0, 0, int(v["bw"] * (0.6 + 0.4 * ease)), v["bh"])
            r.midtop = (area.centerx, y + v["bdy"])
            G.rect(s, shade(col, 0.28), r, border_radius=v["bh"] // 2)
            G.rect(s, col, r, 2, border_radius=v["bh"] // 2)
            text(s, VERDICT_TEXT[vb], font("segoeui", v["banner_fs"], True), col, r.center, "center", alpha=ease)

    def flash_duplicate(self, s, rect, p):
        """Nhấp nháy đỏ lên thẻ nút con khi nhánh của nó trả về cutoff / failure."""
        flash = pygame.Surface((round(rect.w * SC), round(rect.h * SC)), pygame.SRCALPHA)
        flash.fill((255, 98, 112, int(70 * (0.5 + 0.5 * math.sin(p * 12)))))
        s.blit(flash, (round(rect.x * SC), round(rect.y * SC)))

    # =====================================================================
    # Vòng lặp chính: nhận phím / chuột rồi gọi press()
    # =====================================================================
    def to_canvas(self, pos):
        L = self.LAYOUT
        ww, wh = self.win.get_size()
        sc = min(ww / L.W, wh / L.H)
        ox, oy = (ww - L.W * sc) / 2, (wh - L.H * sc) / 2
        return ((pos[0] - ox) / sc, (pos[1] - oy) / sc)

    def handle_key(self, k):
        keys = {pygame.K_SPACE: "play", pygame.K_RIGHT: "next", pygame.K_LEFT: "back", pygame.K_n: "node", pygame.K_r: "reset",
                pygame.K_UP: "fast", pygame.K_DOWN: "slow", pygame.K_g: "rand", pygame.K_t: "edit", pygame.K_v: "replay",
                pygame.K_LEFTBRACKET: "lim_down", pygame.K_RIGHTBRACKET: "lim_up",
                pygame.K_KP_MINUS: "lim_down", pygame.K_KP_PLUS: "lim_up"}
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
        for b in self.buttons:
            if b.rect.collidepoint(m):
                self.press(b.key)
                return
        if L.bar_y - 6 <= m[1] <= L.bar_y + 12 and 12 <= m[0] <= L.W - 12:                    # bấm lên thanh tiến độ để tua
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


# ------------------------------------------------------------------------------------------------------
# 2.4  HÌNH VẼ RIÊNG CỦA 8-PUZZLE: bàn cờ
# ------------------------------------------------------------------------------------------------------
TILE_COL = {1: (239, 122, 122), 2: (240, 170, 110), 3: (240, 214, 110), 4: (150, 215, 120),
            5: (100, 210, 190), 6: (100, 170, 240), 7: (150, 130, 240), 8: (210, 130, 220)}

_MINI = register_cache({})


def mini_surface(state, size):
    ps = max(6, round(size * SC))
    key = (state, ps)
    if key in _MINI:
        return _MINI[key]
    s = pygame.Surface((ps, ps), pygame.SRCALPHA)
    pygame.draw.rect(s, (26, 33, 52), (0, 0, ps, ps), border_radius=max(4, ps // 7))
    pad, gap = max(2, ps // 12), max(1, ps // 26)
    ts = (ps - 2 * pad - 2 * gap) // 3
    f = pfont("segoeui", max(8, int(ts * 0.78)), True)
    for i, v in enumerate(flat(state)):
        r, c = divmod(i, 3)
        rect = pygame.Rect(pad + c * (ts + gap), pad + r * (ts + gap), ts, ts)
        if v == 0:
            pygame.draw.rect(s, (12, 16, 26), rect, border_radius=3)
        else:
            pygame.draw.rect(s, TILE_COL[v], rect, border_radius=3)
            t = f.render(str(v), True, (26, 26, 40))
            s.blit(t, t.get_rect(center=rect.center))
    _MINI[key] = s
    return s


def blit_board(dst, state, cx, cy, size, scale=1.0, alpha=1.0):
    """Vẽ bàn cờ `state` (3x3) thành hình vuông cạnh `size` tâm (cx, cy). Trả về Rect đã vẽ."""
    img = mini_surface(state, size)
    owned = False
    if abs(scale - 1) > 0.02:
        n = max(2, int(img.get_width() * scale))
        img = pygame.transform.smoothscale(img, (n, n))
        owned = True
    if alpha < 0.98:
        if not owned:
            img = img.copy()
        img.set_alpha(int(255 * max(0, alpha)))
    dst.blit(img, img.get_rect(center=(round(cx * SC), round(cy * SC))))
    half = size * (scale if owned else 1.0) / 2
    return pygame.Rect(round(cx - half), round(cy - half), round(half * 2), round(half * 2))


class BigBoard:
    def __init__(self, x, y, size=132):
        self.x, self.y, self.size = x, y, size
        self.ts = (size - 8 * 2) // 3 - 2
        self.state = None           # 9 ô
        self.pos = {}               # số -> vị trí đang trượt của ô đó
        self.alpha = 1.0

    def slot(self, i):
        r, c = divmod(i, 3)
        step = self.ts + 4
        return 8 + c * step, 8 + r * step

    def set_state(self, state, copy_from=None):
        """Đổi sang bàn cờ mới; ô nào đã có vị trí thì trượt từ vị trí đó (copy_from: mượn vị trí từ bàn khác)."""
        state = flat(state)
        self.state = state
        if copy_from is not None:
            for v, p in copy_from.pos.items():
                self.pos[v] = list(p)
        for i, v in enumerate(state):
            if v and v not in self.pos:
                self.pos[v] = list(self.slot(i))

    def clear(self):
        self.state, self.pos = None, {}

    def snap(self):
        """Đặt ngay mọi ô về đúng chỗ (không trượt)."""
        if self.state:
            for i, v in enumerate(self.state):
                if v:
                    self.pos[v] = list(self.slot(i))

    def update(self, dt):
        if not self.state:
            return
        for i, v in enumerate(self.state):
            if v:
                tx, ty = self.slot(i)
                p = self.pos[v]
                p[0], p[1] = sm(p[0], tx, 10, dt), sm(p[1], ty, 10, dt)

    @property
    def center(self):
        return (self.x + self.size / 2, self.y + self.size / 2)

    def draw(self, dst, border, alpha=1.0):
        s = pygame.Surface((round(self.size * SC), round(self.size * SC)), pygame.SRCALPHA)
        G.rect(s, (24, 30, 48), (0, 0, self.size, self.size), border_radius=12)
        for i in range(9):
            sx, sy = self.slot(i)
            G.rect(s, (14, 18, 30), (sx, sy, self.ts, self.ts), border_radius=8)
        if self.state:
            f = font("segoeui", 26, True)
            for i, v in enumerate(self.state):
                if not v:
                    continue
                px, py = self.pos[v]
                tx, ty = self.slot(i)
                moving = min(1.0, math.hypot(px - tx, py - ty) / 20)           # ô đang trượt thì nổi lên một chút
                if moving > 0.05:
                    G.rect(s, (0, 0, 0, 90), (px + 2, py + 5, self.ts, self.ts), border_radius=8)
                G.rect(s, TILE_COL[v], (px, py - 2 * moving, self.ts, self.ts), border_radius=8)
                t = f.render(str(v), True, (26, 26, 40))
                s.blit(t, t.get_rect(center=(round((px + self.ts / 2) * SC), round((py + self.ts / 2 - 2 * moving) * SC))))
        G.rect(s, border, (0, 0, self.size, self.size), 3, border_radius=12)
        if alpha < 0.98:
            s.set_alpha(int(255 * alpha))
        dst.blit(s, (round(self.x * SC), round(self.y * SC)))


# ------------------------------------------------------------------------------------------------------
# 2.5  MÀN HÌNH 8-PUZZLE VÀ HỘP THOẠI TỰ ĐẶT
# ------------------------------------------------------------------------------------------------------
GLYPH = {"Lên": "↑", "Xuống": "↓", "Trái": "←", "Phải": "→"}      # mũi tên cho từng hành động


class Puzzle8Screen(DLSScreen):
    CAPTION = "DLS 8-puzzle - trực quan hóa từng dòng code"
    SUBTITLE = "8-puzzle · từng dòng code sáng lên trên hình"
    TABLE_TITLE = "bảng node theo độ sâu  (số ở góc = limit còn lại)"
    LAYOUT = Layout(W=1400, H=900, code=pygame.Rect(12, 92, 528, 540), tab=pygame.Rect(552, 92, 468, 540),
                    side=pygame.Rect(1032, 92, 356, 540), q_y=644, e_y=752, bar_y=832, btn_y=846,
                    preset_w=80, tools=(86, 108, 160), replay_stop="Dừng",
                    line_h=20, code_size=14)

    def __init__(self):
        side = self.LAYOUT.side
        self.node_board = BigBoard(side.centerx - 66, side.y + 56)
        self.child_board = BigBoard(side.centerx - 66, side.y + 56 + 132 + 68)
        self.last_child_key = None
        self.replay_k = None                    # trạng thái của lời giải đang hiện trên bàn cờ lớn
        super().__init__(Puzzle8Session())

    # ---------- phần riêng: kích thước thẻ, vị trí, hình vẽ ----------
    def build_metrics(self):
        return Metrics(cell=(50, 50, 6, 8), q=(46, 46, 60, 20), e=(52, 52, 58, 20))

    def draw_card(self, s, state, cx, cy, w, h, scale, alpha):
        return blit_board(s, state, cx, cy, w, scale, alpha)

    def anchors(self):
        return {"child": self.child_board.center, "node": self.node_board.center}

    def draw_goal(self, s, x):
        text(s, "Đích", font("segoeui", 14, True), GREEN, (x - 66, 38), "midright")
        blit_board(s, self.session.goal, x - 34, 38, 46)

    def on_loaded(self):
        self.node_board.clear()
        self.child_board.clear()
        self.child_board.alpha = 0.0
        self.last_child_key = None
        self.replay_k = None
        self.sync_boards(snap=True)

    # ---------- chuyển động của hai bàn cờ lớn ----------
    def sync_boards(self, snap=False):
        """Đưa hai bàn cờ lớn về đúng nút đang xét / nút con của sự kiện hiện tại."""
        ev, nb, cb = self.ev, self.node_board, self.child_board
        if nb.state != flat(ev["node_state"]):
            nb.set_state(ev["node_state"])
        ch = ev["child"]
        key = ch[2] if ch else None
        if ch and key != self.last_child_key:
            cb.clear()
            cb.set_state(ch[0], copy_from=nb)
        self.last_child_key = key
        if snap:
            nb.snap()
            cb.snap()

    def sync_replay_board(self, replay):
        nb = self.node_board
        if replay.k == self.replay_k:
            return
        if self.replay_k is None:               # vừa bắt đầu chạy lời giải: đặt ngay bàn cờ về trạng thái đầu
            nb.clear()
            nb.set_state(replay.state)
            nb.snap()
        else:
            nb.set_state(replay.state)
        self.replay_k = replay.k

    def update_stage(self, dt, ev):
        replay = self.session.replay
        if replay:
            self.sync_replay_board(replay)
        else:
            self.replay_k = None
            self.sync_boards()
        self.node_board.update(dt)
        self.child_board.update(dt)
        self.child_board.alpha = sm(self.child_board.alpha, 1.0 if ev["child"] else 0.18, 8, dt)

    # ---------- khung bên phải ----------
    def draw_side(self, s, ev, p):
        if self.session.replay:
            self.draw_replay(s)
            return
        side, nb, cb = self.LAYOUT.side, self.node_board, self.child_board
        panel(s, side, "nút đang xét", ORANGE)
        text(s, "node", font("segoeui", 15, True), ORANGE, (nb.x - 2, nb.y - 20))
        text(s, f"limit = {ev['limit']}", font("segoeui", 14), GOLD, (nb.x + nb.size + 2, nb.y - 19), "topright")
        nb.draw(s, ORANGE if ev["node_eid"] is not None or ev["line"] >= 1 else PANEL_L)
        if ev["act"]:                                                   # hành động đang thử: ↑ Lên, ↓ Xuống, ...
            r = pygame.Rect(0, 0, 148, 30)
            r.midtop = (side.centerx, nb.y + nb.size + 12)
            G.rect(s, (32, 42, 66), r, border_radius=15)
            G.rect(s, CYAN, r, 2, border_radius=15)
            text(s, f"{GLYPH[ev['act']]}  {ev['act']}", font("segoeui", 18, True), CYAN, r.center, "center")
        border = VERDICT_COLOR[ev["verdict"]]
        text(s, "child", font("segoeui", 15, True), border, (cb.x - 2, cb.y - 20))
        if ev["child"]:
            text(s, f"limit = {ev['child'][3]}", font("segoeui", 14), GOLD, (cb.x + cb.size + 2, cb.y - 19), "topright")
        cb.draw(s, border, cb.alpha)
        if ev["verdict"] in ("cutoff", "failure") and ev["child"]:
            self.flash_duplicate(s, pygame.Rect(cb.x, cb.y, cb.size, cb.size), p)
        self.draw_verdict(s, side, cb.y + cb.size + 12, ev, p)

    def draw_replay(self, s):
        """Chạy lời giải: bàn cờ lớn trượt lần lượt từng nước từ trạng thái đầu tới đích."""
        side, nb, rp = self.LAYOUT.side, self.node_board, self.session.replay
        panel(s, side, "chạy lời giải", GOLD)
        text(s, "ĐÃ TỚI ĐÍCH" if rp.k == rp.n else f"bước {rp.k} / {rp.n}", font("segoeui", 15, True), GOLD,
             (side.centerx, nb.y - 20), "midtop")
        nb.draw(s, GREEN if rp.k == rp.n else GOLD)
        r = pygame.Rect(0, 0, 148, 30)
        r.midtop = (side.centerx, nb.y + nb.size + 12)
        G.rect(s, shade(GOLD, 0.3), r, border_radius=15)
        G.rect(s, GOLD, r, 2, border_radius=15)
        act = rp.action
        text(s, f"{GLYPH[act]}  {act}" if act else "trạng thái đầu", font("segoeui", 18, True), GOLD, r.center, "center")
        by, bw = r.bottom + 22, side.w - 48
        G.rect(s, PANEL_L, (side.x + 24, by, bw, 8), border_radius=4)
        G.rect(s, GOLD, (side.x + 24, by, max(8, bw * rp.k / max(1, rp.n)), 8), border_radius=4)
        text(s, "các nước tiếp theo", font("segoeui", 13, True), MUTED, (side.x + 24, by + 22))
        upcoming = "  ".join(GLYPH[a] for a in rp.actions[rp.k:rp.k + 12]) or "—"
        text(s, upcoming, font("segoeui", 18, True), TEXT, (side.x + 24, by + 44))
        text(s, f"Lời giải {rp.n} bước · bấm \"Dừng\" hoặc phím V để thoát", font("segoeui", 12), MUTED,
             (side.centerx, side.bottom - 28), "midtop")

    def open_editor(self):
        self.dialog = Puzzle8Dialog(self)


class Puzzle8Dialog:
    """Hộp thoại "Tự đặt": vẽ hai bàn cờ và nhận chuột. Việc đổi ô, kiểm tra, áp dụng do Puzzle8Editor (mục 1.4) làm."""
    MOD = pygame.Rect(350, 170, 700, 500)
    CELL, GAP = 70, 6

    def __init__(self, screen):
        self.screen = screen
        self.editor = Puzzle8Editor(screen.session)
        M = self.MOD
        self.buttons = [
            Button((M.x + 56, M.y + 330, 222, 36), "Xáo ngẫu nhiên", "shuffle"),
            Button((M.right - 56 - 222, M.y + 330, 222, 36), "Đích chuẩn 1-8", "standard"),
            Button((M.right - 56 - 230, M.h + M.y - 58, 110, 40), "Hủy", "cancel"),
            Button((M.right - 56 - 112, M.h + M.y - 58, 112, 40), "Áp dụng", "apply"),
        ]

    def cell_rect(self, which, i):
        size = 3 * self.CELL + 2 * self.GAP
        bx = self.MOD.x + 56 if which == "init" else self.MOD.right - 56 - size
        r, c = divmod(i, 3)
        return pygame.Rect(bx + c * (self.CELL + self.GAP), self.MOD.y + 96 + r * (self.CELL + self.GAP), self.CELL, self.CELL)

    def press(self, key):
        ed = self.editor
        if key == "cancel":
            self.screen.dialog = None
        elif key == "apply":
            result = ed.apply()
            if result:
                self.screen.dialog = None
                self.screen.apply_custom(*result)
        elif key == "standard":
            ed.use_standard_goal()
        elif key == "shuffle":
            ed.shuffle()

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
            for which in ("init", "goal"):
                for i in range(9):
                    if self.cell_rect(which, i).collidepoint(m):
                        self.editor.click_cell(which, i)
                        return
            if not self.MOD.collidepoint(m):
                self.editor.selected = None

    def draw(self, s, mouse):
        ed, M = self.editor, self.MOD
        veil = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        veil.fill((4, 6, 12, 190))
        s.blit(veil, (0, 0))
        G.rect(s, (22, 29, 46), M, border_radius=18)
        G.rect(s, ACCENT, M, 2, border_radius=18)
        text(s, "Tự đặt trạng thái", font("segoeui", 22, True), TEXT, (M.x + 28, M.y + 18))
        text(s, "Bấm một ô rồi bấm ô thứ hai (cùng bàn cờ) để đổi chỗ hai ô.", font("segoeui", 14), MUTED, (M.x + 28, M.y + 46))
        for which, title, col in (("init", "Trạng thái đầu", ORANGE), ("goal", "Trạng thái đích", GREEN)):
            c0 = self.cell_rect(which, 0)
            text(s, title, font("segoeui", 16, True), col, (c0.x, c0.y - 28))
            size = 3 * self.CELL + 2 * self.GAP
            G.rect(s, (14, 18, 30), (c0.x - 8, c0.y - 8, size + 16, size + 16), border_radius=12)
            for i, v in enumerate(ed.boards()[which]):
                r = self.cell_rect(which, i)
                if v:
                    G.rect(s, TILE_COL[v], r, border_radius=10)
                    text(s, str(v), font("segoeui", 30, True), (26, 26, 40), r.center, "center")
                else:
                    G.rect(s, (30, 38, 58), r, border_radius=10)
                    text(s, "trống", font("segoeui", 13), MUTED, r.center, "center")
                if ed.selected == (which, i):
                    G.rect(s, CYAN, r.inflate(4, 4), 4, border_radius=12)
        text(s, "→", font("segoeui", 40, True), MUTED, (M.centerx, M.y + 96 + 111), "center")
        col = LEVEL_COLOR[ed.check.level]
        box = pygame.Rect(M.x + 56, M.y + 386, M.w - 112, 40)
        G.rect(s, shade(col, 0.22), box, border_radius=10)
        G.rect(s, col, box, 2, border_radius=10)
        for k, line in enumerate(wrap(ed.check.msg, font("segoeui", 15), box.w - 24)[:2]):
            text(s, line, font("segoeui", 15), col, (box.x + 12, box.y + 4 + k * 17))
        for b in self.buttons:
            b.active = b.key == "apply" and ed.ok
            b.draw(s, mouse)


# ------------------------------------------------------------------------------------------------------
# 2.6  CHẠY
# ------------------------------------------------------------------------------------------------------


def main():
    enable_dpi_awareness()
    Puzzle8Screen().run()


if __name__ == "__main__":
    main()

