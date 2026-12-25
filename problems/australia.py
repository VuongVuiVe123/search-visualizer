"""Bài toán CSP: tô màu bản đồ nước Úc (và bài nhỏ A < B < K, A khác K).

Đề bài (setup) là một dict:
    {"kind": "map", "order": [...], "assigned": {"WA": "R"}}   tô màu bản đồ; order = thứ tự chọn biến,
                                                               assigned = các vùng đã cho sẵn màu
    {"kind": "abk"}                                            ba biến A, B, K với A < B, B < K, A != K
"""
import random

from core.csp import CSP

VARIABLES = ["WA", "NT", "SA", "Q", "NSW", "V", "T"]
COLORS = ["R", "G", "B"]
EDGES = [("WA", "NT"), ("WA", "SA"), ("NT", "Q"), ("NT", "SA"), ("SA", "Q"),
         ("SA", "NSW"), ("SA", "V"), ("V", "NSW"), ("NSW", "Q")]


def make_neighbors(variables, edges):
    neighbors = {}
    for var in variables:
        neighbors[var] = []
    for x, y in edges:
        neighbors[x].append(y)
        neighbors[y].append(x)
    return neighbors


def different(Xi, x, Xj, y):
    return x != y


def make_map_csp(order, assigned):
    domains = {}
    for var in order:
        domains[var] = list(COLORS)
    for var in assigned:
        domains[var] = [assigned[var]]
    arcs = []
    for x, y in EDGES:
        arcs.append((x, y))
        arcs.append((y, x))
    return CSP(order, domains, make_neighbors(order, EDGES), arcs, different)


def less(x, y):
    return x < y


def greater(x, y):
    return x > y


def not_equal(x, y):
    return x != y


RELATIONS = {
    ("A", "B"): less, ("B", "A"): greater,
    ("B", "K"): less, ("K", "B"): greater,
    ("A", "K"): not_equal, ("K", "A"): not_equal,
}


def constraint_abk(Xi, x, Xj, y):
    return RELATIONS[(Xi, Xj)](x, y)


def make_abk_csp():
    variables = ["A", "B", "K"]
    domains = {"A": [1, 2, 3], "B": [1, 2, 3], "K": [1, 2]}
    neighbors = {"A": ["B", "K"], "B": ["A", "K"], "K": ["B", "A"]}
    arcs = [("A", "B"), ("B", "A"), ("B", "K"), ("K", "B"), ("A", "K"), ("K", "A")]
    return CSP(variables, domains, neighbors, arcs, constraint_abk)


def make_csp(setup):
    if setup["kind"] == "abk":
        return make_abk_csp()
    return make_map_csp(list(setup["order"]), setup["assigned"])


def map_setup(order=None, assigned=None):
    return {"kind": "map", "order": list(order or VARIABLES), "assigned": dict(assigned or {})}


PRESETS = {
    "ac3": [
        ["WA=R, Q=G", map_setup(assigned={"WA": "R", "Q": "G"})],
        ["WA=R, NT=G", map_setup(assigned={"WA": "R", "NT": "G"})],
        ["A < B < K", {"kind": "abk"}],
    ],
    "backtracking": [
        ["Thứ tự 1", map_setup(["WA", "NT", "SA", "V", "Q", "NSW", "T"])],
        ["Thứ tự 2", map_setup(["WA", "NT", "NSW", "Q", "SA", "V", "T"])],
        ["A < B < K", {"kind": "abk"}],
    ],
}


def random_setup(algo):
    """AC-3: cho sẵn màu 1-3 vùng ngẫu nhiên. Backtracking: thứ tự chọn biến ngẫu nhiên."""
    if algo == "ac3":
        names = random.sample(VARIABLES, random.randint(1, 3))
        return map_setup(assigned={var: random.choice(COLORS) for var in VARIABLES if var in names})
    return map_setup(random.sample(VARIABLES, len(VARIABLES)))
