# Bake-off score: tuning3 (tuning lists)

17 lists. Scored against data/labels/labels_checked.csv (checked rows only).

| Metric | A | B | C | A-typed | B-typed | C-typed |
|---|---|---|---|---|---|---|
| Line accuracy (target 85%; extra lines count against it) | 39% | 94% | 58% | 68% | 88% | 79% |
| Labelled lines right | 97 of 215 | 202 of 215 | 133 of 215 | 146 of 215 | 190 of 215 | 170 of 215 |
| Product type right (product lines) | 53% | 97% | 74% | 78% | 96% | 88% |
| Top-3 hit (target 90%) | 51% | 99% | 73% | 78% | 98% | 91% |
| "Not available" handled | 7 of 19 | 12 of 19 | 10 of 19 | 4 of 19 | 12 of 19 | 11 of 19 |
| Category lines handled | 1 of 2 | 1 of 2 | 0 of 2 | 1 of 2 | 1 of 2 | 1 of 2 |
| Extra lines (e.g. cancelled item kept) | 31 | 0 | 13 | 0 | 2 | 1 |
| Missing lines | 23 | 0 | 31 | 0 | 0 | 1 |
| Confidently wrong (ready but wrong) | 13 | 4 | 33 | 17 | 14 | 21 |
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
| photo, normal | 54% (62 lines) | 94% (62 lines) | 43% (62 lines) | 52% (62 lines) | 90% (62 lines) | 73% (62 lines) |
| voice, edge case | 12% (35 lines) | 91% (35 lines) | 64% (35 lines) | 89% (35 lines) | 91% (35 lines) | 91% (35 lines) |
| voice, normal | 40% (46 lines) | 93% (46 lines) | 74% (46 lines) | 65% (46 lines) | 93% (46 lines) | 87% (46 lines) |

## Error types

| Error | A | B | C | A-typed | B-typed | C-typed |
|---|---|---|---|---|---|---|
| category_forced | 0 | 1 | 2 | 0 | 1 | 1 |
| category_said_not_available | 1 | 0 | 0 | 1 | 0 | 0 |
| extra_line | 31 | 0 | 13 | 0 | 2 | 1 |
| lookalike_picked | 12 | 7 | 6 | 15 | 7 | 8 |
| missing_line | 23 | 0 | 31 | 0 | 0 | 1 |
| said_not_available | 57 | 5 | 11 | 32 | 6 | 13 |
| wrong_product | 11 | 0 | 11 | 10 | 1 | 9 |
| wrong_quantity | 30 | 0 | 27 | 13 | 10 | 18 |

## Where it went wrong (hint)

| Step | A | B | C | A-typed | B-typed | C-typed |
|---|---|---|---|---|---|---|
| match | 13 | 10 | 20 | 18 | 10 | 13 |
| read or understand | 54 | 0 | 7 | 0 | 0 | 0 |
| read or understand (line not found) | 23 | 0 | 31 | 0 | 0 | 0 |
| read+understand | 0 | 3 | 0 | 0 | 0 | 0 |
| understand (extra or cancelled item, or a bad split) | 31 | 0 | 13 | 0 | 2 | 1 |
| understand (line not found) | 0 | 0 | 0 | 0 | 0 | 1 |
| understand (quantity) | 27 | 0 | 24 | 12 | 10 | 17 |
| understand (typed list: no read step) | 0 | 0 | 0 | 38 | 5 | 14 |

Every line, with the label and each variant's answer: line_results.csv (filter right = no).
