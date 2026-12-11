# Bake-off score: tuning3 (tuning lists)

17 lists. Scored against data/labels/labels_checked.csv (checked rows only).

| Metric | A | B | C | A-typed | B-typed | C-typed |
|---|---|---|---|---|---|---|
| Line accuracy (target 85%; extra lines count against it) | 40% | 93% | 58% | 68% | 87% | 79% |
| Labelled lines right | 98 of 215 | 201 of 215 | 133 of 215 | 147 of 215 | 189 of 215 | 171 of 215 |
| Product type right (product lines) | 53% | 97% | 74% | 79% | 96% | 89% |
| Top-3 hit (target 90%) | 51% | 98% | 73% | 77% | 97% | 91% |
| "Not available" handled | 8 of 20 | 12 of 20 | 10 of 20 | 5 of 20 | 12 of 20 | 12 of 20 |
| Category lines handled | 2 of 3 | 2 of 3 | 1 of 3 | 2 of 3 | 2 of 3 | 2 of 3 |
| Extra lines (e.g. cancelled item kept) | 31 | 0 | 13 | 0 | 2 | 1 |
| Missing lines | 23 | 0 | 31 | 0 | 0 | 1 |
| Confidently wrong (ready but wrong) | 13 | 5 | 33 | 17 | 15 | 21 |
| Ask-back rate (Check these; target ≤ 20%) | 23% | 11% | 16% | 25% | 12% | 13% |
| Cost per list, ₹ (photo / voice) | 0.433 (0.5 / 0.311) | 1.192 (1.159 / 1.252) | 0.744 (0.85 / 0.548) | 0.0 (0.0 / 0.0) | 1.091 (1.103 / 1.068) | 0.135 (0.092 / 0.212) |
| Time per list, p50 / p95 (s) | 4.33 / 13.49 | 10.27 / 22.34 | 19.72 / 50.22 | 0.83 / 1.97 | 7.06 / 22.74 | 4.01 / 28.04 |
| Named brand shown (side metric) | 9 of 14 | 10 of 14 | 4 of 14 | 9 of 14 | 9 of 14 | 8 of 14 |
| Failed lists | none | none | none | none | none | none |
| Meets launch threshold | no | yes | no | no | yes | no |

## Line accuracy by group

| Group | A | B | C | A-typed | B-typed | C-typed |
|---|---|---|---|---|---|---|
| photo, edge case | 41% (72 lines) | 96% (72 lines) | 60% (72 lines) | 74% (72 lines) | 80% (72 lines) | 73% (72 lines) |
| photo, normal | 56% (62 lines) | 92% (62 lines) | 43% (62 lines) | 53% (62 lines) | 89% (62 lines) | 74% (62 lines) |
| voice, edge case | 12% (35 lines) | 91% (35 lines) | 64% (35 lines) | 89% (35 lines) | 91% (35 lines) | 91% (35 lines) |
| voice, normal | 40% (46 lines) | 93% (46 lines) | 74% (46 lines) | 65% (46 lines) | 93% (46 lines) | 87% (46 lines) |

## Error types

| Error | A | B | C | A-typed | B-typed | C-typed |
|---|---|---|---|---|---|---|
| category_forced | 0 | 1 | 2 | 0 | 1 | 1 |
| category_said_not_available | 1 | 0 | 0 | 1 | 0 | 0 |
| extra_line | 31 | 0 | 13 | 0 | 2 | 1 |
| lookalike_picked | 12 | 8 | 6 | 15 | 8 | 8 |
| missing_line | 23 | 0 | 31 | 0 | 0 | 1 |
| said_not_available | 56 | 5 | 11 | 31 | 6 | 12 |
| wrong_product | 11 | 0 | 11 | 10 | 1 | 9 |
| wrong_quantity | 29 | 0 | 27 | 13 | 10 | 18 |

## Where it went wrong (hint)

| Step | A | B | C | A-typed | B-typed | C-typed |
|---|---|---|---|---|---|---|
| match | 13 | 11 | 20 | 18 | 11 | 13 |
| read or understand | 54 | 0 | 7 | 0 | 0 | 0 |
| read or understand (line not found) | 23 | 0 | 31 | 0 | 0 | 0 |
| read+understand | 0 | 3 | 0 | 0 | 0 | 0 |
| understand (extra or cancelled item, or a bad split) | 31 | 0 | 13 | 0 | 2 | 1 |
| understand (line not found) | 0 | 0 | 0 | 0 | 0 | 1 |
| understand (quantity) | 26 | 0 | 24 | 12 | 10 | 17 |
| understand (typed list: no read step) | 0 | 0 | 0 | 37 | 5 | 13 |

Every line, with the label and each variant's answer: line_results.csv (filter right = no).
