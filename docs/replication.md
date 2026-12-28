# Replication guide

Run commands from the repository root in Python 3.12 with assertions enabled. All analysis code uses the standard library.

## Offline replay

    python -I -B src/check.py

This reads results/histograms.csv and src/published.csv, regenerates all 21 CSV files in a temporary directory and compares their bytes. It checks all small panels through ten tasks and the published claims about the design optimum. On success the last line starts with Verified 21 CSV files. Use a clean checkout. The repository pins the CSV line endings to LF. The offline replay treats the derived histograms as inputs.

## From the public trial file

Download the following CSV as input/trials.csv. It is intentionally omitted from the package.

[Download the pinned CSV](https://raw.githubusercontent.com/solomonmg/totalevalerror-replication/4513d575eb339b858e361afa169167c0099755aa/data/processed/tbench2_trials.csv)

Expected SHA-256 is 06964e34c269c92bae8c95106761a9f7b669fb0444b216f5350dd6a5b2e07749. The digest, binary values, task coverage and unique trial identifiers are checked before aggregation.

    python -I -B src/check.py input/trials.csv
    python -I -B src/recount.py

The second command runs an independently implemented tally of inclusion, success counts, the original pass columns and strict signs in the primary and design subsets. It writes src/counts.md. That report uses denominator 445 for pass@4. The shared CSV files use 890 for all three budgets at 89 tasks. Scripts ignore all task contents. No ordering of attempts is required.

## Evidence map

* Tables 1 and 3 and Figure 1 use full in histograms.csv, intervals.csv, dominance.csv, decisions.csv and comparisons.csv. System IDs restart within each sample in lexicographic order of the label. Table 1 uses 44 and 3. Figure 1 uses the five IDs with upper bound at least 744. The second reversal is 42 against 20.
* Table 2 uses 11 triples transcribed in src/published.csv as tenths of a percentage point from Mingjun Xu et al., DeltaScience, arXiv:2611.35868v3, Table 5, page 10, [source PDF](https://arxiv.org/pdf/2611.35868v3#page=10). Check these input triples against that page. Results in published.csv and published_pairs.csv isolate the binary columns. They make no claims about hidden runs.
* Table 4 uses rules.csv and the analytic bounds. The CSV lists each informative increment triple by denominator D for T=89. Redundant directions are omitted. Values use units of 1/890.
* Table 5 and the alternate panels use precision.csv and summary.csv. The samples full, design, outside and common correspond to 55, 15, 40 and 74 labels. Report names base, p2, p3, p4, two and eleven mean the three-column baseline alone or with the single indicated addition. The last two denote Q5 and Q11. In precision.csv ticks=1000 gives tenth-point displays and ticks=100 rounds only the extra column to whole percentages, with nearest rounding and upward ties. Exact baseline totals stay fixed.
* Score, width, margin and regret numerators use units of 1/(10T). A witness histogram lists h0 to h5. In pair tables reverse means either side can strictly win. Weak means one side can win or tie. Tie means forced equality. Observed ties can occur within reverse. Strict counts exclude ties. Sum widths are across system-budget cells. The decisions table chooses the lowest system ID to break minimax ties. Blank recorded outcomes for the published table are unknown.
* src/audit.py implements enumeration and reporting design. src/applications.py decodes the external table, audits strict dominance and aggregates comparisons. src/decision.py computes possible leaders and robust losses. src/check.py also includes the 91-task rounding counterexample. The tests use deterministic enumeration without random seeds.

## Calculator for another five-run row

    python -I -B src/conditional.py 65 17.8 40.0 4.6

Give the number of tasks (1 to 200), mean success, ever successful and all-five success as percentages with at most one decimal. Optionally append the displayed Q11 percentage. For a rounded Q50 display instead, append --q50 and the printed percentage. For example, the following commands compare two fourth-column choices for system 4.

    python -I -B src/conditional.py 89 77.3 87.6 66.3 82.6
    python -I -B src/conditional.py 89 77.3 87.6 66.3 --q50 84.1

The first uniquely reconstructs the histogram. The second allows a shared first place at three attempts.

The output gives attainable score limits and witnesses. It assumes nearest rounding with upward ties and uniform subsets of the same five records. Inputs that cannot jointly be decoded give an error.

## Additional analyses

* conditional.csv gives the fixed-baseline limits and counts of distinct releases, including an adaptive column using weights (0,0,10,11,11,11)/11. by_table.csv searches over feasible denominators for one shared rule per table. The published sample reports possibilities only. The actual fourth column is unknown.
* alphabet.csv uses every histogram of 89 interior tasks grouped by excess. Conditional on the baseline, if there are at most 1,001 possibilities, send the zero-based lexicographic index. Otherwise group by h1, sort by h4 and pair consecutive entries, leaving a last singleton in an odd block. Send the index of this group in ascending h1 then h4 order. An index is a code, without percentage semantics.
* choice.csv compares the highest mean score to minimax choice for a known budget. label_check.csv drops one of the two capitalization variants. task_count.csv gives the full-grid optimal worst width from 65 to 100 tasks, plus the Q5 and Q11 values before rounding. Q11 can require more digits above 90 tasks.
* src/alternatives.py and src/conditional.py implement these extensions. The independent src/recount.py intentionally covers only the two original panels and conventional pass scores.

## Rounding and external consistency

* src/display.py produces the exact rational covering certificate in strips.csv. Each row gives the task cost, difference coordinates, largest score change, largest circular gap, open-strip threshold, and the count of convex pieces left after clipping. It keeps boundary segments and points. Noncutting strips are skipped. The last row leaves zero pieces. This proves the lower bound for a single fixed additive column with real monotone weights from 0 to 1, a final nearest-tenth percentage display, and 89 tasks.
* rounded.csv groups histograms by the printed Q50 value, even when exact numerators differ. It reports residual widths and order counts including the three sensitivity samples. selection.csv compares direct sorting of extra scores to the recorded order and to sorting by coverage with mean as a tiebreaker. Its worst loss is evaluated on the baseline information alone for the selected system, whereas rounded.csv uses the additional printed value.
* pooled.csv checks the external table against DeltaScience Figure 7 on page 10. Its six displayed percentages (61.1, 9.8, 6.7, 5.2, 3.4, 13.8) uniquely identify pooled bin totals on 715 cells. For each pair of rows, the program builds the attainable sums for h2 and h3 over the remaining nine rows. It checks all proposed complements, including every endpoint witness.

* src/sequence.py tests the effect of prematurely rounding the two component percentages in rounding_order.csv. Direct uses the counts and one final nearest rounding. Early rounds both tail frequencies first, combines them and rounds again. The task is unchanged.
* Run python -I -B src/vertices.py from this directory for a short independent verification of strips.csv. This verifies the widths, shifts and gaps with integer arithmetic. If the bounded closed residual set were nonempty, selecting an exterior half-plane for each strip at any residual point would leave a nonempty compact polygon, segment or point. A vertex is an intersection of two nonparallel boundaries. Every such intersection in the triangle is strictly inside some open strip.

## Attribution

The derived counts transform the Terminal-Bench 2.0 records in Solomon Messing's replication archive, revision 4513d575eb339b858e361afa169167c0099755aa. Original upstream sources yoonholee/terminalbench-trajectories and laude-institute/terminal-bench-experiments. See the [source terms](../input/terms.md) and [Apache 2.0 license](../input/Apache-2.0.txt). Changes include filtering task counts, grouping results and replacing trial-level records with aggregate histograms. The DeltaScience values are attributed above. See the paper for citations and disclosure of AI assistance.
