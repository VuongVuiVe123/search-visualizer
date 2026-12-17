"""Thông tin hiển thị của từng thuật toán (tên, màu, nhãn...). Không phải thuật toán.

Thêm thuật toán mới: thêm một mục ở đây với cùng khóa như trong core/algorithms/__init__.py.
    frontier   "stack" (LIFO), "queue" (FIFO) hoặc "priority" (theo chi phí g): để vẽ frontier đúng kiểu
    optimal    thuật toán có đảm bảo lời giải tốt nhất không
    cost       thuật toán có dùng chi phí g không (có thì giao diện hiện g của các nút)
    gates      nhãn hai đèn kiểm tra trước khi đưa nút con vào frontier
    limit      số nút tối đa được mở trước khi coi bài là quá lớn để trình chiếu
    hotkey     phím tắt chọn thuật toán trên web (mặc định: chữ cái đầu của tên)

    prio       "h" (Greedy) hoặc "f" (A*): frontier xếp theo node.priority, giao diện ghi giá trị này ở góc thẻ

Thuật toán cần thêm giới hạn độ sâu (DLS, trong LIMITED_ALGORITHMS) để ở LIMITED_ALGORITHM_INFO, có thêm:
    max_depth  giới hạn độ sâu lớn nhất được chọn trên giao diện
IDS (trong DEEPENING_ALGORITHMS) để ở DEEPENING_ALGORITHM_INFO, cùng các khóa như DLS
(max_depth ở đây là số vòng lặp tối đa trước khi coi bài là quá sâu).

Hill Climbing, Simulated Annealing (LOCAL_ALGORITHMS) và RBFS (RECURSIVE_ALGORITHMS) để ở LOCAL_ALGORITHM_INFO,
giao diện vẽ chúng theo kiểu riêng (mode), có thêm:
    mode       "hill" / "sa" / "rbfs": cách vẽ các khung (xem web/shared/engine.js)
    gate_col   màu đèn khi điều kiện ĐÚNG / SAI, cho từng đèn
    replay     nhãn nút chạy lại đường đi trên hình lớn
    node_label nhãn nút "Node kế" (nhảy tới bước leo / lần lặp / lời gọi kế tiếp)
    table      tiêu đề khung bảng (SA: khung biểu đồ)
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
    "greedy": dict(name="Greedy", full="Greedy Best-First Search", l1="Tham lam", l2="ưu tiên theo h",
                   color=(110, 220, 130), limit=600, frontier="priority", optimal=False, cost=True, prio="h",
                   gates=("child.state in explored ?", "existing is not None ?"), hotkey="e"),
    "astar": dict(name="A*", full="A* Search", l1="A sao", l2="ưu tiên theo f = g + h",
                  color=(255, 135, 95), limit=600, frontier="priority", optimal=True, cost=True, prio="f",
                  gates=("child.state in explored ?", "existing is not None ?"), hotkey="a"),
}

LIMITED_ALGORITHM_INFO = {
    "dls": dict(name="DLS", full="Depth-Limited Search", l1="Giới hạn độ sâu", l2="đệ quy",
                color=(240, 140, 230), limit=900, frontier="recursion", optimal=False, cost=False,
                gates=("is_goal(node.state) ?", "limit == 0 ?"), hotkey="l", max_depth=8),
}

DEEPENING_ALGORITHM_INFO = {
    "ids": dict(name="IDS", full="Iterative Deepening Search", l1="Sâu dần", l2="DLS với limit 0, 1, 2…",
                color=(200, 225, 80), limit=900, frontier="recursion", optimal=True, cost=False,
                gates=("is_goal(node.state) ?", "limit == 0 ?"), hotkey="i", max_depth=8),
}

GREEN, MUTED, RED, GOLD = (104, 224, 150), (126, 140, 166), (255, 98, 112), (255, 214, 90)

LOCAL_ALGORITHM_INFO = {
    "hill": dict(name="Hill", full="Hill Climbing", l1="Leo đồi", l2="hàng xóm tốt nhất",
                 color=(110, 200, 255), limit=None, frontier="local", optimal=False, cost=False, mode="hill",
                 gates=("VALUE neighbor > best ?", "VALUE neighbor <= current ?"), gate_col=((GREEN, MUTED), (RED, GREEN)),
                 replay="Chạy đường leo", node_label="Bước leo kế", hotkey="h",
                 table="đường leo theo từng bước  (số ở góc = VALUE)"),
    "sa": dict(name="SA", full="Simulated Annealing", l1="Luyện kim", l2="nhận bước xấu theo xác suất",
               color=(255, 200, 80), limit=None, frontier="local", optimal=False, cost=False, mode="sa",
               gates=("delta > 0 ?", "random() < e^(delta/T) ?"), gate_col=((GREEN, MUTED), (GOLD, RED)),
               replay="Chạy đường đi", node_label="Vòng lặp kế", hotkey="s",
               table="VALUE của current theo t  (nền cam = nhiệt độ T)"),
    "rbfs": dict(name="RBFS", full="Recursive Best-First Search", l1="Đệ quy f", l2="f = g + h, f_limit",
                 color=(200, 130, 255), limit=320, frontier="recursion", optimal=True, cost=True, mode="rbfs",
                 gates=("is_goal(node.state) ?", "best.f > f_limit ?"), gate_col=((GOLD, GREEN), (RED, GREEN)),
                 replay="Chạy lời giải", node_label="Lời gọi kế", hotkey="f",
                 table="node theo độ sâu  (số ở góc = f, đổi khi quay lui)"),
}

CYAN = (86, 214, 230)

# AND-OR Search (môi trường không tất định, trả về kế hoạch có điều kiện) và Local Beam Search (k trạng thái).
# limit của AND-OR: số lời gọi OR_SEARCH tối đa để còn trình chiếu được.
BELIEF_ALGORITHM_INFO = {
    "andor": dict(name="AND-OR", full="AND-OR Search", l1="Kế hoạch", l2="môi trường không tất định",
                  color=(90, 230, 190), limit=150, frontier="recursion", optimal=False, cost=False, mode="andor",
                  gates=("GOAL_TEST(problem, state) ?", "state in path ?"), gate_col=((GOLD, MUTED), (RED, GREEN)),
                  replay="Xem kế hoạch", node_label="Lời gọi kế", hotkey="o",
                  table="cây AND-OR theo độ sâu  (góc = hành động dẫn tới)"),
    "beam": dict(name="Beam", full="Local Beam Search", l1="Chùm k", l2="giữ k trạng thái tốt nhất",
                 color=(230, 232, 245), limit=None, frontier="local", optimal=False, cost=False, mode="beam",
                 gates=("is_goal(problem, state) ?", "VALUE state > VALUE top ?"), gate_col=((GOLD, MUTED), (GREEN, MUTED)),
                 replay="Chạy đường đi", node_label="Vòng kế", hotkey="k",
                 table="từng vòng: k trạng thái, rồi successors  (góc = VALUE)"),
}
