"""Cổng giao tiếp giữa giao diện web (JavaScript, qua Pyodide) và Python. Mọi hàm nhận / trả chuỗi JSON.

Bên JavaScript gọi các hàm này trong web/shared/engine.js (đối tượng PY).
"""
import json

from core.algorithms import (ALGORITHMS, BEAM_K, BELIEF_ALGORITHMS, DEEPENING_ALGORITHMS, LIMITED_ALGORITHMS,
                             LOCAL_ALGORITHMS, ORDER, RECURSIVE_ALGORITHMS)
from core.belief import ENVS
from problems import PROBLEMS, australia
from tracing import belief_tracer, dls_tracer, ids_tracer, local_tracer, rbfs_tracer
from tracing.algorithm_info import (ALGORITHM_INFO, BELIEF_ALGORITHM_INFO, DEEPENING_ALGORITHM_INFO,
                                    LIMITED_ALGORITHM_INFO, LOCAL_ALGORITHM_INFO)
from tracing.belief_tracer import AndOrRecording, BeamRecording, andor_tree, tree_index
from tracing.csp_tracer import CSP_INFO, INFERENCE_NAMES, CSPRecording, solution_text
from tracing.dls_tracer import DLSRecording
from tracing.ids_tracer import IDSRecording
from tracing.local_tracer import HillRecording, SARecording
from tracing.rbfs_tracer import RBFSRecording
from tracing.stats import (fit_limit, quick, quick_belief, quick_deepening, quick_limited, quick_local, random_belief,
                           random_deepening, random_env, random_initial, random_limited, random_local,
                           shallowest)

MODES = dict(LOCAL_ALGORITHMS, **RECURSIVE_ALGORITHMS)      # các thuật toán vẽ theo kiểu riêng: hill, sa, rbfs
from tracing.tracer import Recording, algorithm_code, take_line


def _info_json(info):
    return {
        "name": info["name"], "full": info["full"], "l1": info["l1"], "l2": info["l2"],
        "color": list(info["color"]), "limit": info["limit"], "frontier": info["frontier"],
        "cost": info["cost"], "gates": list(info["gates"]), "hotkey": info.get("hotkey", info["name"][0].lower()),
        "prio": info.get("prio"),
    }


def algos_json(_arg=""):
    """Danh sách thuật toán (theo thứ tự ORDER): thông tin hiển thị + mã nguồn thật của hàm (để tô sáng từng dòng).
    DLS hiển thị cả hai hàm recursive_dls và DLS; IDS hiển thị ba hàm IDS, DLS, Recursive_DLS.
    Với hai thuật toán đệ quy này, "Node kế" nhảy tới dòng is_goal (mỗi lời gọi xét một nút)."""
    out = {}
    for key in ORDER:
        if key in ALGORITHMS:
            out[key] = dict(_info_json(ALGORITHM_INFO[key]), code=algorithm_code(key)[0], takeLine=take_line(key),
                            sig=f"{ALGORITHMS[key].__name__}(problem)")
        elif key in LIMITED_ALGORITHMS:
            info = LIMITED_ALGORITHM_INFO[key]
            out[key] = dict(_info_json(info), code=dls_tracer.CODE, takeLine=dls_tracer.NODE_LINE,
                            sig=f"{info['name']}(problem, limit)", maxDepth=info["max_depth"], limited=True)
        elif key in DEEPENING_ALGORITHMS:
            info = DEEPENING_ALGORITHM_INFO[key]
            out[key] = dict(_info_json(info), code=ids_tracer.CODE, takeLine=ids_tracer.NODE_LINE,
                            sig=f"{info['name']}(problem)", maxDepth=info["max_depth"], deepening=True)
        elif key in MODES:
            info = LOCAL_ALGORITHM_INFO[key]
            code, line = ((rbfs_tracer.CODE, rbfs_tracer.NODE_LINE) if key == "rbfs"
                          else (local_tracer.CODE[key], local_tracer.NODE_LINE[key]))
            out[key] = dict(_info_json(info), code=code, takeLine=line, mode=info["mode"],
                            sig=f"{MODES[key].__name__}(problem{', schedule' if key == 'sa' else ''})",
                            gateCol=[[list(c) for c in pair] for pair in info["gate_col"]], replay=info["replay"],
                            nodeLabel=info["node_label"], table=info["table"])
        elif key in BELIEF_ALGORITHMS:
            info = BELIEF_ALGORITHM_INFO[key]
            out[key] = dict(_info_json(info), code=belief_tracer.CODE[key], takeLine=belief_tracer.NODE_LINE[key],
                            mode=info["mode"], sig=f"{BELIEF_ALGORITHMS[key].__name__}(problem{', k' if key == 'beam' else ''})",
                            gateCol=[[list(c) for c in pair] for pair in info["gate_col"]], replay=info["replay"],
                            nodeLabel=info["node_label"], table=info["table"], k=BEAM_K)
    return json.dumps(out, ensure_ascii=False)


