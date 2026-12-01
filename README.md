# Address Segmentation — khung cho 4 Pull Request

Nhánh đích: `feature/solution-orchestration`. Nhánh này chỉ cung cấp hợp đồng,
hàm điều phối và benchmark. Các file trong `members/` báo `ComponentNotReady`
cho đến khi thành viên phụ trách đưa bản triển khai vào bằng PR.

| Chủ sở hữu | File chính | Hợp đồng |
|---|---|---|
| TV1 | `members/tv1_preprocessing.py` | `build(catalog) -> (prepare, select)`; tách, chuẩn hóa, exact/alias và chọn kết quả cuối. |
| TV2 | `members/tv2_retrieval.py` | `build(catalog) -> retrieve`; `retrieve(query, field, k)` trả tối đa K `Candidate`, không chọn đáp án cuối. |
| TV3 | `members/tv3_reranker.py` | `build(catalog) -> rerank`; Method A, ghi rõ biến thể khoảng cách dùng thực tế. |
| TV4 | `members/tv4_reranker.py` | `build(catalog) -> rerank`; Method B (Jaro–Winkler). |

`catalog` ánh xạ `street`, `ward`, `province` tới các tên gốc từ danh mục.
Khởi tạo index/cache trong `build()`, không đọc dữ liệu chấm trong module thành viên.

- `prepare(address)` trả danh sách phương án. Mỗi phương án có đủ ba trường
  `FieldPlan`: `missing` nếu thiếu, `resolved` nếu đã chắc chắn (`name` là tên
  gốc), `unresolved` nếu cần tìm thêm (`query` là chuỗi đã chuẩn hóa). Ứng viên
  alias nhập nhằng đi vào `extra_candidates`.
- `retrieve(query, field, k)` trả `Candidate(name, variant, retrieval_score, variants)`.
  Tên phải thuộc đúng danh mục, điểm retrieval trong `[0, 1]`. Dùng thứ tự ổn
  định, không phụ thuộc phương pháp rerank. Ưu tiên bản không dấu, chữ thường
  và khoảng trắng đơn cho `query`/`variant`, cùng quy ước cho hai phương pháp.
- `rerank(query, candidates)` trả **đúng một `RankedCandidate` cho mỗi ứng viên**,
  không cắt Top-K, không lọc theo ngưỡng và không sửa/tạo thêm ứng viên. Chấm
  `variant` và các `variants` đã nhận, giữ điểm tốt nhất. Điểm `[0, 1]`, cao hơn
  tốt hơn. Khung sắp thứ tự theo điểm rerank, rồi điểm retrieval, rồi tên gốc.
- `select(evaluated_plans)` nhận danh sách cặp `(plan, ranked_by_field)`, giữ
  các trường đã khớp chắc chắn, quyết định phương án cuối và trả dict đúng ba
  trường, dùng `""` khi không có kết quả. Không tự suy ra quan hệ địa lý.

## Cách mở PR tránh đụng file

Mỗi người tạo nhánh PR từ khung mới, sau đó đưa **chỉ phần code của mình** vào
file được phân công (có thể thêm helper riêng và `tests/test_tvN_*.py`). Không
merge nguyên nhánh cũ nếu nhánh đó chứa file dùng chung hoặc khác layout.
Giữ nhánh cũ để lấy lại code. Thay đổi `contracts.py`, `solution.py`, benchmark
hoặc quy ước chung đi qua PR riêng do nhóm thống nhất.

```powershell
git fetch origin
git switch -c feature/tv3-scaffold origin/feature/solution-orchestration
# Đưa code TV3 vào members/tv3_reranker.py, rồi commit và push nhánh TV3.
git push -u origin feature/tv3-scaffold
```

Khi mở PR, chọn **base `feature/solution-orchestration`** và **compare nhánh
của thành viên**. Người đã checkout nhánh đích đời cũ nên giữ bản local và tạo
nhánh mới từ `origin/...` như trên, không dùng `git pull` để gộp hai lịch sử.

## Cách chạy sau khi clone

Cần Python 3.10 trở lên, không cần cài thư viện ngoài. Clone đúng nhánh đích
và chạy lệnh từ thư mục repo (PowerShell):

```powershell
git clone --branch feature/solution-orchestration https://github.com/banhca02/address_segmentation.git
Set-Location address_segmentation
py -3 -B -m unittest discover -s tests -v
```

Unit test của khung chạy được ngay bằng module giả lập. Bộ public của đề đã
có trong `data/`: `public.json` và ba file `public_list_street.txt`,
`public_list_ward.txt`, `public_list_province.txt`. Không cần tải hay giải nén
thêm. Script tự tìm danh mục cạnh `public.json`. `address` là đầu vào;
`result` chỉ dùng để chấm.

### Phần 1: So sánh TV3 và TV4, không lọc ứng viên

Sau khi có cả hai reranker, chạy:

```powershell
py -3 -B benchmark_public.py data/public.json --mode rerank --output rerank-report.json
```

Hai phương pháp nhận cùng truy vấn đã tách theo dấu phẩy và chuẩn hóa bằng
quy tắc cố định. Mỗi trường được so với **toàn bộ danh mục**: không gọi TV1,
TV2, không N-gram, không Top-K và không bỏ qua trường khớp exact.

### Phần 2: So sánh hai cấu hình toàn pipeline

Sau khi có TV1, TV2 và cả hai reranker, chạy:

```powershell
py -3 -B benchmark_public.py data/public.json --mode pipeline --k 20 --output pipeline-report.json
```

TV1 chuẩn bị → TV2 lấy Top-K cho trường chưa khớp → TV3 hoặc TV4 chấm → TV1
chọn kết quả. Hai lượt dùng cùng quy tắc và K. Thời gian tính cả xử lý trong
`process()`, không tính đọc file hay khởi tạo module.

Cả hai chế độ mặc định chạy TV3 và TV4; chọn `--method tv3` hoặc `--method tv4`
nếu mới có một reranker. Nếu module cần thiết vẫn là khung, chương trình báo
`ComponentNotReady`; có dữ liệu không thay thế được thuật toán còn thiếu.
Báo cáo gồm accuracy từng trường, đúng cả địa chỉ, thời
gian trung bình/P95/tối đa và danh sách sai khi dùng `--output`. Đây không phải
điểm notebook chấm chính thức. Unit test của khung dùng thành phần giả lập
để kiểm tra luồng; không dùng chúng làm kết quả so sánh phương pháp.