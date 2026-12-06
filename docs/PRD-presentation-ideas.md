# Things to add in the presentation

Points, evidence and demo moments collected while building, for the 10-minute talk. Add new ones as they come up; tick them once they are on a slide.

## Problem

- [ ] **The problem is real:** 25 of 30 households (83%) get their grocery list on paper or as a voice note; in 18 of 30 (60%) someone else (a cook, a parent) writes or says it. Evidence: Day 1 survey.
- [ ] **The list habit is real:** FirstClub built a whole list feature (typed lists and curated "Add all" lists). But it assumes the shopper types the list, which misses the cook and the parent. Screenshot: data/competitor-check/firstclub-list.png.

## Competitors

- [ ] **Comparison table:** Instamart, Zepto, Blinkit, FirstClub and List to Cart, on photo of a handwritten list, forwarded voice note, and whole spoken list split by meaning. Only List to Cart has all three. Screenshots in data/competitor-check/.
- [ ] **Instamart Say it, hands-on:** with pauses it splits items; said continuously ("milk chips ice cream") it becomes one item and one product, and the rest of the list is silently lost. No visible reason for which product it picks.
- [ ] **Head-to-head on real voice notes:** Instamart 0/8 on both ("Sorry, I didn't get that"); Gemini 8/8 on both, including the run-on "olive oil 500 ml peanut butter 1 box".
- [ ] **Demo moment:** a 10-second screen recording of Instamart turning "milk chips ice cream" into one product, next to List to Cart showing 3 lines.
- [ ] **Demo moment, a cancelled item:** in voice note V08 the speaker says "sakkare" (sugar), then "sakkare beda" (no sugar). Gemini understood it and left sugar out (11 items, no sugar). Splitting by pauses, as Instamart does, would probably keep sugar as an item. Not yet tested in Instamart; Variant A (which splits the same way) is checked in the bake-off. Evidence: data/labels/labelling\_findings.md, test 10.

## How it works

- [ ] **Two models, two jobs in Variant C:** step 1 reads (OCR or speech-to-text), step 2 understands (a small language model). Variant B does both in one model.
- [ ] **Works in any Indian language, no setup:** the user never picks a language; the tools detect it, and lists are usually mixed (Kannada, Hindi, English).
- [ ] **Nothing is added automatically:** reading "atta" correctly is not the same as picking the brand, pack and price the household wants.

## Product decisions

- [ ] **"1 kg means 1 kg":** a quantity on the list is exact, so only packs that add up to it are offered, never a 5 kg pack. If none does, the nearest size is shown and the line is flagged. Reason: don't spoil the customer journey.
- [ ] **Missing quantities are common, so don't ask back:** 4 of 7 lines in test 1 had no quantity. Asking would make the ask-back rate 57%. Instead the usual pack is pre-selected and other sizes are offered.
- [ ] **Flagged errors beat silent ones:** Gemini flagged its only miss as unsure (it lands in Check these); Sarvam's misses went through silently. A silent wrong item reaches the cart.

## Results and trade-offs

- [ ] **Accuracy:** Gemini 30/31 products on the first 4 lists; the Sarvam cascade 28/31; after Match, 29/31 with 13% of lines in Check these (under the 20% limit).
- [ ] **Speed and cost:** the Sarvam cascade takes about 2 s per list and about ₹0.01 to parse, against 8–57 s for Gemini. The OCR (about ₹0.5 a photo) is most of the cost.
- [ ] **Kannada script is the weak spot:** Gemini took 57 s on it; Sarvam's OCR turned it into Telugu script and misread rice flour as "akka baruvu" with no flag. Supports a routing rule: cheap cascade for English-letter lists, Gemini for Kannada-script or unclear lines.
- [ ] **The catalog's local names rescue parse misses:** Sarvam left "sakkare" untranslated, but Match still found sugar through the catalog's also-called names.
- [ ] **Search by meaning, not just spelling:** a before/after table of 31 tricky words. Spelling only found 18 of 27 store items; adding meaning search found 26. Indian-script words (पनीर, ಪನೀರ್, दही) went from 0/7 to 7/7, while toothpaste and biscuits correctly stay "not available". Answers the question "what if someone writes panir?". Evidence: data/experiments/test07-meaning-search/.
- [ ] **Why the ₹2-per-list budget:** ₹2 is about 0.4% of an average ₹500 quick-commerce basket, but about 7% of Blinkit's roughly ₹28 profit per order, and Instamart and Zepto still lose money per order. So cost is a real constraint, not a rounding error. Variant C measured about ₹0.5 a list. Say the figures are analyst estimates (MediaNama, Datumintell; in the PRD).
- [ ] **The feature pays for itself:** a 15-line list is likely a bigger-than-average basket, and an uploaded list isn't abandoned halfway the way retyping can be. Even a small rise in order value or completed orders covers ₹0.5–2 per list.
- [ ] **Expected against actual cost:** before the bake-off, A was estimated at ≈ ₹0.50 a photo and ₹0.17 a voice note, C at ₹0.55–0.65 and ₹0.20–0.35, and B at ₹1.0–2.4 (its thinking tokens can break the ₹2 budget). Show the estimate next to the Day 7 measured numbers. The PRD's Experiment plan has the table.

## Evaluation rigour

- [ ] **Friendly test vs honest test:** the prompts contained words from the first 4 lists, so those scores are flattering. Lists are split into a tuning half and an unseen test half, and only the test half is reported.
- [ ] **Variant A as the baseline:** rules only, no language model. A against C shows exactly what the language model adds, and A splits voice like Instamart (on pauses), so it tests gap 3 directly.
- [ ] **Cost-conscious model choice:** tested Sarvam (already paid for) before paying to test Claude Haiku; Sarvam 30B was retired mid-project, a real model-churn risk to mention.
