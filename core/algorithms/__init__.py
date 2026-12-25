"""Danh sách các thuật toán. Thêm thuật toán mới: tạo tệp mới trong thư mục này rồi thêm vào ALGORITHMS.

ALGORITHMS gồm các thuật toán dạng vòng lặp có frontier, gọi bằng một tham số: thuật toán(problem).
DLS(problem, limit) cần thêm tham số giới hạn độ sâu nên để riêng trong LIMITED_ALGORITHMS.
IDS(problem) gọi DLS đệ quy với giới hạn 0, 1, 2, ... nên để riêng trong DEEPENING_ALGORITHMS
(giao diện ghi lại từng dòng của nó theo kiểu đệ quy giống DLS, không theo kiểu frontier).
Hill Climbing và Simulated Annealing là tìm kiếm cục bộ, trả về (trạng thái cuối, đường đi / lịch sử);
SA cần thêm hàm schedule: LOCAL_ALGORITHMS. RBFS(problem) trả về lời giải như A* nhưng chạy đệ quy: RECURSIVE_ALGORITHMS.
AND_OR_SEARCH(problem) trả về kế hoạch có điều kiện (môi trường không tất định) và LOCAL_BEAM_SEARCH(problem, k)
giữ k trạng thái cùng lúc: BELIEF_ALGORITHMS (mỗi thuật toán một kiểu kết quả riêng, giao diện vẽ riêng).
AC3(csp) và BACKTRACKING_SEARCH(csp, INFERENCE) giải bài toán thỏa ràng buộc (core/csp.py), không nhận Problem:
CSP_ALGORITHMS.
ORDER là thứ tự các thuật toán trên thanh chọn của giao diện web.
"""
from .ac3 import AC3
from .and_or import AND_OR_SEARCH
from .astar import A_STAR_SEARCH
from .backtracking import BACKTRACKING_SEARCH
from .bfs import BFS
from .dfs import DFS
from .dls import DLS
from .greedy import GREEDY_BEST_FIRST_SEARCH
from .hill_climbing import HILL_CLIMBING
from .ids import IDS
from .local_beam import LOCAL_BEAM_SEARCH
from .rbfs import RBFS
from .simulated_annealing import SIMULATED_ANNEALING, schedule
from .ucs import UCS

ALGORITHMS = {"bfs": BFS, "dfs": DFS, "ucs": UCS, "greedy": GREEDY_BEST_FIRST_SEARCH, "astar": A_STAR_SEARCH}
LIMITED_ALGORITHMS = {"dls": DLS}       # thuật toán(problem, limit)
DEEPENING_ALGORITHMS = {"ids": IDS}     # thuật toán(problem), bên trong gọi DLS đệ quy nhiều lần
LOCAL_ALGORITHMS = {"hill": HILL_CLIMBING, "sa": SIMULATED_ANNEALING}     # tìm kiếm cục bộ
RECURSIVE_ALGORITHMS = {"rbfs": RBFS}   # thuật toán(problem), đệ quy theo f = g + h
BELIEF_ALGORITHMS = {"andor": AND_OR_SEARCH, "beam": LOCAL_BEAM_SEARCH}   # AND-OR (kế hoạch), Local Beam (k trạng thái)
CSP_ALGORITHMS = {"ac3": AC3, "backtracking": BACKTRACKING_SEARCH}       # CSP: bài tô màu bản đồ
BEAM_K = 3                              # Local Beam Search giữ k = 3 trạng thái, như notebook
ORDER = ["bfs", "dfs", "ucs", "dls", "ids", "greedy", "astar", "hill", "sa", "rbfs", "andor", "beam"]
