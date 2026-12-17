"""Chạy thuật toán ngay trong cửa sổ dòng lệnh, không cần giao diện.

    python run_console.py                  DFS, robot hút bụi
    python run_console.py bfs              BFS, robot hút bụi
    python run_console.py dfs puzzle8      DFS, 8-puzzle
    python run_console.py ucs puzzle8      UCS, 8-puzzle (in thêm chi phí g của từng bước)
    python run_console.py dls puzzle8 2    DLS giới hạn độ sâu 2 (bỏ số thì chạy lần lượt giới hạn 1 và 2)
    python run_console.py ids puzzle8      IDS (gọi DLS với giới hạn 0, 1, 2, ... tới khi hết "cutoff")
    python run_console.py astar puzzle8    A* (in thêm chi phí g); greedy: Greedy Best-First Search
    python run_console.py hill puzzle8     Hill Climbing (in đường leo và VALUE từng bước)
    python run_console.py sa puzzle8 5     Simulated Annealing với random.seed(5) (bỏ số thì seed 1)
    python run_console.py rbfs puzzle8     RBFS (in thêm chi phí g)
    python run_console.py andor vacuum     AND-OR Search, in kế hoạch có điều kiện (robot: thêm "slip" hoặc "erratic")
    python run_console.py beam puzzle8 1   Local Beam Search k = 3 với random.seed(1) (bỏ số thì seed 1)

Trạng thái đầu / đích lấy từ INITIAL_STATE / GOAL_STATE trong problems/<tên bài>.py.
"""
import sys

import random

from core.algorithms import (ALGORITHMS, AND_OR_SEARCH, BEAM_K, DEEPENING_ALGORITHMS, DLS, HILL_CLIMBING,
                             LOCAL_BEAM_SEARCH, RECURSIVE_ALGORITHMS, SIMULATED_ANNEALING, schedule)
from core.algorithms.and_or import failure
from core.local_search import value_of
from core.problem import is_goal
from tracing.belief_tracer import state_text
from problems import PROBLEMS


def print_state(state):
    if isinstance(state[0], tuple):          # bàn cờ 3x3 (8-puzzle): in từng hàng
        for row in state:
            print(list(row))
    else:                                    # robot hút bụi: in trên một dòng
        print("[" + ", ".join(state) + "]")
    print()


def move_cost(problem, prev_state, state):
    """Chi phí đi từ prev_state sang state: tìm hành động nối hai trạng thái rồi hỏi step_cost."""
    for action in problem.actions(prev_state):
        if problem.result(prev_state, action) == state:
            return problem.step_cost(prev_state, action)
    return 0


def in_ket_qua(result, limit):
    """In kết quả một lần chạy DLS: "cutoff", "failure" hoặc từng bước của lời giải."""
    print("===== Giới hạn độ sâu =", limit, "=====")
    if result == "cutoff":
        print("Cutoff: chưa tìm thấy lời giải trong giới hạn độ sâu này")
    elif result == "failure":
        print("Failure: không có lời giải")
    else:
        for i in range(len(result)):
            print("Bước", i)
            print_state(result[i])
        print("Số bước:", len(result) - 1)
    print()


def main_dls(problem, limits):
    for limit in limits:
        in_ket_qua(DLS(problem, limit), limit)


def main_hill(problem):
    current, path = HILL_CLIMBING(problem)
    for i in range(len(path)):
        print("Bước", i, "- VALUE =", value_of(problem, path[i]))
        print_state(path[i])
    if current == problem.goal_condition:
        print("Tới đích sau", len(path) - 1, "bước leo")
    else:
        print("Dừng sau", len(path) - 1, "bước leo: kẹt ở cực đại cục bộ, chưa tới đích")


def main_sa(problem, seed):
    random.seed(seed)
    current, history = SIMULATED_ANNEALING(problem, schedule)
    for t, T, before, next_state, delta, outcome in history:
        if outcome != "từ chối":
            print("t =", t, "| T =", round(T, 3), "| delta =", delta, "|", outcome)
    nhan = sum(1 for row in history if row[5] != "từ chối")
    print("Số lần lặp:", len(history), "| nhận:", nhan, "| từ chối:", len(history) - nhan)
    print("Trạng thái cuối (VALUE =", value_of(problem, current), "):")
    print_state(current)
    print("Tới đích" if current == problem.goal_condition else "Chưa tới đích")


def in_ke_hoach(plan, indent=""):
    """In kế hoạch có điều kiện của AND-OR như hàm in_ke_hoach của notebook."""
    if plan == failure:
        print(indent + "failure")
        return
    if len(plan) == 0:
        print(indent + "empty_plan (đã tới goal)")
        return
    print(indent + "Làm:", plan[0])
    conditional_plan = plan[1]
    for state in conditional_plan:
        print(indent + "  Nếu state =", state_text(state))
        in_ke_hoach(conditional_plan[state], indent + "    ")


def main_beam(problem, seed):
    random.seed(seed)
    result, history = LOCAL_BEAM_SEARCH(problem, BEAM_K)
    for i in range(len(history)):
        print("Vòng", i)
        for state in history[i]:
            line = "    " + state_text(state) + "  VALUE = " + str(value_of(problem, state))
            if is_goal(problem, state):
                line = line + "  <- goal"
            print(line)
    print()
    if result is None:
        print("Không tìm thấy lời giải (failure)")
    else:
        print("Tìm thấy goal ở vòng", len(history) - 1)
        print_state(result)


def main(algo="dfs", problem_id="vacuum", limit=None):
    pmod = PROBLEMS[problem_id]
    if algo == "andor":                  # limit = kiểu môi trường của robot hút bụi ("slip" / "erratic")
        problem = pmod.make_problem(pmod.INITIAL_STATE, pmod.GOAL_STATE, limit)
        print("State ban đầu:", state_text(problem.initial_state))
        in_ke_hoach(AND_OR_SEARCH(problem))
        return
    problem = pmod.make_problem(pmod.INITIAL_STATE, pmod.GOAL_STATE)
    if algo == "beam":
        main_beam(problem, int(limit) if limit is not None else 1)
        return
    if algo == "dls":
        main_dls(problem, [int(limit)] if limit is not None else [1, 2])
        return
    if algo == "hill":
        main_hill(problem)
        return
    if algo == "sa":
        main_sa(problem, int(limit) if limit is not None else 1)
        return
    if algo in RECURSIVE_ALGORITHMS:
        path = RECURSIVE_ALGORITHMS[algo](problem)
    elif algo in DEEPENING_ALGORITHMS:
        result = DEEPENING_ALGORITHMS[algo](problem)
        path = None if result == "failure" else result
    else:
        path = ALGORITHMS[algo](problem)
    if path is None:
        print("Không tìm thấy lời giải")
        return
    show_cost = algo in ("ucs", "greedy", "astar", "rbfs")
    total = 0
    for i in range(len(path)):
        if i > 0:
            total = total + move_cost(problem, path[i - 1], path[i])
        if show_cost:
            print("Bước", i, "- chi phí g =", total)
        else:
            print("Bước", i)
        print_state(path[i])
    print("Số bước:", len(path) - 1)
    if show_cost:
        print("Tổng chi phí:", total)


if __name__ == "__main__":
    main(*sys.argv[1:])
