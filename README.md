# Search Visualizer

Trực quan hóa thuật toán tìm kiếm (BFS, DFS, UCS, DLS, IDS, Greedy, A*, Hill Climbing, Simulated Annealing, RBFS,
AND-OR Search, Local Beam Search) trên hai bài toán: **8-puzzle** và **robot hút bụi nhiều phòng**.
BFS và DFS còn chạy được trong môi trường **không cảm biến** (sensorless) và **quan sát một phần** (partially observable):
mỗi nút là một belief (tập trạng thái có thể đang xảy ra).
Bài toán thứ ba, **tô màu bản đồ Úc**, là bài toán thỏa ràng buộc (CSP), dùng **AC-3** và **Backtracking Search**
(có hoặc không có forward checking).
Mỗi dòng code đang chạy sáng lên và hiện đúng thứ nó làm trên hình (frontier, explored, bảng node).

Thuật toán viết gọn trong `core/` (`Node`, `child_node`, `solution`, `Stack`/`push`/`pop`, `Problem`, `DFS(problem)`);
giao diện chạy **chính hàm đó** và ghi lại từng dòng, không có bản viết lại riêng cho giao diện.

## Cấu trúc: 4 tầng, mỗi tầng một việc

```
core/                    ① THUẬT TOÁN (không có giao diện)
  node.py                Node (có path_cost = chi phí g), child_node, solution
  problem.py             Problem (có step_cost, heuristic, value, results, random_state), is_goal
  data_structures.py     Stack / push / pop (DFS), Queue / enqueue / dequeue (BFS), is_empty
  priority_queue.py      PriorityQueue / push / pop theo chi phí g (UCS)
  best_first.py          PriorityQueue / push / pop theo node.priority, h_value, find_in_frontier (Greedy, A*)
  local_search.py        value_of, expand (các trạng thái kề) cho Hill Climbing và Simulated Annealing
  belief.py              apply_action, make_belief_problem: BFS / DFS trên belief (không cảm biến, quan sát một phần)
  csp.py                 CSP (biến, miền, biến kề, cung, ràng buộc), copy_domains: cho AC-3 và Backtracking
  algorithms/
    dfs.py               def DFS(problem)
    bfs.py               def BFS(problem)
    ucs.py               def UCS(problem), find_in_frontier
    dls.py               def DLS(problem, limit), recursive_dls (đệ quy, có giới hạn độ sâu)
    ids.py               def IDS(problem), DLS, Recursive_DLS (sâu dần: giới hạn 0, 1, 2, ...)
    greedy.py            def GREEDY_BEST_FIRST_SEARCH(problem) (ưu tiên theo h)
    astar.py             def A_STAR_SEARCH(problem) (ưu tiên theo f = g + h)
    hill_climbing.py     def HILL_CLIMBING(problem), highest_valued_successor (leo đồi dốc nhất)
    simulated_annealing.py  def SIMULATED_ANNEALING(problem, schedule), schedule (luyện kim mô phỏng)
    rbfs.py              def RBFS(problem), RBFS_RECURSIVE, find_best, second_lowest_f (đệ quy theo f, có f_limit)
    and_or.py            def AND_OR_SEARCH(problem), OR_SEARCH, AND_SEARCH, GOAL_TEST (kế hoạch có điều kiện)
    local_beam.py        def LOCAL_BEAM_SEARCH(problem, k), all_successors, k_best (giữ k trạng thái cùng lúc)
    ac3.py               def AC3(csp), RM_INCONSISTENT_VALUES, REMOVE_FIRST (nhất quán cung)
    backtracking.py      def BACKTRACKING_SEARCH(csp, INFERENCE), BACKTRACK, is_consistent, FORWARD_CHECKING, NO_INFERENCE
    __init__.py          ALGORITHMS = danh sách thuật toán; LIMITED_ALGORITHMS = DLS (cần thêm tham số limit);
                         LOCAL_ALGORITHMS = Hill, SA; RECURSIVE_ALGORITHMS = RBFS; BELIEF_ALGORITHMS = AND-OR, Beam

problems/                ② BÀI TOÁN
  puzzle8.py             trạng thái đầu / đích / bài mẫu (DLS_PRESETS kèm giới hạn), find_blank, actions_8puzzle, result_8puzzle, step_cost_8puzzle
                         BELIEF_PRESETS, make_belief_problem, random_belief_initial (belief cho từng môi trường)
  vacuum.py              trạng thái đầu / đích / bài mẫu, actions_vacuum, result_vacuum, chi_so_phong, step_cost_vacuum
  australia.py           CSP tô màu bản đồ Úc và bài A < B < K: VARIABLES, COLORS, EDGES, make_csp, PRESETS, random_setup
  __init__.py            PROBLEMS = danh sách bài toán

tracing/                 ③ CẦU NỐI thuật toán ↔ giao diện (không chứa thuật toán)
  tracer.py              chạy hàm DFS/BFS thật, ghi lại từng dòng code + frontier / explored
  dls_tracer.py          như tracer.py cho DLS đệ quy: ghi từng lời gọi, ngăn xếp lời gọi, các nút bị cắt
  ids_tracer.py          như dls_tracer.py cho IDS: thêm vòng lặp depth, mỗi vòng dựng lại cây từ nút gốc
  local_tracer.py        ghi từng dòng của Hill Climbing (3 hàm) và SA (seed cố định để chạy lại y hệt)
  rbfs_tracer.py         ghi từng dòng của RBFS: ngăn xếp lời gọi, f_limit, f của mỗi nút thay đổi khi quay lui
  belief_tracer.py       ghi từng dòng của AND-OR (cây lời gọi OR / AND, kế hoạch) và Local Beam (k trạng thái mỗi vòng)
  csp_tracer.py          ghi từng dòng của AC-3 và Backtracking: queue cung, miền, assignment, bảng từng bước, lời thuyết minh
  narration.py           lời thuyết minh tiếng Việt cho từng dòng code
  algorithm_info.py      tên, màu, giới hạn số nút của từng thuật toán
  stats.py               đếm nhanh số bước / số nút, tạo bài ngẫu nhiên
  api.py                 cổng JSON cho giao diện web

web/                     ④ GIAO DIỆN WEB (chỉ vẽ)
  shared/engine.js       khung chung: code sáng dòng, bảng node, frontier, explored, nút điều khiển
                         (DLS: khung CALL STACK + nút giới hạn độ sâu − / +, khung CUTOFF)
  shared/local.js        khung riêng cho Hill (SUCCESSORS, PATH), SA (biểu đồ VALUE / T, NHIỆT ĐỘ, TRAIL),
                         RBFS (CALL STACK kèm f_limit, SUCCESSORS kèm f)
  shared/belief.js       khung riêng cho AND-OR (PATH, KẾT QUẢ, kế hoạch có điều kiện) và Beam (STATES, SUCCESSORS)
  shared/andtree.js      cây AND-OR (trạng thái → OR → hành động → AND → mọi kết quả) như vẽ trên bảng
  puzzle8/               trang + view.js (vẽ bàn cờ 3x3)
  vacuum/                trang + view.js (vẽ ngôi nhà isometric)
  australia/             trang tô màu bản đồ Úc (AC-3, Backtracking); bố cục riêng, chỉ mượn hàm vẽ của engine.js
  manifest.json          danh sách tệp Python trình duyệt cần nạp
desktop/                 ④ GIAO DIỆN PYGAME (chạy local, dùng để nộp bài)
  8puzzle_ucs.py         UCS cho 8-puzzle: MỘT TỆP tự chứa, chia rõ PHẦN 1 LOGIC và PHẦN 2 GIAO DIỆN
  vacuum_ucs.py          UCS cho robot hút bụi: cùng cách chia
  8puzzle_dls.py         DLS cho 8-puzzle: MỘT TỆP tự chứa, cùng cách chia PHẦN 1 LOGIC / PHẦN 2 GIAO DIỆN
  vacuum_dls.py          DLS cho robot hút bụi: cùng cách chia
  8puzzle_ids_greedy_astar.py  IDS + Greedy + A* cho 8-puzzle trong MỘT TỆP tự chứa (đổi thuật toán bằng tab / phím Tab)
  vacuum_ids_greedy_astar.py   IDS + Greedy + A* cho robot hút bụi (chi phí như bản UCS: Suck 1, Left/Right 2)
  8puzzle_hill_sa_rbfs.py      Hill Climbing + Simulated Annealing + RBFS cho 8-puzzle trong MỘT TỆP tự chứa
  vacuum_hill_sa_rbfs.py       Hill Climbing + Simulated Annealing + RBFS cho robot hút bụi
  8puzzle_andor_beam.py        AND-OR Search + Local Beam Search cho 8-puzzle trong MỘT TỆP tự chứa
  vacuum_andor_beam.py         AND-OR Search + Local Beam Search cho robot hút bụi
  8puzzle_belief_bfs_dfs.py    BFS + DFS trên belief cho 8-puzzle (không cảm biến / quan sát một phần) trong MỘT TỆP tự chứa
  vacuum_belief_bfs_dfs.py     BFS + DFS trên belief cho robot hút bụi
  australia_ac3_backtracking.py  AC-3 + Backtracking cho bài tô màu bản đồ Úc trong MỘT TỆP tự chứa
  8puzzle_pygame.py      bản BFS / DFS / UCS dùng chung core/ problems/ tracing/ (một tệp, vừa vẽ vừa điều khiển)
  vacuum_pygame.py       như trên, cho robot hút bụi

index.html               trang chủ (GitHub Pages cần tệp này ở thư mục gốc)
run_console.py           chạy thuật toán trong cửa sổ dòng lệnh, không giao diện
```

