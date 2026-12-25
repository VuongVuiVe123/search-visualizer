"""Backtracking Search cho CSP, có thể kèm suy diễn (INFERENCE): FORWARD_CHECKING hoặc NO_INFERENCE."""
from core.csp import copy_domains


def is_complete(assignment, csp):
    return len(assignment) == len(csp.variables)


def SELECT_UNASSIGNED_VARIABLE(assignment, csp):
    for var in csp.variables:
        if var not in assignment:
            return var
    return None


def ORDER_DOMAIN_VALUES(var, assignment, csp):
    return list(csp.domains[var])


def add_inferences(csp, inferences):
    for var in inferences:
        for value in inferences[var]:
            csp.domains[var].remove(value)


def remove_inferences(csp, inferences, saved_domains):
    for var in inferences:
        csp.domains[var] = saved_domains[var]


def BACKTRACKING_SEARCH(csp, INFERENCE):
    return BACKTRACK({}, csp, INFERENCE)


def BACKTRACK(assignment, csp, INFERENCE):
    if is_complete(assignment, csp):
        return assignment
    var = SELECT_UNASSIGNED_VARIABLE(assignment, csp)
    for value in ORDER_DOMAIN_VALUES(var, assignment, csp):
        if is_consistent(var, value, assignment, csp):
            assignment[var] = value
            saved_domains = copy_domains(csp.domains)
            inferences = INFERENCE(csp, var, value, assignment)
            if inferences is not None:
                add_inferences(csp, inferences)
                result = BACKTRACK(assignment, csp, INFERENCE)
                if result is not None:
                    return result
                remove_inferences(csp, inferences, saved_domains)
            del assignment[var]
    return None


def is_consistent(var, value, assignment, csp):
    for neighbor in csp.neighbors[var]:
        if neighbor in assignment:
            if not csp.constraint(var, value, neighbor, assignment[neighbor]):
                return False
    return True


def NO_INFERENCE(csp, var, value, assignment):
    return {}


def FORWARD_CHECKING(csp, var, value, assignment):
    inferences = {}
    for neighbor in csp.neighbors[var]:
        if neighbor not in assignment:
            removed = []
            for y in csp.domains[neighbor]:
                if not csp.constraint(var, value, neighbor, y):
                    removed.append(y)
            if len(removed) == len(csp.domains[neighbor]):
                return None
            inferences[neighbor] = removed
    return inferences
