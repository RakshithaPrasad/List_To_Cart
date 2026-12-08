# Tuning1 error analysis (Day 6)

Working notes while going through `score/line_results.xlsx`. Row numbers are Excel rows.

## Choose the top 2 (wrong lines per variant, tuning1)

| # | Error | A | B | C | Where the fix goes | Notes |
|---|---|---|---|---|---|---|
| 1 | Lookalikes: not in the store, nearest product picked | 12 | 15 | 15 | Match (all variants) | 15 of B's 19 wrong lines; B could go from 91% to about 98%. Bookmarked below |
| 2 | 105B drops lines (empty or short replies) | – | – | 56 missing | C's runner | Makes C's score fair (see the rerun below) |
| 3 | Script and regional words not matched ("Not available") | 57 | 2 | 8 | A's spelling-only Match | A is the no-AI baseline by design |
| 4 | Extra lines: cancellations, fillers, bad splits | 31 | 0 | 12 | A's rules; C's prompt | B already handles these |
| 5 | Wrong quantity | 30 | 1 | 21 | A's rules; C's prompt | Overlaps #2 and #6 |
| 6 | Missing quantity goes straight to Ready | 3 | 0 | 7 | Recommend (product decision) | Small |
| 7 | "jola" catalog decision | 1 | 1 | – | Catalog | One line |

Recommended: #1 and #2. **Decision (user): fix #1 and #2, add whole jowar ("jola") to the catalog under vegetables,
and a prompt fix for C for #6 only.**

### What was built (Day 6, before the tuning rerun)

- **#1 lookalikes:** word rules in Match were tested on the saved replies and rejected (B: 12 of 14 caught but 18
  correct lines flagged; or 7 of 14 and 21 flagged). Instead (user, option 1) the B and C prompt has a new field
  `kind` (the word that makes it a specific variety: "A2", "sourdough", "organic"); if no product of the matched
  type carries it, the line is Not available with the plain product's picks as suggestions, nothing pre-selected.
  The demo shows those suggestions with Skip selected. A has no model, so no fix. Can't be tested without the rerun.
- **#2 105B:** a reply that's empty, has an item with no name, or has fewer than half the items the transcript
  suggests (separators + 1, HTML tags ignored) is asked again, up to 3 times, then the fullest reply is kept;
  raw replies saved in C's output (`understand_raw`); temperature 0; max_tokens 8192. Checked on every saved C
  reply: flags exactly V01, V05, V11 (both runs).
- **#6 for C:** C's prompt says a quantity belongs to the item next to it; never a quantity alone, never dropped.
- **Jowar:** whole jowar (bb Royal organic, 500 g / 1 kg / 2 kg) under vegetables with "jola"; "jola" removed from
  jowar flour. Built after chicken so no existing item ID or stock flag moved. P01 label → jowar.
- **Replay tool** `scripts/bakeoff_replay.py`: runs a finished run's saved lines through the current Match for free.
  tuning1 replayed with the jowar change: B 92% (was 91%).

## Bookmarked fix (come back to this when picking the top 2)

**Lookalikes: say "Not available" but still recommend the nearest product.**
Rule agreed on Day 5; the scorer follows it, but Match was never changed to do it.

- Seen in: row 524 (Surf Top load 2 l → detergent powder), 532 (Sourdough bread → milk bread),
  533 (A2 Milk → regular milk, marked **ready**: confidently wrong).
- Size: lookalike_picked = A 12, B 15, C 15 lines. All three variants fail the same way, so it's Match.
- Wanted behaviour: "Sourdough bread: not available in this store. Closest we have: Milk Bread …", nothing pre-selected.
- Build idea:
  1. If Match flags an unrecognised word that isn't a misspelling of the matched product → status not_available,
     keep the picks as suggestions (today not_available has no picks at all).
  2. Tell misspellings ("brocoli", "Barhavita") from product-changing words ("sourdough") by spelling/meaning
     closeness to the matched product's names. Main risk: lines we do sell turning into "Not available".
  3. "A2" isn't flagged today (too short). Needs a short list of product-changing words, or B/C's model flagging it
     in Understand.
  4. Demo page: show suggestions under a "Not available" line.
