"""AC-3: làm cho mọi cung nhất quán bằng cách xóa các giá trị không còn giá trị nào bên kia đi cùng được."""


def REMOVE_FIRST(queue):
    arc = queue[0]
    del queue[0]
    return arc


def AC3(csp):
    queue = list(csp.arcs)
    while len(queue) > 0:
        Xi, Xj = REMOVE_FIRST(queue)
        if RM_INCONSISTENT_VALUES(csp, Xi, Xj):
            if len(csp.domains[Xi]) == 0:
                return False
            for Xk in csp.neighbors[Xi]:
                if (Xk, Xi) not in queue:
                    queue.append((Xk, Xi))
    return True


def RM_INCONSISTENT_VALUES(csp, Xi, Xj):
    removed = False
    for x in list(csp.domains[Xi]):
        satisfied = False
        for y in csp.domains[Xj]:
            if csp.constraint(Xi, x, Xj, y):
                satisfied = True
        if not satisfied:
            csp.domains[Xi].remove(x)
            removed = True
    return removed
