"""Phần dùng chung của Greedy Best-First Search và A*.

Hàng đợi ưu tiên ở đây xếp các nút theo node.priority tăng dần (khác priority_queue.py của UCS xếp theo path_cost):
    Greedy:  priority = h(n)            chỉ nhìn ước lượng còn lại tới đích
    A*:      priority = g(n) + h(n)     chi phí đã đi + ước lượng còn lại
    push  chèn nút vào đúng chỗ theo priority (nút cùng priority thì nút vào sau đứng sau)
    pop   lấy nút ở ĐẦU hàng đợi, tức nút có priority NHỎ NHẤT
"""


def PriorityQueue():
    return []


def push(queue, node):
    i = 0
    while i < len(queue) and queue[i].priority <= node.priority:
        i += 1
    queue.insert(i, node)


def is_empty(queue):
    return len(queue) == 0


def pop(queue):
    if is_empty(queue):
        return None
    node = queue[0]
    del queue[0]
    return node


def h_value(problem, state):
    """Giá trị heuristic h của một trạng thái (bài toán tự định nghĩa hàm heuristic)."""
    return problem.heuristic(state, problem.goal_condition)


def find_in_frontier(frontier, state):
    """Tìm nút đang chờ trong frontier có cùng trạng thái; không có thì trả về None."""
    for n in frontier:
        if n.state == state:
            return n
    return None
