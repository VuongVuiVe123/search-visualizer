"""Danh sách các thuật toán. Thêm thuật toán mới: tạo tệp mới trong thư mục này rồi thêm vào ALGORITHMS.

ALGORITHMS gồm các thuật toán dạng vòng lặp có frontier, gọi bằng một tham số: thuật toán(problem).
DLS(problem, limit) cần thêm tham số giới hạn độ sâu nên để riêng trong LIMITED_ALGORITHMS.
IDS(problem) gọi DLS đệ quy với giới hạn 0, 1, 2, ... nên để riêng trong DEEPENING_ALGORITHMS
(giao diện ghi lại từng dòng của nó theo kiểu đệ quy giống DLS, không theo kiểu frontier).
Hill Climbing và Simulated Annealing là tìm kiếm cục bộ, trả về (trạng thái cuối, đường đi / lịch sử);
SA cần thêm hàm schedule: LOCAL_ALGORITHMS. RBFS(problem) trả về lời giải như A* nhưng chạy đệ quy: RECURSIVE_ALGORITHMS.
ORDER là thứ tự các thuật toán trên thanh chọn của giao diện web.
"""
from .astar import A_STAR_SEARCH
from .bfs import BFS
from .dfs import DFS
from .dls import DLS
from .greedy import GREEDY_BEST_FIRST_SEARCH
from .hill_climbing import HILL_CLIMBING
from .ids import IDS
from .rbfs import RBFS
from .simulated_annealing import SIMULATED_ANNEALING, schedule
from .ucs import UCS

ALGORITHMS = {"bfs": BFS, "dfs": DFS, "ucs": UCS, "greedy": GREEDY_BEST_FIRST_SEARCH, "astar": A_STAR_SEARCH}
LIMITED_ALGORITHMS = {"dls": DLS}       # thuật toán(problem, limit)
DEEPENING_ALGORITHMS = {"ids": IDS}     # thuật toán(problem), bên trong gọi DLS đệ quy nhiều lần
LOCAL_ALGORITHMS = {"hill": HILL_CLIMBING, "sa": SIMULATED_ANNEALING}     # tìm kiếm cục bộ
RECURSIVE_ALGORITHMS = {"rbfs": RBFS}   # thuật toán(problem), đệ quy theo f = g + h
ORDER = ["bfs", "dfs", "ucs", "dls", "ids", "greedy", "astar", "hill", "sa", "rbfs"]
