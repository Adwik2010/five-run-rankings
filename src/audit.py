"""Recompute every reporting comparison from a pinned public trial table. Standard library only."""

import collections as co
import csv
import hashlib
import itertools as it
import math
import sys
from pathlib import Path
from statistics import median

assert __debug__
root = Path(__file__).resolve().parent
URL = "https://raw.githubusercontent.com/solomonmg/totalevalerror-replication/4513d575eb339b858e361afa169167c0099755aa/data/processed/tbench2_trials.csv"
HASH = "06964e34c269c92bae8c95106761a9f7b669fb0444b216f5350dd6a5b2e07749"

M = tuple(
    tuple(10 - 10 * math.comb(5 - j, k) // math.comb(5, k) for j in range(6))
    for k in (2, 3, 4)
)
extra = {
    "base": (0,) * 6,
    "p2": M[0],
    "p3": M[1],
    "p4": M[2],
    "two": (0, 0, 4, 5, 5, 5),
    "eleven": (0, 0, 9, 11, 11, 11),
}


def dot(x, y):
    return sum(a * b for a, b in zip(x, y))


def span(h):
    z, a, b, c, d, f = h
    n = a + b + c + d
    r = b + 2 * c + 3 * d
    for j4 in range(r // 3 + 1):
        for j3 in range(max(0, r - 2 * j4 - n), (r - 3 * j4) // 2 + 1):
            j2 = r - 2 * j3 - 3 * j4
            yield (z, n - j2 - j3 - j4, j2, j3, j4, f)


def scores(h):
    return tuple(dot(w, h) for w in M)


def panel(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == HASH
    trials = co.defaultdict(lambda: co.defaultdict(list))
    ids = set()
    flags = {}
    with path.open(encoding="utf8") as f:
        for s in csv.DictReader(f):
            assert s["trial_name"] not in ids and s["reward"] in ("0", "1")
            ids.add(s["trial_name"])
            name = s["agent"] + " | " + s["model"]
            assert flags.setdefault(name, s["paper_design"]) == s["paper_design"]
            trials[name][s["task_name"]].append(
                (s["started_at"], s["trial_name"], int(s["reward"]))
            )
    assert len(ids) == 47152 and len(trials) == 109
    tasks = sorted(set.union(*(set(x) for x in trials.values())))
    assert len(tasks) == 89 and all(set(x) == set(tasks) for x in trials.values())

    def get(names, chosen):
        assert all(len(trials[a][t]) == 5 for a in names for t in chosen)
        return {
            a: tuple(
                sum(sum(z[2] for z in trials[a][t]) == j for t in chosen)
                for j in range(6)
            )
            for a in names
        }

    names = sorted(trials)
    main = [a for a in names if all(len(x) == 5 for x in trials[a].values())]
    near = [a for a in names if sum(len(x) == 5 for x in trials[a].values()) >= 87]
    common = [t for t in tasks if all(len(trials[a][t]) == 5 for a in near)]
    assert len(main) == 55
    return {
        "full": get(main, tasks),
        "design": get([a for a in main if flags[a] == "True"], tasks),
        "outside": get([a for a in main if flags[a] == "False"], tasks),
        "common": get(near, common),
    }


def bounds(h):
    pool = list(span(h))
    assert h in pool
    observed = scores(h)
    result = {}
    for label, w in extra.items():
        allowed = [g for g in pool if dot(g, w) == dot(h, w)]
        for k in (2, 3, 4):

            def key(g, weights=M[k - 2]):
                return dot(g, weights)

            lo = min(allowed, key=key)
            hi = max(allowed, key=key)
            result[label, k] = (key(lo), key(hi), observed[k - 2], lo, hi)
    return result


def measures(xs):
    unique = co.Counter()
    for a, b in it.combinations(xs, 2):
        lower, h, x, *_ = a
        u, v, y, *_ = b
        if h < u or v < lower:
            kind = "strict"
        elif lower < v and u < h:
            kind = "reverse"
        elif lower == h == u == v:
            kind = "tie"
        else:
            kind = "weak"
        unique[kind] += 1
        if x == y:
            unique["observed_ties"] += 1
        if kind == "reverse" and x != y:
            unique["reverse_strict"] += 1
    widths = [r[1] - r[0] for r in xs]
    return [
        unique[k]
        for k in ("strict", "reverse", "weak", "tie", "observed_ties", "reverse_strict")
    ] + [sum(widths), median(widths), max(widths)]


def design(D, T):
    for u, v, w in it.product(range(D + 1), repeat=3):
        if u + v + w > D:
            continue
        a, b = v - w, v - u
        if a == b == 0:
            continue
        g = math.gcd(a, b)
        a //= g
        b //= g
        if a < 0 or (a == 0 and b < 0):
            a = -a
            b = -b
        delta = (a, b - 2 * a, a - 2 * b, b)
        cost = sum(max(t, 0) for t in delta)
        amplitude = max(abs(a + b), abs(2 * a + b), 2 * abs(a))
        assert cost <= 4 * amplitude
        yield amplitude * (T // cost), a, b, u, v, w, cost, amplitude


def save(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)


def compute(samples, out):
    out.mkdir(exist_ok=True)
    allrows = [
        [
            "sample",
            "systems",
            "tasks",
            "report",
            "k",
            "strict",
            "reverse",
            "weak",
            "tie",
            "observed_ties",
            "reverse_strict",
            "sum_width",
            "median_width",
            "max_width",
        ]
    ]
    data = [["sample", "id", "system", "h0", "h1", "h2", "h3", "h4", "h5"]]
    ends = [
        [
            "sample",
            "id",
            "report",
            "k",
            "lo",
            "hi",
            "observed",
            "witness_lo",
            "witness_hi",
        ]
    ]
    for sample, rows in samples.items():
        n = len(rows)
        T = sum(next(iter(rows.values())))
        assert 0 < T <= 89
        print(sample, n, T)
        table = {i: bounds(h) for i, h in enumerate(rows.values(), 1)}
        for i, (name, h) in enumerate(rows.items(), 1):
            assert sum(h) == T
            data.append([sample, i, name, *h])
            for (label, k), (lower, u, x, lo, hi) in table[i].items():
                for w in (lo, hi):
                    assert (
                        w[0] == h[0]
                        and w[5] == h[5]
                        and dot(w, range(6)) == dot(h, range(6))
                    )
                    assert (
                        sum(w) == T
                        and min(w) >= 0
                        and dot(w, extra[label]) == dot(h, extra[label])
                    )
                assert lower <= x <= u
                ends.append(
                    [
                        sample,
                        i,
                        label,
                        k,
                        lower,
                        u,
                        x,
                        " ".join(map(str, lo)),
                        " ".join(map(str, hi)),
                    ]
                )
        for lab in extra:
            for k in (2, 3, 4):
                m = measures([x[lab, k] for x in table.values()])
                assert sum(m[:4]) == n * (n - 1) // 2
                allrows.append([sample, n, T, lab, k, *m])
    save(out / "histograms.csv", data)
    save(out / "intervals.csv", ends)
    save(out / "comparisons.csv", allrows)
    rules = [["D", "worst_units", "a", "b", "u", "v", "w", "cost", "amplitude"]]
    for D in range(1, 16):
        q = sorted(design(D, 89))
        assert len(q) == math.comb(D + 3, 3) - (D // 3 + 1)
        rules.extend([D, *r] for r in q)
        print(D, q[0])
    save(out / "rules.csv", rules)


if __name__ == "__main__":
    compute(panel(Path(sys.argv[1])), Path(sys.argv[2]))
