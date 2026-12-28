"""Equal alphabet comparison, label sensitivity, and mean-leader benchmark."""

import collections as co
import itertools as it
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import bounds, design, dot, extra, measures, save, scores, span


def chunks(hs):
    for _, block in it.groupby(
        sorted(hs, key=lambda h: (h[1], h[4])), key=lambda h: h[1]
    ):
        rows = list(block)
        for i in range(0, len(rows), 2):
            yield rows[i : i + 2]


def alphabet(out):
    T = 89
    rows = [
        [
            "excess",
            "interior_hits",
            "options",
            "codes_if_paired",
            "largest_paired_width_units",
        ]
    ]
    groups = co.defaultdict(list)
    for b in range(T + 1):
        for c in range(T - b + 1):
            for d in range(T - b - c + 1):
                groups[b + 2 * c + 3 * d].append((0, T - b - c - d, b, c, d, 0))
    for r, hs in sorted(groups.items()):
        assert len(set(map(scores, hs))) == len(hs)
        codes = list(chunks(hs))
        worst = max(max(max(x) - min(x) for x in zip(*map(scores, z))) for z in codes)
        assert worst <= 1 and len(codes) < 1001
        rows.append([r, T + r, len(hs), len(codes), worst])
    assert max(r[2] for r in rows[1:]) == 1035 and len(groups[132]) == 1035
    save(out / "alphabet.csv", rows)


def detail(samples, out):
    alphabet(out)
    full = samples["full"]
    names = list(full)
    h = list(full.values())
    assert [
        (i + 1, j + 1)
        for i, j in it.combinations(range(len(h)), 2)
        if names[i].casefold() == names[j].casefold()
    ] == [(16, 17)]
    assert max(len(list(span(x))) for x in h) == 285
    bounds0 = [bounds(x) for x in h]
    assert [
        j + 1
        for j, x in enumerate(h)
        if dot(x, range(6)) == max(dot(y, range(6)) for y in h)
    ] == [15]
    assert [j + 1 for j, x in enumerate(h) if x[5] == max(y[5] for y in h)] == [15]
    rec = [["rule", "k", "choice", "worst_loss", "observed_loss"]]
    for k in (2, 3, 4):
        b = [v["base", k] for v in bounds0]
        costs = [
            max([0] + [w[1] - x[0] for j, w in enumerate(b) if i != j])
            for i, x in enumerate(b)
        ]
        for lab, j in [("mean", 14), ("minimax", costs.index(min(costs)))]:
            rec.append([lab, k, j + 1, costs[j], max(x[2] for x in b) - b[j][2]])
    save(out / "choice.csv", rec)
    tab = [["exclude_id", "report", "k", "strict", "reverse", "weak", "tie"]]
    for drop in [16, 17]:
        for lab in extra:
            for k in (2, 3, 4):
                m = measures([x[lab, k] for j, x in enumerate(bounds0, 1) if j != drop])
                tab.append([drop, lab, k, *m[:4]])
    save(out / "label_check.csv", tab)
    save(
        out / "task_count.csv",
        [["tasks", "Dmax", "best_units", "Q5_units", "Q11_exact_units"]]
        + [
            [T, 1000 // T, min(design(1000 // T, T))[0], 2 * (T // 8), 5 * (T // 18)]
            for T in range(65, 101)
        ],
    )