def problem_json(arg):
    """Trạng thái đầu / đích / bài mẫu của một bài toán (khai báo trong problems/<tên>.py)."""
    pmod = PROBLEMS[json.loads(arg)]

    def norm(ps):       # [nhãn, đầu, đích, giới hạn độ sâu (chỉ bài mẫu DLS có)]
        return [[p[0], p[1], p[2] if len(p) > 2 else pmod.GOAL_STATE, p[3] if len(p) > 3 else None] for p in ps]
    presets = pmod.PRESETS
    presets = {k: norm(v) for k, v in presets.items()} if isinstance(presets, dict) else norm(presets)
    limited = {k: norm(pmod.DLS_PRESETS) for k in LIMITED_ALGORITHMS if hasattr(pmod, "DLS_PRESETS")}
    limited.update({k: norm(pmod.IDS_PRESETS) for k in DEEPENING_ALGORITHMS if hasattr(pmod, "IDS_PRESETS")})
    limited.update({k: norm(v) for k, v in getattr(pmod, "ALGO_PRESETS", {}).items()})   # SA: phần tử thứ 4 là seed
    belief = {env: [[p[0], p[1], p[2], env, p[3]] for p in ps] for env, ps in pmod.BELIEF_PRESETS.items()}
    return json.dumps({"initial": pmod.INITIAL_STATE, "goal": pmod.GOAL_STATE, "presets": presets,
                       "limitedPresets": limited, "beliefPresets": belief, "defaultPreset": pmod.DEFAULT_PRESET},
                      ensure_ascii=False)


def _frontier_problem(pid, algo, init, goal, env):
    """BFS / DFS / UCS / Greedy / A*. Với BFS, DFS: env = "sensorless" / "partial" thì chạy trên không gian belief
    (core/belief.py, init là danh sách trạng thái), còn lại là bài toán thường."""
    if env in ENVS:
        return PROBLEMS[pid].make_belief_problem(init, goal)
    return PROBLEMS[pid].make_problem(init, goal)


def record_json(arg):
    pid, algo, init, goal, limit = json.loads(arg)
    if algo in BELIEF_ALGORITHMS:
        return _record_belief(pid, algo, init, goal, limit)
    if algo in MODES:
        return _record_mode(pid, algo, init, goal, limit)
    if algo in LIMITED_ALGORITHMS:
        return _record_limited(pid, init, goal, limit)
    if algo in DEEPENING_ALGORITHMS:
        return _record_deepening(pid, init, goal)
    rec = Recording(algo, pid, _frontier_problem(pid, algo, init, goal, limit))
    events = []
    for e in rec.events:
        ch = e["child"]
        events.append({
            "line": e["line"], "cap": e["cap"], "dur": e["dur"], "kind": e["kind"], "act": e["act"],
            "child": None if ch is None else {"state": ch[0], "parent": ch[1], "key": ch[2], "cost": ch[3], "prio": ch[4]},
            "childEid": e["child_eid"], "frontier": e["frontier"], "explored": e["explored"], "tn": e["tn"],
            "gate": e["gate"], "verdict": e["verdict"], "match": e["match"], "scanMatch": e["scan_match"],
            "nodeState": e["node_state"], "nodeEid": e["node_eid"], "nodeDepth": e["node_depth"],
            "nodeCost": e["node_cost"], "nodePrio": e["node_prio"],
            "path": e["path"],
        })
    return json.dumps({
        "events": events,
        "solution": rec.solution,
        "nodes": rec.nodes,
        "env": limit if limit in ENVS else None,
    }, separators=(",", ":"), ensure_ascii=False)


