# ADDRESS SEGMENTATION — KẾ HOẠCH TRIỂN KHAI NHÓM 4 THÀNH VIÊN

> Phương án đề xuất: Exact & Abbreviation Matching + N-gram Inverted Index + Comparative Reranking (Damerau–Levenshtein và Jaro–Winkler).

## 1. Mục tiêu và yêu cầu bài toán

Xây dựng thuật toán phân tách và chuẩn hóa địa chỉ tiếng Việt từ chuỗi văn bản có thể bị lỗi OCR, thiếu dấu, viết tắt, thiếu thành phần hoặc thiếu dấu phân cách. Không thực hiện OCR hay huấn luyện mô hình Machine Learning.

### Input

- Chuỗi địa chỉ cần xử lý.
- Ba danh mục do giảng viên cung cấp: Street, Ward, Province.

### Output

Dictionary có đúng ba trường, sử dụng tên gốc trong danh mục thay vì tên đã chuẩn hóa:

```python
{
    "street": "Lý Thường Kiệt",
    "ward": "Diên Hồng",
    "province": "Hồ Chí Minh"
}
```

Ví dụ trên giả định các tên tương ứng tồn tại trong danh mục. Không trả về số nhà hoặc quận/huyện. Chuỗi đầu vào rỗng trả về cả ba trường `""`. Thành phần bị thiếu hoặc không có ứng viên phù hợp cũng dùng `""` theo quy ước triển khai của nhóm, cần đối chiếu với notebook chấm điểm.

### Ràng buộc

| Tiêu chí | Yêu cầu |
|---|---|
| Phương pháp | Giải thuật truyền thống, không dùng Machine Learning |
| Thời gian trung bình | ≤ 0,01 giây/request (10 ms) |
| Thời gian tối đa | ≤ 0,1 giây/request (100 ms) |
| Điểm | 20% public test + 80% private test |
| Ngưỡng matching | Theo thông tin bổ sung từ giảng viên, chấp nhận sai lệch tới 60%; cần xác nhận chính xác thước đo |
| Chuỗi rỗng | Trả về `""`, không thực hiện fuzzy matching |
| Môi trường | Không phụ thuộc Internet trong quá trình xử lý |
| Tổ chức code | Tất cả hàm giải thuật tích hợp trong class `Solution`; chuẩn bị dữ liệu ở `__init__()`, xử lý ở `process()` |

Nếu sai lệch 60% được định nghĩa bằng khoảng cách chỉnh sửa chuẩn hóa thì similarity tối thiểu là 0,40. Đây là giả định triển khai ban đầu, không phải công thức đã được xác nhận cho mọi thước đo. Điểm Jaro–Winkler không tương đương trực tiếp với điểm Damerau–Levenshtein.

## 2. Pipeline xử lý chung

```mermaid
flowchart TD
    I[Input address] --> P[1. Preprocessing and preliminary segmentation]
    P --> E{Ranh giới rõ ràng?}
    E -->|Có| S[Phân tách trực tiếp theo dấu phẩy hoặc tiền tố]
    E -->|Không| G[Giữ đoạn chưa tách / sinh phương án phân tách giới hạn]
    S --> M[2. Exact and Abbreviation Matching]
    G --> M
    M --> C{Đã khớp rõ ràng?}
    C -->|Có| F[5. Final selection]
    C -->|Chưa / nhập nhằng| N[3. N-gram Inverted Index: Top-K]
    N --> D[4A. Damerau-Levenshtein]
    N --> J[4B. Jaro-Winkler]
    D --> F
    J --> F
    F --> O[Output: street, ward, province]
```

**Bước 1 — Preprocessing & Preliminary Segmentation:** Chuẩn hóa chuỗi, nhận diện số nhà, số hẻm và tiền tố. Chỉ phân tách trực tiếp khi ranh giới đủ rõ. Nếu chưa rõ, giữ nguyên phần chưa tách hoặc sinh một số phương án phân tách tiềm năng; không đoán cứng ba trường.

**Bước 2 — Exact & Abbreviation Matching:** Dùng Hash Table để tìm tên chính xác và các biến thể viết tắt. Với địa chỉ chưa rõ ranh giới, dùng Greedy Matching từ phải sang trái kết hợp tra cứu danh mục. Nếu khớp chắc chắn thì giữ kết quả đó; nếu còn nhập nhằng thì giữ nhiều ứng viên hoặc phương án.

