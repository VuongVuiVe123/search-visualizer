"""Danh sách các thuật toán. Thêm thuật toán mới: tạo tệp mới trong thư mục này rồi thêm vào ALGORITHMS.

DLS(problem, limit) cần thêm tham số giới hạn độ sâu nên để riêng trong LIMITED_ALGORITHMS
(ALGORITHMS chỉ gồm các hàm gọi được bằng một tham số: thuật toán(problem)).
"""
from .bfs import BFS
from .dfs import DFS
from .dls import DLS
from .ucs import UCS

ALGORITHMS = {"bfs": BFS, "dfs": DFS, "ucs": UCS}
LIMITED_ALGORITHMS = {"dls": DLS}       # thuật toán(problem, limit)
