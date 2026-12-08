# Bake-off score: tuning2 (tuning lists)

17 lists. Scored against data/labels/labels_checked.csv (checked rows only).

| Metric | A | B | C | B-typed |
|---|---|---|---|---|
| Line accuracy (target 85%; extra lines count against it) | 40% | 92% | 54% | 87% |
| Labelled lines right | 98 of 215 | 198 of 215 | 120 of 215 | 189 of 215 |
| Product type right (product lines) | 53% | 95% | 66% | 95% |
| Top-3 hit (target 90%) | 51% | 97% | 65% | 97% |
| "Not available" handled | 7 of 18 | 12 of 18 | 10 of 18 | 12 of 18 |
| Category lines handled | 1 of 2 | 0 of 2 | 0 of 2 | 0 of 2 |
| Extra lines (e.g. cancelled item kept) | 31 | 0 | 7 | 2 |
| Missing lines | 23 | 0 | 43 | 0 |
| Confidently wrong (ready but wrong) | 12 | 3 | 23 | 12 |
| Ask-back rate (Check these; target ≤ 20%) | 23% | 10% | 20% | 11% |
| Cost per list, ₹ (photo / voice) | 0.433 (0.5 / 0.311) | 1.192 (1.159 / 1.252) | 0.717 (0.732 / 0.689) | 1.091 (1.103 / 1.068) |
| Time per list, p50 / p95 (s) | 4.33 / 13.49 | 10.27 / 22.34 | 12.57 / 53.39 | 7.06 / 22.74 |
| Named brand shown (side metric) | 9 of 14 | 10 of 14 | 8 of 14 | 9 of 14 |
| Failed lists | none | none | P10, V11 | none |
| Meets launch threshold | no | yes | no | yes |

## Line accuracy by group

| Group | A | B | C | B-typed |
|---|---|---|---|---|
| photo, edge case | 41% (72 lines) | 93% (72 lines) | 47% (72 lines) | 78% (72 lines) |
| photo, normal | 54% (62 lines) | 89% (62 lines) | 71% (62 lines) | 89% (62 lines) |
| voice, edge case | 12% (35 lines) | 91% (35 lines) | 17% (35 lines) | 91% (35 lines) |
| voice, normal | 43% (46 lines) | 96% (46 lines) | 72% (46 lines) | 96% (46 lines) |

## Error types

| Error | A | B | C | B-typed |
|---|---|---|---|---|
| category_forced | 0 | 1 | 1 | 1 |
| category_said_not_available | 1 | 1 | 1 | 1 |
| extra_line | 31 | 0 | 7 | 2 |
| lookalike_picked | 11 | 6 | 8 | 6 |
| missing_line | 23 | 0 | 43 | 0 |
| said_not_available | 57 | 9 | 13 | 8 |
| wrong_product | 11 | 0 | 10 | 1 |
| wrong_quantity | 30 | 0 | 23 | 10 |

## Where it went wrong (hint)

| Step | A | B | C | B-typed |
|---|---|---|---|---|
| match | 12 | 12 | 20 | 10 |
| read or understand | 54 | 0 | 10 | 0 |
| read or understand (line not found) | 23 | 0 | 43 | 0 |
| read+understand | 0 | 4 | 0 | 0 |
| understand (extra or cancelled item, or a bad split) | 31 | 0 | 7 | 2 |
| understand (quantity) | 27 | 0 | 21 | 10 |
| understand (typed list: no read step) | 0 | 0 | 0 | 5 |

Every line, with the label and each variant's answer: line_results.csv (filter right = no).
