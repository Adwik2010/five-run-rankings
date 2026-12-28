"""Exact cover certificate for arbitrary monotone weights and robustness checks."""

import csv
import itertools as it
import math
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from applications import decode, rounded
from audit import bounds, dot, extra, measures, save, scores, span


def clip(polygon, a, b, t):
    def f(p):
        return a * p[0] + b * p[1] - t

    q = []
    for p, r in zip(polygon, polygon[1:] + polygon[:1]):
        x, y = f(p), f(r)
        if x >= 0:
            q.append(p)
        if x * y < 0:
            q.append(tuple((x * r[i] - y * p[i]) / (x - y) for i in (0, 1)))
    return list(dict.fromkeys(q))


def certificate(out):
    cells = [
        [
            (Fraction(1000), Fraction(0)),
            (Fraction(-1000), Fraction(1000)),
            (Fraction(0), Fraction(-1000)),
        ]
    ]
    rows = [["cost", "a", "b", "M", "gap", "threshold", "closed_cells_remaining"]]
    candidates = []

    for i in range(90):
        for j in range(-89, 90):
            if math.gcd(i, j) != 1 or (i == 0 and j < 0):
                continue
            m = max(abs(i + j), abs(2 * i + j), 2 * i)
            k = (4 + m - 1) // m
            a, b = i * k, j * k
            c = sum(max(0, x) for x in (a, b - 2 * a, a - 2 * b, b))
            if c < 89:
                candidates.append((c, a, b, k * m))
    for c, a, b, m in sorted(candidates):
        residues = sorted((1000 * i) % 89 for i in range(90 - c)) + [89]
        gap = max(y - x for x, y in it.pairwise(residues))
        t = 89 - gap
        nxt = []
        for poly in cells:
            vals = [a * x + b * y for x, y in poly]
            if min(vals) >= t or max(vals) <= -t:
                nxt.append(poly)
                continue
            for sign in (-1, 1):
                q = clip(poly, sign * a, sign * b, t)
                if q:
                    nxt.append(q)
        if cells != nxt:
            rows.append([c, a, b, m, gap, t, len(nxt)])
        cells = nxt
        if not cells:
            break
    assert not cells
    print(
        "Cover using",
        len(rows) - 1,
        "strips with peak",
        max(x[-1] for x in rows[1:]),
        "surviving polygons",
    )
    save(out / "strips.csv", rows)
    z = (11, 0, 4, 0, 4, 70)
    s = (11, 0, 0, 8, 0, 70)
    assert (
        s in list(span(z))
        and rounded(dot(z, Q), 4450) == rounded(dot(s, Q), 4450) == 876
    )
    assert max(abs(x - y) for x, y in zip(scores(z), scores(s))) == 4


Q = (0, 0, 49, 50, 50, 50)


def rounded_rule(samples, out):
    rows = [
        [
            "sample",
            "k",
            "unique_histograms",
            "strict",
            "reverse",
            "weak",
            "tie",
            "max_width_units",
            "minimax_loss",
            "minimax_id",
            "recorded_loss",
            "two_sided_1pp",
        ]
    ]
    for name, systems in samples.items():
        T = sum(next(iter(systems.values())))
        vals = [[], [], []]
        N = 0
        for h in systems.values():

            def code(g, denominator=50 * T):
                return rounded(dot(g, Q), denominator)

            q = code(h)
            hs = [g for g in span(h) if code(g) == q]
            N += len(hs) == 1
            for j in range(3):
                xs = [scores(g)[j] for g in hs]
                vals[j].append((min(xs), max(xs), scores(h)[j]))
        for k, b in enumerate(vals, 2):
            m = measures(b)
            risk, id0 = min(
                (max([0] + [w[1] - x[0] for j, w in enumerate(b) if i != j]), i)
                for i, x in enumerate(b)
            )
            sided = sum(
                min(x[1] - y[0], y[1] - x[0]) * 100 >= 10 * T
                for x, y in it.combinations(b, 2)
            )
            rows.append(
                [
                    name,
                    k,
                    N,
                    *m[:4],
                    m[-1],
                    risk,
                    id0 + 1,
                    max(x[2] for x in b) - b[id0][2],
                    sided,
                ]
            )
    save(out / "rounded.csv", rows)


def selection(samples, out):
    hs = list(samples["full"].values())

    def order(h):
        return -h[0], dot(h, range(6))

    choice = max(range(len(hs)), key=lambda i: order(hs[i]))
    assert choice == 3
    rec = [
        [
            "report",
            "k",
            "choice",
            "worst_loss",
            "recorded_loss",
            "strict_sign_disagreements",
        ]
    ]
    opts = [bounds(h) for h in hs]
    for k in (2, 3, 4):
        z = [x["base", k] for x in opts]
        for lab, w in [
            ("coverage_then_mean", None),
            ("Q11", extra["eleven"]),
            ("rounded_Q50", Q),
        ]:
            if w is None:
                rank = [order(h) for h in hs]
            else:
                rank = [rounded(dot(h, w), 89 * w[-1]) for h in hs]
            i = rank.index(max(rank))
            diff = sum(
                (int(rank[u] > rank[v]) - int(rank[u] < rank[v])) * (z[u][2] - z[v][2])
                < 0
                for u, v in it.combinations(range(len(z)), 2)
            )
            rec.append(
                [
                    lab,
                    k,
                    i + 1,
                    max([0] + [x[1] - z[i][0] for j, x in enumerate(z) if i != j]),
                    max(x[2] for x in z) - z[i][2],
                    diff,
                ]
            )
    save(out / "selection.csv", rec)


def pooled(out):
    pool = tuple(decode(q, 715) for q in (611, 98, 67, 52, 34, 138))
    assert pool == (437, 70, 48, 37, 24, 99)
    with (out / "published.csv").open() as f:
        opts = [
            list(span(tuple(map(int, x["low_hist"].split()))))
            for x in csv.DictReader(f)
            if x["k"] == "2"
        ]
    for w in [(1, 0, 0, 0, 0, 0), (0, 0, 0, 0, 0, 1), (1,) * 6, range(6)]:
        assert sum(dot(q[0], w) for q in opts) == dot(pool, w)
    rows = [["i", "j", "possible_pairs", "extend_to_pooled"]]
    for i, j in it.combinations(range(11), 2):
        target = {
            (pool[2] - a[2] - b[2], pool[3] - a[3] - b[3])
            for a in opts[i]
            for b in opts[j]
        }
        reach = {(0, 0)}
        for k, group in enumerate(opts):
            if k in (i, j):
                continue
            reach = {
                (x + h[2], y + h[3])
                for x, y in reach
                for h in group
                if x + h[2] <= pool[2] and y + h[3] <= pool[3]
            }
        assert target <= reach
        count = len(opts[i]) * len(opts[j])
        rows.append([i + 1, j + 1, count, count])
    print(
        "Pooled check",
        len(rows) - 1,
        "row pairs",
        sum(r[2] for r in rows[1:]),
        "histogram pairs",
    )
    save(out / "pooled.csv", rows)


def run(samples, out):
    certificate(out)
    rounded_rule(samples, out)
    selection(samples, out)
    pooled(out)
