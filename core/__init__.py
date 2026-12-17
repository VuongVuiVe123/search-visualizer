"""CORE: phần thuật toán tìm kiếm.

Không có giao diện, không có lời thuyết minh, không có màu sắc. Chỉ có:
    node.py             Node (có path_cost = chi phí g, priority cho Greedy / A*), child_node, solution
    problem.py          Problem (có step_cost, heuristic), is_goal
    data_structures.py  Stack (push, pop) cho DFS, Queue (enqueue, dequeue) cho BFS, is_empty
    priority_queue.py   PriorityQueue (push, pop theo chi phí g) cho UCS
    best_first.py       PriorityQueue (push, pop theo priority), h_value, find_in_frontier cho Greedy, A* (h_value cả RBFS)
    local_search.py     value_of, expand (trạng thái kề) cho Hill Climbing và Simulated Annealing
    algorithms/         mỗi thuật toán một tệp: bfs.py, dfs.py, ucs.py, dls.py, ids.py, greedy.py, astar.py,
                        hill_climbing.py, simulated_annealing.py, rbfs.py
"""
