"""TV2: đo Recall@K của retrieve() (chỉ bước truy xuất, không cần TV1/TV3/TV4).

Nguồn query:
- public: tách public.json theo dấu phẩy, query = đoạn thô (còn số nhà, tiền tố) -> cận dưới.
- noise-X: tên trong danh mục bị thêm lỗi giả lập X ký tự (xóa/thay/đảo/chèn, seed cố định).

Chạy từ thư mục repo: py -3 -B -m members.tv2_recall_at_k data/public.json
"""
import random
import string
import sys
import time
from pathlib import Path

from benchmark_public import load_public
from contracts import FIELDS
from members.tv2_retrieval import build, normalize

KS = (1, 5, 10, 20, 50, 100)


def add_noise(text: str, rate: float, rng: random.Random) -> str:
    chars = list(normalize(text) if rng.random() < 0.5 else text)
    for _ in range(max(1, round(len(chars) * rate))):
        if len(chars) < 2:
            break
        i = rng.randrange(len(chars) - 1)
        op = rng.choice("dsti")
        if op == "d":
            del chars[i]
        elif op == "s":
            chars[i] = rng.choice(string.ascii_lowercase)
        elif op == "t":
            chars[i], chars[i + 1] = chars[i + 1], chars[i]
        else:
            chars.insert(i, rng.choice(string.ascii_lowercase))
    return "".join(chars)


def public_queries(rows, catalog):
    for row in rows:
        parts = row["address"].split(",")
        if len(parts) == len(FIELDS):
            for field, part in zip(FIELDS, parts):
                if row["result"][field] in catalog[field]:
                    yield field, part, row["result"][field]


def noise_queries(catalog, rate, seed=0):
    rng = random.Random(seed)
    for field in FIELDS:
        for name in catalog[field]:
            yield field, add_noise(name, rate, rng), name


def evaluate(retrieve, queries):
    """Trả (hits[field][k], totals[field], thời gian từng query)."""
    hits = {f: dict.fromkeys(KS, 0) for f in FIELDS}
    totals = dict.fromkeys(FIELDS, 0)
    times = []
    for field, text, answer in queries:
        start = time.perf_counter()
        names = [c.name for c in retrieve(text, field, max(KS))]
        times.append(time.perf_counter() - start)
        totals[field] += 1
        rank = names.index(answer) if answer in names else len(names) + max(KS)
        for k in KS:
            hits[field][k] += rank < k
    return hits, totals, times


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    rows, catalog = load_public(Path(argv[0] if argv else "data/public.json"))
    retrieve = build(catalog)
    sources = [("public", public_queries(rows, catalog))]
    sources += [(f"noise-{r}", noise_queries(catalog, r)) for r in (0.1, 0.2, 0.3, 0.4)]
    print(f"{'source':10} {'field':9} {'n':>4} " + " ".join(f"R@{k:<4}" for k in KS) + "  avg ms  max ms")
    for label, queries in sources:
        hits, totals, times = evaluate(retrieve, queries)
        for field in FIELDS:
            if totals[field]:
                row = " ".join(f"{100 * hits[field][k] / totals[field]:5.1f}" for k in KS)
                print(f"{label:10} {field:9} {totals[field]:4} {row}")
        print(f"{'':{16 + 6 * len(KS)}} {1000 * sum(times) / len(times):6.3f}  {1000 * max(times):6.3f}")


if __name__ == "__main__":
    main()