- Needs a tuning rerun to test (user's go).

## Findings so far

| Row(s) | What | Cause / stage | Status |
|---|---|---|---|
| 465, 470 | P01 "jola", C: one error counted as missing + extra | Sarvam-105B left `written` blank and said "millet" → ragi flour. 6 of C's 171 lines have a blank `written`. | Noted |
| P01 line 3 | Label was jowar flour; list means whole jowar | Label fix (user). Whole jowar isn't in the catalog, but the catalog lists "jola" as another name for jowar flour, so A and B now pick it confidently | **Decide:** add whole jowar, or remove "jola" from jowar flour's names |
| 275, 492 | Noodles 500 g: right, but no top-3 hit | Store sells only 70/280/560 g | Fixed: top-3 counts product only when the quantity isn't sold; app message now "500 g isn't sold here; recommending the closest pack sizes" |
| V05 "Coconut 2" | Labelled coconut oil, 2 pieces | Coconuts or coconut oil? | **Ask the user** |
| 513 | P07 toor dal in Kannada script, C: "Not available" | Read: Sarvam OCR garbled ತೊಗರಿ ಬೇಳೆ → ತೂಗಲೀ ಬೆಲೆ; Understand returned no product; Match 0.52 | Known Sarvam OCR weakness on Kannada script (test 5) |
| 515 | P07 Bournvita 500 g, C: 0.5 g | Understand: Sarvam-105B turned 500 g into 0.5 g (and no product name) | Sarvam-105B quantity/blank-product pattern |
| 524, 532, 533 | Lookalikes | See bookmark above | Bookmarked |
| 598 | V08 spinach 2 bunches, C: 1 bunch, **ready** (confidently wrong) | Read: Sarvam STT moved "2 kante" from spinach onto coriander and invented "karimere soppu" (seen Day 5, `test08`). Understand/Match fine; no quantity → usual pack, ready. Scorer's stage hint says "understand (quantity)" but it's Read. Same list: coriander 2 instead of 1, extra curry leaves, "ಆಮೇಲೆ ಏನ್ ಬೇಕು?" as a line, "ಸಕ್ಕರೆ ಬೇಡ" (no sugar) kept. B right; A matched "ಸ್ಪಿನಾಚ್" to tomato sauce | Sarvam STT mishearing (A and C); cancellation + filler handling in C's Understand |

## Possible fixes (not yet chosen)

**Missing quantity marked "ready" (from row 598).** Confidence only measures the product match, not the quantity.
A line with no quantity defaults to the usual pack and goes to Ready (FR11, on purpose: asking would push the
ask-back rate up; 57% of test 1's lines had no quantity). It goes wrong when the quantity was lost in Read, as in V08.
The only clue today is the pick's small reason text "no quantity on the list". Options (product decision):
1. Show "no quantity on the list" more visibly on Ready lines.
2. Send a line to Check these when the transcript has a quantity word nearby ("kante", "kg") that didn't attach to any line.

## C rerun on V01, V05, V11, P15 (user's go; run `tuning1-rerunC-4lists`, ₹2.16)

Sarvam's Read gave the same transcript both times, and it was good (V05 is clean English). The lines are lost in
**Sarvam-105B's Understand step**, and how many it loses changes from run to run:

| List | Labelled lines | Run 1: app lines / right | Rerun: app lines / right | 105B output tokens (run 1 → rerun) |
|---|---|---|---|---|
| V01 | 8 | 2 / 0 | **0 / 0** | 87 → 6 (empty reply) |
| V05 | 15 | 2 / 1 | **15 / 15** | 804 → 792 |
| V11 | 24 | 5 / 2 | 2 / 2 | 4,258 (1 retry) → 122 |
| P15 | 11 | failed | 9 / 8 | failed → 8,718 (2 retries) |

- The runner accepts any reply that parses as JSON with an `items` key, even an empty or cut-short one, so a broken
  reply silently becomes missing lines instead of a retry.
- Raw 105B replies aren't saved, so we can't see whether it returned different keys, stopped early or thought too long.
- So C's tuning1 score is partly noise from 105B's reliability, not only its reading quality.
- Possible fix for C (not chosen): save the raw reply; retry when the item count is far below the transcript's
  separators (commas, line breaks, "aur", "mattu"); temperature 0.

## Results after the fixes (tuning2, tuning3)

- tuning2 (user's go): all variants rerun with the fixes. Kind false alarms (brands, basmati, uppittu…) fixed with a
  brand list and a kind + product re-match; checked by replay (B 92% → 94%, no regressions).
- Temperature 0 was a mistake (retries came back identical; P10, V11 failed): back to 0.2.
- tuning3-C (user's go): C on all 17 with the final code. 3 lists still broke on all 3 tries (reply stuck repeating
  blank space to the length limit), P02 kept a reply full of nameless items, P08 crashed on a quantity sent as text.
  Fixes: salvage complete items from a cut-off reply, drop nameless items, quantities as text → numbers. Rerun of
  P02, P07, P14, V11 (₹2.2): all recovered by retries (3, 3, 2, 2 tries).
- **Frozen reference `tuning3`:** line accuracy A 40%, B 94%, C 59%, B-typed 88%; top-3 A 51%, B 99%, C 73%;
  confidently wrong A 12, B 3, C 32 (mostly 105B dropping a unit or quantity: "paneer 200", "milk l"); C p95 50 s.
- Same list, different C runs: P07 21 → 0 → 30 lines; P02 7 → 0 → 8. Sarvam-105B's reliability, not reading, drives
  C's score.

## Test run (test1, Day 7): 17 unseen lists, all 6 variants

| | A | B | C | A-typed | B-typed | C-typed |
|---|---|---|---|---|---|---|
| Line accuracy | 35% | 88% | 58% | 49% | 88% | 73% |
| Top-3 hit | 41% | 95% | 70% | 47% | 95% | 83% |
| Confidently wrong | 8 | 6 | 14 | 6 | 6 | 16 |
| Cost per list | ₹0.46 | ₹1.21 | ₹0.86 | ₹0 | ₹1.05 | ₹0.19 |
| p95 time | 10 s | 22 s | 78 s | 3 s | 22 s | 34 s |
| Meets launch threshold | no | yes | no | no | yes | no |

(After the coconut and cooking-oil label fixes: cooking oil is a category line, groundnut, sunflower or coconut oil all count for top-3; tuning3 top-3 now A 51%, B 98%, C 72%, A-typed 77%, B-typed 97%, C-typed 90%.) Test-half mistakes are for the write-up only, never for fixes.

## Still to check

- P18: ~200 s for A and C (Sarvam OCR).
