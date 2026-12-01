# Address Segmentation

## Thành viên 4 — Method B và benchmark

Chạy unit test từ thư mục repo, không cần cài thêm thư viện (Python 3.10+):

```powershell
py -3 -B -m unittest discover -s tests -v
```

`rerank_jw(text, candidates)` nhận chuỗi và biến thể đã chuẩn hóa từ pipeline
chung. Mỗi ứng viên có `name`, `variant`, `retrieval_score` và có thể có thêm
`variants` (danh sách alias chuẩn hóa). Kết quả giữ nguyên ứng viên, thêm
`rerank_score` và `matched_variant`, ưu tiên điểm rerank, điểm retrieval,
rồi tên theo thứ tự tăng dần. Query rỗng không được rerank. Hàm không áp dụng
ngưỡng chấp nhận hay tự chọn kết quả cuối. Khi tích hợp, dùng cùng tập ứng viên,
biến thể và tie-break cho Method A và B.

Benchmark nhận đường dẫn `public.json` và một hoặc nhiều cấu hình có dạng
`NAME=MODULE:FACTORY`. Mỗi factory không nhận đối số và trả về một đối tượng có
`process(address)`. Ví dụ lệnh **sau khi** pipeline chung cung cấp các factory
`make_dl` và `make_jw` trong `solution.py`:

```powershell
py -3 -B benchmark.py $publicJson 'Method-A=solution:make_dl' 'Method-B=solution:make_jw' --output benchmark-report.json
```

Đặt `$publicJson` thành đường dẫn đến dữ liệu được giảng viên cung cấp. Báo cáo
gồm accuracy từng trường, accuracy toàn địa chỉ, thời gian khởi tạo riêng, thời
gian xử lý trung bình/P95/tối đa và từng ca sai. Accuracy là so khớp chính xác
với `result`, không thay thế điểm từ notebook chấm chính thức. Các factory và
kết quả chạy pipeline đầy đủ chưa có trong phần triển khai này.