"""Test the effect of rounding components first. All values are integer tenths of a percentage point."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from applications import rounded
from audit import measures, save, scores, span


def direct(h):
    return rounded(49 * h[2] + 50 * sum(h[3:]), 50 * sum(h))


def early(h):
    p = rounded(sum(h[2:]), sum(h))
    q = rounded(sum(h[3:]), sum(h))
    return (49 * p + q + 25) // 50


def check(samples, out):
    hist = list(samples["full"].values())
    assert hist[3] == (11, 3, 8, 2, 6, 59) and hist[54] == (11, 4, 5, 7, 12, 50)
    witness = (11, 3, 9, 0, 7, 59)
    assert witness in list(span(hist[3]))
    assert direct(witness) == direct(hist[3]) == 841 and direct(hist[54]) == 830
    assert scores(witness)[1] == scores(hist[54])[1] == 759
    rows = [
        [
            "rounding",
            "k",
            "changed_displays",
            "either_winner",
            "choice_4_lower",
            "highest_rival_upper",
            "system_4_risk",
            "minimax_risk",
            "minimax_id",
        ]
    ]
    for f in (direct, early):
        z = sum(f(h) != direct(h) for h in hist)
        sets = [[scores(g) for g in span(h) if f(h) == f(g)] for h in hist]
        for k in (2, 3, 4):
            xs = [
                (min(a), max(a), scores(h)[k - 2])
                for h, s in zip(hist, sets)
                for a in [[t[k - 2] for t in s]]
            ]
            rivals = [
                max(y[1] for j, y in enumerate(xs) if i != j) for i, x in enumerate(xs)
            ]
            loss = [max(0, s - x[0]) for s, x in zip(rivals, xs)]
            rows.append(
                [
                    f.__name__,
                    k,
                    z,
                    measures(xs)[1],
                    xs[3][0],
                    rivals[3],
                    loss[3],
                    min(loss),
                    loss.index(min(loss)) + 1,
                ]
            )
    save(out / "rounding_order.csv", rows)
