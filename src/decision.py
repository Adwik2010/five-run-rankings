"""Additional decision analyses. All comparisons concern a single budget at a time."""

import csv
import itertools as it
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import extra, save


def decisions(path):
    with (path / "intervals.csv").open() as f:
        rows = list(csv.DictReader(f))
    data = [
        [
            "sample",
            "report",
            "k",
            "possible_top",
            "top_ids",
            "best_worst_loss",
            "choice",
            "recorded_top",
            "recorded_loss",
            "two_sided_1pp",
            "two_sided_2pp",
            "two_sided_5pp",
            "largest_two_sided",
            "max_actual_gap_reversible",
        ]
    ]
    for sample in ["full", "design", "outside", "common", "published"]:
        if sample == "published":
            with (path / "published.csv").open() as f:
                rows = [
                    dict(x, sample=sample, report="base", id=x["row"])
                    for x in csv.DictReader(f)
                ]
        T = {"published": 65, "common": 70}.get(sample, 89)
        for r in extra if sample != "published" else ["base"]:
            for k in (2, 3, 4):
                ix = {
                    int(x["id"]): tuple(
                        int(x.get(y, -1)) for y in ("lo", "hi", "observed")
                    )
                    for x in rows
                    if x["sample"] == sample and x["report"] == r and int(x["k"]) == k
                }
                best_low = max(x[0] for x in ix.values())
                entrants = [i for i, x in ix.items() if x[1] >= best_low]
                loss, choice = min(
                    (max([0] + [y[1] - x[0] for j, y in ix.items() if j != i]), i)
                    for i, x in ix.items()
                )
                actual = max(x[2] for x in ix.values())
                gl = [
                    (min(u - L, U - lower), abs(t - T2))
                    for (lower, u, t), (L, U, T2) in it.combinations(ix.values(), 2)
                ]
                counts = [sum(g * 100 >= d * 10 * T for g, _ in gl) for d in [1, 2, 5]]
                top = (
                    " ".join(str(i) for i, x in ix.items() if x[2] == actual)
                    if actual >= 0
                    else ""
                )
                data.append(
                    (
                        sample,
                        r,
                        k,
                        len(entrants),
                        " ".join(map(str, entrants)),
                        loss,
                        choice,
                        top,
                        actual - ix[choice][2] if actual >= 0 else "",
                        *counts,
                        max(0, max(g for g, _ in gl)),
                        max([0] + [v for g, v in gl if g > 0]) if actual >= 0 else "",
                    )
                )
    save(path / "decisions.csv", data)


if __name__ == "__main__":
    decisions(Path(sys.argv[1]))