Quy tắc: tầng sau chỉ được dùng tầng trước. `core/` không biết gì về giao diện; `web/` và `desktop/` không chứa thuật toán.

## Tra nhanh: chức năng nào nằm ở đâu

| Cần tìm | Mở tệp | Tìm tên |
|---|---|---|
| Hàm DFS / BFS / UCS | `core/algorithms/dfs.py`, `bfs.py`, `ucs.py` | `def DFS`, `def BFS`, `def UCS` |
| Hàm DLS (đệ quy, giới hạn độ sâu) | `core/algorithms/dls.py` | `def DLS`, `def recursive_dls` |
| Lớp Node, sinh nút con, lần ngược lời giải | `core/node.py` | `Node`, `child_node`, `solution` |
| Ngăn xếp / hàng đợi | `core/data_structures.py` | `Stack`, `push`, `pop`, `Queue`, `enqueue`, `dequeue` |
| Hàng đợi ưu tiên (UCS) | `core/priority_queue.py` | `PriorityQueue`, `push`, `pop` |
| Chi phí g của một nút | `core/node.py` | `path_cost` trong `Node`, cách tính trong `child_node` |
| Lớp Problem, kiểm tra đích | `core/problem.py` | `Problem`, `is_goal` |
| **Trạng thái đầu / đích của 8-puzzle** | `problems/puzzle8.py` | `INITIAL_STATE`, `GOAL_STATE` |
| Các bài mẫu 8-puzzle (nút "Bài mẫu") | `problems/puzzle8.py` | `PRESETS` |
| Hành động / kết quả hành động 8-puzzle | `problems/puzzle8.py` | `find_blank`, `actions_8puzzle`, `result_8puzzle` |
| Chi phí mỗi bước 8-puzzle (Lên/Xuống 1, Trái/Phải 2) | `problems/puzzle8.py` | `step_cost_8puzzle` |
| Kiểm tra 8-puzzle giải được không | `problems/puzzle8.py` | `solvable` |
| **Trạng thái đầu / đích robot hút bụi** | `problems/vacuum.py` | `INITIAL_STATE`, `GOAL_STATE` |
| Hành động / kết quả robot hút bụi | `problems/vacuum.py` | `actions_vacuum`, `result_vacuum`, `chi_so_phong` |
| Chi phí mỗi bước robot (hút 1, trái/phải 2) | `problems/vacuum.py` | `step_cost_vacuum` |
| Hàm AC-3, Backtracking, Forward checking | `core/algorithms/ac3.py`, `backtracking.py` | `AC3`, `BACKTRACK`, `FORWARD_CHECKING` |
| Bản đồ Úc: biến, màu, cặp kề nhau, bài mẫu | `problems/australia.py` | `VARIABLES`, `COLORS`, `EDGES`, `PRESETS` |
| Vẽ bản đồ Úc | `web/australia/view.js`, `desktop/australia_ac3_backtracking.py` | `REGIONS`, `drawMap` / `draw_map` |
| Tạo `Problem(...)` cho từng bài | `problems/<bài>.py` | `make_problem` |
| Lời giải thích hiện dưới khung code | `tracing/narration.py` | `caption` |
| Tên, màu, giới hạn số nút của thuật toán | `tracing/algorithm_info.py` | `ALGORITHM_INFO` |
| Cách giao diện biết dòng nào đang chạy | `tracing/tracer.py` | `Recording` |
| Ghi từng dòng của DLS đệ quy (bản web) | `tracing/dls_tracer.py` | `DLSRecording` |
| Lời thuyết minh DLS (bản web) | `tracing/narration.py` | `dls_caption` |
| Bài mẫu DLS kèm giới hạn (bản web) | `problems/<bài>.py` | `DLS_PRESETS` |
| Vẽ bàn cờ 8-puzzle | `web/puzzle8/view.js`, `desktop/8puzzle_ucs.py` (mục 2.4) | `BigBoard`, `drawMiniBoard` / `blit_board` |
| Vẽ ngôi nhà, robot | `web/vacuum/view.js`, `desktop/vacuum_ucs.py` (mục 2.4) | `Scene`, `drawRobot` / `draw_robot` |
| Bản desktop UCS: hàm UCS, Node, hàng đợi ưu tiên | `desktop/8puzzle_ucs.py` mục 1.1 | `UCS`, `Node`, `push`, `pop` |
| Bản desktop UCS: trạng thái đầu / đích / bài mẫu / chi phí | `desktop/8puzzle_ucs.py` mục 1.2 (robot: `vacuum_ucs.py`) | `INITIAL_STATE`, `PRESETS`, `step_cost_8puzzle` |
| Bản desktop UCS: ghi từng dòng code đang chạy | mục 1.3 | `Recorder` |
| Bản desktop UCS: nút Phát / Tiếp / Lùi, chạy lời giải, nạp bài, kiểm tra bài tự đặt | mục 1.4 | `Player`, `SolutionReplay`, `UCSSession`, `Puzzle8Editor` |
| Bản desktop UCS: mọi thứ để vẽ | PHẦN 2 (từ dòng kẻ "Ranh giới") | `UCSScreen`, `Puzzle8Screen`, `Puzzle8Dialog` |
| Bản desktop DLS: hàm DLS, recursive_dls, Node | `desktop/8puzzle_dls.py` mục 1.1 (robot: `vacuum_dls.py`) | `DLS`, `recursive_dls`, `Node` |
| Bản desktop DLS: bài mẫu kèm giới hạn độ sâu | mục 1.2 | `PRESETS` (nhãn, đầu, đích, giới hạn) |
| Bản desktop DLS: ghi từng dòng, cả các lần gọi đệ quy | mục 1.3 | `Recorder`, `quick`, `shallowest` |
| Bản desktop DLS: đổi giới hạn, nạp bài, kiểm tra bài tự đặt | mục 1.4 | `DLSSession`, `change_limit`, `Puzzle8Editor` |
| Bản desktop DLS: mọi thứ để vẽ (CALL STACK, CUTOFF, nút Giới hạn − +) | PHẦN 2 | `DLSScreen`, `Puzzle8Screen`, `VacuumScreen` |
| Hàm IDS / Greedy / A* | `core/algorithms/ids.py`, `greedy.py`, `astar.py` | `def IDS`, `def GREEDY_BEST_FIRST_SEARCH`, `def A_STAR_SEARCH` |
| Heuristic h của từng bài | `problems/puzzle8.py`, `problems/vacuum.py` | `h_8puzzle`, `h_vacuum` |
| Bản desktop IDS / Greedy / A*: thuật toán, bài mẫu từng thuật toán | `desktop/8puzzle_ids_greedy_astar.py` (robot: `vacuum_ids_greedy_astar.py`) | `IDS`, `A_STAR_SEARCH`, `PRESETS` |
| Bản desktop IDS / Greedy / A*: ghi từng dòng, đổi thuật toán | cùng tệp | `IDSRecorder`, `BestFirstRecorder`, `SearchSession.set_algo` |
| Hàm Hill Climbing / SA / RBFS | `core/algorithms/hill_climbing.py`, `simulated_annealing.py`, `rbfs.py` | `def HILL_CLIMBING`, `def SIMULATED_ANNEALING`, `def RBFS` |
| VALUE của từng bài (Hill, SA dùng; càng lớn càng tốt, đích = 0) | `problems/puzzle8.py`, `problems/vacuum.py` | `value_8puzzle`, `value_vacuum` |
| Bài mẫu Hill / SA (kèm seed) / RBFS | `problems/puzzle8.py` (robot: `problems/vacuum.py`) | `PRESETS["hill"]`... (robot: `ALGO_PRESETS`) |
| Bản desktop Hill / SA / RBFS: thuật toán, bài mẫu, ghi từng dòng | `desktop/8puzzle_hill_sa_rbfs.py` (robot: `vacuum_hill_sa_rbfs.py`) | `HILL_CLIMBING`, `SARecorder`, `RBFSRecorder`, `PRESETS` |
| Hàm AND-OR / Local Beam | `core/algorithms/and_or.py`, `local_beam.py` | `def AND_OR_SEARCH`, `def LOCAL_BEAM_SEARCH` |
| Môi trường không tất định (AND-OR) và trạng thái ngẫu nhiên (Beam) | `problems/puzzle8.py`, `problems/vacuum.py` | `results_8puzzle`, `results_vacuum`, `results_vacuum_2`, `random_state_...` |
| Bài mẫu AND-OR (kèm kiểu môi trường) / Beam (kèm seed) | `problems/puzzle8.py` (robot: `problems/vacuum.py`) | `PRESETS["andor"]`, `PRESETS["beam"]` (robot: `ALGO_PRESETS`) |
| Bản desktop AND-OR / Beam: thuật toán, bài mẫu, ghi từng dòng | `desktop/8puzzle_andor_beam.py` (robot: `vacuum_andor_beam.py`) | `AND_OR_SEARCH`, `AndOrRecorder`, `BeamRecorder`, `PRESETS` |
| BFS / DFS trên belief: apply_action, is_goal (mọi trạng thái = đích) | `core/belief.py` | `apply_action`, `make_belief_problem` |
| Belief ban đầu của từng môi trường | `problems/puzzle8.py` (robot: `problems/vacuum.py`) | `BELIEF_PRESETS["sensorless"]`, `BELIEF_PRESETS["partial"]` |
| Bản desktop belief: BFS / DFS, bài mẫu, ghi từng dòng | `desktop/8puzzle_belief_bfs_dfs.py` (robot: `vacuum_belief_bfs_dfs.py`) | `BFS`, `DFS`, `apply_action`, `BeliefRecorder`, `PRESETS` |