**Bước 3 — Candidate Retrieval:** Đưa các đoạn chưa matching được, kèm loại trường tương ứng, vào N-gram Inverted Index. Trả về Top-K tên tiềm năng thay vì tính fuzzy similarity trên toàn bộ danh mục lớn.

**Bước 4 — Reranking:** Thực hiện hai phiên bản độc lập trên cùng tập ứng viên:

- Method A: Damerau–Levenshtein.
- Method B: Jaro–Winkler.

**Bước 5 — Final Selection:** Chọn ứng viên và phương án phân tách phù hợp nhất theo điểm reranking, độ tin cậy của exact match, ranh giới, mức độ bao phủ chuỗi và bằng chứng tồn tại của từng trường. Không ép gán một phường nếu đầu vào không chứa thông tin phường.

Hai nhánh A/B là hai cấu hình thực nghiệm riêng, không chạy cả hai rồi chọn điểm lớn hơn trong cùng một request. Sau khi benchmark, nhóm chọn cấu hình cuối cùng để nộp.

## 3. Phân công công việc

| Thành viên | Phụ trách chính | Đầu ra bàn giao |
|---|---|---|
| 1 | Preprocessing, Segmentation, Greedy, Exact & Abbreviation Matching, Final Selection | `prepare()` và `select()`; phương án phân tách, kết quả exact/alias, áp ngưỡng fuzzy và chốt ba trường |
| 2 | N-gram Inverted Index & Top-K Candidate Retrieval | Danh sách ứng viên, điểm N-gram, cơ chế fallback, báo cáo Recall@K |
| 3 | Damerau–Levenshtein Reranking (Method A) | Hàm similarity, danh sách xếp hạng, kết quả thực nghiệm A |
| 4 | Jaro–Winkler Reranking (Method B) & Benchmark | Hàm similarity, danh sách xếp hạng, kết quả thực nghiệm B và bảng so sánh |

### 3.1. Thành viên 1 — Preprocessing, Segmentation, Exact & Abbreviation Matching, Final Selection

**Mục tiêu:** Xử lý đầu vào, xác định các thành phần có thể phân tách và giải quyết nhanh các trường hợp không cần fuzzy matching.

#### Công việc A: Chuẩn hóa dữ liệu

- Chuẩn hóa Unicode NFC, chữ hoa/thường và khoảng trắng.
- Tạo thêm dạng không dấu (bao gồm `đ` → `d`) và dạng compact bỏ khoảng trắng/dấu chấm để phục vụ tra cứu.
- Giữ bản gốc và vị trí đoạn chuỗi để không mất thông tin ranh giới. Không bỏ dấu phẩy trước khi phân tách.
- Nhận diện tiền tố `Đường`, `Phố`, `Phường`, `Xã`, `Tỉnh`, `Thành phố`, `P.`, `X.`, `TP.`... Chỉ loại bỏ khi phù hợp ngữ cảnh; tránh xóa ký tự đầu của tên thật.
- Xử lý số nhà, hẻm, ngõ, ngách ở đầu đoạn Street. Không xóa nhầm tên đường chứa số như `3/2`, `B5`, `Số 4A`, `Cách Mạng Tháng 8`.
- Xử lý địa chỉ rỗng ngay từ đầu.

#### Công việc B: Phân tách sơ bộ

1. Nếu có dấu phẩy và thứ tự rõ ràng: dùng `split` hoặc Regex.
2. Nếu không có dấu phẩy nhưng có tiền tố rõ: dùng Regex để tìm ranh giới.
3. Nếu không có dấu phân cách rõ: dùng Greedy Exact/Abbreviation Matching từ phải sang trái (Province → Ward → Street), ưu tiên đoạn khớp dài và có bằng chứng mạnh.
4. Nếu vẫn nhập nhằng: sinh các phương án phân tách liên tiếp, không chồng lấn, cho phép trường bị thiếu. Giới hạn số phương án dựa trên số từ và dấu hiệu ranh giới; không sinh tổ hợp vô hạn.

Ví dụ:

| Input | Cách xử lý |
|---|---|
| `268 LTK, Diên Hồng, HCM` | Tách theo dấu phẩy, sau đó tra alias |
| `268 LTK Phường Diên Hồng TP.HCM` | Tách theo tiền tố |
| `268 LTK H.C.Minh` | Greedy nhận diện hậu tố `H.C.Minh`; phần còn lại nhận diện `LTK`; Ward rỗng nếu có bằng chứng thiếu trường |
| `268 LTK Diên Hôg H.C.Mihn` | Giữ các phương án phân tách chưa chắc chắn để chuyển sang bước 3–4 |

