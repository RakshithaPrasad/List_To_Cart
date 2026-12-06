# PRD: Handwritten & Voice List to Cart

Dec 2, 2026 · @Rakshitha

## TL;DR

List to Cart turns a photo of a handwritten grocery list, or a WhatsApp-style voice note, into a cart ready for review in under 30 seconds. A multimodal model reads each line, works out the product and quantity, and matches it to in-stock catalog items. Nothing is added to the cart automatically: a list says "atta" or "milk", not the brand, pack size or price the household wants. So for every line the app recommends a top pick (the usual brand from past orders, else the best-value in-stock option) with 2 alternatives, and the user confirms the whole cart in one tap. Lines it is unsure about ("thoda dhania", an unreadable word) are flagged at the top.

The MVP is a 10-day capstone. It compares three approaches (rules; one large model that reads the photo or voice note directly; OCR and speech-to-text feeding a small model) on accuracy, cost and latency against a hand-labelled golden set, and sets a launch threshold before anything ships.

## Problem and evidence

Many Indian households still keep the grocery list on paper or say it out loud, but quick-commerce apps only accept items one search at a time. Someone has to retype every line, guess what vague quantities mean, and call back to ask which brand.

- **Retyping is slow:** a 15-item list means 15 searches, 15 product picks and 15 quantity choices.
- **Lists are messy:** mixed scripts (Kannada, Hindi, English), regional names (jeera, dahi, besan), vague quantities ("thoda", "2 packet", "bada wala").
- **Errors cost money and trust:** a missed item means a second order and delivery fee; a wrong brand or 10x quantity means a return or a complaint.

**Evidence to collect on Day 1** (assumptions until validated):

- [ ] Ask 15–20 people: how is your household's grocery list made (paper, voice, WhatsApp text, in the app)?
- [ ] Time 3 people retyping a real 15-item list into a quick-commerce app.
- [ ] Check Zepto, Blinkit and Instamart for an existing "upload list" or "order from photo" feature, and note how it works if one exists.

**What exists (competitor check):** Instamart has a "Share your shopping list" sheet with two options: **Say it** (live speech-to-text inside the app) and **Write it** (type the list). There is no way to upload a photo of a handwritten list or a recorded voice note, so a list from a cook or a parent still has to be retyped or read aloud again. Its voice input also breaks on natural speech: a rule expects a pause of a few seconds between items. Tested on Day 3: with pauses, Say it splits items correctly; said continuously ("milk chips ice cream"), the whole run becomes one item matched to a single product (milk or ice cream), and the rest of the list is lost. Two recorded voice notes played into it (a noisy Kannada-English note and a fast English one) gave "Sorry, I didn't get that": 0/8 items each, against 8/8 for Gemini on both.

&#91;image: Instamart's Share your shopping list sheet: Say it and Write it, no upload option\]

**Gaps we own:** (1) a photo of a handwritten list, (2) a forwarded voice note, recorded by someone else, (3) items split by meaning, not by pauses.

**Other apps (checked on Day 3):** Zepto has only a text search box; its mic is the phone keyboard's dictation. Blinkit's mic opens Google speech recognition for one search query, so a whole list can't be said. FirstClub is the most list-first: a typed "Add items to your list" box with suggestions and curated lists (Daily essentials, Fresh vegetables, Fresh fruits) added with one tap, but typed or tapped only. This shows the list habit is real, while all three gaps still hold.

|  | Instamart | Zepto | Blinkit | FirstClub | List to Cart |
| --- | --- | --- | --- | --- | --- |
| List feature | Yes: say or type | No | No | Yes: typed and curated | Yes |
| Photo of a handwritten list | No | No | No | No | Yes |
| Forwarded voice note | No | No | No | No | Yes |
| Whole spoken list, split by meaning | Splits by pauses | No | One search at a time | No | Yes |

## Target users and personas

The primary user is whoever places the order: a family member, or a working couple or bachelor in a Tier 1 city whose cook hands over the list. The secondary user is whoever writes or speaks the list: a parent or the cook.