def _record_limited(pid, init, goal, limit):
    """Như record_json nhưng cho DLS: frontier = ngăn xếp lời gọi; thêm nv (số nút đã thăm), nc (số nút bị cắt),
    limit (limit của lời gọi đang chạy); bảng nút có thêm limit, ret, retAt; cutoffs = các nút bị cắt theo thứ tự."""
    rec = DLSRecording(pid, PROBLEMS[pid].make_problem(init, goal), limit)
    events = []
    for e in rec.events:
        ch = e["child"]
        events.append({
            "line": e["line"], "cap": e["cap"], "dur": e["dur"], "kind": e["kind"], "act": e["act"],
            "child": None if ch is None else {"state": ch[0], "parent": ch[1], "key": ch[2], "cost": None, "limit": ch[3]},
            "childEid": e["child_eid"], "frontier": e["stack"], "explored": [], "tn": e["tn"], "nv": e["nv"], "nc": e["nc"],
            "gate": e["gate"], "verdict": e["verdict"], "match": None, "scanMatch": None,
            "nodeState": e["node_state"], "nodeEid": e["node_eid"], "nodeDepth": e["node_depth"], "nodeCost": 0,
            "limit": e["limit"], "path": e["path"],
        })
    nodes = [{"state": n["state"], "parent": n["parent"], "action": n["action"], "depth": n["depth"],
              "limit": n["limit"], "ret": n["ret"], "retAt": n["ret_at"]} for n in rec.nodes]
    result = "found" if isinstance(rec.result, list) else rec.result
    return json.dumps({"events": events, "solution": rec.solution, "nodes": nodes, "cutoffs": rec.cutoffs,
                       "limit": limit, "result": result}, separators=(",", ":"), ensure_ascii=False)


def _record_deepening(pid, init, goal):
    """Như _record_limited nhưng cho IDS: thêm it (vòng IDS đang chạy, tức giá trị depth) cho mỗi sự kiện và mỗi nút;
    giao diện chỉ vẽ các nút và các nút bị cắt của vòng đang chạy."""
    rec = IDSRecording(pid, PROBLEMS[pid].make_problem(init, goal))
    events = []
    for e in rec.events:
        ch = e["child"]
        events.append({
            "line": e["line"], "cap": e["cap"], "dur": e["dur"], "kind": e["kind"], "act": e["act"],
            "child": None if ch is None else {"state": ch[0], "parent": ch[1], "key": ch[2], "cost": None, "limit": ch[3]},
            "childEid": e["child_eid"], "frontier": e["stack"], "explored": [], "tn": e["tn"], "nv": e["nv"], "nc": e["nc"],
            "it": e["it"], "gate": e["gate"], "verdict": e["verdict"], "match": None, "scanMatch": None,
            "nodeState": e["node_state"], "nodeEid": e["node_eid"], "nodeDepth": e["node_depth"], "nodeCost": 0,
            "limit": e["limit"], "path": e["path"],
        })
    nodes = [{"state": n["state"], "parent": n["parent"], "action": n["action"], "depth": n["depth"], "it": n["it"],
              "limit": n["limit"], "ret": n["ret"], "retAt": n["ret_at"]} for n in rec.nodes]
    result = "found" if isinstance(rec.result, list) else rec.result
    return json.dumps({"events": events, "solution": rec.solution, "nodes": nodes, "cutoffs": rec.cutoffs,
                       "limit": None, "result": result}, separators=(",", ":"), ensure_ascii=False)


