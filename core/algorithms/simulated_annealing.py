"""Luyện kim mô phỏng (Simulated Annealing).

Mỗi lần lặp chọn NGẪU NHIÊN một hàng xóm next_state:
  - tốt hơn (delta > 0) thì nhận luôn;
  - xấu hơn thì vẫn nhận với xác suất e^(delta / T), nhờ vậy có thể thoát khỏi cực đại cục bộ.
Nhiệt độ T = schedule(t) giảm dần theo t; T = 0 thì dừng.
Trả về (trạng thái cuối, history = danh sách (t, T, before, next_state, delta, outcome)).
Kết quả phụ thuộc random: giao diện gọi random.seed(seed) trước khi chạy để lần nào cũng giống nhau.
"""
import math
import random

from core.local_search import expand, value_of


def schedule(t):
    T = 0.98 ** t
    if T < 0.02:
        return 0
    return T


def SIMULATED_ANNEALING(problem, schedule):
    current = problem.initial_state
    history = []
    t = 0
    while True:
        t = t + 1
        T = schedule(t)
        if T == 0:
            return current, history

        next_state = random.choice(expand(problem, current))
        delta = value_of(problem, next_state) - value_of(problem, current)

        before = current
        if delta > 0:
            current = next_state
            outcome = "nhận (tốt hơn)"
        elif random.random() < math.exp(delta / T):
            current = next_state
            outcome = "nhận (theo xác suất)"
        else:
            outcome = "từ chối"
        history.append((t, T, before, next_state, delta, outcome))