## Chạy thử

Không cần giao diện:

```
python run_console.py                # DFS, robot hút bụi
python run_console.py bfs puzzle8    # BFS, 8-puzzle
python run_console.py ucs puzzle8    # UCS, 8-puzzle (in thêm chi phí g)
python run_console.py dls puzzle8    # DLS, chạy lần lượt giới hạn 1 và 2 (cutoff rồi tìm thấy)
python run_console.py dls vacuum 3   # DLS, giới hạn độ sâu 3
python run_console.py ids puzzle8    # IDS, 8-puzzle
python run_console.py astar puzzle8  # A*, 8-puzzle (in thêm chi phí g); greedy: Greedy Best-First
python run_console.py hill puzzle8   # Hill Climbing (in đường leo, VALUE từng bước)
python run_console.py sa puzzle8 5   # Simulated Annealing với random.seed(5)
python run_console.py rbfs vacuum    # RBFS (in thêm chi phí g)
python run_console.py andor vacuum   # AND-OR, in kế hoạch có điều kiện (thêm slip / erratic để đổi môi trường)
python run_console.py beam puzzle8 1 # Local Beam Search k = 3 với random.seed(1)
```

Phím tắt trên web: H / S / F chọn Hill / SA / RBFS, O / K chọn AND-OR / Beam. SA và Beam dùng random nên mỗi bài mẫu
đi kèm một seed cố định; "Ngẫu nhiên" chọn cả bài lẫn seed mới. Beam không dùng trạng thái đầu: nó tự sinh k trạng thái
ngẫu nhiên. AND-OR: nút "Xem kế hoạch" đổi bảng node thành kế hoạch có điều kiện (in như notebook).

