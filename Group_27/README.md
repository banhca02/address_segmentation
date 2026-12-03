# Group_27 — Address Segmentation

Nộp `Group_27.ipynb` và `Group_27.py` cùng thư mục `Group_27`. Bản nộp dùng tiền xử lý TV1, truy hồi N-gram Top-20 của TV2, Jaro–Winkler của TV4 và bước chọn kết quả của TV1.

## Chạy bài

- `Group_27.ipynb`: mở theo notebook mẫu của môn. Năm cell đầu không cài thư viện hoặc tải dữ liệu. Hai cell cuối là cell chấm gốc; chúng tải dữ liệu public và tạo báo cáo Excel khi chạy theo mẫu. Không sửa các cell này trong bản nộp.
- `Group_27.py`: chứa cùng mã nguồn giải thuật như notebook, chạy với Python 3.10 trở lên, không cần gói ngoài. Khởi tạo `Solution(list_province=..., list_ward=..., list_street=...)` bằng ba danh sách do bộ chấm cấp. Gọi `process(address)` để nhận dict có ba khóa `street`, `ward`, `province`.
- Khi kiểm tra offline, dùng các danh mục trong thư mục `data/` của repo làm đầu vào cho `Solution`. `public.json` chỉ dùng để kiểm tra kết quả, không phải dữ liệu cho thuật toán dự đoán.