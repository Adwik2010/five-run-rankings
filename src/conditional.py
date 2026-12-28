"""Audit design at fixed baseline totals. Also a calculator for a printed five-run row."""

import csv
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from applications import rounded
from audit import design, dot, extra, save, scores, span


def budgets(h):
    _, a, b, c, d, _ = h
    return b + 2 * c + 3 * d, 3 * a + 2 * b + c


def allowance(a, b):
    pos = tuple(max(v, 0) for v in (a, b - 2 * a, a - 2 * b, b))
    return budgets((0, *pos, 0))


def width(h, a, b):
    r, t = budgets(h)
    x, y = allowance(a, b)
    m = max(abs(a + b), abs(2 * a + b), 2 * abs(a))
    return m * min(r // x, t // y)


def worst(h, w, opts):
    groups = {}
    for g in opts:
        key = dot(w, g)
        if key not in groups:
            groups[key] = [list(scores(g)), list(scores(g))]
        else:
            lo, hi = groups[key]
            for i, n in enumerate(scores(g)):
                lo[i] = min(lo[i], n)
                hi[i] = max(hi[i], n)
    return max(y - x for lo, hi in groups.values() for x, y in zip(lo, hi)), len(groups)


def check(samples, out):
    data = {k: list(v.values()) for k, v in samples.items()}
    with (out / "published.csv").open() as f:
        data["published"] = [
            tuple(map(int, x["low_hist"].split()))
            for x in csv.DictReader(f)
            if x["k"] == "2"
        ]
    proofs = [
        [
            "sample",
            "id",
            "r",
            "slack",
            "possible_histograms",
            "report",
            "distinct_values",
            "max_width_units",
        ]
    ]
    designs = [
        [
            "sample",
            "D",
            "a",
            "b",
            "u",
            "v",
            "w",
            "worst_width_units",
            "guaranteed_unique",
        ]
    ]
    for name, rows in data.items():
        T = sum(rows[0])
        for i, h in enumerate(rows, 1):
            opts = list(span(h))
            for r, q in [(s, w) for s, w in extra.items() if s != "base"] + [
                ("adaptive", (0, 0, 10, 11, 11, 11))
            ]:
                u, v, w = [q[j + 1] - q[j] for j in range(1, 4)]
                g = math.gcd(v - w, v - u)
                z, n = worst(h, q, opts)
                assert z == width(h, (v - w) // g, (v - u) // g)
                assert (z == 0) == (n == len(opts))
                proofs.append([name, i, *budgets(h), len(opts), r, n, z])
        for D in range(1, 1000 // T + 1):
            for _, a, b, u, v, w, c, m in design(D, T):
                vals = [width(h, a, b) for h in rows]
                designs.append([name, D, a, b, u, v, w, max(vals), vals.count(0)])
    save(out / "conditional.csv", proofs)
    save(out / "by_table.csv", designs)
    assert min(x[1] for x in designs[1:] if x[0] == "published" and x[7] == 0) == 8
    assert min(x[7] for x in designs[1:] if x[0] == "full") == 8
    for s in ("published", "full"):
        sub = [x for x in proofs[1:] if x[0] == s and x[5] == "eleven"]
        print(
            s,
            "total candidate histograms",
            sum(x[4] for x in sub),
            "guaranteed unique",
            sum(x[-1] == 0 for x in sub),
        )


def row(T, x, y, z, q=None, q50=False):
    def num(p, m):
        vals = [n for n in range(m + 1) if rounded(n, m) == p]
        if len(vals) != 1:
            raise ValueError("Baseline column inconsistent or has nonunique total")
        return vals[0]

    hits, ever, all5 = num(x, 5 * T), num(y, T), num(z, T)
    n = ever - all5
    r = hits - 5 * all5 - n
    if n < 0 or r < 0 or r > 3 * n:
        raise ValueError("Inconsistent joint totals")
    a, b = divmod(r, 3)
    start = (T - ever, n - a - int(b > 0), int(b == 1), int(b == 2), a, all5)
    weights = (0, 0, 49, 50, 50, 50) if q50 else extra["eleven"]
    opts = [
        h
        for h in span(start)
        if q is None or rounded(dot(weights, h), weights[-1] * T) == q
    ]
    if not opts:
        raise ValueError("Fourth score inconsistent with baseline")
    print(len(opts), "compatible histograms. Divide scores by", 10 * T)
    if not q50 and 11 * T <= 1000:
        print("Largest width over all compatible Q11 releases", width(start, 2, -7))
    for k in (2, 3, 4):
        xs = sorted((scores(h)[k - 2], h) for h in opts)
        print(k, "attempts. Low", xs[0], "High", xs[-1])
    return opts


if __name__ == "__main__":
    from decimal import Decimal

    q50 = len(sys.argv) == 7 and sys.argv[5] == "--q50"
    if not q50 and len(sys.argv) not in (5, 6):
        raise SystemExit(
            "Give T, mean %, ever %, all %, optionally Q11 % or --q50 value, with at most one decimal."
        )
    if q50:
        del sys.argv[5]
    T = int(sys.argv[1])
    if not 1 <= T <= 200:
        raise SystemExit("Use 1 to 200 tasks.")
    fields = [10 * Decimal(x) for x in sys.argv[2:]]
    if not all(x == int(x) and 0 <= x <= 1000 for x in fields):
        raise SystemExit("Use percentages with at most one decimal place.")
    try:
        row(T, *map(int, fields), q50=q50)
    except ValueError as e:
        raise SystemExit(str(e))
