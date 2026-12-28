"""Recount from the public trial CSV alone. Python 3.12, standard library."""

import csv
from collections import Counter, defaultdict
from itertools import combinations
from math import comb
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
N = 89
TARGETS = (2, 3, 4)
EXTRAS = (0, *TARGETS)
DEN = {k: N * comb(5, k) for k in range(1, 6)}
STATES = ("strict", "reversible", "one order or tie", "tie only")


def ingest():
    cells = defaultdict(lambda: defaultdict(list))
    ids, tasks, flags = set(), set(), {}
    with (HERE.parent / "input" / "trials.csv").open(
        encoding="utf-8-sig", newline=""
    ) as f:
        for row in csv.DictReader(f):
            label = row["agent"], row["model"]
            task, id_ = row["task_name"], row["trial_name"]
            assert all(label) and task and id_ and id_ not in ids
            ids.add(id_)
            tasks.add(task)
            assert row["paper_design"] in ("True", "False")
            assert row["reward"] in ("0", "1")
            assert flags.setdefault(label, row["paper_design"] == "True") == (
                row["paper_design"] == "True"
            )
            cells[label][task].append(int(row["reward"]))
    assert len(tasks) == N and all(
        mapping.keys() == tasks for mapping in cells.values()
    )
    assert len(ids) == 47152 and len(cells) == 109
    return cells, flags


def score(hist, k):
    return DEN[k] - sum(count * comb(5 - j, k) for j, count in enumerate(hist))


def candidates(observed):
    n0, n5 = observed[0], observed[-1]
    middle = N - n0 - n5
    wins = score(observed, 1) - 5 * n5
    for n1 in range(middle + 1):
        for n4 in range(middle - n1 + 1):
            remaining = middle - n1 - n4
            n3 = wins - n1 - 4 * n4 - 2 * remaining
            n2 = remaining - n3
            if min(n2, n3) >= 0:
                yield n0, n1, n2, n3, n4, n5


def feasible_sets(mapping):
    wins = Counter(map(sum, mapping.values()))
    observed = tuple(wins[j] for j in range(6))
    actual = {k: score(observed, k) for k in DEN}

    for k in DEN:
        assert actual[k] == sum(
            any(subset) for row in mapping.values() for subset in combinations(row, k)
        )
    options = {(e, k): set() for e in EXTRAS for k in TARGETS}
    counts = Counter()
    for h in candidates(observed):
        assert sum(h) == N and h[5] == observed[5]
        assert all(score(h, k) == actual[k] for k in (1, 5))
        point = {k: score(h, k) for k in TARGETS}
        for e in EXTRAS:
            if e and actual[e] != point[e]:
                continue
            counts[e] += 1
            for k in TARGETS:
                options[e, k].add(point[k])
    assert all(actual[k] in values for (e, k), values in options.items())
    return observed, actual, options, counts


def classify(a, b):
    above = max(a) > min(b)
    below = min(a) < max(b)
    tie = not a.isdisjoint(b)
    if above and below:
        state = "reversible"
    elif above or below:
        state = "one order or tie" if tie else "strict"
    else:
        assert tie
        state = "tie only"

    direct = {(i > j) - (i < j) for i in a for j in b}
    assert (above, below, tie) == (1 in direct, -1 in direct, 0 in direct)
    return state, above, below, tie


