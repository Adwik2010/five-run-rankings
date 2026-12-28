"""Run from extracted directory with python -I -B src/check.py [path/to/trials.csv]."""

import collections as co
import csv
import itertools as it
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alternatives
import conditional
import display
import sequence
from applications import delta, rounded, summarize
from audit import (
    M,
    compute,
    design,
    dot,
    extra,
    measures,
    panel,
    root,
    save,
    scores,
    span,
)
from decision import decisions


def histograms(source):
    samples = {}
    with source.open(encoding="utf8") as f:
        for sample, i, name, *h in list(csv.reader(f))[1:]:
            s = samples.setdefault(sample, {})
            assert int(i) == len(s) + 1 and name not in s
            s[name] = tuple(map(int, h))
    return samples


def small():
    for T in range(1, 11):
        groups = co.defaultdict(set)
        for h in it.combinations_with_replacement(range(6), T):
            g = tuple(h.count(j) for j in range(6))
            groups[g[0], g[5], sum(h)].add(g)
        maxima = [0] * 3
        excess = {s: 0 for s in extra}
        for hs in groups.values():
            assert set(span(next(iter(hs)))) == hs
            for t, ws in enumerate(M):
                val = [dot(h, ws) for h in hs]
                maxima[t] = max(maxima[t], max(val) - min(val))
                for r, w in extra.items():
                    by = co.defaultdict(list)
                    for h in hs:
                        by[dot(h, w)].append(dot(h, ws))
                    excess[r] = max(
                        excess[r], max(max(x) - min(x) for x in by.values())
                    )
        assert maxima == ([T, 5 * T // 3, 2 * (2 * T // 3)] if T >= 2 else [0] * 3)
        assert list(excess.values())[1:] == [
            2 * (T // 4),
            2 * (T // 6),
            T // 2,
            2 * (T // 8),
            5 * (T // 18),
        ]

    for a, b in it.product(range(-10, 11), repeat=2):
        if abs(7 * a + 2 * b) != 1:
            continue
        d = (0, a, b - 2 * a, a - 2 * b, b, 0)
        h = tuple(max(x, 0) for x in d)
        g = tuple(max(-x, 0) for x in d)
        w = extra["eleven"]
        for i in range(92 - sum(h)):
            for j in range(92 - sum(h) - i):
                pad = (91 - sum(h) - i - j, 0, i, j, 0, 0)
                u, v = [tuple(a + b for a, b in zip(t, pad)) for t in (h, g)]
                if rounded(dot(w, u), 1001) == rounded(dot(w, v), 1001):
                    assert v in list(span(u)) and scores(u) != scores(v)
                    print(
                        "91 tasks, distinct targets, same printed score",
                        u,
                        v,
                        dot(w, u),
                        dot(w, v),
                    )
                    return
    raise AssertionError


def precision(samples, out):
    rows = [
        [
            "sample",
            "report",
            "ticks",
            "unique_histograms",
            "strict",
            "reverse",
            "weak",
            "tie",
            "max_width",
            "sum_width",
        ]
    ]
    for sample, systems in samples.items():
        for r, w in extra.items():
            T = sum(next(iter(systems.values())))
            for ticks in (1000, 100):
                rows_k = [[], [], []]
                unique = 0

                def encode(h, w=w, ticks=ticks, T=T):
                    return (
                        (2 * ticks * dot(h, w) + T * w[-1]) // (2 * T * w[-1])
                        if w[-1]
                        else 0
                    )

                for h in systems.values():
                    q = encode(h)
                    opts = [g for g in span(h) if encode(g) == q]
                    unique += len(opts) == 1
                    for k in range(3):
                        xs = [dot(M[k], g) for g in opts]
                        rows_k[k].append((min(xs), max(xs), dot(M[k], h)))
                z = [measures(s) for s in rows_k]
                rows.append(
                    [
                        sample,
                        r,
                        ticks,
                        unique,
                        *[sum(x[i] for x in z) for i in range(4)],
                        max(x[-1] for x in z),
                        sum(x[6] for x in z),
                    ]
                )
    save(out / "precision.csv", rows)


def run(samples, out):
    compute(samples, out)
    delta(out)
    summarize(out)
    decisions(out)
    precision(samples, out)
    conditional.check(samples, out)
    alternatives.detail(samples, out)
    display.run(samples, out)
    sequence.check(samples, out)
    small()
    h = list(samples["full"].values())
    assert sum(dot(x, range(6)) for x in h) == 11498
    assert [min(design(d, 89))[0] for d in range(1, 16)] == [44] * 3 + [28] + [
        22
    ] * 6 + [20] * 5
    assert {x[1:3] for x in design(11, 89) if x[0] == 20} == {(2, -7)}
    assert {x[1:3] for x in design(10, 89) if x[0] == 22} == {(1, -3)}
    with (out / "precision.csv").open() as f:
        z = list(csv.DictReader(f))
    with (out / "summary.csv").open() as f:
        for row in csv.DictReader(f):
            a = next(
                x
                for x in z
                if x["sample"] == row["sample"]
                and x["report"] == row["report"]
                and x["ticks"] == "1000"
            )
            assert all(a[k] == row[k] for k in ["strict", "reverse", "weak", "tie"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use normal Python with assertions enabled.")
    ref = root.parent / "results"
    data = histograms(ref / "histograms.csv")
    if len(sys.argv) == 2:
        data = panel(Path(sys.argv[1]))
        print("Raw file digest and panel structure checked")
    elif len(sys.argv) != 1:
        raise SystemExit(__doc__)
    if len(sys.argv) == 1 and not (ref / "precision.csv").exists():
        raise SystemExit("Incomplete results directory")
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp)
        run(data, dest)

        def names(p):
            return {x.name for x in p.glob("*.csv")}

        assert names(dest) == names(ref)
        for n in sorted(names(dest)):
            assert (dest / n).read_bytes() == (ref / n).read_bytes(), n
        print(
            "Verified",
            len(names(dest)),
            "CSV files, exhaustive small panels and precision checks.",
        )