Ví dụ phương án ứng viên trước khi fuzzy matching:

```python
[
    {"street": "LTK", "ward": "Diên Hôg", "province": "H.C.Mihn"},
    {"street": "LTK Diên", "ward": "Hôg", "province": "H.C.Mihn"},
    {"street": "LTK Diên Hôg", "ward": "", "province": "H.C.Mihn"}
]
```

Các phương án trên chỉ là ví dụ; không coi chúng là đáp án chuẩn. Một đoạn không khớp exact không đồng nghĩa với việc trường đó bị thiếu.

#### Công việc C: Exact & Abbreviation Matching

- Tạo Hash Table riêng cho `street`, `ward`, `province` từ danh mục được cung cấp.
- Ưu tiên exact nguyên bản/chuẩn hóa có dấu trước, sau đó không dấu và alias.
- Sinh alias bằng chữ cái đầu hoặc kết hợp từ đầy đủ và chữ cái đầu; giới hạn số biến thể với tên dài.
- Xử lý hai chiều thông qua danh mục: nếu danh mục chứa `LTK` và input là `Lý Thường Kiệt`, cần thử alias của input để khớp `LTK`.
- Với alias trùng nhiều địa danh, lưu danh sách thay vì ghi đè. Chỉ chốt sớm khi không nhập nhằng; còn lại chuyển sang đánh giá ứng viên.

Ví dụ `Hồ Chí Minh` → `HCM`, `H.C.M`, `H.C.Minh`, `HCMinh`; `Lý Thường Kiệt` → `LTK`.

#### Interface đề xuất

```python
def normalize(self, text: str) -> str: ...
def remove_house_number(self, text: str) -> str: ...
def generate_abbreviations(self, text: str) -> set[str]: ...
def segment_address(self, address: str) -> list[dict[str, str]]: ...
def exact_match(self, text: str, field: str) -> list[str]: ...
def abbreviation_match(self, text: str, field: str) -> list[str]: ...
```

`segment_address()` luôn trả về danh sách phương án (một phần tử nếu tách chắc chắn). Hai hàm match trả về danh sách tên gốc: `[]` khi chưa tìm thấy, một tên nếu khớp duy nhất, nhiều tên nếu nhập nhằng. Khi cần truyền kết quả exact, sử dụng cấu trúc dữ liệu chung ở mục 4.

#### Công việc D: Chọn kết quả cuối và áp ngưỡng

- Triển khai `select(evaluated_plans)` trong `members/tv1_preprocessing.py` theo hợp đồng ở README. Giữ trường `resolved`, trả `""` cho `missing`. Với `unresolved`, chỉ xét ứng viên có điểm rerank lớn hơn hoặc bằng ngưỡng đã chốt; nếu không có ứng viên đạt, trả `""` cho trường đó. Không áp ngưỡng lên điểm retrieval.
- Chọn phương án phân tách cuối dựa trên các ứng viên đủ điều kiện. TV3/TV4 chỉ chấm điểm, không lọc ứng viên theo ngưỡng. `0,40` là giả định thử nghiệm có điều kiện như mục 1, không phải ngưỡng bắt buộc chung cho A/B.

**Bàn giao:** `build(catalog)` trả về hai hàm `prepare()` và `select()`. Test trường rỗng, địa chỉ có/không có dấu phẩy, viết tắt hỗn hợp, alias trùng, tên đường có số và trường fuzzy có điểm dưới/bằng ngưỡng.

### 3.2. Thành viên 2 — N-gram Inverted Index

**Mục tiêu:** Thu hẹp phạm vi tìm kiếm nhưng vẫn giữ được đáp án đúng trong tập ứng viên, kể cả khi OCR làm mất nhiều ký tự.

#### Công việc

- Nghiên cứu Unigram, Bigram và Trigram; ưu tiên Bigram + Trigram, cân nhắc Unigram cho chuỗi ngắn hoặc fallback.
- Xây dựng inverted index riêng cho mỗi loại trường trong `__init__()`.
- Sử dụng cùng quy tắc chuẩn hóa của thành viên 1; lập index cho tên chuẩn và các alias hữu ích, ánh xạ về cùng tên gốc.
- Truy xuất ứng viên có N-gram chung; tính Jaccard hoặc Dice Similarity để xếp hạng sơ bộ.
- Gộp các biến thể trùng tên gốc; giữ điểm tốt nhất và biến thể đạt điểm đó.
- Trả về Top-K ứng viên, không quyết định tên cuối cùng thay reranker.
- Có fallback khi không có N-gram chung hoặc kết quả quá ít: dùng n nhỏ hơn, mở rộng K, hoặc tìm kiếm toàn bộ danh mục nhỏ. Kiểm tra thời gian trước khi áp dụng full scan cho Street.
- Không loại bỏ cứng các ứng viên exact/alias nhập nhằng do thành viên 1 chuyển sang. Có thể thêm chúng vào tập ứng viên chung.