AND-OR còn có khung "cây AND-OR" (bật sẵn; nút "Ẩn cây" / "Xem cây" hoặc phím C), vẽ như trên bảng: trạng thái → OR →
hành động → AND → mọi kết quả, lá ghi goal / loop. Cây vẽ đầy đủ (một kết quả loop không chặn các kết quả khác của nút
AND); vết chạy của AND_OR_SEARCH tô lên trên: viền cam = đang xét / trên path, xanh lơ = kết quả đang xét, xanh lá = có
kế hoạch, đỏ = failure, xám = thuật toán chưa / không xét tới. Nút − / + (phím [ ]) đặt giới hạn độ sâu để chỉ hiện một
phần cây (nút bị cắt ghi số nút ẩn); kéo chuột để di chuyển, lăn chuột để phóng to. Bản pygame có cùng khung cây.

Phím tắt trong app: B / D / U chọn BFS / DFS / UCS.

Môi trường của BFS / DFS: ô "Quan sát đầy đủ / Không cảm biến / Quan sát một phần" dưới tên thuật toán trên web (phím M đổi vòng).
Không cảm biến: belief ban đầu gồm mọi trạng thái có thể (8-puzzle: một nhóm bàn cho trước, như notebook).
Quan sát một phần: chỉ giữ các trạng thái khớp với điều cảm biến thấy. Mỗi hành động được làm trên từng trạng thái
của belief (`apply_action`), đích là khi mọi trạng thái trong belief đều là đích; lời giải là một kế hoạch chắc chắn
tới đích dù ban đầu ở trạng thái nào.

