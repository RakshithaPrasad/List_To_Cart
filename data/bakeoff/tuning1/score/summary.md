# Bake-off score: tuning1 (tuning lists)

17 lists. Scored against data/labels/labels_checked.csv (checked rows only).

| Metric | A | B | C |
|---|---|---|---|
| Line accuracy (target 85%; extra lines count against it) | 39% | 91% | 46% |
| Labelled lines right | 97 of 215 | 196 of 215 | 104 of 215 |
| Product type right (product lines) | 53% | 98% | 62% |
| Top-3 hit (target 90%) | 51% | 98% | 58% |
| "Not available" handled | 7 of 18 | 4 of 18 | 3 of 18 |
| Category lines handled | 1 of 2 | 1 of 2 | 1 of 2 |
| Extra lines (e.g. cancelled item kept) | 31 | 0 | 12 |
| Missing lines | 23 | 0 | 56 |
| Confidently wrong (ready but wrong) | 13 | 8 | 26 |
| Ask-back rate (Check these; target ≤ 20%) | 23% | 13% | 26% |
| Cost per list, ₹ (photo / voice) | 0.433 (0.5 / 0.311) | 1.033 (1.013 / 1.069) | 0.571 (0.649 / 0.428) |
| Time per list, p50 / p95 (s) | 3.49 / 195.44 | 10.42 / 21.91 | 9.65 / 211.63 |
| Named brand shown (side metric) | 9 of 14 | 10 of 14 | 9 of 14 |
| Failed lists | none | none | P15 |
| Meets launch threshold | no | yes | no |

## Line accuracy by group

| Group | A | B | C |
|---|---|---|---|
| photo, edge case | 41% (72 lines) | 93% (72 lines) | 51% (72 lines) |
| photo, normal | 52% (62 lines) | 84% (62 lines) | 66% (62 lines) |
| voice, edge case | 12% (35 lines) | 94% (35 lines) | 20% (35 lines) |
| voice, normal | 43% (46 lines) | 96% (46 lines) | 35% (46 lines) |

## Error types

| Error | A | B | C |
|---|---|---|---|
| category_forced | 0 | 1 | 1 |
| category_said_not_available | 1 | 0 | 0 |
| extra_line | 31 | 0 | 12 |
| lookalike_picked | 11 | 14 | 15 |
| missing_line | 23 | 0 | 56 |
| said_not_available | 57 | 2 | 8 |
| wrong_product | 11 | 1 | 11 |
| wrong_quantity | 30 | 1 | 21 |

## Where it went wrong (hint)

| Step | A | B | C |
|---|---|---|---|
| match | 13 | 16 | 21 |
| read or understand | 53 | 0 | 13 |
| read or understand (line not found) | 23 | 0 | 56 |
| read+understand | 0 | 2 | 0 |
| understand (extra or cancelled item, or a bad split) | 31 | 0 | 12 |
| understand (quantity) | 28 | 1 | 21 |

Every line, with the label and each variant's answer: line_results.csv (filter right = no).
