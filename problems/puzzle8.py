"""Bài toán 8-puzzle: bàn 3x3, 8 ô số và 1 ô trống (số 0).
Trượt ô trống để về trạng thái đích.

Trạng thái là bàn cờ 3x3, mỗi hàng một bộ số:
    ((1, 2, 3),
     (4, 0, 6),      <- 0 là ô trống
     (7, 5, 8))
Dùng tuple (không sửa được) thay vì list để giao diện có thể dùng trạng thái làm khóa
khi lưu hình đã vẽ.
"""
import random

from core import belief
from core.problem import Problem

# =====================================================================
# 1. TRẠNG THÁI BAN ĐẦU / ĐÍCH / BÀI MẪU
# =====================================================================

INITIAL_STATE = ((1, 2, 3),
                 (4, 0, 6),
                 (7, 5, 8))

GOAL_STATE = ((1, 2, 3),
              (4, 5, 6),
              (7, 8, 0))

# Các bài mẫu hiện trên giao diện (nút "Bài mẫu"): (nhãn, trạng thái đầu).
# Mỗi thuật toán có bộ riêng vì DFS đi rất sâu, bài nhỏ với BFS có thể rất dài với DFS.
PRESETS = {
    "bfs": [
        ("2 bước", INITIAL_STATE),
        ("4 bước", ((1, 5, 2), (4, 0, 3), (7, 8, 6))),
        ("6 bước", ((0, 2, 3), (1, 8, 5), (4, 7, 6))),
    ],
    "dfs": [
        ("34 bước", ((4, 1, 3), (2, 5, 6), (0, 7, 8))),
        ("292 bước", ((2, 3, 0), (1, 4, 6), (7, 5, 8))),
        ("320 bước", INITIAL_STATE),
    ],
    "ucs": [                                    # đặt tên theo tổng chi phí g của lời giải rẻ nhất
        ("chi phí 3", INITIAL_STATE),
        ("chi phí 5", ((1, 5, 2), (4, 0, 3), (7, 8, 6))),
        ("chi phí 8", ((0, 2, 3), (1, 8, 5), (4, 7, 6))),
    ],
    "greedy": [                                 # đặt tên theo số bước Greedy tìm ra (bài thứ ba: A* chỉ cần 8 bước)
        ("2 bước", INITIAL_STATE),
        ("6 bước", ((0, 2, 3), (1, 8, 5), (4, 7, 6))),
        ("14 bước", ((2, 5, 3), (1, 7, 6), (4, 8, 0))),
    ],
    "astar": [                                  # đặt tên theo tổng chi phí g của lời giải rẻ nhất
        ("chi phí 3", INITIAL_STATE),
        ("chi phí 8", ((0, 2, 3), (1, 8, 5), (4, 7, 6))),
        ("chi phí 12", ((2, 5, 3), (1, 7, 6), (4, 8, 0))),
    ],
    "hill": [                                   # Leo đồi: có bài tới đích, có bài kẹt ở cực đại cục bộ
        ("tới đích", INITIAL_STATE),
        ("kẹt ngay", ((1, 2, 3), (4, 8, 5), (7, 6, 0))),
        ("leo rồi kẹt", ((1, 5, 2), (7, 0, 3), (8, 4, 6))),
    ],
    "sa": [                                     # (nhãn, đầu, đích, seed của random): cùng seed thì chạy giống hệt
        ("bài 1", INITIAL_STATE, GOAL_STATE, 1),
        ("bài 2", ((1, 2, 3), (4, 8, 5), (7, 6, 0)), GOAL_STATE, 1),
        ("bài 3", ((4, 1, 3), (7, 2, 6), (5, 0, 8)), GOAL_STATE, 5),
    ],
    "rbfs": [                                   # đặt tên theo tổng chi phí g của lời giải
        ("chi phí 3", INITIAL_STATE),
        ("chi phí 8", ((0, 2, 3), (1, 8, 5), (4, 7, 6))),
        ("chi phí 10", ((4, 1, 2), (7, 5, 3), (8, 0, 6))),
    ],
    "andor": [                                  # như notebook: ô trống có thể trượt hụt nên chỉ bài đã ở đích có kế hoạch
        ("bài 1", INITIAL_STATE, GOAL_STATE, None),
        ("bài 2", ((1, 2, 3), (4, 5, 6), (7, 0, 8)), GOAL_STATE, None),
        ("đã ở đích", GOAL_STATE, GOAL_STATE, None),
    ],
    "beam": [                                   # (nhãn, đầu, đích, seed): Beam tự sinh k trạng thái đầu ngẫu nhiên
        ("seed 1", INITIAL_STATE, GOAL_STATE, 1),
        ("seed 3", INITIAL_STATE, GOAL_STATE, 3),
        ("seed 11", INITIAL_STATE, GOAL_STATE, 11),
    ],
}
DEFAULT_PRESET = 1   # bài mẫu được mở sẵn khi vào trang (đếm từ 0)