Bản web: chạy máy chủ ở thư mục gốc (không mở trực tiếp tệp), rồi mở <http://localhost:8000>:

```
python -m http.server 8000
```

Bản pygame (cần `pip install pygame`):

```
python desktop/8puzzle_ucs.py        # 8-puzzle, chỉ UCS, một tệp tự chứa
python desktop/vacuum_ucs.py         # robot hút bụi, chỉ UCS, một tệp tự chứa
python desktop/8puzzle_ucs.py --console   # chỉ phần LOGIC, in lời giải ra màn hình, không cần pygame
python desktop/8puzzle_dls.py        # 8-puzzle, chỉ DLS, một tệp tự chứa ([ / ] hoặc nút − + đổi giới hạn độ sâu)
python desktop/vacuum_dls.py         # robot hút bụi, chỉ DLS, một tệp tự chứa
python desktop/8puzzle_dls.py --console   # in kết quả DLS như notebook: giới hạn nhỏ (cutoff) rồi giới hạn đủ
python desktop/8puzzle_belief_bfs_dfs.py  # BFS / DFS trên belief (M đổi môi trường, B / D đổi thuật toán)
python desktop/vacuum_belief_bfs_dfs.py --console  # in kế hoạch của cả hai môi trường như notebook
python desktop/australia_ac3_backtracking.py       # tô màu bản đồ Úc (A: AC-3, B: Backtracking, M: bật / tắt forward checking)
python desktop/australia_ac3_backtracking.py --console  # in các bảng như notebook
python desktop/8puzzle_pygame.py     # bản BFS / DFS / UCS dùng chung core/ problems/ tracing/
python desktop/vacuum_pygame.py
```

