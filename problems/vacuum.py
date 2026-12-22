"""Bài toán robot hút bụi nhiều phòng (2 đến 6 phòng).

Trạng thái: phần tử đầu là phòng robot đang đứng, sau đó là tình trạng từng phòng.
    ("A", "D", "D")          2 phòng: robot ở A, phòng A bẩn, phòng B bẩn
    ("B", "C", "D", "D")     3 phòng: robot ở B, A sạch, B bẩn, C bẩn
'D' = bẩn (dirty), 'C' = sạch (clean). Các phòng xếp thành hàng A, B, C, ... từ trái sang phải.
"""
import random

from core import belief
from core.problem import Problem

# =====================================================================
# 1. TRẠNG THÁI BAN ĐẦU / ĐÍCH / BÀI MẪU
# =====================================================================

INITIAL_STATE = ("A", "D", "D")
GOAL_STATE = ("B", "C", "C")

# Các bài mẫu hiện trên giao diện: (nhãn, trạng thái đầu, trạng thái đích).
PRESETS = [
    ("2 phòng", INITIAL_STATE, GOAL_STATE),
    ("3 phòng", ("A", "D", "D", "D"), ("C", "C", "C", "C")),
    ("4 phòng", ("B", "D", "C", "D", "D"), ("D", "C", "C", "C", "C")),
    ("6 phòng", ("C", "D", "D", "C", "D", "D", "D"), ("F", "C", "C", "C", "C", "C", "C")),
]
DEFAULT_PRESET = 0

# Bài mẫu riêng cho Hill Climbing, Simulated Annealing (thêm seed của random) và RBFS.
ALGO_PRESETS = {
    "hill": [
        ("2 phòng", INITIAL_STATE, GOAL_STATE),
        ("3 phòng", ("B", "D", "D", "D"), ("A", "C", "C", "C")),
        ("4 phòng", ("C", "C", "D", "D", "D"), ("D", "C", "C", "C", "C")),
    ],
    "sa": [
        ("2 phòng", INITIAL_STATE, GOAL_STATE, 1),
        ("3 phòng", ("A", "D", "D", "D"), ("C", "C", "C", "C"), 3),
        ("4 phòng", ("B", "D", "D", "D", "D"), ("D", "C", "C", "C", "C"), 2),
    ],
    "rbfs": [
        ("2 phòng", INITIAL_STATE, GOAL_STATE),
        ("3 phòng", ("C", "D", "D", "C"), ("A", "C", "C", "C")),
        ("4 phòng", ("C", "D", "D", "D", "C"), ("A", "C", "C", "C", "C")),
    ],
    # AND-OR: phần tử thứ 4 là kiểu môi trường: "slip" = hành động có thể không có tác dụng (results_vacuum),
    # "erratic" = Suck thất thường, có khi hút sạch cả phòng bên cạnh (results_vacuum_2)
    "andor": [
        ("trơn trượt", INITIAL_STATE, GOAL_STATE, "slip"),
        ("Suck lỗi", INITIAL_STATE, GOAL_STATE, "erratic"),
        ("3 phòng", ("A", "D", "D", "D"), ("C", "C", "C", "C"), "erratic"),
    ],
    "beam": [                                   # phần tử thứ 4 là seed: Beam tự sinh k trạng thái đầu ngẫu nhiên
        ("2 phòng", INITIAL_STATE, GOAL_STATE, 2),
        ("3 phòng", ("A", "D", "D", "D"), ("C", "C", "C", "C"), 7),
        ("4 phòng", ("B", "D", "D", "D", "D"), ("D", "C", "C", "C", "C"), 7),
    ],
}

# Bài mẫu riêng cho DLS(problem, limit): (nhãn, trạng thái đầu, trạng thái đích, giới hạn độ sâu limit).
DLS_PRESETS = [
    ("2 phòng", INITIAL_STATE, GOAL_STATE, 3),
    ("3 phòng", ("A", "D", "C", "D"), ("C", "C", "C", "C"), 4),
    ("4 phòng", ("B", "C", "D", "D", "C"), ("C", "C", "C", "C", "C"), 3),
]

# Bài mẫu riêng cho IDS(problem): (nhãn, trạng thái đầu, trạng thái đích).
IDS_PRESETS = [
    ("2 phòng", INITIAL_STATE, GOAL_STATE),
    ("3 phòng", ("A", "D", "C", "D"), ("C", "C", "C", "C")),
    ("4 phòng", ("B", "C", "D", "D", "C"), ("C", "C", "C", "C", "C")),
]


