"""TRACING: cầu nối giữa thuật toán (core/) và giao diện (web/, desktop/).

    tracer.py          chạy hàm thuật toán thật (vd. DFS trong core/algorithms/dfs.py),
                       ghi lại từng dòng code đang chạy cùng frontier / explored / node / child
    dls_tracer.py      như tracer.py nhưng cho DLS đệ quy (core/algorithms/dls.py): theo dõi từng lời gọi,
                       ghi lại ngăn xếp lời gọi, các nút bị cắt vì hết giới hạn độ sâu
    ids_tracer.py      như dls_tracer.py nhưng cho IDS (core/algorithms/ids.py): thêm vòng lặp ngoài depth = 0, 1, 2, ...;
                       mỗi nút ghi thêm vòng IDS đã sinh ra nó
    csp_tracer.py      ghi từng dòng của AC-3 và Backtracking (queue cung, miền, assignment, bảng từng bước) kèm lời thuyết minh
    narration.py       lời thuyết minh tiếng Việt cho từng loại dòng code
    algorithm_info.py  thông tin hiển thị của thuật toán: tên, màu, giới hạn số nút
    stats.py           chạy nhanh không ghi (đếm số bước, số nút) và tạo bài ngẫu nhiên
    api.py             cổng JSON để giao diện web (JavaScript) gọi vào Python

Thư mục này KHÔNG chứa thuật toán. Thuật toán chỉ nằm trong core/.
"""