## Nộp bài bản desktop UCS

Chỉ cần nộp **hai tệp** `desktop/8puzzle_ucs.py` và `desktop/vacuum_ucs.py`. Mỗi tệp tự chứa đủ (hàm UCS, bài toán, bộ ghi từng dòng,
giao diện), không cần `core/`, `problems/`, `tracing/` hay thư mục nào khác. Máy chạy chỉ cần Python 3.8 trở lên và `pip install pygame`.

Trong mỗi tệp, một dòng kẻ lớn ("Ranh giới") chia đôi:

```
PHẦN 1  LOGIC (không dùng pygame)
    1.1  Thuật toán UCS               Node, Problem, PriorityQueue, child_node, solution, find_in_frontier, UCS
    1.2  Bài toán                     trạng thái đầu / đích, actions, result, chi phí mỗi bước, bài mẫu
    1.3  Ghi lại từng dòng của UCS    Recorder: chạy chính hàm UCS dưới sys.settrace, ghi một "sự kiện" sau mỗi dòng
    1.4  Phát lại và phiên làm việc   Player, SolutionReplay, UCSSession, hộp thoại "Tự đặt" (mô hình)
------------------------------------  Ranh giới: phía trên không dùng pygame; --console dừng ở đây
PHẦN 2  GIAO DIỆN (pygame), chỉ vẽ và nhận phím / chuột, gọi sang phần 1 để làm việc
    2.1  Bảng màu   2.2  Bộ vẽ nhỏ   2.3  Khung màn hình chung   2.4  Hình vẽ riêng   2.5  Màn hình và hộp thoại   2.6  main
```

