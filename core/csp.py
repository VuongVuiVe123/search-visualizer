"""Bài toán thỏa ràng buộc (CSP): biến, miền giá trị, các biến kề, các cung và ràng buộc hai ngôi."""


class CSP:
    def __init__(self, variables, domains, neighbors, arcs, constraint):
        self.variables = variables
        self.domains = domains
        self.neighbors = neighbors
        self.arcs = arcs                  # chỉ AC-3 dùng: danh sách cung (Xi, Xj)
        self.constraint = constraint      # constraint(Xi, x, Xj, y) -> True nếu Xi = x và Xj = y đi được với nhau


def copy_domains(domains):
    new_domains = {}
    for var in domains:
        new_domains[var] = list(domains[var])
    return new_domains
