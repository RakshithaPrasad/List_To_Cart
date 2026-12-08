# Bake-off score: tuning1-rerunC-4lists (tuning lists)

4 lists. Scored against data/labels/labels_checked.csv (checked rows only).

| Metric | C |
|---|---|
| Line accuracy (target 85%; extra lines count against it) | 43% |
| Labelled lines right | 25 of 58 |
| Product type right (product lines) | 43% |
| Top-3 hit (target 90%) | 43% |
| "Not available" handled | 0 of 0 |
| Category lines handled | 0 of 0 |
| Extra lines (e.g. cancelled item kept) | 0 |
| Missing lines | 32 |
| Confidently wrong (ready but wrong) | 0 |
| Ask-back rate (Check these; target ≤ 20%) | 19% |
| Cost per list, ₹ (photo / voice) | 0.539 (1.04 / 0.372) |
| Time per list, p50 / p95 (s) | 13.04 / 30.88 |
| Named brand shown (side metric) | 0 of 0 |
| Failed lists | none |
| Meets launch threshold | no |

## Line accuracy by group

| Group | C |
|---|---|
| photo, edge case | 73% (11 lines) |
| voice, edge case | 8% (24 lines) |
| voice, normal | 65% (23 lines) |

## Error types

| Error | C |
|---|---|
| missing_line | 32 |
| wrong_product | 1 |

## Where it went wrong (hint)

| Step | C |
|---|---|
| match | 1 |
| read or understand (line not found) | 32 |

Every line, with the label and each variant's answer: line_results.csv (filter right = no).