def _num(v):
    """JSON không có Infinity: vô cùng gửi sang JavaScript thành chuỗi "∞"."""
    return "∞" if v == float("inf") else v


def _record_mode(pid, algo, init, goal, seed):
    """Hill Climbing, SA, RBFS. Các khung dưới (frontier / explored của thuật toán khác) dùng lại cho:
        Hill  frontier = các hàng xóm (successors) của current,  explored = đường leo (path)
        SA    frontier = [],                                    explored = các trạng thái current đã đi qua (trail:
              các nút 0, 1, ..., tn - 1; để gói JSON nhỏ, giao diện tự dựng danh sách này từ tn)
        RBFS  frontier = ngăn xếp lời gọi,                      explored = các nút con của lời gọi trên đỉnh
    seed: chỉ SA dùng (random.seed(seed) trước khi chạy)."""
    problem = PROBLEMS[pid].make_problem(init, goal)
    out = {"seed": None}
    if algo == "hill":
        rec = HillRecording(pid, problem)
    elif algo == "sa":
        seed = 1 if seed is None else seed
        rec = SARecording(pid, problem, seed)
        out.update(seed=seed, vmin=rec.vmin, vmax=rec.vmax,
                   series=[[t, T, vb, vn, va, code] for t, T, vb, vn, va, code in rec.series])
    else:
        rec = RBFSRecording(pid, problem, cap=4 * LOCAL_ALGORITHM_INFO["rbfs"]["limit"])
    events = []
    for e in rec.events:
        ch = e["child"]
        ev = {
            "line": e["line"], "cap": e["cap"], "dur": e["dur"], "kind": e["kind"], "act": e["act"],
            "child": None if ch is None else {"state": ch[0], "key": ch[1]},
            "childEid": e["child_eid"], "tn": e["tn"], "gate": e["gate"], "verdict": e["verdict"],
            "match": None, "scanMatch": None, "nodeState": e["node_state"], "nodeEid": e["node_eid"],
            "nodeDepth": e.get("node_depth", 0), "nodeCost": 0,
        }
        if algo == "hill":
            ev.update(frontier=e["succ"], explored=e["path"], path=e["path"], best=e["best"], step=e["step"],
                      nodeVal=e["node_val"], childVal=e["child_val"])
        elif algo == "sa":
            ev.update(frontier=[], explored=[], path=(), t=e["t"], T=e["T"], delta=e["delta"], p=e["p"],
                      r=e["r"], nh=e["nh"], counts=e["counts"], nodeVal=e["node_val"], childVal=e["child_val"])
        else:
            ev.update(frontier=e["stack"], explored=e["succ"], path=e["path"], best=e["best"], alt=_num(e["alt"]),
                      fLimit=_num(e["f_limit"]), nodeF=_num(e["node_f"]), calls=e["calls"],
                      limits=[_num(f[1]) for f in e["frames"]])
        events.append(ev)
    nodes = []
    for n in rec.nodes:
        nd = {"state": n["state"], "parent": n["parent"], "action": n["action"], "depth": n["depth"]}
        if algo == "rbfs":
            nd.update(g=n["g"], h=n["h"], fh=[[i, _num(f)] for i, f in n["fh"]], ret=n["ret"], retAt=n["ret_at"])
        else:
            nd["value"] = n["value"]
        nodes.append(nd)
    out.update(events=events, solution=rec.solution, nodes=nodes)
    return json.dumps(out, separators=(",", ":"), ensure_ascii=False)


