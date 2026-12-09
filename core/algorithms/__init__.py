"""Danh sách các thuật toán. Thêm thuật toán mới: tạo tệp mới trong thư mục này rồi thêm vào ALGORITHMS.

ALGORITHMS gồm các thuật toán dạng vòng lặp có frontier, gọi bằng một tham số: thuật toán(problem).
DLS(problem, limit) cần thêm tham số giới hạn độ sâu nên để riêng trong LIMITED_ALGORITHMS.
IDS(problem) gọi DLS đệ quy với giới hạn 0, 1, 2, ... nên để riêng trong DEEPENING_ALGORITHMS
(giao diện ghi lại từng dòng của nó theo kiểu đệ quy giống DLS, không theo kiểu frontier).
ORDER là thứ tự các thuật toán trên thanh chọn của giao diện web.
"""
from .astar import A_STAR_SEARCH
from .bfs import BFS
from .dfs import DFS
from .dls import DLS
from .greedy import GREEDY_BEST_FIRST_SEARCH
from .ids import IDS
from .ucs import UCS

ALGORITHMS = {"bfs": BFS, "dfs": DFS, "ucs": UCS, "greedy": GREEDY_BEST_FIRST_SEARCH, "astar": A_STAR_SEARCH}
LIMITED_ALGORITHMS = {"dls": DLS}       # thuật toán(problem, limit)
DEEPENING_ALGORITHMS = {"ids": IDS}     # thuật toán(problem), bên trong gọi DLS đệ quy nhiều lần
ORDER = ["bfs", "dfs", "ucs", "dls", "ids", "greedy", "astar"]