#### Ví dụ

Chuỗi `NGUYN` có Bigram `NG`, `GU`, `UY`, `YN`. Tên chuẩn `NGUYEN` có Bigram `NG`, `GU`, `UY`, `YE`, `EN`.

- Số Bigram chung: 3.
- Jaccard = 3 / 6 = 0,50.
- Dice = 2 × 3 / (4 + 5) ≈ 0,667.

Index dùng N-gram làm khóa, mỗi khóa trỏ tới các ID ứng viên chứa N-gram đó. Khi query, chỉ cần truy cập các posting list tương ứng rồi xếp hạng sơ bộ.

#### Interface đề xuất

```python
def build_ngram_index(self, names: list[str], field: str) -> None: ...
def retrieve_candidates(self, text: str, field: str, k: int = 100) -> list[dict]: ...
```

Đầu ra minh họa (điểm giả định):

```python
[
    {"name": "Nguyễn Trãi", "variant": "nguyen trai", "retrieval_score": 0.85},
    {"name": "Nguyễn Huệ", "variant": "nguyen hue", "retrieval_score": 0.62}
]
```

`variant` là dạng dùng để truy xuất, còn `name` là tên gốc để trả về. Reranker có thể xét thêm các dạng chuẩn hóa/alias chung của cùng ứng viên.

#### Thực nghiệm riêng

Thử K = 10, 20, 50, 100, 200, 500 (giới hạn theo kích thước danh mục). Đo Recall@K, thời gian truy xuất và số ứng viên trung bình. Với query không rỗng có đáp án trong danh mục:

`Recall@K = số query có đáp án đúng trong Top-K / tổng số query được đánh giá`.

Đo riêng trên các query phải đi qua bước retrieval. Nếu đáp án đúng không có trong Top-K thì reranker không thể khôi phục đáp án đó, trừ khi pipeline mở rộng tìm kiếm.

**Bàn giao:** Index, hàm retrieval, test chuỗi ngắn/lỗi nặng/alias, bảng Recall@K và đề xuất giá trị K.

### 3.3. Thành viên 3 — Damerau–Levenshtein Reranking (Method A)

**Mục tiêu:** Xếp hạng lại cùng một tập ứng viên Top-K dựa trên khoảng cách chỉnh sửa, phục hồi các lỗi OCR và lỗi nhập liệu.

#### Công việc

- Nghiên cứu Levenshtein và Damerau–Levenshtein bằng Dynamic Programming.
- Damerau–Levenshtein tính số thao tác tối thiểu gồm thêm, xóa, thay thế và đảo hai ký tự liền kề.
- Thống nhất dùng Damerau–Levenshtein đầy đủ (unrestricted), không nhầm với biến thể Optimal String Alignment (OSA).
- Tính similarity chuẩn hóa về [0, 1]:

```text
DL_similarity(a, b) = 1 - DL_distance(a, b) / max(len(a), len(b))
```

- Xử lý chuỗi rỗng riêng để tránh chia cho 0 và tránh matching trường bị thiếu.
- Tính điểm trên các biến thể phù hợp đã thống nhất với thành viên 4; chọn điểm tốt nhất của mỗi tên gốc, xếp hạng giảm dần.
- Thử ngưỡng chấp nhận theo yêu cầu giảng viên và quy tắc xử lý đồng điểm chung.
- Tối ưu tính toán; benchmark thư viện hoặc triển khai tự viết tùy quy định giảng viên. Nếu dùng RapidFuzz, gọi đúng `DamerauLevenshtein`, không dùng `OSA` thay thế mà không ghi rõ.

#### Ví dụ

| Input | Candidate | Damerau–Levenshtein distance |
|---|---|---:|
| `HMC` | `HCM` | 1 (đảo ký tự) |
| `Dng Nai` | `Dong Nai` | 1 (thêm ký tự) |
| `NGUYN` | `NGUYEN` | 1 (thêm ký tự) |

Với `HMC` và `HCM`, similarity = 1 - 1/3 ≈ 0,667. Levenshtein thường cần 2 thao tác cho trường hợp này.

#### Interface đề xuất

