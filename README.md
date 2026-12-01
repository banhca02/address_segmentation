# Address Segmentation — khung cho 4 Pull Request

Nhánh đích: `feature/solution-orchestration`. Nhánh này chỉ cung cấp hợp đồng,
hàm điều phối và benchmark. Các file trong `members/` báo `ComponentNotReady`
cho đến khi thành viên phụ trách đưa bản triển khai vào bằng PR.

| Chủ sở hữu | File chính | Hợp đồng |
|---|---|---|
| TV1 | `members/tv1_preprocessing.py` | `build(catalog) -> (prepare, select)`; tách, chuẩn hóa, exact/alias, áp ngưỡng chấp nhận và chọn kết quả cuối. |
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
- `select(evaluated_plans)` của **TV1** nhận các cặp `(plan, ranked_by_field)`.
  Giữ nguyên trường `resolved`, trả `""` cho `missing`. Với `unresolved`, chỉ
  xét ứng viên có `RankedCandidate.score >= ngưỡng chấp nhận` (không dùng
  `retrieval_score` làm ngưỡng); nếu không có ứng viên đạt thì trả `""` cho
  trường đó. TV1 chọn phương án cuối và trả dict đúng ba trường. Không tự suy
  ra quan hệ địa lý. TV3/TV4 không áp ngưỡng trong `rerank()`.

`0,40` chỉ là ngưỡng thử nghiệm nếu sai lệch `60%` được hiểu là khoảng cách
chỉnh sửa chuẩn hóa và similarity bằng `1 - khoảng cách chuẩn hóa`. Không
mặc định quy đổi ngưỡng đó sang Jaro–Winkler. Nhóm xác nhận thước đo và ngưỡng
trước khi chốt; nếu cần ngưỡng riêng theo phương pháp, thống nhất cách truyền
cấu hình vào `select` qua PR hợp đồng riêng. Khung hiện chưa có ngưỡng mặc định.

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

## Từ khung phát triển đến notebook nộp bài

`solution.py` hiện nhận các hàm từ bên ngoài để nhóm làm PR độc lập và test
từng phần. Đây là **giao diện nội bộ**, không phải constructor nộp bài. Sau khi
các PR được merge và nhóm chọn phương pháp, **TV1 chủ trì việc đóng gói**,
TV2–TV4 bàn giao các hàm và cùng kiểm tra kết quả:

1. Dùng notebook mẫu của môn. Đưa các hàm cần dùng của TV1, TV2, reranker được
   chọn và logic điều phối vào `class Solution` ở cell 5 theo Quick Start.
   Không để bài nộp phụ thuộc `import members...`, `contracts.py` hay các
   module nội bộ của repo. Không đưa benchmark hoặc test vào class nộp.
2. `Solution.__init__()` đọc ba danh mục từ đường dẫn notebook cung cấp và
   dựng index, bảng tra cứu, cấu hình phương pháp và ngưỡng một lần. Giữ
   cách khởi tạo mà cell chấm mong đợi; không yêu cầu cell chấm truyền bốn
   hàm như constructor dùng khi phát triển.
3. `Solution.process(address)` chạy thuật toán và trả đúng `street`, `ward`,
   `province`. Không đọc lại danh mục mỗi lần gọi hoặc dùng `public.json`
   làm đầu vào dự đoán.
4. Giữ nguyên hai cell chấm. Chạy **Run all** trong môi trường sạch không có
   module local của repo, kiểm tra kết quả, rồi **Clear all outputs** và chuẩn
   bị cả `Group_xx.ipynb` và `Group_xx.py` theo Quick Start.

Đây là bước bàn giao sau tích hợp; nhánh khung chưa chứa notebook nộp bài.