# Bài mẫu riêng cho DLS(problem, limit): (nhãn, trạng thái đầu, trạng thái đích, giới hạn độ sâu limit).
# DLS sinh số nút tăng theo cấp số nhân với limit nên chỉ dùng bài nông.
DLS_PRESETS = [
    ("độ sâu 2", INITIAL_STATE, GOAL_STATE, 2),
    ("độ sâu 3", ((1, 2, 3), (0, 4, 6), (7, 5, 8)), GOAL_STATE, 3),
    ("độ sâu 4", ((0, 2, 3), (1, 4, 6), (7, 5, 8)), GOAL_STATE, 4),
]

# Bài mẫu riêng cho IDS(problem): (nhãn, trạng thái đầu, trạng thái đích). IDS chạy lại DLS với
# limit = 0, 1, 2, ... nên cũng chỉ dùng bài nông.
IDS_PRESETS = [
    ("2 bước", INITIAL_STATE, GOAL_STATE),
    ("3 bước", ((1, 2, 3), (0, 4, 6), (7, 5, 8)), GOAL_STATE),
    ("4 bước", ((0, 2, 3), (1, 4, 6), (7, 5, 8)), GOAL_STATE),
]


# =====================================================================
# 2. HÀNH ĐỘNG: ô trống có thể đi Lên / Xuống / Trái / Phải (nếu không chạm mép)
# =====================================================================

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


# =====================================================================
# 3. KẾT QUẢ HÀNH ĐỘNG: đổi chỗ ô trống với ô bên cạnh theo hướng đi
# =====================================================================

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


# =====================================================================
# 4. CHI PHÍ MỖI BƯỚC (UCS, A* dùng): ô trống đi Lên / Xuống tốn 1, đi Trái / Phải tốn 2
# =====================================================================

def step_cost_8puzzle(state, action):
    if action == "Lên" or action == "Xuống":
        return 1
    return 2


# =====================================================================
# 4b. HEURISTIC (Greedy, A*, RBFS dùng): số ô số đang nằm sai chỗ so với đích (không tính ô trống)
# =====================================================================

def h_8puzzle(state, goal):
    count = 0
    for i in range(3):
        for j in range(3):
            if state[i][j] != 0 and state[i][j] != goal[i][j]:
                count = count + 1
    return count


# =====================================================================
# 4c. VALUE (Hill Climbing, Simulated Annealing dùng): càng lớn càng tốt, đích có VALUE = 0
# =====================================================================

def value_8puzzle(state, goal):
    count = 0
    for i in range(3):
        for j in range(3):
            if state[i][j] != 0 and state[i][j] != goal[i][j]:
                count = count + 1
    return -count


VALUE_HINT = "VALUE = - số ô đặt sai chỗ"


# =====================================================================
# 5. TẠO PROBLEM: Problem(initial, goal, actions_8puzzle, result_8puzzle, step_cost_8puzzle, h_8puzzle, value_8puzzle)
# =====================================================================

# =====================================================================
# 4d. MÔI TRƯỜNG KHÔNG TẤT ĐỊNH (AND-OR Search dùng): ô trống có thể trượt hụt, đứng yên chỗ cũ
# =====================================================================

def results_8puzzle(state, action):
    new_state = result_8puzzle(state, action)
    return [state, new_state]


# =====================================================================
# 4e. TRẠNG THÁI NGẪU NHIÊN (Local Beam Search dùng): đi ngẫu nhiên 8 bước từ đích
# =====================================================================

def random_state_8puzzle(goal=GOAL_STATE):
    state = goal
    for step in range(8):
        action = random.choice(actions_8puzzle(state))
        state = result_8puzzle(state, action)
    return state


# =====================================================================
# 4f. MÔI TRƯỜNG KHÔNG CẢM BIẾN / QUAN SÁT MỘT PHẦN (BFS, DFS trên belief, xem core/belief.py)
#     như notebook: luôn thử cả 4 hướng; hướng nào đụng mép thì ô trống đứng yên
# =====================================================================

BELIEF_ACTIONS = ["Lên", "Xuống", "Trái", "Phải"]


def result_8puzzle_belief(state, action):
    i, j = find_blank(state)
    new_i, new_j = i, j
    if action == "Lên" and i > 0:
        new_i = i - 1
    elif action == "Xuống" and i < 2:
        new_i = i + 1
    elif action == "Trái" and j > 0:
        new_j = j - 1
    elif action == "Phải" and j < 2:
        new_j = j + 1

    board = []
    for row in state:
        board.append(list(row))

    temp = board[i][j]
    board[i][j] = board[new_i][new_j]
    board[new_i][new_j] = temp
    return tuple(tuple(row) for row in board)