```python
def damerau_levenshtein_similarity(self, a: str, b: str) -> float: ...
def rerank_dl(self, text: str, candidates: list[dict]) -> list[dict]: ...
```

`rerank_dl()` giữ nguyên `name`, `variant`, `retrieval_score` và bổ sung `rerank_score` (có thể thêm `matched_variant`), sau đó sắp xếp giảm dần. Không thay đổi tập ứng viên do thành viên 2 cung cấp.

**Bàn giao:** Hàm DL và reranker, unit test khoảng cách, kết quả Method A, thời gian reranking và phân tích các testcase đúng/sai.

### 3.4. Thành viên 4 — Jaro–Winkler Reranking (Method B) & Benchmark

**Mục tiêu:** Xây dựng phương pháp reranking thứ hai để so sánh với Method A trong cùng điều kiện.

#### Công việc A: Jaro–Winkler

- Nghiên cứu Jaro: số ký tự khớp trong cửa sổ vị trí, độ dài chuỗi và số ký tự khớp sai thứ tự.
- Nghiên cứu Winkler: tăng điểm cho tiền tố chung, tối đa 4 ký tự; hệ số thường dùng p = 0,1.
- Thống nhất biến thể triển khai (ví dụ chỉ áp dụng prefix bonus khi Jaro > 0,7) và ghi rõ trong báo cáo.
- Tính điểm similarity thuộc [0, 1], xếp hạng giảm dần.
- Sử dụng cùng các biến thể ứng viên, cùng Top-K, cùng cách tie-break với Method A.
- Phân tích trường hợp nhiều tên đường có tiền tố giống nhau (`Nguyễn Văn Linh`, `Nguyễn Văn Cừ`, `Nguyễn Văn Trỗi`); prefix bonus có thể dẫn đến chọn nhầm.

Công thức với m là số ký tự khớp, t là một nửa số ký tự khớp sai thứ tự, l là độ dài tiền tố chung (tối đa 4):

```text
Jaro = (m / len(a) + m / len(b) + (m - t) / m) / 3
JaroWinkler = Jaro + l * p * (1 - Jaro)
```

Nếu không có ký tự khớp thì Jaro = 0. Trường rỗng phải được xử lý trước khi reranking theo quy ước chung.

#### Interface đề xuất

```python
def jaro_winkler_similarity(self, a: str, b: str) -> float: ...
def rerank_jw(self, text: str, candidates: list[dict]) -> list[dict]: ...
```

Đầu ra giống `rerank_dl()`; chỉ khác công thức tính `rerank_score`.

#### Công việc B: Benchmark chung

- Xây dựng script đọc `public.json`, gọi từng cấu hình và đối chiếu với `result`.
- Đo độ chính xác theo từng trường, toàn địa chỉ, thời gian trung bình/tối đa, P95 và điểm từ notebook chấm chính thức (nếu có).
- So sánh Baseline 1, Baseline 2, Method A, Method B.
- Xuất bảng kết quả và danh sách testcase dự đoán sai để cả nhóm phân tích.
- Chạy cùng môi trường, cùng bộ dữ liệu, cùng K; khởi tạo index trước khi đo thời gian mỗi request. Báo cáo thêm thời gian khởi tạo riêng nếu cần.

**Bàn giao:** Hàm JW và reranker, unit test, script benchmark, bảng so sánh cuối và phân tích khác biệt giữa hai phương pháp.

## 4. Quy ước tích hợp giữa các thành viên

### 4.1. Định dạng dữ liệu chung

- `field`: chỉ nhận `street`, `ward`, `province`.
- Một phương án phân tách: dictionary gồm ba đoạn chuỗi chưa nhất thiết chuẩn.
- Trạng thái nội bộ: `missing` (có bằng chứng trường không tồn tại), `resolved` (khớp chắc chắn), `unresolved` (còn cần matching). Phân biệt `missing` và `unresolved`; không dùng `""` để biểu diễn cả hai khi còn xử lý nội bộ.
- `Candidate` chứa `name` (tên gốc), `variant` (dạng chuẩn hóa), `retrieval_score` và `variants` tùy chọn. Reranker trả `RankedCandidate(candidate, score)`. Hai loại điểm đều thuộc [0, 1], nhưng chỉ `score` được dùng để áp ngưỡng chấp nhận.
- Khi có nhiều alias hoặc cách chuẩn hóa, dùng chung tập biến thể và quy tắc lựa chọn điểm cho cả A/B. Không dùng danh mục khác nhau giữa hai phương pháp.
- Nếu danh mục không có quan hệ Street–Ward–Province, không tự suy ra quan hệ địa lý từ ba danh sách độc lập. Chỉ dùng ánh xạ địa lý nếu có dữ liệu đáng tin cậy và được phép.