# =====================================================================
# 2. HÀNH ĐỘNG
# =====================================================================

def actions_vacuum(state):
    return ["Suck", "Left", "Right"]


# =====================================================================
# 3. KẾT QUẢ HÀNH ĐỘNG
# =====================================================================

def chi_so_phong(vi_tri):
    """Phòng 'A' nằm ở ô 1 của trạng thái, 'B' ở ô 2, 'C' ở ô 3, ..."""
    return ord(vi_tri) - ord("A") + 1


def ten_phong(k):
    """Ngược lại với chi_so_phong: ô 1 -> 'A', ô 2 -> 'B', ..."""
    return chr(ord("A") + k - 1)


def result_vacuum(state, action):
    new_state = list(state)
    so_phong = len(state) - 1
    k = chi_so_phong(state[0])
    if action == "Suck":
        new_state[k] = "C"
    elif action == "Left":
        if k > 1:                       # phòng ngoài cùng bên trái thì đứng yên
            new_state[0] = ten_phong(k - 1)
    elif action == "Right":
        if k < so_phong:                # phòng ngoài cùng bên phải thì đứng yên
            new_state[0] = ten_phong(k + 1)
    return tuple(new_state)


# =====================================================================
# 4. CHI PHÍ MỖI BƯỚC (UCS, A* dùng): hút bụi tốn 1, sang trái / phải tốn 2
# =====================================================================

def step_cost_vacuum(state, action):
    if action == "Suck":
        return 1
    return 2


# =====================================================================
# 4b. HEURISTIC (Greedy, A*, RBFS dùng): số ô của trạng thái khác đích (vị trí robot + từng phòng còn bẩn)
# =====================================================================

def h_vacuum(state, goal):
    count = 0
    for i in range(len(state)):
        if state[i] != goal[i]:
            count = count + 1
    return count


# =====================================================================
# 4c. VALUE (Hill Climbing, Simulated Annealing dùng): càng lớn càng tốt, đích có VALUE = 0
# =====================================================================

def value_vacuum(state, goal):
    count = 0
    for k in range(len(state)):
        if state[k] != goal[k]:
            count = count + 1
    return -count


VALUE_HINT = "VALUE = - số vị trí khác đích, tính cả chỗ robot đứng"


# =====================================================================
# 4d. MÔI TRƯỜNG KHÔNG TẤT ĐỊNH (AND-OR Search dùng): results trả về DANH SÁCH trạng thái có thể xảy ra
#     results_vacuum    hành động có thể không có tác dụng (robot đứng nguyên)
#     results_vacuum_2  Suck thất thường: hút phòng đang đứng, có khi hút sạch luôn phòng bên cạnh
# =====================================================================

def results_vacuum(state, action):
    new_state = result_vacuum(state, action)
    if new_state == state:
        return [state]
    return [state, new_state]


def results_vacuum_2(state, action):
    new_state = result_vacuum(state, action)
    if action == "Suck":
        both = list(new_state)
        k = chi_so_phong(state[0])
        if k > 1:
            both[k - 1] = "C"
        if k < len(state) - 1:
            both[k + 1] = "C"
        both = tuple(both)
        if new_state == state:
            return [state]
        if both == new_state:
            return [new_state]
        return [new_state, both]
    return [new_state]


RESULTS = {"slip": results_vacuum, "erratic": results_vacuum_2}
MODEL_TEXT = {"slip": "hành động có thể không có tác dụng", "erratic": "Suck có khi hút sạch luôn phòng bên cạnh"}


# =====================================================================
# 4e. TRẠNG THÁI NGẪU NHIÊN (Local Beam Search dùng): robot ở phòng bất kỳ, mỗi phòng bẩn hoặc sạch
# =====================================================================

def random_state_vacuum(n=2):
    return (random.choice([ten_phong(k) for k in range(1, n + 1)]),) + tuple(random.choice(["D", "C"]) for _ in range(n))


# =====================================================================
# 4f. MÔI TRƯỜNG KHÔNG CẢM BIẾN / QUAN SÁT MỘT PHẦN (BFS, DFS trên belief, xem core/belief.py)
#     không cảm biến: belief ban đầu gồm MỌI trạng thái có n phòng (n x 2^n trạng thái)
#     quan sát một phần: chỉ giữ các trạng thái khớp với điều cảm biến thấy (PERCEPTS)
# =====================================================================

