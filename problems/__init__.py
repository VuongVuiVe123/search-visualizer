"""PROBLEMS: mỗi bài toán một tệp. Thêm bài toán mới: tạo tệp mới rồi thêm vào PROBLEMS.

Mỗi tệp bài toán có cùng bố cục:
    1. Trạng thái ban đầu / đích / bài mẫu   (INITIAL_STATE, GOAL_STATE, PRESETS, DLS_PRESETS, IDS_PRESETS,
                                                ALGO_PRESETS: bài mẫu riêng từng thuật toán khi PRESETS dùng chung)
    2. actions_<tên>(state)                     các hành động làm được
    3. result_<tên>(state, action)              trạng thái sau khi làm hành động
    4. step_cost_<tên>(state, action)           chi phí một bước đi (UCS, A* dùng)
       h_<tên>(state, goal)                     heuristic: ước lượng chi phí còn lại (Greedy, A*, RBFS dùng)
       value_<tên>(state, goal)                 VALUE: càng lớn càng tốt (Hill Climbing, Simulated Annealing dùng)
    5. make_problem(initial, goal)              ghép lại thành Problem(...)
    6. Tiện ích cho giao diện                   solvable, scramble, random_goal, describe_action

australia.py (tô màu bản đồ) là bài toán thỏa ràng buộc (CSP): không có trạng thái đầu / đích nên không nằm trong
PROBLEMS; AC-3 và Backtracking dùng thẳng make_csp(setup).
"""
from . import australia, puzzle8, vacuum

PROBLEMS = {"puzzle8": puzzle8, "vacuum": vacuum}