# Bài mẫu: (nhãn, belief ban đầu, đích, ghi chú). Bài đầu của mỗi môi trường lấy đúng từ notebook.
# 8-puzzle có 181440 trạng thái nên "không cảm biến" chỉ dùng một nhóm bàn cờ cho trước, như notebook.
BELIEF_PRESETS = {
    "sensorless": [
        ("4 bàn", (((1, 0, 3), (4, 2, 6), (7, 5, 8)), ((1, 2, 0), (4, 5, 3), (7, 8, 6)),
                   ((1, 2, 3), (4, 0, 6), (7, 5, 8)), ((1, 2, 3), (4, 5, 0), (7, 8, 6))), GOAL_STATE,
         "không biết đang ở bàn nào trong 4 bàn"),
        ("5 bàn", (((1, 0, 3), (4, 2, 6), (7, 5, 8)), ((1, 2, 0), (4, 5, 3), (7, 8, 6)),
                   ((1, 2, 3), (4, 0, 6), (7, 5, 8)), ((1, 2, 3), (4, 5, 0), (7, 8, 6)),
                   ((1, 2, 3), (4, 5, 6), (7, 0, 8))), GOAL_STATE, "không biết đang ở bàn nào trong 5 bàn"),
    ],
    "partial": [
        ("3 bàn", (((1, 0, 3), (4, 2, 6), (7, 5, 8)), ((1, 2, 3), (4, 0, 6), (7, 5, 8)),
                   ((1, 2, 3), (4, 5, 0), (7, 8, 6))), GOAL_STATE, "thấy được ô 1, 3, 4, 7 → còn 3 bàn khớp"),
        ("2 bàn", (((1, 2, 0), (4, 5, 3), (7, 8, 6)), ((1, 2, 3), (4, 5, 0), (7, 8, 6))), GOAL_STATE,
         "thấy được ô 1, 2, 4, 5, 6, 7, 8 → còn 2 bàn khớp"),
    ],
}


def make_belief_problem(initial_belief, goal_state=GOAL_STATE):
    initial_belief = [tuple(tuple(row) for row in s) for s in initial_belief]
    goal_state = tuple(tuple(row) for row in goal_state)
    return belief.make_belief_problem(initial_belief, goal_state, BELIEF_ACTIONS, result_8puzzle_belief,
                                      lambda action: "làm «" + action + "» trên từng bàn của belief (apply_action)")


def belief_note(env, states):
    """Ghi chú của một belief: số bàn, và với quan sát một phần là các ô nằm cùng chỗ ở mọi bàn (cảm biến thấy được)."""
    if env == "sensorless":
        return f"không biết đang ở bàn nào trong {len(states)} bàn"
    seen = sorted(states[0][i][j] for i in range(3) for j in range(3)
                  if states[0][i][j] != 0 and all(s[i][j] == states[0][i][j] for s in states))
    return "thấy được ô " + ", ".join(str(v) for v in seen) + f" → còn {len(states)} bàn khớp"


def random_belief_initial(env, goal_state=None):
    """(belief, đích, ghi chú) ngẫu nhiên: vài bàn cờ cách đích ít bước
    (không cảm biến: 4-5 bàn, quan sát một phần: 2-3 bàn)."""
    goal_state = tuple(tuple(row) for row in goal_state) if goal_state is not None else GOAL_STATE
    k = random.randint(4, 5) if env == "sensorless" else random.randint(2, 3)
    states = []
    while len(states) < k:
        s = goal_state
        for _ in range(random.randint(1, 3)):
            s = result_8puzzle(s, random.choice(actions_8puzzle(s)))
        if s != goal_state and s not in states:
            states.append(s)
    return tuple(states), goal_state, belief_note(env, states)


# =====================================================================
# 5. TẠO PROBLEM: Problem(initial, goal, actions_8puzzle, result_8puzzle, ..., results_8puzzle, random_state)
#    model: kiểu môi trường không tất định cho AND-OR (8-puzzle chỉ có một kiểu: trượt hụt), bỏ qua
# =====================================================================

def make_problem(initial_state=INITIAL_STATE, goal_state=GOAL_STATE, model=None):
    initial_state = tuple(tuple(row) for row in initial_state)
    goal_state = tuple(tuple(row) for row in goal_state)
    return Problem(initial_state, goal_state, actions_8puzzle, result_8puzzle, step_cost_8puzzle, h_8puzzle,
                   value_8puzzle, results_8puzzle, lambda: random_state_8puzzle(goal_state))


# =====================================================================
# 6. TIỆN ÍCH CHO GIAO DIỆN (không thuộc thuật toán)
# =====================================================================

def _inversions(state):
    t = [v for row in state for v in row if v]
    return sum(1 for i in range(len(t)) for j in range(i + 1, len(t)) if t[i] > t[j])


def solvable(initial_state, goal_state):
    """Bàn 3x3: giải được khi hai trạng thái có cùng tính chẵn lẻ của số cặp nghịch thế."""
    return _inversions(initial_state) % 2 == _inversions(goal_state) % 2


def random_goal():
    return GOAL_STATE


def scramble(goal_state):
    """Xáo ngẫu nhiên vài nước từ đích (nên luôn giải được)."""
    s, prev = tuple(tuple(row) for row in goal_state), None
    for _ in range(random.randint(6, 9)):
        opts = [o for o in (result_8puzzle(s, a) for a in actions_8puzzle(s)) if o != prev]
        prev, s = s, random.choice(opts)
    return s


def describe_action(action):
    """Câu mô tả ngắn hành động, dùng trong lời thuyết minh dòng child_node."""
    return "trượt ô trống để sinh nút con"