def _record_belief(pid, algo, init, goal, param):
    """AND-OR và Local Beam Search. Các khung dưới dùng lại chỗ frontier / explored:
        AND-OR  frontier = ngăn xếp OR (path + state),   explored = các kết quả của hành động đang xét (states của
                AND_SEARCH), outsSt = "ok" / "fail" / null cho từng kết quả; planLines = kế hoạch in theo dòng
        Beam    frontier = k trạng thái của vòng đang chạy, explored = successors gom được, picked = các nút k_best đã chọn
    param: kiểu môi trường với AND-OR (robot hút bụi: "slip" / "erratic"), seed của random với Beam."""
    pmod = PROBLEMS[pid]
    problem = pmod.make_problem(init, goal, param if algo == "andor" else None)
    out = {"seed": param}
    if algo == "andor":
        rec = AndOrRecording(pid, problem, cap=2 * BELIEF_ALGORITHM_INFO["andor"]["limit"])
        r = rec.result
        out.update(planLines=rec.lines, result="failure" if r == "failure" else ("empty" if len(r) == 0 else "plan"),
                   replay=rec.replay_states, model=getattr(pmod, "MODEL_TEXT", {}).get(param or "erratic")
                   if pid == "vacuum" else "ô trống có thể trượt hụt (đứng yên)")
        tnodes, tdepth, complete = andor_tree(problem)
        out["tree"] = {"nodes": tnodes, "maxD": tdepth, "complete": complete, "eid": tree_index(tnodes, rec.nodes)}
    else:
        param = 1 if param is None else param
        rec = BeamRecording(pid, problem, param)
        out.update(seed=param, k=rec.k, found=rec.found is not None)
    events = []
    for e in rec.events:
        ch = e["child"]
        ev = {
            "line": e["line"], "cap": e["cap"], "dur": e["dur"], "kind": e["kind"], "act": e["act"],
            "child": None if ch is None else {"state": ch[0], "key": ch[1]},
            "childEid": e["child_eid"], "tn": e["tn"], "gate": e["gate"], "verdict": e["verdict"],
            "match": None, "scanMatch": None, "nodeState": e["node_state"], "nodeEid": e["node_eid"],
            "nodeDepth": e.get("node_depth", 0), "nodeCost": 0, "path": e["path"],
            "nodeTitle": e["node_title"], "childTitle": e["child_title"],
        }
        if algo == "andor":
            ev.update(frontier=e["stack"], explored=e["outs"], outsSt=e["outs_st"], ors=e["ors"])
        else:
            ev.update(frontier=e["beam"], explored=e["pool"], picked=e["picked"], round=e["round"],
                      nodeVal=e["node_val"], childVal=e["child_val"], bestVal=e["best_val"])
        events.append(ev)
    nodes = []
    for n in rec.nodes:
        nd = {"state": n["state"], "parent": n["parent"], "action": n["action"], "depth": n["depth"]}
        if algo == "andor":
            nd.update(ret=n["ret"], retAt=n["ret_at"], k=n["k"], n=n["n"])
        else:
            nd["value"] = n["value"]
        nodes.append(nd)
    out.update(events=events, solution=rec.solution, nodes=nodes)
    return json.dumps(out, separators=(",", ":"), ensure_ascii=False)


