"""Independent cross-check. Every nonempty closed residual polytope has an extreme point."""

import csv
import itertools as it

strips = []
with open("results/strips.csv") as f:
    for line in list(csv.reader(f))[1:]:
        c, a, b, m, g, t, n = map(int, line)
        assert sum(map(abs, (a, b - 2 * a, a - 2 * b, b))) == 2 * c
        assert max(abs(a + b), abs(2 * a + b), 2 * abs(a)) == m >= 4
        vals = {(j * 1000) % 89 for j in range(90 - c)}

        assert g == max(min((y - x) % 89 for y in vals if y != x) for x in vals)
        assert t + g == 89
        strips.append((a, b, t))

outer = [(1, 2, 1000), (-2, -1, 1000), (1, -1, 1000)]
lines = outer + [(a, b, sign * t) for a, b, t in strips for sign in (-1, 1)]
total = inside = 0
for (a, b, c), (d, e, f) in it.combinations(lines, 2):
    det = a * e - b * d
    if det == 0:
        continue
    px, py = c * e - b * f, a * f - c * d
    if det < 0:
        det = -det
        px = -px
        py = -py
    total += 1
    if any(x * px + y * py > det * z for x, y, z in outer):
        continue
    inside += 1
    assert any(abs(x * px + y * py) < det * z for x, y, z in strips), (px, py, det)
print(
    len(strips),
    "open strips,",
    total,
    "nonparallel boundary pairs,",
    inside,
    "intersections in triangle incl. multiplicity, no uncovered vertices.",
)