def tabulate(out, headers, rows):
    out.extend(["", "| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)])
    out.extend("| " + " | ".join(map(str, row)) + " |" for row in rows)
    out.append("")


def panel(out, labels, data, title):
    out.extend(
        [f"## {title} with {len(labels)} labels and {comb(len(labels), 2)} pairs", ""]
    )
    rows, widths, totals = [], [], []
    for e in EXTRAS:
        ns = [data[x][3][e] for x in labels]
        summary, actual_strict = Counter(), Counter()
        for k in TARGETS:
            possible = {x: data[x][2][e, k] for x in labels}
            values = {x: data[x][1][k] for x in labels}
            spread = [max(v) - min(v) for v in possible.values()]
            widths.append(
                [
                    e,
                    k,
                    sum(n == 1 for n in ns),
                    max(ns),
                    spread.count(0),
                    f"{100 * mean(spread) / DEN[k]:.4f}",
                    f"{100 * max(spread) / DEN[k]:.4f}",
                ]
            )
            freq, tied, observed = Counter(), Counter(), Counter()
            for x, y in combinations(labels, 2):
                state, above, below, tie = classify(possible[x], possible[y])
                freq[state] += 1
                tied[state] += tie
                delta = values[x] - values[y]
                assert above if delta > 0 else below if delta < 0 else tie
                observed[state, (delta > 0) - (delta < 0)] += 1
            assert sum(freq.values()) == comb(len(labels), 2)
            assert sum(observed[s, 0] for s in STATES) == sum(
                comb(n, 2) for n in Counter(values.values()).values()
            )
            assert observed["strict", 0] == 0
            assert observed["tie only", 0] == freq["tie only"]
            summary.update(freq)
            for state in STATES:
                actual_strict[state] += freq[state] - observed[state, 0]

            def triple(states, observed=observed):
                return "/".join(
                    str(sum(observed[s, d] for s in states)) for d in (1, -1, 0)
                )

            rows.append(
                [
                    e,
                    k,
                    *(freq[s] for s in STATES),
                    tied["reversible"],
                    sum(tied.values()),
                    triple(STATES),
                    *(triple([s]) for s in STATES),
                ]
            )
        totals.append(
            [
                e,
                *(summary[s] for s in STATES),
                sum(actual_strict.values()),
                actual_strict["reversible"],
                sum(summary.values()) - sum(actual_strict.values()),
            ]
        )
    tabulate(
        out,
        [
            "Extra",
            "k",
            *STATES,
            "Reversible with tie",
            "Tie feasible",
            "Observed",
            "Observed strict",
            "Observed reversible",
            "Observed one order or tie",
            "Observed tie only",
        ],
        rows,
    )
    tabulate(
        out,
        [
            "Extra",
            "k",
            "Unique histogram",
            "Max histograms",
            "Point scores",
            "Mean width (pp)",
            "Max width (pp)",
        ],
        widths,
    )
    out.append(
        "Totals count each pair once per target budget. A recorded tie in the reversible class "
        "allows either strict sign but has no strict recorded order to reverse."
    )
    tabulate(
        out,
        [
            "Extra",
            *STATES,
            "Recorded strict",
            "Recorded strict and reversible",
            "Recorded ties",
        ],
        totals,
    )


def witness(out, data):
    reports = [(a[1], a[5], h[5]) for h, a, _, _ in data.values()]
    assert len(set(reports)) == len(reports)
    x = max(data, key=lambda x: max(data[x][2][0, 3]) - min(data[x][2][0, 3]))
    h, obs, opt, counts = data[x]
    by_score = {score(v, 3): v for v in candidates(h)}
    assert by_score.keys() == opt[0, 3]
    out.extend(
        [
            "## Witness for the widest baseline pass@3 interval",
            "",
            (
                f"All {len(data)} observed baseline reports are distinct. The label {x[0]} with {x[1]} has "
                f"pass@1 of {obs[1]}/445, pass@5 of {obs[5]}/89 and {h[5]}/89 tasks with five successes. "
                f"Exactly {counts[0]} histograms are feasible for this report. "
                "The two hypothetical rows below attain its sharp endpoints."
            ),
            "",
        ]
    )
    tabulate(
        out,
        ["Status", "Histogram", "pass@3"],
        [
            ["Observed", h, f"{obs[3]}/890"],
            ["Hypothetical low", by_score[min(by_score)], f"{min(by_score)}/890"],
            ["Hypothetical high", by_score[max(by_score)], f"{max(by_score)}/890"],
        ],
    )


def main():
    cells, flags = ingest()
    out = [
        "# Independent recount",
        "",
        (
            "All labels cover all 89 tasks and have a constant paper_design flag. "
            "Under and over count labels with only short or only long cells, respectively. "
            "Mixed labels have both kinds of cells. Cell columns count individual tasks within labels."
        ),
        "",
    ]
    rows, complete = [], []
    for flag in (None, True, False):
        selected = [x for x in sorted(cells) if flag is None or flags[x] == flag]
        shapes, sizes = Counter(), Counter()
        for x in selected:
            sizes_x = list(map(len, cells[x].values()))
            sizes.update(sizes_x)
            key = (min(sizes_x) < 5, max(sizes_x) > 5)
            shapes[key] += 1
            if flag is None and key == (False, False):
                complete.append(x)
        rows.append(
            [
                "All" if flag is None else flag,
                len(selected),
                sum(k * v for k, v in sizes.items()),
                sum(sum(row) for x in selected for row in cells[x].values()),
                shapes[0, 0],
                shapes[1, 0],
                shapes[0, 1],
                shapes[1, 1],
                *(sizes[k] for k in range(1, 7)),
            ]
        )
        assert max(sizes) <= 6
    tabulate(
        out,
        [
            "Flag",
            "Labels",
            "Rows",
            "Positive",
            "Complete",
            "Under",
            "Over",
            "Mixed",
            *[f"Cells n={k}" for k in range(1, 7)],
        ],
        rows,
    )
    design = [x for x in complete if flags[x]]
    assert len(complete) == 55 and len(design) == 15
    data = {x: feasible_sets(cells[x]) for x in complete}
    selection = []
    for flag in (None, True, False):
        for retained in (True, False):
            members = [
                x
                for x in cells
                if (flag is None or flags[x] == flag) and (x in data) == retained
            ]
            total = sum(len(row) for x in members for row in cells[x].values())
            positive = sum(sum(row) for x in members for row in cells[x].values())
            selection.append(
                [
                    "All" if flag is None else flag,
                    retained,
                    len(members),
                    positive,
                    total,
                    f"{100 * positive / total:.4f}",
                ]
            )
    out.append(
        "Descriptive pooled success rates weight individual trials equally. Excluded labels may have unequal trial counts."
    )
    tabulate(
        out,
        ["Flag", "Retained", "Labels", "Positive", "Rows", "Positive (%)"],
        selection,
    )
    out.extend(
        [
            (
                "Extra 0 releases pass@1, pass@5 and the share with five successes. Other rows add pass@k for the indicated extra budget. "
                "Strict means a uniquely determined strict order. Reversible means both strict orders are possible. "
                "Tie feasibility uses the intersection of exact attainable scores. A reversible pair may allow a tie too. "
                "Observed triples count wins/losses/ties of the first label in lexicographic order within the indicated class. "
                "All recorded signs were checked against attainable signs. The classification was verified "
                "by exhausting all score pairs for each pair of labels. Widths use percentage points."
            ),
            "",
            (
                "The largest denominator is 890. One-decimal percentages recover every individual numerator uniquely "
                "because adjacent integers differ by at least 100/890 percentage points. This assumes rounding only after aggregation."
            ),
            "",
        ]
    )
    for den in [N, *DEN.values()]:
        assert len({(2000 * n + den) // (2 * den) for n in range(den + 1)}) == den + 1
    panel(out, complete, data, "Complete")
    panel(out, design, data, "Complete paper design")
    witness(out, data)
    out.extend(
        [
            "## Sharp bounds for every retained label",
            "",
            (
                "The observed histogram lists counts from zero through five successes. Each score cell shows minimum, "
                "recorded and maximum numerators. Divide by 890 for k=2,3 or 445 for k=4. Each bound is attained individually. "
                "This does not imply every interior value is attainable."
            ),
            "",
        ]
    )
    detail = []
    for i, x in enumerate(complete, 1):
        hist, obs, opt, counts = data[x]
        for e in EXTRAS:
            detail.append(
                [
                    i,
                    *x,
                    flags[x],
                    ",".join(map(str, hist)),
                    e,
                    counts[e],
                    *(f"{min(opt[e, k])}/{obs[k]}/{max(opt[e, k])}" for k in TARGETS),
                ]
            )
    tabulate(
        out,
        [
            "ID",
            "Agent",
            "Model",
            "Design",
            "Histogram",
            "Extra",
            "Histograms",
            "k=2",
            "k=3",
            "k=4",
        ],
        detail,
    )
    (HERE / "counts.md").write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    main()
