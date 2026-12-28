"""Interpret published percentages, audit the design, and aggregate by report."""

import collections as co
import csv
import itertools as it
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import bounds, dot, extra, root, save, scores, span


def rounded(n, d):
    return (2000 * n + d) // (2 * d)


def decode(q, d):
    ok = [i for i in range(d + 1) if rounded(i, d) == q]
    assert len(ok) == 1
    return ok[0]


def delta(out):
    T = 65
    table = {}
    total = {}
    pool = {}
    rows = [
        [
            "row",
            "hits",
            "ever",
            "all",
            "count",
            "k",
            "lo",
            "hi",
            "low_hist",
            "high_hist",
        ]
    ]
    with (root / "published.csv").open() as f:
        for a in list(csv.reader(f))[1:]:
            i, x, y, z = map(int, a)
            s, c, f = decode(x, 5 * T), decode(y, T), decode(z, T)
            total[i] = (s, c, f)
            options = []
            for h1 in range(c - f + 1):
                for h2 in range(c - f - h1 + 1):
                    n = c - f - h1 - h2
                    h4 = s - h1 - 2 * h2 - 5 * f - 3 * n
                    if 0 <= h4 <= n:
                        options.append((T - c, h1, h2, n - h4, h4, f))
            assert set(options) == set(span(options[0]))
            pool[i] = options
            for k in (2, 3, 4):
                p = sorted((scores(h)[k - 2], h) for h in options)
                lower, L = p[0]
                u, U = p[-1]
                table[i, k] = lower, u
                rows.append(
                    (
                        i,
                        s,
                        c,
                        f,
                        len(options),
                        k,
                        lower,
                        u,
                        *[" ".join(map(str, v)) for v in (L, U)],
                    )
                )
    save(out / "published.csv", rows)
    pairs = [["i", "j", "k", "relation", "i_dominates", "j_dominates"]]
    stat = co.Counter()

    def dom(a, b):
        return int(all(x > y for x, y in zip(total[a], total[b])))

    for i, j in it.combinations(total, 2):
        for k in (2, 3, 4):
            lower, u = table[i, k]
            L, U = table[j, k]
            status = (
                "strict"
                if u < L or U < lower
                else "reverse"
                if u > L and U > lower
                else "tie"
                if lower == u == L == U
                else "weak"
            )
            pairs.append((i, j, k, status, dom(i, j), dom(j, i)))
            stat[status] += 1
            if dom(i, j) or dom(j, i):
                stat[status + "_dom"] += 1
    save(out / "published_pairs.csv", pairs)
    print("Published", stat)
    for i in [3, 4, 6, 8]:
        print("row", i, total[i], len(pool[i]), [table[i, k] for k in (2, 3, 4)])


def summarize(path):
    with (path / "comparisons.csv").open() as h:
        records = list(csv.DictReader(h))
    data = [
        [
            "sample",
            "report",
            "strict",
            "reverse",
            "weak",
            "tie",
            "actual_ties",
            "reverse_strict",
            "sumwidth",
            "maxwidth",
        ]
    ]
    for sample in ["full", "design", "outside", "common"]:
        for r in extra:
            rr = [s for s in records if s["sample"] == sample and s["report"] == r]
            data.append(
                [sample, r]
                + [
                    sum(int(s[x]) for s in rr)
                    for x in [
                        "strict",
                        "reverse",
                        "weak",
                        "tie",
                        "observed_ties",
                        "reverse_strict",
                        "sum_width",
                    ]
                ]
                + [max(int(s["max_width"]) for s in rr)]
            )
    save(path / "summary.csv", data)
    for T in [65, 70, 89]:
        for D in range(1, 12):
            assert all(decode(rounded(n, T * D), T * D) == n for n in range(T * D + 1))
    with (path / "histograms.csv").open(encoding="utf8") as h:
        hist = [
            tuple(map(int, x[3:])) for x in list(csv.reader(h))[1:] if x[0] == "full"
        ]
    rec = [
        ["a", "b", "k", "strictly_dominates", "reverse", "observed_against_dominance"]
    ]

    def sig(h):
        return dot(h, range(6)), 89 - h[0], h[5]

    assert len(set(map(sig, hist))) == 55
    bb = [bounds(h) for h in hist]
    for i, j in it.permutations(range(len(hist)), 2):
        if not all(x > y for x, y in zip(sig(hist[i]), sig(hist[j]))):
            continue
        for k in (2, 3, 4):
            a, b = bb[i]["base", k], bb[j]["base", k]
            rec.append(
                (i + 1, j + 1, k, 1, int(a[0] < b[1] and a[1] > b[0]), int(a[2] < b[2]))
            )
    save(path / "dominance.csv", rec)
    print("Dominance", len(rec) - 1, [sum(x[z] for x in rec[1:]) for z in (4, 5)])


if __name__ == "__main__":
    path = Path(sys.argv[1])
    delta(path)
    summarize(path)
