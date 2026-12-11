# Bake-off score: test1 (test lists)

17 lists. Scored against data/labels/labels_checked.csv (checked rows only).

| Metric | A | B | C | A-typed | B-typed | C-typed |
|---|---|---|---|---|---|---|
| Line accuracy (target 85%; extra lines count against it) | 35% | 88% | 58% | 49% | 88% | 72% |
| Labelled lines right | 83 of 207 | 182 of 207 | 124 of 207 | 102 of 207 | 182 of 207 | 151 of 207 |
| Product type right (product lines) | 45% | 94% | 70% | 50% | 94% | 82% |
| Top-3 hit (target 90%) | 41% | 95% | 69% | 47% | 95% | 83% |
| "Not available" handled | 16 of 30 | 15 of 30 | 10 of 30 | 18 of 30 | 15 of 30 | 11 of 30 |
| Category lines handled | 1 of 4 | 4 of 4 | 3 of 4 | 1 of 4 | 4 of 4 | 4 of 4 |
| Extra lines (e.g. cancelled item kept) | 33 | 0 | 7 | 0 | 0 | 2 |
| Missing lines | 21 | 0 | 43 | 0 | 0 | 12 |
| Confidently wrong (ready but wrong) | 8 | 7 | 15 | 6 | 7 | 17 |
| Ask-back rate (Check these; target ≤ 20%) | 24% | 18% | 26% | 17% | 19% | 24% |
| Cost per list, ₹ (photo / voice) | 0.463 (0.5 / 0.394) | 1.213 (1.015 / 1.577) | 0.863 (0.905 / 0.785) | 0.0 (0.0 / 0.0) | 1.046 (0.884 / 1.343) | 0.194 (0.226 / 0.135) |
| Time per list, p50 / p95 (s) | 5.58 / 10.27 | 12.61 / 22.11 | 21.12 / 78.39 | 0.98 / 2.78 | 8.65 / 22.1 | 8.71 / 34.02 |
| Named brand shown (side metric) | 0 of 0 | 0 of 0 | 0 of 0 | 0 of 0 | 0 of 0 | 0 of 0 |
| Failed lists | none | none | P03 | none | none | none |
| Meets launch threshold | no | yes | no | no | yes | no |

## Line accuracy by group

| Group | A | B | C | A-typed | B-typed | C-typed |
|---|---|---|---|---|---|---|
| photo, edge case | 48% (65 lines) | 92% (65 lines) | 76% (65 lines) | 88% (65 lines) | 92% (65 lines) | 64% (65 lines) |
| photo, normal | 63% (48 lines) | 81% (48 lines) | 39% (48 lines) | 69% (48 lines) | 81% (48 lines) | 75% (48 lines) |
| voice, edge case | 10% (42 lines) | 88% (42 lines) | 28% (42 lines) | 17% (42 lines) | 90% (42 lines) | 74% (42 lines) |
| voice, normal | 10% (52 lines) | 88% (52 lines) | 81% (52 lines) | 10% (52 lines) | 87% (52 lines) | 79% (52 lines) |

## Error types

| Error | A | B | C | A-typed | B-typed | C-typed |
|---|---|---|---|---|---|---|
| category_forced | 1 | 0 | 1 | 1 | 0 | 0 |
| category_said_not_available | 2 | 0 | 0 | 2 | 0 | 0 |
| extra_line | 33 | 0 | 7 | 0 | 0 | 2 |
| lookalike_picked | 12 | 15 | 12 | 12 | 15 | 19 |
| missing_line | 21 | 0 | 43 | 0 | 0 | 12 |
| said_not_available | 72 | 5 | 8 | 83 | 4 | 11 |
| wrong_product | 5 | 5 | 9 | 4 | 6 | 8 |
| wrong_quantity | 27 | 0 | 12 | 16 | 0 | 6 |

## Where it went wrong (hint)

| Step | A | B | C | A-typed | B-typed | C-typed |
|---|---|---|---|---|---|---|
| match | 14 | 21 | 20 | 15 | 21 | 30 |
| read or understand | 61 | 0 | 8 | 0 | 0 | 0 |
| read or understand (line not found) | 21 | 0 | 43 | 0 | 0 | 0 |
| read+understand | 0 | 4 | 0 | 0 | 0 | 0 |
| understand (extra or cancelled item, or a bad split) | 33 | 0 | 7 | 0 | 0 | 2 |
| understand (line not found) | 0 | 0 | 0 | 0 | 0 | 12 |
| understand (quantity) | 26 | 0 | 12 | 15 | 0 | 6 |
| understand (typed list: no read step) | 0 | 0 | 0 | 73 | 4 | 8 |

Every line, with the label and each variant's answer: line_results.csv (filter right = no).
