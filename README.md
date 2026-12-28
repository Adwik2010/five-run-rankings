# Which agent wins at three attempts?

A benchmark runs each agent five times per task. You know the mean success rate, the share of tasks solved at least once, and the share solved all five times. Can you tell which agent would win if you drew **three of those five attempts** at random?

In the 55-label panel studied here, those summaries left **228 of 1,485 pairs** open to either winner. For 128 pairs, each side could lead by at least two percentage points. This is uncertainty about the recorded attempts. It does not predict performance on future runs.

[Read the paper](paper/Which-Agent-Wins-at-Three-Attempts.pdf) · [Explore the data](demo/index.html) · [Reproduce the study](docs/replication.md)

## Try a comparison

Open [`demo/index.html`](demo/index.html) locally in a browser. The explorer works offline. Start with labels 44 and 3, keep the budget at three attempts, and switch from the baseline to **All six counts**. The original summaries leave both winners possible. The recorded counts reveal a one-subset difference, 646 versus 647 out of 890.

For a printed benchmark row, run the calculator with the task count and the three percentages in the order **mean, ever, all five**.

```sh
python -I -B src/conditional.py 65 17.8 40.0 4.6
```

This [DeltaScience example](https://arxiv.org/pdf/2611.35868v3#page=10) has 44 compatible histograms. The three-attempt success rate can range from 196/650 to 228/650. The calculator prints counts that attain both extremes.

## What one extra column reveals

The panel contains 24,475 binary trial records across 55 archived agent–model labels and 89 tasks. Each row below counts pairs for which either side can still strictly win, given just the displayed information.

| Published information | 2 attempts | 3 attempts | 4 attempts | Total |
|---|---:|---:|---:|---:|
| Mean, ever and all five | 145 | 228 | 135 | 508 |
| Baseline plus pass@3 | 11 | 0 | 23 | 34 |
| Baseline plus Q11 | 0 | 0 | 0 | 0 |
| Baseline plus rounded Q50 | 12 | 7 | 0 | 19 |

Q11 and Q50 give partial credit for exactly two successes and full credit for three or more. The partial credits are 9/11 and 49/50 respectively. Both columns are interpreted together with the baseline, using percentages rounded once to one decimal place. Q11 still permits five win-or-tie comparisons. The paper explains why the rule with the smallest worst-case score range can leave more pairwise orders open.

Source tables are [comparisons.csv](results/comparisons.csv) and [rounded.csv](results/rounded.csv). For a lossless archive, publish the six counts of tasks with zero through five successes.

## Reproduce the results

Run from the repository root with Python 3.12. The analysis uses only the standard library.

```sh
python -I -B src/check.py
python -I -B src/vertices.py
```

The first command regenerates all 21 CSV files in a temporary directory and checks their bytes. The second independently verifies the geometric proof in Section 6. The [replication guide](docs/replication.md) covers the pinned public trial file, the independent recount, and how each result maps to the paper.

## Build the paper

The [LaTeX source](paper/main.tex) and ICLR style files are in `paper/`. With TeX Live installed, run the following command three times from that directory to resolve all cross-references.

```sh
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error main.tex
```

The build produces `paper/main.pdf`. The checked manuscript is stored separately as [Which-Agent-Wins-at-Three-Attempts.pdf](paper/Which-Agent-Wins-at-Three-Attempts.pdf).

## Data and research status

The analysis uses the [pinned Terminal-Bench 2.0 trial archive](https://github.com/SolomonMg/totalevalerror-replication/tree/4513d575eb339b858e361afa169167c0099755aa) and published binary summaries from [DeltaScience](https://arxiv.org/abs/2611.35868v3). Only derived counts and the numerical transcription are bundled. See the [data terms](input/terms.md) and [attribution](docs/replication.md#attribution).

This is a research draft. The manuscript discloses extensive AI assistance. Human author verification and approval remain pending.
