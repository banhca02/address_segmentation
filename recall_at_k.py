"""Đo Recall@K của N-gram retrieval (chỉ bước 3, không cần reranker).

Hai nguồn query:
- public: tách public.json theo dấu phẩy (chỉ địa chỉ đúng 3 đoạn), query = đoạn thô
  chưa qua tiền xử lý của TV1 (còn số nhà, tiền tố) -> cận dưới.
- noise-X: tên trong danh mục bị thêm lỗi OCR giả lập với tỉ lệ X ký tự (seed cố định).

Chạy: python -B recall_at_k.py [data_dir]
"""
import json
import random
import string
import sys
import time

from ngram_index import FIELDS, load_index, normalize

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


def public_queries(data_dir, catalog):
    with open(f"{data_dir}/public.json", encoding="utf-8") as f:
        cases = json.load(f)
    for case in cases:
        parts = case["address"].split(",")
        if len(parts) != 3:
            continue
        for field, part in zip(FIELDS, parts):
            answer = case["result"][field]
            if answer and answer in catalog[field]:
                yield field, part, answer


def noise_queries(catalog, rate, seed=0):
    rng = random.Random(seed)
    for field in FIELDS:
        for name in sorted(catalog[field]):
            yield field, add_noise(name, rate, rng), name


def evaluate(index, queries):
    hits = {f: {k: 0 for k in KS} for f in FIELDS}
    totals = {f: 0 for f in FIELDS}
    times = []
    for field, text, answer in queries:
        t0 = time.perf_counter()
        names = [c["name"] for c in index.retrieve_candidates(text, field, k=max(KS))]
        times.append(time.perf_counter() - t0)
        totals[field] += 1
        rank = names.index(answer) if answer in names else None
        for k in KS:
            hits[field][k] += rank is not None and rank < k
    return hits, totals, times


def main():
    data_dir = sys.argv[1] if len(sys.argv) > 1 else "data"
    index = load_index(data_dir)
    catalog = {f: {e[0] for e in index.entries[f]} for f in FIELDS}
    sources = [("public", public_queries(data_dir, catalog))]
    sources += [(f"noise-{r}", noise_queries(catalog, r)) for r in (0.1, 0.2, 0.3, 0.4)]

    print(f"{'source':10} {'field':9} {'n':>4} " + " ".join(f"R@{k:<4}" for k in KS) + "  avg ms  max ms")
    for label, queries in sources:
        hits, totals, times = evaluate(index, queries)
        for field in FIELDS:
            n = totals[field]
            if n:
                row = " ".join(f"{100 * hits[field][k] / n:5.1f}" for k in KS)
                print(f"{label:10} {field:9} {n:4} {row}")
        print(f"{'':10} {'':9} {'':4} {'':{6 * len(KS) - 1}}  "
              f"{1000 * sum(times) / len(times):6.3f}  {1000 * max(times):6.3f}")


if __name__ == "__main__":
    main()
