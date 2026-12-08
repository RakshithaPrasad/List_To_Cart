# Bake-off score: selftest-day6 (tuning lists)

17 lists. Scored against data/labels/labels_checked.csv (checked rows only).

| Metric | SELFTEST |
|---|---|
| Line accuracy (target 85%; extra lines count against it) | 93% |
| Labelled lines right | 201 of 215 |
| Product type right (product lines) | 100% |
| Top-3 hit (target 90%) | 100% |
| "Not available" handled | 5 of 18 |
| Category lines handled | 1 of 2 |
| Extra lines (e.g. cancelled item kept) | 0 |
| Missing lines | 0 |
| Confidently wrong (ready but wrong) | 4 |
| Ask-back rate (Check these; target ≤ 20%) | 24% |
| Cost per list, ₹ (photo / voice) | 0.0 (0.0 / 0.0) |
| Time per list, p50 / p95 (s) | 0.76 / 1.98 |
| Named brand shown (side metric) | 10 of 14 |
| Failed lists | none |
| Meets launch threshold | yes |

## Line accuracy by group

| Group | SELFTEST |
|---|---|
| photo, edge case | 97% (72 lines) |
| photo, normal | 84% (62 lines) |
| voice, edge case | 94% (35 lines) |
| voice, normal | 100% (46 lines) |

## Error types

| Error | SELFTEST |
|---|---|
| category_said_not_available | 1 |
| lookalike_picked | 13 |

## Where it went wrong (hint)

| Step | SELFTEST |
|---|---|
| match | 13 |

Every line, with the label and each variant's answer: line_results.csv (filter right = no).