### 4.2. Hàm điều phối chung

Khung phát triển dùng `contracts.py` làm hợp đồng và `solution.py` làm bộ điều phối. `Solution.from_catalog(catalog, method, k=...)` lấy `prepare` và `select` từ TV1, `retrieve` từ TV2, và `rerank` từ TV3 **hoặc** TV4. Luồng của `process(address)`:

1. Trả ba trường rỗng nếu địa chỉ rỗng; nếu không, gọi `prepare(address)` để lấy phương án tách và trạng thái từng trường.
2. Với mỗi trường `unresolved` có truy vấn, gọi `retrieve(query, field, k)` rồi gộp ứng viên trùng tên và các biến thể do TV1 bổ sung.
3. Gọi `rerank(query, candidates)` của phương pháp đang chạy. Khung sắp thứ tự theo điểm rerank, rồi điểm retrieval, rồi tên gốc.
4. Chuyển các cặp `(plan, ranked_by_field)` cho `select(evaluated_plans)` của TV1 để áp ngưỡng và trả kết quả cuối.

Constructor nhận các hàm từ bên ngoài chỉ dùng khi phát triển và test. TV1 chủ trì chuyển các hàm vào `Solution` của notebook khi đóng gói; xem mục 7.

### 4.3. Final Selection

- Giữ exact match rõ ràng; không ghi đè tùy tiện bằng fuzzy match.
- Với các đoạn chưa rõ ranh giới, đánh giá phương án trên toàn chuỗi thay vì chọn từng kết quả độc lập rồi ghép máy móc.
- Ưu tiên phương án có ranh giới hợp lý, bao phủ phần địa chỉ có thông tin và ít đoạn bị bỏ dư. Trừ điểm các đoạn dư hoặc việc gán trường thiếu căn cứ.
- Không so điểm DL và JW trực tiếp để chọn phương pháp cho một request. Mỗi cấu hình chọn phương án tốt nhất bằng điểm của riêng nó.
- Quy tắc tie-break đề xuất: bằng chứng exact mạnh hơn, sau đó điểm rerank, điểm retrieval, rồi thứ tự tên ổn định; nếu còn nhập nhằng thì giữ ứng viên cho bước chọn phương án.
- Nếu một trường thật sự rỗng hoặc không có ứng viên đạt điều kiện chấp nhận, trả `""` theo quy ước nhóm.

## 5. Minh họa xử lý end-to-end

### Case 1 — Địa chỉ có ranh giới rõ

```text
355 ặng Xuân Phong, PQuy Nhơn, T Gia Lai
```

| Bước | Kết quả |
|---|---|
| 1 | Street = `ặng Xuân Phong`; Ward = `Quy Nhơn`; Province = `Gia Lai` |
| 2 | Ward và Province khớp exact; Street chưa khớp |
| 3 | Truy xuất Top-K tên đường, có thể chứa `Đặng Xuân Phong` |
| 4A / 4B | Mỗi phương pháp độc lập xếp hạng tập ứng viên |
| 5 | Trả về `Đặng Xuân Phong`, `Quy Nhơn`, `Gia Lai` nếu ứng viên đúng được tìm thấy và đạt điều kiện |

### Case 2 — Không dấu phẩy, viết tắt, thiếu Ward

```text
268 LTK H.C.Minh
```

- Bước 1: Nhận diện số nhà, giữ `LTK H.C.Minh` vì chưa có ranh giới rõ.
- Bước 2: Greedy từ phải sang trái tìm alias `H.C.Minh` → `Hồ Chí Minh`; phần còn lại `LTK` → `Lý Thường Kiệt`.
- Nếu cả hai khớp duy nhất và không còn đoạn dư, Ward rỗng; không cần N-gram hoặc reranking.

```json
{"street": "Lý Thường Kiệt", "ward": "", "province": "Hồ Chí Minh"}
```

### Case 3 — Không dấu phẩy, viết tắt và lỗi ký tự

```text
268 LTK Diên Hôg H.C.Mihn
```

- Bước 1–2: `LTK` có thể khớp alias; ranh giới Ward/Province chưa chắc chắn. Sinh phương án phân tách giới hạn.
- Bước 3: Truy xuất ứng viên cho `Diên Hôg` từ Ward index và `H.C.Mihn` từ Province index, gồm các biến thể alias nếu có.
- Bước 4: A dùng DL, B dùng JW để xếp hạng riêng.
- Bước 5: Đánh giá phương án tổng thể; kết quả mong muốn (giả định có trong danh mục):