Hai tệp này có bản sao của hàm UCS và bài toán, nên khi sửa `core/algorithms/ucs.py` hay `problems/*.py`, bản desktop UCS không tự đổi theo
(và ngược lại). Bản web và `run_console.py` vẫn dùng `core/`, `problems/`, `tracing/`.

## Nộp bài bản desktop DLS

Tương tự UCS: nộp **hai tệp** `desktop/8puzzle_dls.py` và `desktop/vacuum_dls.py`, mỗi tệp tự chứa đủ, chỉ cần `pip install pygame`.
Bố cục y như bản UCS (PHẦN 1 LOGIC 1.1 đến 1.4, dòng kẻ "Ranh giới", PHẦN 2 GIAO DIỆN 2.1 đến 2.6). Khác bản UCS ở chỗ:

- hàm thuật toán là `recursive_dls` + `DLS(problem, limit)` viết y như notebook; `Node` và `Problem` không có chi phí;
- không có frontier / explored: hàng dưới khung code là **CALL STACK** (các lời gọi đệ quy đang chờ, nút gốc ở đáy)
  và **CUTOFF** (các nút bị cắt vì `limit == 0`); góc mỗi thẻ ghi limit còn lại của lời gọi cho nút đó;
- thanh điều khiển có thêm **Giới hạn − / +** (phím `[` / `]`): chạy lại cùng bài với giới hạn mới để thấy cutoff và lời giải;
- bài ngẫu nhiên và bài tự đặt tự chọn giới hạn nhỏ nhất đủ để tìm thấy lời giải. Cây DLS không loại trạng thái lặp nên lớn rất nhanh:
  bài nào phải sinh hơn 900 nút thì app tự hạ giới hạn và báo.

## Thêm thuật toán mới (vd. IDS, A*)

1. Tạo `core/algorithms/<ten>.py` có hàm `<TEN>(problem)` viết cùng kiểu với `dfs.py`, thêm vào `ALGORITHMS`
   trong `core/algorithms/__init__.py` và vào `web/manifest.json`.
2. Thêm thông tin hiển thị vào `ALGORITHM_INFO` trong `tracing/algorithm_info.py`.
3. Nếu thuật toán có dòng code kiểu mới, thêm mẫu nhận dạng vào `ROLES` và câu thuyết minh vào `caption()` trong `tracing/narration.py`.

Giao diện web tự có thêm thẻ chọn thuật toán, áp dụng cho mọi bài toán; đoạn code hiển thị lấy thẳng từ tệp Python.

## Thêm bài toán mới

1. Tạo `problems/<ten>.py` theo bố cục của `vacuum.py` (`INITIAL_STATE`, `GOAL_STATE`, `PRESETS`, `DEFAULT_PRESET`,
   `actions_<ten>`, `result_<ten>`, `step_cost_<ten>`, `make_problem`, `solvable`, `random_goal`, `scramble`, `describe_action`),
   thêm vào `PROBLEMS` trong `problems/__init__.py` và vào `web/manifest.json`.
2. Tạo `web/<ten>/` gồm `index.html` và `view.js` (xem `web/puzzle8/view.js` làm mẫu), rồi thêm một thẻ ở `index.html` gốc.

## Đưa lên GitHub Pages

Settings → Pages → Deploy from a branch → `main`, thư mục `/ (root)`.
Các link: `/` (trang chủ), `/web/puzzle8/`, `/web/vacuum/`, `/web/australia/`. Mọi đường dẫn đều là đường dẫn tương đối.
