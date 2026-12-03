"""Thông tin hiển thị của từng thuật toán (tên, màu, nhãn...). Không phải thuật toán.

Thêm thuật toán mới: thêm một mục ở đây với cùng khóa như trong core/algorithms/__init__.py.
    frontier   "stack" (LIFO), "queue" (FIFO) hoặc "priority" (theo chi phí g): để vẽ frontier đúng kiểu
    optimal    thuật toán có đảm bảo lời giải tốt nhất không
    cost       thuật toán có dùng chi phí g không (có thì giao diện hiện g của các nút)
    gates      nhãn hai đèn kiểm tra trước khi đưa nút con vào frontier
    limit      số nút tối đa được mở trước khi coi bài là quá lớn để trình chiếu
    hotkey     phím tắt chọn thuật toán trên web (mặc định: chữ cái đầu của tên)

Thuật toán cần thêm giới hạn độ sâu (DLS, trong LIMITED_ALGORITHMS) để ở LIMITED_ALGORITHM_INFO, có thêm:
    max_depth  giới hạn độ sâu lớn nhất được chọn trên giao diện
"""

GATES = ("child.state in explored ?", "in_frontier ?")

ALGORITHM_INFO = {
    "bfs": dict(name="BFS", full="Breadth-First Search", l1="Chiều rộng", l2="hàng đợi FIFO",
                color=(86, 214, 230), limit=450, frontier="queue", optimal=True, cost=False, gates=GATES),
    "dfs": dict(name="DFS", full="Depth-First Search", l1="Chiều sâu", l2="ngăn xếp LIFO",
                color=(255, 126, 170), limit=600, frontier="stack", optimal=False, cost=False, gates=GATES),
    "ucs": dict(name="UCS", full="Uniform-Cost Search", l1="Chi phí đều", l2="hàng đợi ưu tiên",
                color=(176, 146, 255), limit=600, frontier="priority", optimal=True, cost=True,
                gates=("child.state in explored ?", "old is not None ?")),
}

LIMITED_ALGORITHM_INFO = {
    "dls": dict(name="DLS", full="Depth-Limited Search", l1="Giới hạn độ sâu", l2="đệ quy",
                color=(240, 140, 230), limit=900, frontier="recursion", optimal=False, cost=False,
                gates=("is_goal(node.state) ?", "limit == 0 ?"), hotkey="l", max_depth=8),
}
