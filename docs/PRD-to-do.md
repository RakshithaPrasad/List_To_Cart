# To-do

My open tasks, most urgent first. Tick them off as they're done; finished work goes into the Work log.

## Plan to finish by Dec 11

- [ ] **Dec 6:** step 2 tuning run; first confidence threshold; check the demo (plan Days 4–5).
- [ ] **Dec 7:** error analysis on tuning errors; fix the top 2 error types; rerun tuning; freeze (plan Day 8, moved earlier).
- [ ] **Dec 8:** test run, once: the real A/B/C comparison, into the PRD; small LLM judge + Kappa on 50 lines (plan Days 7 and 6).
- [ ] **Dec 9:** finish the demo (customer view + behind-the-scenes view); prepare the user test.
- [ ] **Dec 10:** user test with the 6 people; risk slide; online A/B write-up (plan Day 9).
- [ ] **Dec 11:** deck from the Presentation ideas tab; rehearse 3 times (plan Day 10).

What could make it slip: the user test date (swap Dec 9 and 10 if needed); your hours on Dec 7–8 (fix decisions, about 1 hour labelling 50 lines for Kappa); new ideas (they go to a "later" list, not this week).

## Today (Day 5)

- [x] You: drop the new voice notes and photos into data/lists/ (photos/, voice/, edge cases in different/).
- [x] You: download the current Labels tab as data/labels/labels\_checked.csv first, so your edits carry over.
- [x] Claude: pre-fill the new lists with the labelling tool; make labelling sheet v4 = your checked rows + the new rows.
- [x] Claude: compare your labels with Gemini's pre-fill; list every changed row without a note and ask you the reason; record them in labelling\_findings.md.
- [x] You: label the new rows, plus P07, P14–P19 and V01–V09.
- [ ] Claude: demo UI with two views: the customer's view, and a step-by-step view of what happens behind the scenes.
- [ ] Claude: feedback loop in the demo: log every swap and correction, and turn them into also-called names and past orders.
- [ ] Claude: local model trial on your Mac (IndicOCR): accuracy, latency and cost against Sarvam and Gemini, on tuning lists only.
- [x] Claude: Mermaid diagram of all variants as branches, in the PRD.

  Done as a drawn diagram (not Mermaid) under the Offline A/B/C table, with C-local.
- [x] Claude: bake-off scripts (A/B/C runner, run log, scoring); the demo shares the same pipeline code.

  Built and self-tested (no API calls). Not run on any variant yet: waiting for your go.
- [x] You: invite people for the Day 9 user test. Done: 6 people lined up.

## Now (finish Day 1)

- [ ] Keep collecting lists: target 20 photos and 10 voice notes. Ask the 4 households whose cook sends voice notes and the 6 whose mother does. Get consent from each.
- [x] Gemini billing: ₹500 added to the key (done). Still to do: usage alerts could not be set up yet. Set a ₹500 budget with email alerts at 50%, 90% and 100% (Billing → Budgets & alerts), and optionally a daily cap of about 300 requests (APIs & Services → Generative Language API → Quotas). Expected cost about ₹300.

  Done (Day 5): ₹400 monthly budget alert set in Google Cloud. It only emails; it does not stop spending.
- [x] Labelling: finish checking P07 (tuning list, 35+ lines) in the Labels tab of the labelling sheet. Then download the Labels tab as data/labels/labels\_checked.csv.
- [x] Labelling: tell Claude what you found in P08 (tuning list), so it goes into data/labels/labelling\_findings.md.
- [x] Zepto and Blinkit check: is there any list, photo or voice-list feature? Take screenshots.
- [ ] Instamart head-to-head: play fast.opus from a second phone into "Say it" and screenshot the cart it builds.
- [x] Check the exact Gemini model name in the AI Studio model picker Confirmed: "Gemini 4 Hydrogen" is the model's name in AI Studio.

## Next (Day 2)

- [x] Make a Kaggle account (Sign in with Google) and download the "BigBasket Entire Product List" CSV into Capstone\_2026/data/.
- [ ] Split the collected lists at random into a "catalog" half and a "test" half. The 4 lists already tested are seen and go in the catalog half.
- [ ] Decide the small model for Variant C: Sarvam-105B (Sarvam 30B is retired; tested in test 6: 28/31, about ₹0.01 a list) or Claude Haiku 5.5 (not tested; needs a paid Anthropic account). On hold: decide whether a paid Haiku test is worth it.
- [ ] Set up API accounts and keys: Gemini and Sarvam done and tested. Cloud Vision on hold until the lists are in (only needed if many are in Kannada or Hindi script). Small-model key still to do.
- [ ] Bake-off: 5 voice notes through Sarvam Saaras (translit and codemix) and Gemini; 5 photos through Google Vision and Sarvam Vision. Pick the winners.
- [x] Build the 150-item catalog with Claude: regional names, in-stock flags, simulated past orders. Done: first build of 169 items (data/catalog.csv), later grown to 398.
- [ ] Confirm the slip rule: if the schedule slips, drop Variant A first, then in-app voice recording.
- [x] Review the catalog (data/catalog.csv): fix any regional names that are wrong or missing (especially Kannada), and add items your lists need that aren't there.

  Done: 398 items in 9 categories, reviewed category by category, and re-imported into the Google Sheet.

## More tests (when inputs arrive)

- [ ] A cook's voice note.
- [ ] Messy handwriting.
- [ ] Kannada-only speech.
- [ ] Instamart "Say it" on 5 recorded voice notes, against our tool on the same files.

## Later

- [ ] Update Project 8 on the ideas canvas to the 10-day plan and mark it as chosen.
- [ ] Day 10: build the deck from the **Presentation ideas** tab. Go through every point there (including the ₹2 budget justification and "the feature pays for itself") and tick each one once it is on a slide.
