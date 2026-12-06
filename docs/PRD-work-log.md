# Work log

Highlights of what I've done, latest first.

| Step | Highlight | Evidence |
| --- | --- | --- |
| Bake-off trial (P07 + V08) | All 3 variants ran end to end with no failures. Long voice notes work via Sarvam batch speech-to-text (60 s note in 8 s, ₹0.49). Line accuracy on 2 lists: A 35%, B 89%, C 63% (too few lists to compare). Cost per list: A ₹0.50, B ₹1.84, C ₹0.57. Scorer fixed: bare counts ("one candle" = 1 piece), p50, and Kannada-script vs English-letter line pairing. | data/bakeoff/trial1-P07-V08/score/summary.md; data/experiments/test08-sarvam-batch-stt/ |
| Day 3: first labelling and split | 28 lists (11 edge cases) split half and half per group and pre-filled by Gemini (346 lines, about ₹1 a list) in a Google Sheet. Catalog grown to 1,397 items (several pack sizes per product, plus fruits). Gemini free tier: only 20 calls a day. | Labelling Google Sheet; data/lists/index.csv; data/catalog.csv |
| Day 3: labelling tool | Built: Gemini pre-fills every line, Match fills the product type, the user only checks. On the 4 tested lists: 31/31 right, 4–8 s and about ₹0.5–0.7 a list. | scripts/make\_labelling\_sheet.py; data/labels/labelling\_sheet.csv |
| Day 3: meaning search in Match | Added Gemini embeddings to Match. On 31 tricky words: right product 18 → 26 of 27; Indian-script words 0/7 → 7/7 (पनीर, ಪನೀರ್ → paneer). Variant A keeps spelling only. | data/experiments/test07-meaning-search/ |
| Day 3: competitors | Zepto and Blinkit: single-item search only. FirstClub: typed lists only. Instamart Say it: continuous speech becomes one item; 2 real voice notes got 0/8 (Gemini 8/8). All 3 gaps hold. | data/competitor-check/ |
| Day 3: decisions | Quantity rule: "1 kg" means exactly 1 kg; no quantity means the usual pack plus other sizes. Keep Variant A as the no-LLM baseline. | PRD v1.14 |
| Day 3: Match and Recommend | Built (no LLM). 29/31 lines right; 13% go to Check these. | scripts/match\_recommend.py |
| Day 3: test 6, Variant C | All-Sarvam cascade: 28/31, about 2 s and ₹0.01 a list (Gemini 30/31, 8–57 s). Its misses are silent. Small model: Sarvam-105B (30B retired); a paid Haiku test is on hold. | data/experiments/test06-sarvam-cascade/ |
| Day 2: test 5, Sarvam OCR | English letters 7/7; Kannada script came out as Telugu and was misread silently. Cloud Vision on hold until the lists are in. | data/experiments/test05-sarvam-ocr/ |
| Day 2: API keys | Gemini and Sarvam set up and tested. | .env |
| Day 2: catalog | Reviewed category by category; final at 398 items, 150 types, 9 categories, 14 added by hand. | data/catalog.csv |
| Day 2: catalog source | BigBasket data from Kaggle: 27,555 products, no pack sizes; keyword search is noisy ("dahi" finds chips). | data/raw/ |
| Day 1–2: Gemini tests 1–4 | 30/31 products; the only miss (Kannada script) was flagged. 8–57 s. Missing quantities are common (4 of 7). Splits fast speech by meaning. | data/experiments/test01–test04 |
| Experiment design | B = one large model; C = OCR or speech-to-text, then a small model; log every step. | PRD v1.2 |
| Scope | Voice-note upload made P0 (10 of 30 households). | PRD v1.2 |
| Day 1: survey | 30 households: 83% paper or voice; 60% get the list from someone else. | PRD |
| Day 1: Instamart | Say it and Write it only; no upload; splits voice by pauses. | Instamart app |
| PRD | Written: 6 personas, 5-step pipeline, no auto-add, no fine-tuning, 10-day plan. | PRD |
| Project choice | Chose List to Cart; dropped Hinglish search (Zepto already has it). | Ideas canvas |