def quick_json(arg):
    """[số bước, số nút đã mở] hoặc null nếu bài quá lớn.
    Với DLS: [số bước, số nút đã sinh, giới hạn nhỏ nhất tìm thấy lời giải] hoặc null.
    Với IDS: [số bước, số nút đã sinh qua mọi vòng, depth của vòng tìm thấy lời giải] hoặc null."""
    pid, algo, init, goal, *seed = json.loads(arg)
    if algo in BELIEF_ALGORITHMS:   # [số bước, số nút, câu nhận xét, có kết quả không] hoặc null (AND-OR quá lớn)
        param = seed[0] if seed else None
        problem = PROBLEMS[pid].make_problem(init, goal, param if algo == "andor" else None)
        return json.dumps(quick_belief(algo, problem, param), ensure_ascii=False)
    if seed and seed[0] in ENVS:            # BFS / DFS trên belief: [số bước, số nút đã mở]
        return json.dumps(quick(algo, _frontier_problem(pid, algo, init, goal, seed[0])))
    problem = PROBLEMS[pid].make_problem(init, goal)
    if algo in MODES:          # [số bước, số nút, câu nhận xét, có tới đích không] hoặc null (RBFS quá lớn)
        return json.dumps(quick_local(algo, problem, (seed[0] if seed and seed[0] is not None else 1)),
                          ensure_ascii=False)
    if algo in LIMITED_ALGORITHMS:
        return json.dumps(shallowest(algo, problem))
    if algo in DEEPENING_ALGORITHMS:
        return json.dumps(quick_deepening(algo, problem))
    return json.dumps(quick(algo, problem))


def limit_json(arg):
    """DLS với một giới hạn cụ thể: ["found" / "cutoff" / "failure", số bước, số nút đã sinh] hoặc null nếu quá lớn."""
    pid, algo, init, goal, limit = json.loads(arg)
    return json.dumps(quick_limited(algo, PROBLEMS[pid].make_problem(init, goal), limit))


def fit_json(arg):
    """Giới hạn độ sâu nên dùng cho một bài tự đặt (xem stats.fit_limit)."""
    pid, algo, init, goal = json.loads(arg)
    return json.dumps(fit_limit(algo, PROBLEMS[pid].make_problem(init, goal)))


def solvable_json(arg):
    pid, init, goal = json.loads(arg)
    return json.dumps(PROBLEMS[pid].solvable(tuple(init), tuple(goal)))


def random_json(arg):
    """Trả về [trạng thái đầu, trạng thái đích] (DLS: thêm giới hạn độ sâu);
    nếu không đưa đích thì bài toán tự chọn đích ngẫu nhiên."""
    pid, algo, goal, *env = json.loads(arg)
    if env and env[0] in ENVS:                              # BFS / DFS trên belief: [đầu, đích, môi trường, ghi chú]
        return json.dumps(list(random_env(pid, algo, env[0], goal)), ensure_ascii=False)
    if algo in BELIEF_ALGORITHMS:                           # [đầu, đích, seed (Beam) / kiểu môi trường (AND-OR)]
        return json.dumps(list(random_belief(pid, algo, goal)))
    if algo in MODES:                                       # [đầu, đích, seed (chỉ SA, còn lại null)]
        return json.dumps(list(random_local(pid, algo, goal)))
    if algo in LIMITED_ALGORITHMS:
        return json.dumps(list(random_limited(pid, algo, goal)))
    if algo in DEEPENING_ALGORITHMS:
        return json.dumps(list(random_deepening(pid, algo, goal)) + [None])
    return json.dumps(list(random_initial(pid, algo, goal)))


# ----- CSP (tô màu bản đồ Úc): AC-3 và Backtracking, xem tracing/csp_tracer.py và web/australia/ -----

def csp_info_json():
    return json.dumps({"algos": CSP_INFO, "inferences": INFERENCE_NAMES, "presets": australia.PRESETS,
                       "colors": australia.COLORS, "edges": australia.EDGES}, ensure_ascii=False)


def csp_record_json(arg):
    """arg: [thuật toán, đề bài (setup), kiểu suy diễn "fc" / "none"]."""
    algo, setup, inference = json.loads(arg)
    rec = CSPRecording(algo, setup, inference)
    return json.dumps({"code": rec.code, "events": rec.events, "rows": rec.rows, "dom0": rec.dom0, "found": rec.found,
                       "variables": rec.csp.variables, "arcs": rec.csp.arcs, "result": solution_text(rec)}, ensure_ascii=False)


def csp_random_json(arg):
    return json.dumps(australia.random_setup(json.loads(arg)))
