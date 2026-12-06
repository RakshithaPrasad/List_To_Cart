# Bake-off score: trial1-P07-V08 (tuning lists)

2 lists. Scored against data/labels/labels_checked.csv (checked rows only).

| Metric | A | B | C |
|---|---|---|---|
| Line accuracy (target 85%; extra lines count against it) | 35% | 89% | 63% |
| Labelled lines right | 18 of 46 | 41 of 46 | 31 of 46 |
| Product type right (product lines) | 45% | 98% | 85% |
| Top-3 hit (target 90%) | 28% | 82% | 60% |
| "Not available" handled | 1 of 5 | 1 of 5 | 0 of 5 |
| Category lines handled | 0 of 1 | 1 of 1 | 1 of 1 |
| Extra lines (e.g. cancelled item kept) | 6 | 0 | 3 |
| Missing lines | 0 | 0 | 1 |
| Confidently wrong (ready but wrong) | 0 | 1 | 6 |
| Ask-back rate (Check these; target ≤ 20%) | 27% | 20% | 29% |
| Cost per list, ₹ (photo / voice) | 0.495 (0.5 / 0.49) | 1.837 (2.56 / 1.113) | 0.569 (0.603 / 0.534) |
| Time per list, p50 / p95 (s) | 4.46 / 13.65 | 14.13 / 23.32 | 14.65 / 18.29 |
| Named brand shown (side metric) | 6 of 10 | 7 of 10 | 6 of 10 |
| Failed lists | none | none | none |
| Meets launch threshold | no | no | no |

## Line accuracy by group

| Group | A | B | C |
|---|---|---|---|
| photo, normal | 36% (35 lines) | 91% (35 lines) | 67% (35 lines) |
| voice, edge case | 31% (11 lines) | 82% (11 lines) | 54% (11 lines) |

## Error types

| Error | A | B | C |
|---|---|---|---|
| category_said_not_available | 1 | 0 | 0 |
| extra_line | 6 | 0 | 3 |
| lookalike_picked | 4 | 4 | 4 |
| missing_line | 0 | 0 | 1 |
| said_not_available | 21 | 1 | 3 |
| wrong_product | 1 | 0 | 3 |
| wrong_quantity | 6 | 0 | 4 |

## Where it went wrong (hint)

| Step | A | B | C |
|---|---|---|---|
| match | 4 | 4 | 4 |
| read or understand | 17 | 0 | 6 |
| read or understand (line not found) | 0 | 0 | 1 |
| read+understand | 0 | 1 | 0 |
| understand (extra or cancelled item, or a bad split) | 6 | 0 | 3 |
| understand (quantity) | 6 | 0 | 4 |

Every line, with the label and each variant's answer: line_results.csv (filter right = no).