| Persona | Who | Situation | What they need |
| --- | --- | --- | --- |
| Priya, the orderer (primary) | 29, working professional in Bengaluru, orders 3–4 times a week | Gets a photo of her mother's handwritten list on WhatsApp and retypes it between meetings | Cart built in seconds; only check the lines that are unclear |
| Ananya and Karthik, the working couple (primary) | Early 30s, both work full time in Bengaluru, a cook comes every day | The cook writes what's running out on the fridge whiteboard or a paper slip; one of them photographs it and orders later | Order straight from the fridge photo; no calls to the cook to decode a word |
| Arjun, the bachelor with a cook (primary) | 26, shares a flat in a Tier 1 city, a cook comes on weekday evenings | The cook tells him the list at the door or sends a voice note in Kannada or Hindi | Turn the cook's voice note into a cart; vague amounts ("thoda", "half kilo wala") handled sensibly |
| Lakshmi, the parent list-writer (secondary) | 58, writes lists in Kannada and English, not comfortable searching in apps | Writes the list on paper or sends a voice note | Her words understood as written, including local names and "thoda" |
| Manjula, the cook (secondary) | 40s, cooks for 3–4 households, writes phonetically in Kannada or Hindi | Writes items as she says them ("kotmbri", "tomoto") or speaks the list in a hurry between houses | Her list ordered correctly without having to repeat or explain it |
| Ravi, the busy parent | 38, orders while commuting | Speaks the list as a voice note | Hands-free input, right brands from past orders |

## Goals and non-goals

The MVP proves one thing: a model can turn a real handwritten or spoken list into the right product choices faster than retyping, while the user stays in control of every item that goes into the cart.

**Goals (MVP)**

1. Accept a list as a photo (handwritten or printed) or a voice note.
2. Support Kannada, Hindi and English, including mixed-script lists.
3. Match lines to a catalog of about 1,400 items (about 450 products, each in several pack sizes) across 12 categories: dairy, vegetables, green leafy vegetables, staples, masalas, household, eggs, meat & fish (added because real lists include them), plant-based (tofu, which is not dairy), dry fruits & seeds, fruits (a common quick-commerce order), and snacks & drinks and personal care (health drinks, biscuits, bath soap, seen on real lists).
4. Ask the user about unclear lines instead of guessing.
5. Measure accuracy, cost and latency for 3 approaches and set a launch threshold.

**Non-goals (out of scope for MVP)**

- Payments, delivery or a real store integration (the cart is the end of the flow).
- Fine-tuning a model (planned once confirmed line-to-product pairs exist; see Flywheel under Solution).
- Full catalog coverage, fruits and meat, or languages beyond the three above.
- Personal recommendations beyond simple brand preference from past orders.

## User journey and user stories

The happy path takes four steps and under 30 seconds.

1. Priya taps **Add list** and uploads the photo of her mother's list (or records a voice note).
2. The app shows progress: Reading list → Understanding lines → Matching products → Picking recommendations.
3. **A review screen appears** (the cart is still empty). Each line shows the recommended product with brand, pack size and price, plus 2 alternatives. Unclear lines sit at the top under Check these.
4. Priya swaps a brand or pack size where needed, picks an option for each flagged line, adjusts quantities, taps Add all to cart, and checks out.

**User stories**