```json
{"street": "Lý Thường Kiệt", "ward": "Diên Hồng", "province": "Hồ Chí Minh"}
```

### Case 4 — Đầu vào rỗng

```text
""
```

```json
{"street": "", "ward": "", "province": ""}
```

Không thực hiện retrieval hoặc reranking.

## 6. Kế hoạch thực nghiệm và đánh giá

| Cấu hình | Tiền xử lý + Exact/Alias | N-gram | DL | JW |
|---|:---:|:---:|:---:|:---:|
| Baseline 1 | Có | — | — | — |
| Baseline 2 | Có | Có (chọn theo điểm N-gram) | — | — |
| Method A | Có | Có | Có | — |
| Method B | Có | Có | — | Có |

Baseline 1 trả rỗng cho trường chưa có match phù hợp. Baseline 2 sử dụng điểm N-gram để chọn ứng viên. Tất cả cấu hình dùng chung nguyên tắc xử lý trường thiếu và phân tách sơ bộ; báo cáo rõ nếu có khác biệt bắt buộc trong cách chọn phương án cuối.

Để so sánh A/B công bằng: cố định bộ dữ liệu, tiền xử lý, phương án phân tách, tập ứng viên, K, fallback và tie-break. Có thể cache tập ứng viên theo query trong **thí nghiệm reranking riêng**, nhưng benchmark end-to-end phải tính cả thời gian retrieval của mỗi request; không dùng cache đáp án theo testcase để làm sai lệch kết quả.

Thực hiện hai chế độ ngưỡng nếu phù hợp với quy định: (1) fixed threshold chung 0,40 như giả định minh họa; (2) threshold được điều chỉnh riêng trên development/validation cho từng thước đo nếu được phép. Không điều chỉnh theo private test cuối cùng.

### Bảng kết quả cần điền sau thực nghiệm

| Chỉ số | Baseline 1 | Baseline 2 | Method A | Method B |
|---|---:|---:|---:|---:|
| Street Accuracy (%) | — | — | — | — |
| Ward Accuracy (%) | — | — | — | — |
| Province Accuracy (%) | — | — | — | — |
| Full Address Accuracy (%) | — | — | — | — |
| Candidate Recall@K (%) | N/A | — | — | — |
| Average Time (ms) | — | — | — | — |
| P95 Time (ms) | — | — | — | — |
| Maximum Time (ms) | — | — | — | — |
| Điểm notebook (/10) | — | — | — | — |

Chỉ tiêu bắt buộc về thời gian: trung bình ≤ 10 ms, tối đa ≤ 100 ms. Các số liệu chưa được điền vì nhóm chưa chạy benchmark. Candidate Recall@K giống nhau giữa A/B nếu tập ứng viên được cố định.

### Dạng lỗi cần kiểm thử

- Có dấu phẩy / thiếu dấu phẩy / tiền tố viết liền / thiếu trường.
- Mất dấu / khác chữ hoa-thường / khoảng trắng thừa.
- Viết tắt đầy đủ hoặc một phần, alias nhập nhằng.
- Thêm, xóa, thay thế, đảo ký tự; lỗi nặng gần ngưỡng chấp nhận.
- Tên đường chứa số, số nhà nhiều cấp, tên đường trùng tên phường.
- Tên không có trong danh mục, input rỗng.

Không dùng toàn bộ public test để vừa điều chỉnh tham số vừa tuyên bố khả năng tổng quát hóa; có thể tách validation hoặc tạo thêm mẫu lỗi độc lập từ danh mục. Private test do giảng viên giữ lại là thước đo cuối.

## 7. Tổ chức code và tiến độ

Cấu trúc làm việc nội bộ đề xuất:

```text
address-segmentation/
├── data/                         # Danh mục và public.json (không sửa đáp án)
├── members/
│   ├── tv1_preprocessing.py       # Chuẩn bị và chọn kết quả
│   ├── tv2_retrieval.py           # Truy xuất ứng viên
│   ├── tv3_reranker.py            # Method A
│   └── tv4_reranker.py            # Method B
├── contracts.py                   # Hợp đồng chung
├── solution.py                    # Điều phối khi phát triển
├── benchmark_public.py            # Đo rerank riêng và toàn pipeline
├── tests/                         # Test từng module và integration
└── README.md
```