def all_states(n):
    states = []
    for k in range(1, n + 1):
        for mask in range(2 ** n):
            states.append((ten_phong(k),) + tuple("D" if mask >> (n - 1 - i) & 1 else "C" for i in range(n)))
    return states


PERCEPTS = {
    "dirty": ("thấy phòng đang đứng BẨN", lambda s: s[chi_so_phong(s[0])] == "D"),
    "clean": ("thấy phòng đang đứng SẠCH", lambda s: s[chi_so_phong(s[0])] == "C"),
    "at_a": ("biết robot ở phòng A, không thấy bụi", lambda s: s[0] == "A"),
}


def percept_belief(n, percept):
    return tuple(s for s in all_states(n) if PERCEPTS[percept][1](s))


# Bài mẫu: (nhãn, belief ban đầu, đích, ghi chú). Bài đầu của mỗi môi trường lấy đúng từ notebook.
BELIEF_PRESETS = {
    "sensorless": [
        ("2 phòng", tuple(all_states(2)), GOAL_STATE, "không biết robot ở đâu, phòng nào bẩn: 8 trạng thái"),
        ("3 phòng", tuple(all_states(3)), ("C", "C", "C", "C"), "không biết gì: 3 × 2³ = 24 trạng thái"),
    ],
    "partial": [
        ("thấy bẩn", percept_belief(2, "dirty"), GOAL_STATE, PERCEPTS["dirty"][0] + ": 4 trạng thái khớp"),
        ("thấy sạch", percept_belief(2, "clean"), GOAL_STATE, PERCEPTS["clean"][0] + ": 4 trạng thái khớp"),
        ("3 phòng", percept_belief(3, "dirty"), ("C", "C", "C", "C"), PERCEPTS["dirty"][0] + ": 12 trạng thái khớp"),
    ],
}


def make_belief_problem(initial_belief, goal_state=GOAL_STATE):
    return belief.make_belief_problem([tuple(s) for s in initial_belief], tuple(goal_state), actions_vacuum(None),
                                      result_vacuum, lambda action: "làm «" + action + "» trên từng trạng thái của belief")


def random_belief_initial(env, goal_state=None):
    """(belief ban đầu, đích, ghi chú) ngẫu nhiên với 2 hoặc 3 phòng."""
    n = len(goal_state) - 1 if goal_state is not None else random.randint(2, 3)
    goal = tuple(goal_state) if goal_state is not None else (ten_phong(random.randint(1, n)),) + ("C",) * n
    if env == "sensorless":
        return tuple(all_states(n)), goal, f"không biết gì: {n} × 2^{n} = {n * 2 ** n} trạng thái"
    key = random.choice(list(PERCEPTS))
    init = percept_belief(n, key)
    return init, goal, f"{PERCEPTS[key][0]}: {len(init)} trạng thái khớp"


# =====================================================================
# 5. TẠO PROBLEM: Problem(initial, goal, actions_vacuum, result_vacuum, ..., results, random_state)
#    model: kiểu môi trường cho AND-OR, "erratic" (mặc định) hoặc "slip"
# =====================================================================

def make_problem(initial_state=INITIAL_STATE, goal_state=GOAL_STATE, model=None):
    n = len(goal_state) - 1
    return Problem(tuple(initial_state), tuple(goal_state), actions_vacuum, result_vacuum, step_cost_vacuum, h_vacuum,
                   value_vacuum, RESULTS.get(model, results_vacuum_2), lambda: random_state_vacuum(n))


# =====================================================================
# 6. TIỆN ÍCH CHO GIAO DIỆN (không thuộc thuật toán)
# =====================================================================

def solvable(initial_state, goal_state):
    return len(initial_state) == len(goal_state)


def random_goal():
    """Đích ngẫu nhiên: 2 đến 6 phòng, tất cả sạch, robot dừng ở một phòng bất kỳ."""
    n = random.randint(2, 6)
    return (ten_phong(random.randint(1, n)),) + ("C",) * n


def scramble(goal_state):
    """Trạng thái đầu ngẫu nhiên cùng số phòng với đích: mỗi phòng bẩn với xác suất 60%."""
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
    """Câu mô tả ngắn hành động, dùng trong lời thuyết minh dòng child_node."""
    return MO_TA[action]