- As an orderer, I want to upload a photo of a handwritten list so that I don't retype every item.
- As an orderer, I want unclear lines flagged with a best guess so that I only check what needs checking.
- As an orderer, I want a recommended brand and pack size for each line (my usual one first, with 2 alternatives and prices) so that I can pick the right product without searching.
- As an orderer, I want to either record the list in the app or upload a voice message someone sent me (for example, my cook's WhatsApp voice note), the same way I upload a photo, so that the cart is built from it without retyping.
- As an orderer, I want to see which written line each cart item came from so that I can spot mistakes quickly.
- As an orderer, I want to edit or remove any item before checkout so that nothing is ordered without my say.

## Solution and AI approach

The pipeline has five stages. The model recommends; the person decides. Nothing goes into the cart until the user confirms it.

1. **Read:** a multimodal model transcribes the photo; speech-to-text transcribes the voice note. Output: one text line per item, in the original script. Variants B and C (see Experiment plan) run this stage differently: B gives the photo or audio straight to a large model, while C uses OCR or speech-to-text and hands the text to a small model for the later stages.
2. **Understand:** an LLM parses each line into product, quantity, unit and preference ("2 packet dahi" → curd, 2, packet, no brand).
3. **Match:** retrieval over the catalog finds the in-stock products that fit each line. Each line gets a confidence score for how sure the model is about what was meant. How: every catalog item carries its regional names (curd: dahi, mosaru); each line is searched by keyword and by meaning, out-of-stock items are dropped, and the model picks from the top 5–10 candidates by catalog ID only, so it cannot invent products. The confidence score combines three signals we can check (an unclear reading, a vague item or quantity, and how far the best match leads the next one) rather than the model's own guess, and is tested against the golden set on Day 8.
4. **Recommend:** rank a top pick and 2 alternatives per line. A quantity on the list means exactly that: only packs that add up to it are offered ("1 kg" gets 1 × 1 kg or 2 × 500 g, never a 5 kg pack), ranked by the household's past item and brand, then popular in-stock options, then best value. If no pack adds up, the nearest size is shown and the line goes to Check these. With no quantity, the usual pack is pre-selected and other sizes are offered as the alternatives, so the user chooses without being asked. Each pick shows brand, size, price and the reason ("you ordered this last time").
5. **Confirm (human in the loop):** every line appears on one review screen with its top pick pre-selected; the user swaps what they want and adds everything with one tap. Low-confidence lines are highlighted at the top and need an explicit choice. Why not auto-add, even when accuracy is high: reading "atta" correctly is not the same as picking the brand, pack size and price this household wants.

&#91;embedded content: List to Cart pipeline · 5 stages, user confirms every line\]

The confidence score decides how a line is shown, not whether it is added: confident lines arrive with the top pick pre-selected, unclear lines are highlighted for a choice. Every pick the user keeps or swaps becomes labelled data.

**Why AI, not rules:** every list is different. Handwriting, mixed scripts, regional names and vague quantities would need a dictionary per language and spelling, and rules still could not read handwriting or pick a sensible default for "thoda".

**Flywheel:** every confirmed or corrected line becomes a labelled (written line → product) pair. More lists → better reading of local handwriting and vague quantities → fewer lines to check → faster checkout → more lists. Once a few thousand pairs exist, fine-tuning a small model becomes worth testing.

Next step after the MVP: smarter recommendations. Learn from which picks users keep or swap to add household-level preferences ("always 1 kg, never 500 g"), substitutes when the usual brand is out of stock, and current offers. Brand handling (a few households write brands, e.g. "Red label", "Fortune", "Ganesha shavige"): put the written brand first, say "\<brand> not found, other brands shown" when the store doesn't carry it, and learn each household's brands from the feedback loop. The MVP keeps recommendations simple: past orders, then popularity, then price. In the MVP a brand on the list only has to lead to the right product (Red label → tea), and brand is not scored; the bake-off reports it on the side (named brand shown: x of 13 lines).

## Functional requirements

P0 items are required for the demo; P1 items are nice to have if time allows.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR1 | Upload a photo (JPG/PNG) of a handwritten or printed list | P0 |
| FR2 | Voice input two ways: record in the app, or upload a voice message file (e.g. a forwarded WhatsApp voice note: .opus, .m4a, .mp3). Both build the cart the same way as a photo; show the transcript | P0 |
| FR3 | Parse each line into product, quantity, unit, brand preference | P0 |
| FR4 | Match each line to an in-stock catalog item; use past orders for brand | P0 |
| FR5 | Give each line a confidence score (0–1) | P0 |
| FR6 | Recommend a top pick + 2 alternatives per line; show brand, size, price and the reason for the pick. A quantity on the list is exact: offer only packs that add up to it (past brand first, then popular, then best value); if none does, show the nearest size and flag the line. With no quantity, pre-select the usual pack and offer other sizes | P0 |
| FR7 | Review screen: top pick pre-selected for every line; lines below the confidence threshold (starting value 0.8, tuned on Day 8) sit at the top under "Check these" and need an explicit choice. Nothing enters the cart until the user taps Add all to cart | P0 |
| FR8 | Mark unreadable lines "Couldn't read" and let the user type them | P0 |
| FR9 | Show the original written line next to each cart item | P0 |
| FR10 | Let the user change quantity, swap product or remove any item | P0 |
| FR11 | Default a vague quantity ("thoda", "2 packet") to a stated rule and always flag it. A missing quantity is not asked back: the usual pack is pre-selected, with other sizes as alternatives (see FR6) | P0 |
| FR12 | Show run stats: lines read, % top picks kept, lines to check, time taken | P1 |
| FR13 | Remove names, phone numbers and addresses from the transcript before matching | P0 |
| FR14 | Show an item that is not in the catalog as "Not available in this store" with its original text; let the user search for it or skip it. A close item appears only as a suggestion, never pre-selected | P0 |

**Non-functional:** end-to-end time under 30 seconds for a 15-line list (p95); cost under ₹2 per list on the chosen model.

**Why ₹2 per list:** about 0.4% of an average quick-commerce basket of about ₹500, and under 10% of Blinkit's roughly ₹28 profit (contribution) per order. Instamart (about −₹7) and Zepto (about −₹59 adjusted EBITDA) still lose money per order, so the cost has to stay small. These are analyst estimates, not company-confirmed figures ([MediaNama](https://www.medianama.com/2026/10/223-blinkit-instamart-order-numbers-profitability-gap/), [Datumintell](https://daily.datumintell.com/daily-content/issues/2026-06-11-quick-commerce-zepto-blinkit-instamart.html)). The feature can pay for itself: a 15-line list is likely a bigger-than-average basket, and an uploaded list is not abandoned halfway the way retyping can be, so even a small rise in order value or completed orders covers ₹0.5–2.

## Success metrics

We ship only if line accuracy is at least 85% and the product the user wants is among the 3 shown for at least 90% of lines.

**North star:** % of uploaded lists that become a cart with no retyping.

| Metric | Type | Definition | Launch threshold |
| --- | --- | --- | --- |
| Line accuracy | Primary | Lines with correct product and quantity ÷ all lines | ≥ 85% |
| Top-3 hit rate | Guardrail | Lines where the wanted product is among the 3 shown ÷ all lines | ≥ 90% |
| Top-pick acceptance | Outcome | Lines added with the pre-selected pick, no swap ÷ all lines | Report; aim for ≥ 70% |
| Ask-back rate | Guardrail | Lines sent to "Check these" ÷ all lines | ≤ 20% |
| Unreadable rate | Diagnostic | Lines marked "Couldn't read" ÷ all lines | Track only |
| Not-in-catalog rate | Diagnostic | Lines whose item the store doesn't sell ÷ all lines (measures catalog coverage, not model quality) | Track only |
| Time to cart (p95) | Guardrail | Upload to cart shown, 15-line list | < 30 s |
| Cost per list | Guardrail | Model spend for one 15-line list | < ₹2 |
| Time saved | Outcome | Retyping time minus tool time, in the user test | Report the median |

Top-3 hit rate matters more than top-pick acceptance: a swap costs one tap, but if the right product isn't shown at all the user has to search, which is the retyping we set out to remove. Top-pick acceptance tells us how good the ranking is.

## Evaluation plan

Every variant is scored on the same hand-labelled golden set before any user sees it.

**Golden set:** 20 handwritten lists and 10 voice notes, about 250 lines in total. Each line is labelled with:

- the correct catalog product (or "not in catalog")
- the correct quantity and unit
- whether the app should ask back (yes / no) and why

Include deliberate edge cases: messy handwriting, Kannada and Hindi script, regional names, vague quantities, crossed-out items, and items not in the catalog.

**Scoring:**

1. **Exact scoring** (script): product match, quantity match, ask-back decision. No judge needed. A "not in catalog" line is correct only if the app flags it as unavailable (forcing a match is wrong); these lines are left out of the top-3 hit rate, since there is no right product to show.
2. **LLM-as-judge** for the wording of ask-back questions (clear, polite, one tap to answer). Rubric: 1–3 on clarity and on correctness of the best guess.
3. **Judge agreement:** label 50 ask-back questions yourself, compare with the judge, and compute Cohen's Kappa. Trust the judge only if Kappa ≥ 0.6; otherwise tighten the rubric and re-run.

**Error analysis (Day 8):** read every failure, tag it (handwriting, script, vague quantity, wrong brand, not in catalog, transcription error), count the tags, and fix the top 2 before re-running.

## Experiment plan

The MVP runs an offline A/B/C test on the golden set and a small user test; a live A/B test is designed but not run.

**Offline A/B/C (Day 7)**

| Variant | How it works | What it tests | Hypothesis |
| --- | --- | --- | --- |
| A: Rules | OCR (photo) or speech-to-text (voice), then fuzzy keyword match per line; no LLM | Baseline: what you get without an LLM | Cheapest and fastest; weakest on vague quantities and regional names |
| B: One large model | The photo or voice note goes straight to one large multimodal model that reads, parses and matches against the catalog | Best quality at the highest cost | Most accurate, because it sees the original handwriting; likely above the ₹2 per list target |
| C: Cascade | OCR (photo) or speech-to-text (voice), then a small LLM parses, matches and recommends | Is a chain of cheaper specialist models good enough? | Far cheaper and faster than B; accuracy limited by OCR on handwritten Kannada and Hindi, since the small model never sees the original |
| C-local: IndicOCR on the Mac (planned) | Same as C, but photos are read by IndicOCR, an open model (Bodhan AI + AI4Bharat) running on the Mac instead of Sarvam OCR; voice notes still use Saaras v4 | Can a free, local OCR replace paid OCR? | No OCR bill (runs on the Mac). Its published handwriting score is higher than Sarvam Vision's (66.7 vs 55.4). Joins the bake-off only if a trial on tuning photos works; offering it as a hosted service needs a licence sign-off |

&#91;embedded content: the variants side by side · 5 steps, 3 variants + 1 planned\]

Only in Variant B does one AI call do two steps (Read and Understand together). A and C share the same Read output, so A against C shows what the AI adds in Understand and Match. Recommend and Confirm are the same code for every variant, so any difference in results comes from steps 1 to 3.

Report each variant on line accuracy, top-3 hit rate, top-pick acceptance, ask-back rate, transcription accuracy, tokens, cost per list and p50/p95 latency. Recommend one, or a routing rule (cascade first, large model for low-confidence lines).

**Expected cost per list (estimate before the bake-off):** built from published prices; the run log replaces these with measured numbers on Day 7.

| Variant | Photo of a 15-line list | Voice note (\~20 s) | Main cost |
| --- | --- | --- | --- |
| A: rules | ≈ ₹0.50 | ≈ ₹0.17 | Sarvam OCR (₹0.5 a page) or speech-to-text (₹30 an hour); matching runs locally |
| C: cascade | ≈ ₹0.55–0.65 | ≈ ₹0.20–0.35 | Read step, plus Sarvam-105B at ₹0.03–0.15 a list |
| B: one large model | ≈ ₹1.0–2.4 | ≈ ₹1.0–2.4 | Gemini 4 Hydrogen ($1.50 in / $7.50 out per 1M tokens); its thinking is billed as output |

Assumptions: ₹88 to the dollar; meaning search adds about ₹0.003 a list; Gemini image and audio priced like text (no separate rate found); Sarvam-105B's published price ranges from ₹4/₹16 to ₹29/₹73 per 1M tokens (in/out). Risk: Variant B can exceed the ₹2 budget when it thinks at length, so its thinking level is a setting to test. Sources: [Sarvam pricing](https://docs.sarvam.ai/api/pricing), [Sarvam changelog](https://docs.sarvam.ai/changelog/2026/8/18), [Gemini 4 Hydrogen pricing](https://docs.litellm.ai/blog/gemini-4-hydrogen).

**Run log:** every run writes one row per stage, so cost and errors can be traced to the stage that caused them. Fields: variant, list id, input type (photo or voice), language, stage (read, understand, match, recommend), model, input tokens, output tokens, latency (ms), cost (₹), output, correct against the golden label (yes or no), and an error tag when wrong. A summary table with one row per variant goes into this PRD after Day 7.

**User test (Day 9):** 8–10 people build the same 15-item cart twice, once by retyping and once with the tool, in random order. Record time taken and errors, and ask which they would use again.

**Online A/B design (not run in MVP)**

- **Hypothesis:** offering "Add list from photo or voice" increases the share of list-based orders that are completed in one order.
- **Control:** current search-only flow. **Treatment:** search + list upload entry point.
- **Primary metric:** orders completed without a second top-up order within 24 hours.
- **Guardrails:** return and complaint rate on list-built items, average time to checkout, support contacts.
- **Unit and duration:** randomise by user; run for 2 weeks to cover weekly shopping cycles. Size the sample from the baseline rate and the smallest lift worth shipping (for example, a 2-point lift).

## Risks, privacy and responsible AI

The biggest risk is a wrong item or quantity added without the user noticing; every mitigation below aims at that.

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Wrong brand, pack size or 10x quantity pre-selected and not noticed at review | Returns, refunds, lost trust | Nothing is auto-added; review screen shows brand, size and price per line; show the source line next to each item; cap quantities at a sensible max per item |
| Model invents a product not in the catalog | Broken cart | Match only against catalog IDs; anything else becomes "not in catalog" |
| Poor accuracy on some handwriting or scripts | Some users excluded | Report accuracy by script and by writer; collect lists from older and younger writers |
| Personal data in photos and voice notes (names, phone numbers, addresses) | Privacy breach; DPDP Act duties | Collect with consent; remove personal details before matching; don't keep images after processing; state the purpose to the user |
| Brand bias toward expensive or sponsored items | Higher basket, lower trust | Default to the user's past brand, else the cheapest in-stock match; log the reason for each pick |
| Small, synthetic-feeling golden set | Numbers don't generalise | Use real lists from real people; say the sample size on every result slide |
| Demo fails live | Bad presentation | Keep 3 pre-run sample lists with saved results as a fallback |
| OCR or speech-to-text misreads a line in the cascade (Variant C) | Wrong product; the small model can't recover what it never saw | Log each stage separately to find where errors start; report transcription accuracy by script; send low-confidence lines to the large model |

## Data, dependencies and assumptions

All data is public or collected with consent; the only hard dependency is getting real lists by Day 2.

**Data**

| Source | Use | Notes |
| --- | --- | --- |
| Real handwritten lists (20) and voice notes (10, required now that voice upload is P0) from friends and family | Golden set, demo | Collect with consent; remove personal details |
| BigBasket product dataset (Kaggle) | Catalog of about 450 products in several pack sizes each (about 1,400 items) across 12 categories, chosen from common grocery items plus the items on half of the collected lists. The other half stays unseen until testing, so the not-in-catalog rate is honest (no data leakage). Built: 1,413 items, 170 product types, up to 3 products each, and each product sold in 2–5 pack sizes (for example 250 g, 500 g, 1 kg, 2 kg, 5 kg for dals and flours), so a quantity on the list usually has an exact pack (data/catalog.csv). Leafy greens (coriander, curry leaves, mint, spinach, methi, spring onion, amaranthus) are sold by the bunch, as households write them ("ondu kattu", "ek gaddi"); a bunch has a usual weight (50–250 g), so "100 g coriander" still finds one bunch. Prices were sanity-checked against typical Bengaluru prices (Nandini toned milk 500 ml ₹26). Fruits are the tenth category (16 types, such as banana, apple, mango and avocado), added because they are a common quick-commerce order. Health drinks, biscuits, bath soap and candles were added because they appear on tuning-half lists; items seen only on test-half lists (penne pasta, nutmeg, muesli, bhujia, dosa batter and others) stay out, so the not-in-catalog rate stays honest. Names and brands come from BigBasket; pack sizes, prices and stock (64 items out of stock) are simulated, since the dataset has no pack sizes. 14 products were added by hand because the dataset has no plain fresh milk, no chicken at all (fresh fish and mutton are there), fresh green peas, Italian basil, matchboxes, mosquito coils or the best-known cockroach gel and chalk. Dairy includes buttermilk, lassi and cream; regional names include dudh (milk), chaas and majjige (buttermilk) and clarified butter (ghee) | Prices and stock are simulated for the demo |
| Simulated past orders (two household profiles, 28 orders: data/past\_orders.csv) | Brand preference | For example: usually buys Nandini curd, Aashirvaad atta |

**Dependencies**

- For B: a large multimodal LLM API (one that takes audio, or speech-to-text first for voice). For A and C: an OCR service that reads handwriting in Kannada, Hindi and English, and a speech-to-text service for Indian languages. For C: a small LLM API.
- A notebook (Colab or local Python) for the eval scripts.
- The demo UI (built as a web page).

**Assumptions to validate**

- Enough households use paper or voice lists to matter (Day 1 survey). Validated: 30 households surveyed (family, friends and colleagues across cities). 25 of 30 (83%) keep the list on paper or as a voice note: 15 on paper (8 handwritten by the cook, 7 on their own notepad) and 10 as voice notes (4 from the cook, 6 from a parent at the weekend). Only 5 type it in a phone notes app. In 18 of 30 (60%) someone else writes or says the list (12 cooks, 6 parents), which set the primary persona.
- Users accept checking 1 in 5 lines if the rest is instant.
- No major app already does this well (Day 1 competitor check). Done for Instamart: it takes live speech and typed lists only, has no photo or voice-file upload, and splits items by pauses. Zepto and Blinkit are still to check.

## Timeline

Ten working days at 5–6 hours each; Days 6–8 (evals and comparison) are protected even if the UI stays basic.

- [ ] **Day 1:** Finish this PRD. Message 15–20 people for list photos and voice notes. Run the survey and competitor check.
- [ ] **Day 2:** Build the 150-item catalog from the BigBasket dataset. Set up OCR and speech-to-text (shared by Variants A and C); build Variant A (rules).
- [ ] **Day 3:** Label the golden set (about 250 lines).
- [ ] **Day 4:** Build Variants B (one large model) and C (OCR or speech-to-text, then a small model) in a notebook; run both on the golden set with the run log on.
- [ ] **Day 5:** Connect Variant B to the demo UI; set the first confidence threshold.
- [ ] **Day 6:** Exact-scoring script; LLM judge for ask-back wording; Cohen's Kappa on 50 lines.
- [ ] **Day 7:** Offline A/B/C: compare A, B and C from the run log on accuracy, tokens, cost and latency.
- [ ] **Day 8:** Error analysis; fix the top 2 failure types; re-run; lock the launch threshold.
- [ ] **Day 9:** User test with 8–10 people; write the risk slide and online A/B design.
- [ ] **Day 10:** Build the 10-minute deck; rehearse 3 times.

**If the schedule slips:** drop Variant A first (B against C is still a real comparison), then in-app voice recording (keep voice-file upload). Never drop voice-file upload, the golden set or the error analysis.

## Things to test after build

These come from gaps seen in existing apps; each one is a head-to-head test against Instamart's voice cart.

- [ ] **Continuous speech, no pauses:** speak a 10–15 item list without stopping between items. Does our pipeline split it into the right items? Instamart needs a pause of a few seconds between items. Record 10 voice notes spoken continuously and 10 with pauses; compare item-split accuracy for both apps.
- [ ] **Self-corrections and fillers:** "2 kilo atta… no, 1 kilo", "umm, and some dhania". Is only the corrected item added?
- [ ] **Same list, both apps:** Instamart only takes live speech, so play each of 5 recorded voice notes aloud into its Say it button from a second phone, and give the same files to our tool. Compare items correct, time to cart and edits needed. For handwritten lists, the baseline is retyping the list into Write it.

## Open questions

- [x] Instamart has voice and text cart building. Do Zepto or Blinkit have it, and does any app accept a photo of a handwritten list? Answered on Day 3: no. Zepto and Blinkit have single-query search only; FirstClub has a typed list; none accepts a photo or a voice note (see Problem and evidence).
- [ ] What should "thoda", "2 packet" and "bada wala" default to, per category?
- [ ] What confidence threshold decides which lines go under Check these, keeping that to ≤ 20% of lines without missing real mistakes?
- [ ] Which models to use: the large model for B (it needs audio input, or speech-to-text first), and the OCR, speech-to-text and small model for C, given Indian-language handwriting and speech and the cost and latency targets?
- [x] How should a line for an item not in the catalog be shown? Decided in v1.4: see FR14.
- [ ] When is the presentation, and is a live demo allowed?