Cấu trúc trên chỉ dùng khi phát triển. Sau khi merge các PR và chọn cấu hình, TV1 chủ trì đưa phần triển khai cần thiết và logic điều phối vào `class Solution` của notebook mẫu. `__init__()` tự đọc danh mục theo đường dẫn notebook và khởi tạo index/cấu hình một lần; `process(address)` trả đúng ba trường. Không truyền bốn hàm vào constructor nộp bài, không import module nội bộ của repo, không sửa hai cell chấm. Chạy **Run all** trong môi trường sạch, **Clear all outputs**, rồi nộp cả `Group_xx.ipynb` và `Group_xx.py` theo Quick Start. Xem hướng dẫn chi tiết trong README.

| Giai đoạn | Công việc | Kết quả |
|---|---|---|
| Giai đoạn 1 | Thống nhất interface, normalization, danh mục, test mẫu; mỗi thành viên nghiên cứu phương pháp | Contract chung và test đầu vào/đầu ra |
| Giai đoạn 2 | Bốn thành viên triển khai song song; unit test từng phần | Bốn module hoạt động độc lập |
| Giai đoạn 3 | Tích hợp pipeline, sửa lỗi, tối ưu retrieval và reranking | Hai cấu hình A/B hoàn chỉnh |
| Giai đoạn 4 | Benchmark, phân tích kết quả, chọn cấu hình cuối, hoàn thiện notebook và README | Bộ file nộp bài |

Khi phát triển song song, thành viên 2 có thể dùng danh mục chuẩn hóa mẫu, thành viên 3–4 có thể dùng candidate list giả lập, không cần chờ toàn bộ module của người trước hoàn thành.

## 8. Checklist trước khi nộp

- [ ] Đã thống nhất cách tính ngưỡng sai lệch với giảng viên và kiểm tra quy ước chuỗi rỗng.
- [ ] Đã kiểm tra quyền sử dụng thư viện bên ngoài nếu sử dụng (ví dụ RapidFuzz).
- [ ] Đã test riêng các module của 4 thành viên.
- [ ] Đã chạy đủ các cấu hình thực nghiệm và phân tích lỗi.
- [ ] Đã kiểm tra hai giới hạn thời gian xử lý.
- [ ] Đã chọn cấu hình cuối theo điểm, thời gian và khả năng tổng quát hóa.
- [ ] Đã tích hợp toàn bộ hàm vào class `Solution`, dùng đúng đường dẫn dữ liệu notebook.
- [ ] Đã giữ nguyên các cell chấm điểm; chạy Run all và kiểm tra kết quả.
- [ ] Không mount Google Drive cá nhân; nếu dùng `gdown` theo Quick Start thì cấp quyền truy cập và duy trì file, đồng thời xác nhận cách xử lý yêu cầu môi trường offline.
- [ ] Đã Clear all outputs và chuẩn bị `Group_xx.ipynb`, `Group_xx.py`, README và dữ liệu liên quan nếu cần.

## 9. Những nội dung nhóm cần thống nhất trước khi code

1. Thống nhất hướng pipeline và phân công thành viên 1–4.
2. Thống nhất interface, cách chuẩn hóa và dữ liệu ứng viên dùng chung.
3. Chốt cách sinh phương án phân tách, giới hạn số phương án, fallback và K ban đầu (đề xuất thử K = 100).
4. Xác nhận định nghĩa ngưỡng 60% và quy định sử dụng thư viện; chọn quy tắc Final Selection chung.
5. Sau thực nghiệm, chọn Method A hoặc Method B để nộp. Hybrid DL + JW chỉ là phần mở rộng nếu còn thời gian, không bắt buộc.

## 10. Tài liệu tham chiếu

- `3. Address segmentation.pdf`: đề bài chính thức; trang 6 mô tả input/output, trang 7 quy mô dữ liệu, trang 11 yêu cầu thời gian, cách tính điểm và quy định không sử dụng Machine Learning.
- `Quick start_v2 - Google Tài liệu.pdf`: hướng dẫn notebook, cấu trúc `Solution`, cách chạy, chấm và nộp bài.
- `v2_2_level_address-20260415T110839Z-3-001.zip`: bộ public testcase và ba danh mục địa chỉ.
- Thông tin bổ sung từ giảng viên do thành viên nhóm cung cấp: sai lệch matching tới 60% và chuỗi rỗng trả `""`.

Các giải thuật, interface, cách phân công, ngưỡng minh họa, giá trị K, ví dụ và quy trình benchmark trong tài liệu này là **phương án đề xuất của nhóm**, không phải toàn bộ yêu cầu bắt buộc của giảng viên.
