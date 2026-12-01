"""Thành viên 2 — N-gram Inverted Index và Top-K candidate retrieval."""
import unicodedata
from collections import defaultdict

FIELDS = ("street", "ward", "province")


def normalize(text: str) -> str:
    """Chữ thường, bỏ dấu (đ -> d), gộp khoảng trắng.

    shortcut: bản tạm cho TV2 tự chạy; khi TV1 có normalize() chung thì dùng chung hàm đó.
    """
    text = unicodedata.normalize("NFD", text.lower().replace("đ", "d").replace("Đ", "d"))
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return " ".join(text.split())


def ngrams(text: str, sizes=(2, 3)) -> set[str]:
    """Bigram + trigram trên chuỗi có đệm khoảng trắng hai đầu để giữ ranh giới từ."""
    padded = f" {text} "
    return {padded[i:i + n] for n in sizes for i in range(len(padded) - n + 1)}


class NgramIndex:
    def __init__(self):
        self.postings = {f: defaultdict(list) for f in FIELDS}  # field -> gram -> [id]
        self.entries = {f: [] for f in FIELDS}  # field -> [(name, variant, grams)]

    def build_ngram_index(self, names: list[str], field: str) -> None:
        seen = set()
        for name in names:
            name = unicodedata.normalize("NFC", name.strip())
            variant = normalize(name)
            if not variant or name in seen:
                continue
            seen.add(name)
            grams = ngrams(variant)
            idx = len(self.entries[field])
            self.entries[field].append((name, variant, grams))
            for g in grams:
                self.postings[field][g].append(idx)

    def retrieve_candidates(self, text: str, field: str, k: int = 100) -> list[dict]:
        """Top-K theo Dice trên bigram+trigram. Không chọn kết quả cuối thay reranker."""
        query = normalize(text)
        if not query:
            return []
        q_grams = ngrams(query)
        shared = defaultdict(int)
        for g in q_grams:
            for idx in self.postings[field].get(g, ()):
                shared[idx] += 1
        entries = self.entries[field]
        scored = [
            {"name": entries[i][0], "variant": entries[i][1],
             "retrieval_score": 2 * c / (len(q_grams) + len(entries[i][2]))}
            for i, c in shared.items()
        ]
        scored.sort(key=lambda c: (-c["retrieval_score"], c["name"]))
        return scored[:k]


def load_index(data_dir: str = "data") -> NgramIndex:
    index = NgramIndex()
    for field in FIELDS:
        with open(f"{data_dir}/public_list_{field}.txt", encoding="utf-8") as f:
            index.build_ngram_index(f.read().splitlines(), field)
    return index
