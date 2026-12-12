# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# Capstone 2026: Handwritten & Voice List to Cart

Context for any Claude session working in this folder. It records what has been decided so far, so work picks up from here instead of starting over.

## Code: how to run it and how it fits together

- **Plain Python 3, standard library only.** There is no requirements file, virtualenv, linter or test suite, and this folder is not a git repo. API calls use `urllib`; keys are read by hand from `.env` (`GEMINI_API_KEY`, `SARVAM_API_KEY`). Scripts are run as `/usr/bin/python3 -I scripts/<name>.py` from the project root (paths are resolved from the script's own location).
- **Commands:**
  - `python3 scripts/build_catalog.py`: rebuilds `data/catalog.csv` and `data/past_orders.csv` from `data/raw/BigBasket Products.csv`. All catalog content lives in the table `T` (one tuple per product type: BigBasket types, include/exclude regex, pack sizes, price per unit, preferred brands, also-called names) plus `SIZES`, `BUNCH_G`, `BRAND_PRICE`, `BY_NAME` and `MANUAL` (hand-added rows). Edit those, never the CSV.
  - `/usr/bin/python3 -I scripts/make_labelling_sheet.py [--include-tests] [--cached-only]`: indexes lists, renames files, sets the split, pre-fills new lists with Gemini and appends them to `data/labels/labelling_sheet.csv`.
  - `/usr/bin/python3 -I scripts/match_recommend.py`: runs Match + Recommend on the test 6 parses and writes `match-recommend-output.json` there.
  - `/usr/bin/python3 -I scripts/test07_meaning_search.py`: prints spelling-only vs spelling+meaning matches for 31 tricky words (the closest thing to a regression check for Match).
  - `scripts/test06_sarvam_parse.py`: one-off Variant C parse experiment (calls Sarvam).
  - `/usr/bin/python3 -I scripts/bakeoff_run.py --split tuning|test [--variants A,B,C] [--lists P07,V08] [--frozen-from <run>] [--go]`: the bake-off runner. **Without `--go` it only prints the plan and an estimated cost (no API calls); never add `--go` without the user's OK.** A and C share one Sarvam read per list; B is one fresh Gemini call (not the labelling cache); C's Understand uses the labelling prompt (`C_PROMPT`) on Sarvam-105B; A's Understand is rules (`rules_understand`). Voice notes over 29 s go to Sarvam's batch speech-to-text API (8 of 12 voice notes are that long; tried Day 5 on V08, 60 s: worked first time, 8 s end to end, ₹0.49; output in `data/experiments/test08-sarvam-batch-stt/`). A test run must name its tuning run (`--frozen-from`) and refuses if code, catalog, past orders, prompts or thresholds changed. `--self-test --go` feeds the labels into Match with no API calls (checks the scripts). Typed list = input kind 3 (user, Day 7: typing a list in the app's search bar is a real input, as is in-app live voice): `A-typed` (rules split on line breaks, commas, semicolons), `B-typed` (Gemini), `C-typed` (Sarvam-105B, same words as B-typed: `TEXT_NOTE` + the list + `PROMPT`) get each list as typed text built from its labelled lines (`typed_text()`); no Read step, never in the default A,B,C. B minus B-typed = what Read costs. Typed text from labels is cleaner than real typing, and a quantity written once for a group (P18) is missing from each line. In-app voice (input kind 4) has no separate run: after recording it is the voice-note pipeline; its own test is continuous speech vs Instamart (Day 9). Output: `data/bakeoff/<run_id>/` (meta.json, run_log.csv, outputs/<variant>/<list>.json, reads/).
  - `/usr/bin/python3 -I scripts/bakeoff_replay.py <run_id> [--out <name>]`: no Read/Understand calls; puts a finished run's saved parsed lines through the CURRENT Match + Recommend (cached embeddings) into a new run folder to score. For testing Match, catalog or threshold changes for free (not a substitute for a rerun).
  - Day 6 fixes (user's picks from the tuning1 error analysis): (1) lookalikes: the shared `PROMPT` has a `kind` field (the word that makes an item a specific variety: "A2", "sourdough", "organic"); `match_recommend.kind_missing()` makes a line `not_available` with the plain type's picks kept as suggestions (demo shows them, Skip selected); (2) `sarvam_understand` retries an empty, nameless or cut-short reply (`usable()`, `expected_items()`), saves raw replies as `understand_raw`, temperature 0.2 (0 made retries identical, so they couldn't help); keeps the complete items of a cut-off reply (`salvage()`) and drops items with no name (`named()`); brand words in `kind` are ignored (`data/brands.txt`, written by `build_catalog.py`); quantities sent as text ("1", "1/2") become numbers in `process()` (`as_number`); (#6) `C_PROMPT` says a quantity belongs to the item next to it. Whole jowar added (`LATE` in `build_catalog.py`, built after chicken so existing item IDs and stock don't move; add later types there).
  - `/usr/bin/python3 -I scripts/transcription_score.py <run_id>`: transcription accuracy (Read) for A, B, C from `score/line_results.csv`, no API calls; writes `score/transcription.md`. Ignores case, punctuation and number words; lines where label and transcript use different scripts are counted, not compared. Labels were pre-filled by Gemini, so it favours B.
  - `/usr/bin/python3 -I scripts/bakeoff_score.py <run_id>`: scores a run against `labels_checked.csv` (rules below) and writes `score/summary.md`, `summary.json`, `line_results.csv` (one row per labelled or extra line per variant, with error tags and a stage hint).
  - `/usr/bin/python3 -I scripts/demo_server.py` then open http://127.0.0.1:8765 (`PORT=…` to change): the demo store. `demo/index.html` is the whole front end (vanilla JS, no build): mobile-first: catalog by category, search, cart, household switch (the delivery-address picker), and one "+" button next to search whose menu opens the list input (paste, photo, voice-note upload, in-browser mic). The search bar also takes a whole typed list (FR15, `listItems()`: 2+ items split by commas/semicolons, or 2+ quantities in 4+ words): it offers "Build my cart from this list" (or Enter) and sends it down the paste flow with `source: "search"`; a pasted multi-line list keeps its line breaks as commas. `POST /api/list` takes `{kind: text|image|audio, text | data (base64) + mime, household}`, makes one Gemini call (the labelling tool's `PROMPT`) for Read + Understand, then runs `process()`, and returns the lines, the transcript and stats (seconds, tokens, estimated ₹). Mic recordings are converted to 16 kHz WAV in the browser; uploaded voice notes go as is; photos go at full resolution like the bake-off (only files over 10 MB are shrunk to a 2000 px JPEG). Uploads are never written to disk. Every call is logged to `data/demo_log/calls.jsonl` (input text or upload size, lines, picks, stats; never the photo or audio) and what the shopper chose to `feedback.jsonl` (kept / swapped / skipped, counts: for top-pick acceptance in the user test); committed to git on purpose (user, Day 8: personal project, consent taken from every tester, not production; remove later). Customer / Debug switch in the header (saved in the browser): Customer hides the pipeline steps, confidence, time, cost, tokens and technical reasons ("word not recognised", "no quantity on the list"); Debug shows everything. The review screen has a quantity stepper per line; after "Add to cart" the list stays open ("Back to your list", then "Update cart" replaces that list's items).
  - Demo additions (Day 11, user's go): **review order** is Check these, Ready, Not in this store (page only; `match_recommend` still sorts check, not_available, ready). **Carousel:** after the top 3 picks, Check these and Ready lines show every other in-stock item of the type (`more_options()` in `demo_server.py`, mirrors Recommend's pack count without touching `match_recommend.py`; packs that make the written quantity first, then past orders and usual brands, then cheapest per unit) under "More options", and a Check-these line with a runner-up adds that type's items under "Did you mean …?". Top-3 hit rate is still scored on the 3 picks; `calls.jsonl` logs the extra cards as `more`, `feedback.jsonl` logs `chosen_from` (top3 / more / second_guess). **Debug lists:** a photo or voice note with the same bytes as a file in `data/lists/photos/debug/` or `data/lists/voice/debug/` is read by Gemini once; the reply goes to `debug/cache/<name>.json` (git-ignored) and is reused (₹0, `"cached"` in stats, a chip in Debug mode); delete the .json to re-read. `make_labelling_sheet.py` skips `debug/` folders.
  - **Shop on Instamart + Chrome extension** (`extension/`, MV3, the team's own; load via chrome://extensions → Developer mode → Load unpacked; see `extension/README.md`): the cart's "Shop on Instamart ›" button opens swiggy.com/instamart with the whole cart in the URL hash (`#l2c=`, base64url JSON `{id, source, lines}`): every list added, in order, as the written word + numeric quantity ("sooji 1 kg"; Kannada/Hindi script falls back to the English reading), deduped, then items added by browsing as type + pack. The extension shows them as a panel on Instamart; clicking a line searches it there. The shopper picks and adds; the extension never adds to the cart or touches checkout. Taps and panel clicks are logged via `POST /api/event` to `data/demo_log/instamart.jsonl`.
  - **Real Instamart cart through Swiggy MCP** (Day 11, the mentor's suggestion; user's go; tested end to end by the user): the cart drawer's "Build my Instamart cart ›" opens a sheet (pick a saved Swiggy address), searches Instamart for every thaili cart line plus every "Not in this store" line (unless a suggestion was taken), and the shopper confirms; one `update_cart` call then puts it in the real Instamart cart, and "Open Instamart cart" opens swiggy.com/instamart/cart. **Never checkout:** `scripts/swiggy_mcp.py` only lets `ALLOWED` tools through (search_products, get_addresses, get_cart, update_cart, clear_cart, your_go_to_items); checkout, payment and order tools are refused in code. **Sign-in:** `/usr/bin/python3 -I scripts/swiggy_mcp.py login` once (OAuth 2.1 + PKCE, phone + OTP on Swiggy's own page, redirect on localhost:8766); client and token in `data/swiggy/` (git-ignored, chmod 600); the token lasts about 5 days and refreshes itself; `... swiggy_mcp.py tools` checks it. **Matching** (`scripts/instamart.py`): cart items search "brand + type" (type alone for BigBasket's own brands, `OWN_BRANDS`), promoted results dropped, sorted same brand and pack ("SAME BRAND & PACK" badge, pre-selected) → brand → pack → name words; gap lines need every written word in the name (digits kept, so "A2 milk" ≠ a+), nothing pre-selected, packs that make the written quantity first, capped at maxQuantity. `fill()` keeps items already in the Instamart cart (user: leftovers are fine). **Stale website cart:** swiggy.com keeps its own copy of the cart in IndexedDB (`keyval-store` → `instacart`) and writes it back over the MCP cart; the extension's `fresh.js` deletes it when the URL has `?l2c_fresh=`, which every thaili link adds. Demo habit: keep only the Instamart tab the button opens (another open Instamart tab can push the old cart back); blur the address in recordings. **Clear cart:** the extension's `clear.js` puts a "Clear cart" button on Instamart pages (confirm → `POST /api/im/clear` → reload fresh). **Logs** (`instamart.jsonl`): `im_match` (counts only), `im_fill` (the shopper's choices: exact / other / skipped / not_in_catalog_picked / not_in_catalog_skipped, counts sent, out of stock, reduced), `im_clear`, `im_error`; Swiggy data rules: never log or store Instamart products or prices.
  - `/usr/bin/python3 -I scripts/fetch_product_images.py [--candidates [--only type,type]]`: one real photo per product type from Wikimedia Commons into `demo/img/<slug>.jpg` plus `demo/img/credits.json` (shown in the app's photo credits). `--candidates` searches Commons with `QUERIES` and saves up to 6 options per type to `data/image_candidates.json`; `CHOICE` holds the hand-picked option per type. A new product type needs a query and a pick, then rerun both steps. Commons rate-limits, so the script goes slowly. The team's own photos live in `demo/img/own/` (`"own": true` in credits.json, left out of the credits list); entries marked `own` or `keep` (hand-cropped or hand-picked) are never replaced by the script. Keys `type|brand|name` are per-product photos: the page shows them instead of the type photo for that product; with `"pack": true` (a pack shot, or a type photo too wide to crop, e.g. butter paper, foil) it shows the whole picture on white, otherwise the photo fills the card.
- **Data flow:** `build_catalog.py` → `catalog.csv` + `past_orders.csv` → `match_recommend.py` (Match: fuzzy spelling fused with `semantic.py` embeddings; Recommend: quantity rule and ranking) → used by `make_labelling_sheet.py` to map Gemini's pre-fill to product types. The Read and Understand steps don't exist as modules yet; they live in the experiment scripts and the labelling tool's Gemini prompt.
- **Entry point for the pipeline:** `match_recommend.process(lines, household="H1", meaning=True)`. Input lines are `{original, product, quantity, unit, unsure}`; output rows carry `match`, `confidence`, `runner_up`, `picks`, `status` (`ready` / `check` / `not_available`) and `why`, sorted Check-these first. `meaning=False` is the Variant A baseline. Thresholds `CONFIDENT` (0.80), `NOT_FOUND` (0.60) and `CLOSE` (0.05) are constants at the top of the file.
- **Side effects to know about:**
  - `match_recommend` loads the catalog and past orders at import time, so re-import (or restart) after rebuilding the catalog.
  - `meaning=True` calls the Gemini embeddings API for any text not in `data/embeddings_cache.json`. Changing a product type's name, also-called names or items changes its embedding text, so the next run re-embeds it.
  - `make_labelling_sheet.py` renames files under `data/lists/` and rewrites `data/lists/index.csv`; it never overwrites existing sheet rows, and Gemini replies are cached in `data/labels/prefill/<id>.json` (delete one to re-read that list).
  - Rebuilding the catalog renumbers `item_id`s and moves which items are out of stock, and `past_orders.csv` is regenerated to match. Anything else holding item IDs goes stale.
- **Bake-off scripts built Day 5.** Self-test passed. Step 1 trial run (user's go, Day 5): `trial1-P07-V08`, all variants ran, no failures (A 35%, B 89%, C 63% line accuracy on 2 lists). Scorer fixed after the trial: a bare count matches a piece/pack/box/bunch label, p50 uses nearest rank, and leftover lines in two different scripts are paired in order so one error isn't counted as both missing and extra. Step 2 ran (user's go, Day 5): `tuning1`, 17 lists. Day 6: `tuning2` (all variants after the fixes), then the frozen reference **`tuning3`** = A, B, B-typed from tuning2 replayed through the final Match + C from `tuning3-C` (13 lists) and `tuning3-C-rerun4` (P02, P07, P14, V11; rerun after salvage), replayed; fingerprint matches the final code. tuning3 has 6 variants (A-typed, C-typed from `tuning3-typed`). **Test run `test1` (Day 7, user's go, 17 unseen lists, all 6 variants, ~₹56 real spend):** line accuracy A 35%, B 88%, C 58%, A-typed 49%, B-typed 88%, C-typed 72% (after the Day 10 label fix); top-3 B 95%, B-typed 95%; only B and B-typed meet the launch threshold; C failed on P03 (105B returned `{}` 3 times), p95 78 s. B's test errors (write-up only, never fixes): lookalikes (maida → rice flour, mustard oil → mustard seeds, ragi → ragi flour, coconut → coconut oil), `kind` false alarms (bansi rava, bombay rava, masala oats, peeled corn), Kannada ರವೆ → jaggery. **Launch recommendation locked (user, Day 9): B for all four inputs** (photo, voice-note upload, in-app recording, typed list); no routing rule. Local models (C-local / a local LLM for Understand) are still open: nothing locked. Day 7 label fix (user): "coconut 2" = whole coconut, not in the catalog (V05, V06, V07 → not_in_catalog); "cooking oil 1 liter" (V05–V07) = a category line (user, Day 7: a group, not one product); scorer: right only in Check these, and any groundnut, sunflower or coconut oil pick is a top-3 hit (`GROUPS` in `bakeoff_score.py`; vegetables/fruits lines still have no top-3). Rescored: test numbers unchanged; tuning3 top-3 B 98%, B-typed 97%, C 72% Day 6 error analysis in `data/bakeoff/tuning1/error-analysis.md` (findings, bookmarked lookalike fix, possible fixes); `score/line_results.xlsx` is the Excel copy of `line_results.csv` (rebuilt by a scratch script after each rescore).

## Who this is for and why

- The user is an aspiring AI Product Manager targeting PO/PM roles in Bengaluru.
- This is the capstone for an AI PM course. It must show evals, A/B testing and (optionally) fine-tuning, and ends in a **10-minute presentation**.
- **Time budget: 10 days at 5–6 hours a day.** This was cut from 2 weeks, so the plan below is the 10-day version.
- Preferred domain: e-commerce and quick commerce.
- Course modules (Weeks 2–9): RAG, agents, evals, spec-driven development, UX/HITL, risks and metrics, model selection and routing. The project should visibly touch as many of these as it can.

## Key links

| What | Link | Notes |
|---|---|---|
| PRD (Claude Docs) | https://claude.ai/artifact/8A6zLgnCVZEEExDeMqZmHc | Source of truth for scope. Container id `39f55aeb-ea91-4f28-a994-64d1214a98b3`, prose body node `43da5fb7-ed02`, tab file `ff5f4c79-d7b4`, pipeline diagram widget `fff22cee-0c18`. Block ids use session prefix `mkqj7n0knww.` Last known rev: 141. Variants diagram widget `d5564b0b-3fa6` (under the Offline A/B/C table in the Experiment plan). |
| Work log (tab in the PRD) | https://claude.ai/artifact/8A6zLgnCVZEEExDeMqZmHc#7bacf052-7c6e | Highlights only, latest first, no dates. 3 columns: Step, Highlight, Evidence. Tab file `7bacf052-7c6e`, prose body node `8dd85ba1-64f0`; insert new rows after the header row `mkqj7n0knww.20534` (3 cells). **Add one short row for a real milestone, result or decision. No rows for reminders or small housekeeping; merge related items into one row.** |
| To-do (tab in the PRD) | https://claude.ai/artifact/8A6zLgnCVZEEExDeMqZmHc#03a1c472-f4e9 | The user's open tasks as tick boxes (Now / Next (Day 2) / More tests / Later). Tab file `03a1c472-f4e9`, prose body node `c1f182e9-44d9`. Tick items off as they're done, add new ones as they come up, and log finished work in the Work log. |
| Version history (tab in the PRD) | https://claude.ai/artifact/8A6zLgnCVZEEExDeMqZmHc#f8a80eea-66a5 | Named PRD versions mapped to main-tab revisions. Tab file `f8a80eea-66a5`, prose body node `7c8a0148-26b5`. v1.0 = rev 27 (baseline), v1.1 = rev 30 (Day 1 evidence), v1.2 = rev 40 (voice P0, cascade Variant C, run log), v1.3 = rev 41 (Match method and confidence signals), v1.4 = rev 45 (not-in-catalog handling: FR14, metric, scoring, half-unseen catalog rule), v1.5 = rev 48 (catalog built, 6 categories), v1.6 = rev 55 (dairy review: 177 items, 7 categories), v1.7 = rev 59 (vegetables review: 214 items, 8 categories), v1.8 = rev 63 (masalas review: 261 items), v1.9 = rev 68 (dry fruits category: 281 items, 9 categories), v1.10 = rev 73 (more staples and seeds: 335 items), v1.11 = rev 77 (melon seeds, flaxseeds, sabja, dry apricots: 347 items), v1.12 = rev 83 (fish and mutton: 361 items), v1.13 = rev 89 (household: 398 items), v1.14 = rev 94 (quantity rule in Recommend/FR6/FR11; Zepto, Blinkit, FirstClub competitor table; Variant A kept), v1.15 = rev 95 (Instamart head-to-head results), v1.16 = rev 96 (why ₹2 per list: ~0.4% of a ₹500 basket, <10% of Blinkit's ~₹28 profit per order; analyst estimates). v1.17 = rev 97 (expected cost per list for A, B, C in the Experiment plan). v1.18 = rev 102 (catalog: 2–5 pack sizes per product, 1,397 items; fruits category). v1.19 = rev 104 (leafy greens by the bunch; price sanity check; 1,383 items). v1.20 = rev 109 (snacks & drinks, personal care, candles: 1,413 items, 170 types, 12 categories). v1.21 = rev 110 (brand handling is a future plan; brand not scored in the MVP). v1.22 = rev 111 (variants diagram; planned 4th variant C-local: IndicOCR on the Mac instead of Sarvam OCR). v1.23 = rev 116 (FR15 P2 paste a typed list; B-typed diagnostic variant; "quantity isn't sold here" message in FR6/Recommend; top-3 counts product only when the store can't make the quantity). v1.24 = rev 121 (Day 7 Results table for 6 variants, test and tuning; FR15 typed list in the search bar, priority to confirm; FR2 in-app recording splits by meaning; FR14 variety not carried → Not available + suggestion; typed-list row for A, B, C; C-local not run, with evidence; open questions: launch recommendation, local models, FR15 priority). v1.25 = rev 127 (cooking oil is a category line; tuning top-3 updated). v1.26 = rev 131 (launch locked: B for all four inputs). v1.27 = rev 132 (user test result: informal, 5 people). v1.28 = rev 133 (online A/B design in full: primary metric = top-up order within 24 h; ~8,400 orders per arm at an assumed 30% top-up rate; 2 weeks; intention to treat). v1.29 = rev 134 (item-split target ≥ 90% and above Instamart; transcription accuracy as a diagnostic: B photo 100%, voice 95%). v1.30 = rev 141 (LLM judge done: Qwen 3.5 27B test Kappa 0.73 / 0.75 after a label fix; 2 label fixes in the Results table). |
| Presentation ideas (tab in the PRD) | https://claude.ai/artifact/8A6zLgnCVZEEExDeMqZmHc#8b73814c-fd43 | Points, evidence and demo moments for the 10-minute talk, as tick boxes under Problem, Competitors, How it works, Product decisions, Results and trade-offs, Evaluation rigour. Tab file `8b73814c-fd43`, prose body node `8781827b-2d98`. **Add a point whenever a finding or decision would make a good slide.** |
| Speakers notes (tab in the PRD) | https://claude.ai/artifact/8A6zLgnCVZEEExDeMqZmHc#a2ad6dce-6f07 | One-line talk lines by topic (Problem, How it works, Ranking). Tab file `a2ad6dce-6f07`, prose body node `85d95c17-920a`. Problem slide deck: https://claude.ai/artifact/AmPovJtyozvqr1jyQeKTXN (slug `4f1507c4-074d-4e36-a832-294894c15109`). |
| Labelling sheet (Google Sheet) | https://docs.google.com/spreadsheets/d/1G_antf9Kmswq_h8ffF--ipAR5ufI-5vXUCaNW8EKbrc/edit | Current one (v3): all 28 lists, 346 lines, catalog with 12 categories. The two earlier copies (v1, 11 lists; v2, before the new categories) were moved to the Drive trash with the user's OK. Made Day 3 from an .xlsx upload (tabs: How to label, Labels, Lists, Product types, Catalog). The user corrects labels here. The Sheets connector gets "Permission denied" (like the catalog sheet); read it with Drive `read_file_content` or have the user download the Labels tab as CSV into `data/labels/labelling_sheet.csv`. New lists: add rows by hand or re-upload. |
| Catalog (Google Sheet) | https://docs.google.com/spreadsheets/d/14AGTmeqBgXrW4r8NoBahxkdJXqx8ybIT6liUR4LFgXo/edit | Copy of `data/catalog.csv` for viewing (398 items, re-imported by the user). The CSV built by the script is the master; re-import after any rebuild. The Sheets connector gets "Permission denied" on it, so read it back with Drive `read_file_content` or have the user download it as CSV. |
| Past orders (Google Sheet) | https://docs.google.com/spreadsheets/d/1JXCu_kHrSgcqoSbJRJ7voHHWAqgUK0UuA8Yv9KiHXW8/edit | Copy of `data/past_orders.csv`. |
| GitHub repo | https://github.com/RakshithaPrasad/List_To_Cart | Public (portfolio for hiring managers). Push over SSH (key on account RakshithaPrasad; `gh` is installed but not logged in). Commit identity is repo-local: rakshithaprasad0911 + GitHub no-reply address. **Never commit the real lists**: photos and voice notes in `data/lists/`, `data/experiments/**/input-*` and the Instamart screenshot (shows an address) are git-ignored. `.env` and `data/raw/` are ignored too. Ask before every push. |
| Ideas canvas | https://claude.ai/artifact/CNM6nH9dFrfLnYsNVBb5Si | 10 project ideas with ratings, build plans and talk outlines. Project 8 is the chosen one, but it still shows the old 14-day plan. |

## How the project was chosen

- Started from the user's own idea canvas. Ten e-commerce/quick-commerce ideas were compared on: data ready, build risk, course fit, demo impact, fine-tuning fit.
- The ten: Trip planner, Meal planner, Resale, Substitute Picker, Hinglish Search, Size & Fit, Rental Agreement, **Handwritten & Voice List to Cart**, Catalog Label Accuracy Checker, Damaged & Missing Item Triage.
- **Hinglish search was dropped** because Zepto and other apps already do it, so it is not unique.
- Health-sector ideas were also suggested (for pregnancy and similar user groups), in chat only. They were not taken forward.
- **Chosen: Handwritten & Voice List to Cart.** It is doable in 10 days without fine-tuning.

## The product in one paragraph

A photo of a handwritten grocery list, or a voice note (recorded in the app or uploaded, e.g. a forwarded WhatsApp voice note), becomes a quick-commerce cart ready for review in under 30 seconds. A multimodal model reads each line, works out product and quantity, and matches it to in-stock catalog items. **Nothing is added to the cart automatically.** For every line the app recommends a top pick plus 2 alternatives, and the user confirms the whole cart in one tap.

## Competitor check (done by the user)

- **Instamart** has "Share your shopping list" with **"Say it"** (live in-app speech-to-text) and **"Write it"** (typed list).
- There is **no photo upload and no voice-file upload**. Voice works only live, inside the app.
- **Breaking point:** Instamart splits items by pauses. If you speak continuously without a few seconds between items, the split breaks.
- **Gaps we own:**
  1. Photo of a handwritten list.
  2. Uploading a forwarded voice note.
  3. Splitting items by meaning, not by pauses.
- **Zepto (checked by the user, Day 3):** nothing. Only a text search box; no list feature, no photo or voice-file upload (the mic is the phone keyboard's dictation). Screenshot in `data/competitor-check/zepto-search.png`.
- **Blinkit (checked by the user, Day 3):** a mic in the search bar that opens Google speech recognition (English (India)) for a single search query. You can't say a whole list; no list feature, no photo or voice-file upload. Screenshots in `data/competitor-check/blinkit-*.png`.
- **FirstClub (checked by the user, Day 3):** the most list-first app seen. "Add items to your list" is a typed box with suggestion chips, plus curated "Recommended lists" (Daily essentials 12 items, Fresh vegetables 20, Fresh fruits 16), each with "Add all to your list". Typed or tapped only: no photo, no voice note, no voice. Screenshot in `data/competitor-check/firstclub-list.png`.
- **Instamart head-to-head (Day 3):** the test 3 voice note, played from a second phone, gave "Sorry, I didn't get that. Try saying… Milk, Chips, Ice creams": 0/8, against 8/8 for Gemini and Sarvam on the same file. Screenshot `data/competitor-check/instamart-test03-voice.png`. The fast test 4 note got the same failure (0/8; Gemini 8/8). Hands-on in Say it (the user): with pauses it splits items correctly; said continuously ("milk chips ice cream") it makes one item and suggests a single product (milk or ice cream), with no visible reason, and the rest of the list is lost.
- **Result:** none of the three big apps (Instamart, Zepto, Blinkit) accepts a handwritten photo or a voice-note file, and none splits a spoken list by meaning. FirstClub has a list feature, but typed only.
- **Variant A is kept (decided Day 3):** the Match step is most of it; it is the no-LLM baseline and splits voice like Instamart. Still first to drop if time runs short.

## Users and personas

- **Primary user: the orderer.** This can be a family member, or a Tier 1 city couple or bachelor whose cook hands them the grocery list (written on paper, stuck on the fridge, or sent as a voice note).
- **Problem validated (Day 1 survey, done by the user):** 30 households (family, friends, colleagues, across cities).
  - 5 type the list in a phone notes app (not our target).
  - 12 get it from a cook: 8 handwritten, 4 voice notes.
  - 6 get a voice note from their mother at the weekend.
  - 7 write it on their own notepad.
  - So 25/30 (83%) are paper or voice: 15 paper (50%), 10 voice (33%). In 18/30 (60%) someone else writes or says the list.
  - Recorded in the PRD's "Evidence to collect on Day 1" (rev 30). 10/30 voice is evidence for making FR2 (voice upload) P0.
- **Secondary user: the list-writer.** Usually a parent or the cook.
- The PRD has 6 personas: Priya, Ananya & Karthik, Arjun, Lakshmi, Manjula (the cook), Ravi.

## Key product decisions (and why)

1. **Voice input works two ways: record in the app, or upload a voice message file** (.opus, .m4a, .mp3). Both build the cart the same way a photo does, and the transcript is shown. **FR2 is P0 (decided in PRD v1.2)**, because 10 of 30 surveyed households get the list as a forwarded voice note.
2. **No auto-add to cart, even at high accuracy.** A list says "atta" or "milk", not the brand, pack size or price the household wants. Reading the line correctly is not the same as picking the right product. So recommendations come in as a pipeline stage.
3. **No fine-tuning in the MVP.** The flywheel (confirmed or swapped picks become labelled pairs) justifies fine-tuning later, once a few thousand pairs exist.
4. **Confidence score decides how a line is shown, not whether it is added.** Confident lines arrive with the top pick already selected. Unclear lines are highlighted under "Check these" and need an explicit choice.

## Pipeline (5 stages)

Read → Understand → Match → **Recommend** → Confirm (human in the loop)

1. **Read:** a multimodal model transcribes the photo; speech-to-text transcribes the voice note. One line per item, in the original script.
2. **Understand:** an LLM parses each line into product, quantity, unit and preference ("2 packet dahi" → curd, 2, packet, no brand).
3. **Match:** retrieval over the catalog finds in-stock products for each line, plus a confidence score.
4. **Recommend:** a top pick and 2 alternatives per line. Ranked by the household's past brand and pack size first, then popular in-stock options, then best value. Each pick shows brand, size, price and the reason ("you ordered this last time").
5. **Confirm:** one review screen with the top pick pre-selected. The user swaps what they want, then taps "Add all to cart". Low-confidence lines sit at the top.

**Next step after the MVP: smarter recommendations.**
- Learn from which picks users keep or swap.
- Household preferences ("always 1 kg").
- Substitutes when the usual brand is out of stock.
- Current offers.

## Scope

- Catalog: **rebuilt Day 3 (user request): 1,413 items, 170 product types, 12 categories.** Day 6: + whole jowar ("jola"; 3 items) = 1,416 items, 171 types; "jola" removed from jowar flour's names. Day 8 (user): whole jowar moved from vegetables to staples; sweet corn also called "makka" and "mekke jola" (plain "jola" stays jowar only, user's choice, so a bare "jola" never splits between jowar and corn). Only those 6 rows changed; item IDs, stock and past orders did not. Day 8 (user): local names "erulli" (onion, P15) and "charmuri" (murmura, P22) added, both from tuning lists; they were losing 25 points to the "word not recognised" penalty (100% → 75%, Check these). 18 rows changed, nothing else. New categories from tuning-half lists: snacks & drinks (health drink: Bournvita, Horlicks, Boost; biscuits: Dark Fantasy (manual row), Good Day, Parle Platina), personal care (bath soap: Lux, Santoor, Mysore Sandal; sold per piece, 1 or 4); candles under household. Gayathri powder left out (very local; user: keep as unsure). Test-half gaps (penne pasta, nutmeg, byadagi chilli, muesli, bhujia, dosa batter, schezwan chutney) stay out on purpose. Before that: 1,383 items, 166 types, 10 categories. Leafy greens (coriander, curry leaves, mint, spring onion, spinach, methi, amaranthus) are sold as "1 bunch" (user: household lists say bunch, not 100 g); `BUNCH_G` gives a bunch's usual weight (50–250 g), stored in the new `pack_weight_g` column, so "100 g coriander" = 1 bunch in Recommend. Picks show greens as "1 bunch (about 100 g)" (`label()` in match_recommend.py). "bunch" (kattu, katta, gaddi) is a unit in Match and the labelling prompt. Price sanity check (Day 3, against typical Bengaluru prices from memory, not live): realistic except curd (per kg 110 → 80; `BRAND_PRICE` puts Nandini curd at ₹58/kg) and noodles (₹500/kg → ₹210/kg; Maggi 280 g ≈ ₹68). Nandini toned milk 500 ml = ₹26. Every product is listed in 2–5 pack sizes (table `SIZES` in `scripts/build_catalog.py`, usual size first; e.g. dals/flours 250 g, 500 g, 1 kg, 2 kg, 5 kg; oats/rajma/sabudana up to 2 kg), sizes stripped from names, bigger packs a little cheaper per kg. Fruits category added (16 types: banana in 6/12 pc, apple, pomegranate, mosambi, orange, papaya, watermelon, muskmelon, grapes, guava, pineapple, sapota, mango, kiwi, pear, avocado). Soy sauce now in ml; ketchup and thick sauces stay in g (Indian brands label them by weight; g and ml are treated alike in Recommend). 64 rows out of stock. Recommend with an exact quantity now prefers the usual brand, then the fewest packs, one pick per brand. Test 6 re-check: same product types, Check these 4 → 3 of 31. Before Day 3 it had 398 items, 150 types, 9 categories: staples 120, masalas 68, vegetables 50, dry fruits & seeds 44, dairy 26, household 54, green leafy vegetables 12, eggs, meat & fish 20, plant-based 3. Eggs & meat was added because real lists contain them. Plant-based holds tofu (the user: tofu is not dairy).
  - The user is reviewing the catalog category by category. Dairy is done: dudh (milk) and clarified butter (ghee) added as also-called names, and buttermilk (chaas, majjige), lassi (2 options) and cream added. Vegetables is done: a green leafy vegetables category (coriander, curry leaves, mint, basil, spring onion, spinach, methi, amaranthus) and 14 more vegetables. Fresh green peas and Italian basil were added by hand (8 manual rows now). Tulsi counts as a basil option. Most vegetables have only 1–2 options (Fresho only). Masalas is done: red chilli powder added as a name, and 16 masala types added (jeera powder, hing, methi seeds, ajwain, fennel, cardamom, cinnamon sticks not powder, cloves, bay leaves, black pepper, pepper powder, chaat masala, amchur, oregano, chilli flakes, kala namak). Dry fruits added at the user's request (cashews, almonds, raisins, walnuts, pistachios, dates, figs); many picks are organic because ranking favours rating. Staples additions: masoor dal, rajma, tamarind (whole, not concentrate), garlic pickle, mixed veg pickle, white vinegar, soy sauce, red chilli sauce, tomato sauce (hot & sweet style), ketchup, vermicelli, murmura (2 options), papad, sabudana (1 option), oats. Dry fruits renamed dry fruits & seeds, with makhana, pumpkin, sunflower, chia, melon seeds, flaxseeds, sabja and dry apricots. Eggs, meat & fish (renamed from eggs & meat): BigBasket has fresh fish and mutton (Fresho only) but no chicken, so seer fish, rohu, mackerel, prawns, basa, mutton (curry cut, boneless, biryani pieces), mutton keema and mutton liver were added; these types dedupe by product name (BY_NAME in the script). No pomfret in the data. Household is done: scrub pads, kitchen towel, butter paper (1 option), aluminium foil, ziplock bags (2), fabric conditioner, air freshener, mosquito vaporiser refill, mosquito coil, cockroach gel, cockroach chalk, tissues, batteries, matchbox. Added by hand because missing from the data: Good knight and Mortein coils, Ship and Homelites matchboxes, Lakshman Rekha chalk, HIT gel (14 manual rows in total). **The catalog is final for the build** (the user re-imported it into the Google Sheet and checked it); the original 78 staples were kept as built. Any later change still goes into `scripts/build_catalog.py`, which is rerun. Adding types renumbers item IDs and moves which items are out of stock (the rule is position-based).
  - Columns: item_id, product_type, name, brand, pack_size, price_inr, category, also_called (regional names), in_stock (18 are "no"), source (bigbasket:<index> or manual).
  - Rebuild with `python3 scripts/build_catalog.py`, which also writes `data/past_orders.csv` (2 households, 28 orders: H1 Ananya & Karthik with Nandini, Aashirvaad etc.; H2 Priya).
  - Real: names and brands from BigBasket. Simulated: pack sizes (the dataset has none), prices and stock. 14 rows were added by hand (Nandini milk ×2, Nandini curd, Fresho chicken ×3, Fresho basil, Fresho fresh green peas, 2 mosquito coils, 2 matchboxes, Lakshman Rekha chalk, HIT gel). Herbs have only 1–2 options.
  - Source file: `data/raw/BigBasket Products.csv` (27,555 rows, 2022 prices; columns: product, category, sub_category, brand, sale_price, market_price, type, rating, description). Every item from tests 1–4 is in it. Fresh produce is thin. Keyword search is noisy ("dahi" → Dahi Papdi Chaat chips).
  - Built from common grocery items plus the items on half the collected lists. The other half stays unseen until testing, to avoid data leakage.
  - Items not in the catalog (FR14, P0): shown as "Not available in this store" with the original text; the user searches or skips; close items only as suggestions. In scoring, correct only if flagged; left out of the top-3 hit rate; not-in-catalog rate tracked as a diagnostic.
- Past orders are simulated (e.g. Nandini curd, Aashirvaad atta).
- Languages: Kannada, Hindi, English, and mixes of them.
- Non-goals:
  - fine-tuning
  - personalised ranking beyond past orders
  - real checkout or payment
- Non-functional targets: p95 under 30 s for a 15-line list, and under ₹2 per list. The ₹2 was first an assumption by Claude; now justified (PRD v1.16): about 0.4% of an average ~₹500 basket (Blinkit ~₹525, Instamart ~₹506 net), but ~7% of Blinkit's ~₹28 contribution per order; Instamart ~−₹7, Zepto ~−₹59 adjusted EBITDA per order (analyst estimates: MediaNama, Datumintell).
- Privacy (DPDP Act):
  - collect lists only with consent
  - remove names, phone numbers and addresses before matching (FR13)
  - don't keep images after processing

## Metrics

**North star:** % of uploaded lists that become a cart with no retyping.

**Launch threshold:** ship only if line accuracy ≥ 85% and top-3 hit rate ≥ 90%.

### Input metrics

The team can move these directly, and they drive the north star. They follow the chain: list uploaded → read → understood → right product shown → accepted quickly → in cart.

| Input metric | Definition | Target | Levers that move it |
|---|---|---|---|
| Transcription accuracy | Lines transcribed correctly ÷ all lines (photo and voice reported separately) | diagnostic, no target (test1, B: photo 100%, voice 95% close match; 22 of 24 wrong lines read right) | Model choice (A/B/C), image clean-up, keep-original-script prompt, retake prompt for blurry photos |
| Item-split accuracy (voice) | Items split correctly from continuous speech | ≥ 90% and above Instamart on the same notes (set Day 9, before the test) | Split by meaning with an LLM, not by pauses; prompt examples; show split lines before matching |
| Line accuracy | Correct product and quantity ÷ all lines | ≥ 85% | Prompt examples of local terms ("dahi" = curd); synonym list; default quantities for "thoda", "2 packet", "bada wala"; fix the top 2 error types on Day 8 |
| Not-in-catalog / "Couldn't read" rate | Lines with no usable match ÷ all lines | not set | Catalog coverage, regional names and spellings in the catalog, retrieval settings |
| Top-3 hit rate | Wanted product is among the 3 shown ÷ all lines | ≥ 90% | Ranking logic; how many past orders are used; different pack sizes among the alternatives |
| Top-pick acceptance | Lines added without a swap ÷ all lines | aim ≥ 70% | Weight of past brand versus price; usual pack size; showing the reason for each pick |
| Ask-back rate | Lines flagged under "Check these" | ≤ 20% | The confidence threshold (start at 0.8, tune on Day 8) |

The 90% and 70% targets are starting guesses, not benchmarks. Adjust them after the first results.

### Guardrails and outcomes

- **Guardrails:** p95 latency under 30 s; cost under ₹2 per list; wrong pre-selected items noticed only after checkout (returns or complaints).
- **Outcome:** time saved versus retyping (median, from the user test), and the north star itself.
- **Adoption inputs** apply only in the online A/B test, not in the capstone build:
  - % of sessions that tap "Add list"
  - upload-to-review completion
  - review-to-checkout conversion

### Why the inputs are controllable

- Each input metric moves when you change something in your own pipeline: model, prompt, catalog, ranking, threshold or UX. You can't change how people write or speak.
- **Trade-off:** raising the confidence threshold catches more mistakes but raises the ask-back rate. Tuning it on Day 8 is a product decision, not just a technical one.
- **Partly controllable:** bad handwriting or a noisy voice note always costs some transcription accuracy. The UX handles what the model can't fix (retake prompt, "Couldn't read" fallback). This makes a good presentation point.
- The north star has no lever of its own. It moves only through the input metrics.

## Evaluation and experiments

- **Golden set:** 20 handwritten lists and 10 voice notes, about 250 lines, hand-labelled.
  - **Still to add:** a label per line for the product the household actually wants. Without it, top-3 hit rate can't be measured.
- **Exact scoring** by script: product match, quantity match, ask-back decision.
- **LLM-as-judge** only where exact scoring can't decide. Trust it only if Cohen's Kappa ≥ 0.6 against human labels. Built Day 10 (`scripts/llm_judge.py`, user's go): judges B's saved text answers (the app's transcript of the whole list + its answer, never the photo or audio, so misreads are its blind spot); the model answers factual questions and code applies the bakeoff_score rules; prompt examples from tuning lists only. Local Ollama on the Mac: qwen2.5:3b test Kappa 0.46, qwen2.5:7b 0.45 (both deleted, Ollama uninstalled; Qwen 3.5 27B/35B don't fit 8 GB). **qwen3.5:27b on a free Kaggle notebook (2×T4, Ollama; private dataset list-to-cart-judge, notebook saved privately): v3 prompt (`VERSION`, outputs `*-v3.csv`): tuning 0.62, test 0.73 as run, 0.753 after the V07 label fix** (agreement 94%, caught 22 of B's 25 wrong lines, 9 false alarms). Demo log: 64/64 judged right, but those are the team's own tries (5 distinct lists; testers' lists were not logged) and one is a known misread (the same voice note read once as akki, once as akki hittu). Day 10 label fixes from the judge's disagreements (user): P07 line 16 ಜೀರಿಗೆ ಅಕ್ಕಿ = jeerige rice, not in catalog; V07 line 2 आटा = wheat atta. Rescored: B test 182/207 (88%, top-3 95%), tuning 93%. To rerun on Kaggle: zip scripts/llm_judge.py, match_recommend.py, data/catalog.csv, past_orders.csv, brands.txt and the run folders, then `python scripts/llm_judge.py <run> --model qwen3.5:27b`.
- **Error analysis (Day 8):**
  - Tag every failure: handwriting, script, vague quantity, wrong brand, not in catalog, or transcription error.
  - Fix the top 2 failure types, then re-run.
- **Offline A/B/C test:**
  - A: rules (OCR or speech-to-text, then fuzzy keyword match per line; no LLM)
  - B: one large model end to end (photo or voice note goes straight in)
  - C: cascade (OCR or speech-to-text, then a small LLM for understand, match and recommend). This is the user's design, from PRD v1.2.
  - C-local (planned, PRD v1.22): C with IndicOCR running on the Mac instead of Sarvam OCR for photos (voice still Saaras v4). Joins the bake-off only if the Mac trial on tuning photos works.
  - Hypotheses: B is most accurate but likely over the ₹2 target; C is far cheaper, limited by OCR on handwritten Kannada and Hindi.
  - **Run log:** one row per stage per run (variant, list id, input type, language, stage, model, input and output tokens, latency, ₹ cost, output, correct, error tag). A summary table goes into the PRD after Day 7.
  - Open: Claude doesn't take audio input, so B's voice path needs an audio-capable model or speech-to-text first. The OCR, STT and small-model choices are still to make.
  - **Expected cost per list (PRD v1.17, estimates):** A ≈ ₹0.50 a photo / ₹0.17 a voice note; C ≈ ₹0.55–0.65 / ₹0.20–0.35; B ≈ ₹1.0–2.4 for either (Gemini 4 Hydrogen $1.50/$7.50 per 1M; thinking billed as output, so B can break ₹2). Sarvam OCR ₹0.5/page, speech-to-text ₹30/hour, Sarvam-105B ₹4/₹16 to ₹29/₹73 per 1M (sources disagree). Compare with the run log on Day 7.
- Report each on line accuracy, top-3 hit rate, top-pick acceptance, ask-back rate, cost and p95 latency.
  - Recommend one variant, or a routing rule (small model first, large model for low-confidence lines).
- **User test:** planned 8–10 people; done Day 9 informally with 5 people the user knows (formal scripted test skipped, user's call): each tried all four inputs with their own lists (voice notes: 2 mother, 1 cook, 2 own; photos: 3 mother, 1 cook, 1 own; in-app recording and typing: all 5). All reached a cart without help; top picks mostly kept, but they had no order history and their usual products weren't in the catalog; common verdict: would use it if their app had it. In the PRD Evaluation plan.
- **Online A/B design:** written up only, not run.

## Experiments so far

Inputs and outputs are saved under `data/experiments/<testNN-name>/`, and each test gets a row in the Work log.

- **Test 1:** Gemini ("Gemini 4 Hydrogen", Google AI Studio; the user confirmed this is the model's exact name in the picker) on one neat handwritten list, 7 lines of Kannada words in English letters.
  - 7/7 products right, including akki, jola, kottambari soppu, jeerige and "ondu" = 1. 3/3 written quantities right. Took 13 s.
  - 4/7 lines had no quantity, and it said "unsure" instead of guessing.
  - Insight: missing quantities are common. Default to past-order pack size (FR11) rather than ask back, or the ask-back rate explodes (57% here).
  - This list was used in testing, so it is not part of the unseen test half.
- **Test 2:** same model on an 8-line list mixing Kannada script, Kannada words in English letters, and English.
  - 7/8 right: "3 pakk dahi", "five litre", tuppa = ghee, paneer in Kannada script, tofu = unsure, coffee, poha.
  - The miss was line 1, in Kannada script: it read rice + "and" (ಮತ್ತು) and flagged itself unsure. The user confirmed it says ಅಕ್ಕಿ ಹಿಟ್ಟು (akki hittu, rice flour); the model misread ಹಿಟ್ಟು as ಮತ್ತು.
  - **Took 57 s** (vs 13 s in test 1). Kannada script slows reading and is where errors start, so the 30 s target is at risk.
  - It failed safely: flagged, not silently wrong. Also seen, so not part of the unseen test half.
- **Test 3:** same model on a friend's WhatsApp voice note (.opus, 8 items, Kannada and English, loud background pounding).
  - 8/8 products and 5/5 spoken quantities right (akki hittu, godhi hittu with "eradu" = 2, coriander, poha, dahi, milk, honey, peanut butter). The 3 items with no quantity came back "unsure".
  - **8 s.** The fastest and cleanest of the three tests.
  - Missing quantities again (3/8), so defaulting to the usual pack size is confirmed as important.
  - Still untested: Kannada-only speech, a cook's note, fast continuous speech.

- **Test 4:** same model on a voice note the user recorded fast (8 items, English plus "sakkare").
  - Split into exactly 8 items, including "olive oil 500 ml peanut butter 1 box", which was said as one run with no break. Splitting by meaning works, and that is direct evidence for gap 3 against Instamart.
  - 8/8 products and 8/8 quantities right. Jowar atta was right but flagged "unsure (sounds like jowar flour)", so it would land in Check these with the right guess pre-filled.
  - Thought for 14 s; total run time not visible in the screenshot.

- **Test 5:** Sarvam Document AI (OCR, the candidate for Variant C's photo step instead of Google Cloud Vision) on the test 1 and test 2 photos. About 1 s each, about ₹0.5 a page.
  - Test 1 photo: 7/7 lines right.
  - Test 2 photo: 6/6 English-letter lines right, but both Kannada-script lines came out in **Telugu script**, and ಅಕ್ಕಿ ಹಿಟ್ಟು was misread as "akka baruvu" with no flag. Gemini at least flagged its miss. A rerun with automatic language gave identical output, so it is the model, not the setting.
  - Outputs in `data/experiments/test05-sarvam-ocr/`. API keys in `.env`: GEMINI_API_KEY and SARVAM_API_KEY (both tested OK). Cloud Vision is on hold (decided): once the lists are in, count the Kannada/Hindi-script ones; if few, skip Vision and route them to Gemini; if about a third or more, set up Vision and compare it with Sarvam. Leave the OCR/STT language unset (auto), because lists are mixed.

- **Test 6:** Variant C end to end, all Sarvam: OCR or speech-to-text (saaras:v4, auto language), then **sarvam-105b** (Sarvam 30B is retired) to split and parse. Script `scripts/test06_sarvam_parse.py`; outputs in `data/experiments/test06-sarvam-cascade/`.
  - 28/31 products on the best runs (Gemini 30/31). About 2 s per list in total; parsing costs about ₹0.01 a list.
  - Misses: the OCR-garbled Kannada line became "rice" with no flag; speech-to-text heard jowar as "sover"; "sakkare" was left untranslated. 1 of 3 runs on the test 2 photo broke down (garbage until the length limit).
  - Speech-to-text wrote test 3 entirely in Kannada script, English words too.
  - Caveat: the prompt examples came from these lists, so this was a friendly test.
  - Small-model choice for C is not yet locked. Recommended: Sarvam-105B, with a routing rule that sends garbled or Kannada-script lines to Gemini.

- **Match and Recommend built:** `scripts/match_recommend.py`. It uses no LLM: fuzzy matching on product type, also-called names and item names, then ranking.
  - **Quantity rule (user decision):** a quantity on the list means exactly that ("1 kg" never becomes 5 kg). Only packs that add up to it are offered, ranked by past orders, usual brand, catalog order, price per unit. If none adds up, show the nearest size and send the line to Check these. With no quantity, show the usual pack first plus other sizes so the customer chooses. Reason: don't spoil the customer journey.
  - Status per line: ready, check (confidence < 0.8, a close runner-up, an unsure parse, or an unrecognised English-letter word), or not_available (< 0.6).
  - On the test 6 parses: 29/31 right product type, 4/31 (13%) in Check these, and 1 silent miss (the OCR-misread Kannada line).

- **Test 7: meaning search added to Match** (`scripts/semantic.py`, gemini-embedding-2 on the Gemini key, free tier about 100 a minute; vectors cached in `data/embeddings_cache.json`).
  - Spelling and meaning rankings are fused; an exact name match lets spelling decide; the "word not recognised" flag is lifted only when the meaning of the *written* text backs the match.
  - On 31 tricky words: right product 18 → 26 of 27 store items; Indian-script words 0/7 → 7/7; not-in-store words stay not available. The 4 real lists are unchanged.
  - Variant A keeps spelling only (`process(..., meaning=False)`). Still to build: the language model picking from the shortlist by catalog ID (B and C).

- **Labelling tool built:** `scripts/make_labelling_sheet.py` (`--include-tests` adds the 4 test inputs).
  - Lists go in `data/lists/photos/` and `data/lists/voice/`; edge cases go in a `different/` sub-folder of either.
  - Each run renames list files in `data/lists/` to their ID (`photos/P07.jpeg`, `voice/V03.opus`; copies of tested files become `P01-duplicate.jpeg`); the original WhatsApp name is kept in the `notes` column of `index.csv`. Lists are tracked by content hash, so renaming or moving a file never changes its ID or split.
  - `data/lists/index.csv` gives each list a stable id (P01, V01, ...), flags duplicates by content, and marks the 4 already-tested lists `split = tuning`.
  - Gemini 4 Hydrogen (API, thinking low) pre-fills each line; the raw output is cached in `data/labels/prefill/`. Match maps it to a product type.
  - Output is `data/labels/labelling_sheet.csv`: list_id, input_type, edge_case, line_no, written_text, product_type, quantity, unit, not_in_catalog, wanted_item_id, check_status, notes, prefill_hint. Existing rows are never overwritten.
  - `data/labels/product_types.csv` lists every type and its items, for reference.
  - **Split (agreed with the user):** the tool fills `split` in `index.csv` and the sheet. Half of each group (photo/voice × normal/edge case) goes to tuning, half to test. Tested lists are always tuning. With an odd count, the extra normal list goes to tuning and the extra edge case to test (a lone edge case goes to test). It is repeatable (seeded by file hash) and never changes a split already set; the user can edit `index.csv` by hand. Edge case = file inside a `different/` folder. All lists in both halves get labelled; mistakes seen in the test half must not feed prompt fixes.
  - **Day 3 run:** 23 lists (8 normal photos 4/4, 6 edge-case photos 3/3, 9 normal voice 5/4; no voice edge cases yet). 4 files in `data/lists/` are duplicates of tests 1–4. 11 lists pre-filled (113 lines); P07, P11–P14, V03–V09 not yet: **Gemini 4 Hydrogen free tier allows 20 requests a day** (resets about 13:30 IST). `--cached-only` rebuilds the sheet from cached readings with no Gemini calls. One bad JSON reply is retried; a list that still fails is skipped and retried on the next run. Variant B's bake-off needs billing on the Gemini key.
  - **Second Day 3 run (billing on):** 5 more edge-case photos (P15–P19); 28 lists in all: normal photos 4/4, edge-case photos 5/6, normal voice 5/4. Day 5: the user reclassified V04 as an edge case (moved to `voice/different/`); its split stays test, so normal voice is now 5/3 and edge-case voice 0/1. Moving a file into or out of `different/` now updates `edge_case` in the index. All pre-filled: 346 lines; 18 not in the catalog, 41 weak matches. Cost about ₹1 a list (≈ ₹27 for all 28 at paid rates). Not in the catalog on **tuning** lists (may be added): Bournvita, Gayathri powder, Dark Fantasy biscuits, Lux soap, candle. On **test** lists (must stay out): penne pasta, nutmeg, byadagi chilli, muesli, bhujia, dosa batter, schezwan chutney.
  - **Scoring rules (decided Day 5, option a):** a top-3 hit = one of the 3 picks has the labelled product type and packs that add up to the labelled quantity, but if no in-stock pack size of that type can make that quantity (e.g. 500 g noodles from 70/280/560 g), the product type alone counts (user, Day 6; `qty_in_store` column in line_results; the app then says "<qty> isn't sold here; recommending the closest pack sizes" and sends the line to Check these); brand is not scored (user decision: brands are a future plan); wanted_item_id is not used; the bake-off reports "named brand shown: x of 13" on the side (13 brand lines, all in P07). Brand names used as the product's name are also-called names (Day 5: added red label → tea, bambino → vermicelli, dhaniya masala → coriander powder; Maggi, Surf, Vim, Comfort, Lux, Bournvita, Dark Fantasy were already there). not_in_catalog rows are right only if the app says "Not available". Generic category lines ("Vegetables", "Fruits", P09; "Fortune" = any cooking oil, P07 line 2) are right only if they go to Check these with nothing pre-selected (labelled with a note "category: vegetables/fruits"; user's product rule: show a few items from that category, past orders first, built after the bake-off). Only rows with check_status = checked are scored. Lookalike rule (user decision Day 5, option a): when a line is not in the catalog, the app says "Not available" and may show the nearest product as a suggestion, nothing pre-selected. Extra lines the app adds that aren't in the labels (e.g. a cancelled item: V08 "sakkare beda", no sugar) count as errors. The user's checked labels are `data/labels/labels_checked.csv` (all 346 checked, Day 5). Day 5 evening: 6 new edge-case lists (P20–P22 photos, V10–V12 voice; 77 lines; tuning P20, P22, V11; test P21, V10, V12) pre-filled into `labelling_sheet.csv` (423 rows) and uploaded for checking as Google Sheet https://docs.google.com/spreadsheets/d/1cWnXxc5_-Dl1HnAAv5kdBJ8L3UDKkJ-thK5mWdk25JM/edit (only those 77 rows; no Catalog tab). Checked by the user and merged into `labels_checked.csv` (422 lines, 34 lists, all checked; V11 line 19 peanut butter removed: cancelled in the voice note; the as-downloaded copy stays in `labels_checked_new6.csv`). Split now: normal photo 4/4, edge-case photo 7/7, normal voice 4/3, edge-case voice 2/3 (tuning/test).
  - On the 4 tested lists: 31/31 right (including the Kannada-script akki hittu line); 4–8 s and about ₹0.5–0.7 a list at paid rates (free tier now). This suggests Variant B is cheaper than the ₹1.0–2.4 estimate.

**Running total (Gemini, exploratory):** 30/31 products right. The only miss was a Kannada-script handwriting misread, flagged unsure. Time: 13 s (English-letter photo), 57 s (Kannada-script photo), 8 s (voice), about 14 s+ (fast voice).

## Things to test after the build

1. **Continuous speech, no pauses.**
   - Record 10 voice notes spoken without stopping and 10 with pauses.
   - Compare item-split accuracy, ours versus Instamart.
2. **Self-corrections and fillers** ("2 kg, no, 1 kg", "umm").
3. **Same list in both apps.**
   - Instamart takes only live speech, so play 5 recorded voice notes into "Say it" from a second phone.
   - Give the same files to our tool.
   - Compare correct items, time to cart and edits needed.
   - For handwritten lists, the baseline is retyping into "Write it".

## Timeline

- The PRD holds the Day 1–10 checklist.
- **Day 1:** survey, and collect real list photos and voice notes.
- **Day 5:** connect Variant B to the demo UI and set the first confidence threshold.
- **Day 8:** error analysis; fix the top 2 failure types; lock the launch threshold.
- **If the schedule slips:** drop Variant A first, then in-app voice recording. Never drop voice-file upload, the golden set or the error analysis.

## Open items and offered next steps

- [x] FR2 (voice upload) is P0 (PRD v1.2).
- [ ] Add the input-metrics driver tree and levers table to the PRD's Success metrics section.
- [ ] Add the "wanted product" label to the golden set in the PRD's Evaluation plan.
- [ ] Build the demo UI. It's possible as a claude.ai artifact:
  - photo upload sent to the model with images enabled
  - voice through dictation, plus file upload
  - sample lists with pre-run fallbacks
  - a pipeline progress strip, the review screen and a stats bar
- [ ] Update canvas Project 8 to the 10-day plan and mark it as chosen.
- [ ] Draft the WhatsApp message asking friends and family for list photos and voice notes.
- [ ] Answer: do Zepto or Blinkit have list-to-cart? Does any app accept a handwritten photo?

## Presentation reminder

- **When the user starts on the deck or presentation (Day 10, or whenever they mention slides), remind them to go through the PRD's Presentation ideas tab point by point** (it holds the evidence, the ₹2 justification, "the feature pays for itself", the competitor table and demo ideas). The To-do tab has a matching "Later" item. Keep adding points there as findings come up.

## Billing reminder

- **Status (Day 5):** the user added ₹500 to the Gemini key (Day 3) and set a **₹400 monthly budget alert** in Google Cloud (Day 5). It only emails; it does not cap spending. Sarvam: ₹90 left of the ₹100 credit before the bake-off (Day 5, dashboard); the user checks the balance on the Sarvam dashboard (no API for it).
- **When the user sets up Gemini billing (or says billing is on, or before the Day 4–7 bake-off), remind them to:**
  1. Set a **₹500 budget** in console.cloud.google.com → Billing → Budgets & alerts, with email alerts at 50%, 90% and 100%. Expected project cost is about ₹300. The budget only emails; it does not stop spending.
  2. Optionally cap spending for real: APIs & Services → Generative Language API → Quotas, daily requests about 300 (raise it on bake-off and user-test days).

## Working preferences

- Work log = **short highlights only** (the user: "need just highlights of things done so that i can go back if required"). One brief row per real milestone, result or decision (Step | Highlight | Evidence). No rows for reminders, follow-ups or housekeeping; merge related items into one row. **No dates.**
- **Version every meaningful PRD change.** After a set of PRD edits, add a new top row to the Version history tab: next version number, the main tab's rev after the edits, what changed, and why. To pivot back, read the main tab at that rev (`view` + `atRev`) and re-insert the section, or `restore` the whole tab if nothing else changed since.
- Keep the PRD as the single source of truth. When a decision changes, update every section it touches (TL;DR, journey, stories, pipeline, FRs, metrics, risks, open questions), not just one.
- Ask before building the demo UI or changing the canvas.
