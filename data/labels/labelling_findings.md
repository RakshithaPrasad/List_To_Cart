# Labelling findings

Errors spotted while checking the labelling sheet (Day 3 onwards). They feed the Day 8 error analysis.

**Rule:** a finding on a **test** list is not fixed before the bake-off (no prompt, catalog or synonym change), or the test score becomes unfair. A finding on a **tuning** list may be fixed now.

## Confirmed by the user

| List | Line | Written | Pre-fill said | Correct | Split | Error type | Fix now? |
|---|---|---|---|---|---|---|---|
| P04 | 1 | Ek kilo maida | rice flour (match 0.65, Check these) | not in catalog (maida = all-purpose flour) | test | not in catalog, matched to a nearby flour | No. After the bake-off: add maida |
| P05 | 15 | Green gram - 1/2 kg | green peas (match 0.90, **ready**) | moong dal, P276 (green moong split 500 g) | test | missing synonym, **confidently wrong** | No. After the bake-off: add "green gram" as an also-called name for moong dal |
| P09 | 4, 11 | Vegetables / Fruits | broccoli (0.72) / kiwi (0.65) | a whole category, not one product: should go to Check these and ask which ones | test | generic word given a specific product | No. After the bake-off: detect category words and ask back |
| P07 | 2 | Fortune - 3 l | sunflower oil (match 0.45) | a brand that makes several cooking oils (sunflower, groundnut, coconut): treat like a category, Check these with the cooking oils shown, nothing pre-selected | tuning | brand name with no product type | Rule below (category handling); P07 is tuning, so it can be built before the bake-off |
| V08 | (said, then cancelled) | sakkare … sakkare beda | no sugar line (right) | no sugar line | tuning | none: Gemini dropped the cancelled item | Nothing to fix. Keep as a test (10 below) |
| P16 | 9 | apple - 500 gms. * 2 | apple 1000 g; picks = three different 1 kg apples | Shimla apple 500 g (P1031) x 2 | test | written pack size lost: Understand turned "500 g x 2" into 1000 g, and Recommend never offers the 500 g pack | No. After the bake-off: product rule below |
| P20 | 6 | Oil - 500ml | olive oil (match 0.98, **ready**) | category: cooking oil. Olive oil wasn't written; don't give olive oil as the only pick, show the top 3 types of oil | tuning | generic word given one specific product, confidently | Category rule below (same as P07 Fortune) |
| V11 | 19 | peanut butter | peanut butter (kept) | no line: cancelled at the end of the voice note | tuning | **cancelled item kept**: unlike V08 (sugar dropped), Gemini kept it | Row removed from the labels; test 10 |

### Not in the catalog, but the pre-fill picked a lookalike (user's reasons)

All of these should show "Not available in this store". In each one the pre-fill picked a nearby product instead. The "Correct" column gives the user's reason, in their words.

| List | Line | Written | Pre-fill said | Correct (user's reason) | Split |
|---|---|---|---|---|---|
| P04 | 5 | 1 ltr sarson ka tail | mustard seeds | not in catalog: sarson ka tel is mustard seed oil | test |
| V04 | 10 | एक लीटर सरसों का तेल | mustard seeds | not in catalog: sarson ka tel is mustard seed oil | test |
| P04 | 7 | Aadha kilo chole | chana dal | not in catalog: chole is a different item | test |
| P05 | 1 | Rice brand oil - 1 l | rice (sona masoori) | not in catalog: rice bran oil is a cooking oil | test |
| P05 | 9 | Roasted channa - 1/2 kg | chana dal | not in catalog: roasted chana is not chana dal | test |
| P05 | 12 | Ragi - 1 kg | ragi flour | not in catalog: whole ragi, not ragi flour | test |
| V08 | 7 | eradu kg ragi | ragi flour | not in catalog: whole ragi, not ragi hittu | tuning |
| P05 | 13 | Ginger powder - 50 gr | ginger | not in catalog: dried ginger powder, not whole ginger | test |
| P06 | 6 | 2 x Ice Cream | cream | not in catalog: ice cream is a different product from cream | test |
| V08 | 2 | one ice cream | cream | not in catalog: ice cream is not cream | tuning |
| P08 | 5 | Cheri tomato - 1 box | tomato | not in catalog: cherry tomato and tomato are different vegetables | tuning |
| P08 | 7 | Pasta | noodles | not in catalog: pasta is not noodles | tuning |
| P13 | 2 | Bada - coconut | coconut oil | not in catalog: whole coconut, not oil | test |
| V09 | 13 | दो नारियल | coconut oil | not in catalog: whole coconut, not oil | tuning |
| P14 | 7 | Yogurt - greek - 2 | curd | not in catalog: greek yogurt is a different type from curd | tuning |
| V04 | 5 | आधा किलो मैदा | rice flour | not in catalog: maida is refined flour, not rice flour | test |
| V03 | 6 | ಪೌಡರ್ಡ್ ಜಾಗರಿ ಅರ್ಧ ಕೆಜಿ | jaggery | not in catalog: powdered jaggery | test |
| P07 | 1 | Deepa oil - 3 l | groundnut oil (match 0.45) | not in catalog: deepa oil is lamp oil for pooja (deepa = lamp), not cooking oil | tuning |
| P07 | 29 | Surf Top load - 2 l | detergent powder (match 0.73) | not in catalog: liquid detergent; detergent powder is the nearest suggestion | tuning |
| P08 | 1 | Sourdough bread | bread (match 0.73) | not in catalog: sourdough is an artisanal bread; nearest suggestion: bread | tuning |
| P08 | 2 | A2 Milk - 1 litre | milk (match 1.00, **ready**) | not in catalog: A2 is a specific type of cow's milk; nearest suggestion: milk | tuning |
| P08 | 12 | Lal Gajar | carrot (match 1.00, **ready**) | not in catalog: red carrot is seasonal, not available now; nearest suggestion: carrot | tuning |
| P20 | 4 | Cream cheese | cream (match 0.89, **ready**) | not in catalog: cream cheese is a kind of cheese, not cooking cream | tuning |
| P20 | 7 | Ghee - organic - 1 kg | ghee (match 0.98, **ready**) | not in catalog: no organic ghee; recommend ghee | tuning |
| P20 | 9 | kaal kg kadle | chana dal (match 0.78) | not in catalog: kadle means groundnut (peanuts); the catalog has only groundnut oil and peanut butter | tuning |
| P21 | 4 | Lemon Juice | lemon (match 0.75) | not in catalog: lemon juice, not whole lemon | test |
| P21 | 6 | Tomato Puree | tomato sauce (match 0.72) | not in catalog: fresh tomato puree, not sauce | test |
| V10 | 10 | ಕೊತ್ತಂಬರಿ ಅರ್ಧ ಕೆಜಿ | coriander leaves (match 1.00, **ready**) | not in catalog: whole coriander (seeds); show not available and recommend coriander powder | test |
| V10 | 11 | ಘಾಟಿ ಮೆಣಸು ಕಾಲ್ ಕೆಜಿ | chilli sauce (match 0.91, **ready**) | not in catalog: ghati menasu is (dry) red chilli | test |

### Wrong product picked (user's reasons)

| List | Line | Written | Pre-fill said | Correct (user's reason) | Split |
|---|---|---|---|---|---|
| V03 | 3 | ರವೆ ಅರ್ಧ ಕೆಜಿ | vermicelli | sooji / rava: "rave" is Kannada for rava | test |
| P10 | 4 | dhaniya masala - 2 packets | coriander leaves (match 0.54) | coriander powder: dhaniya masala means coriander powder. Fixed (tuning): "dhaniya masala" added as an also-called name; now coriander powder (A: 0.75, Check these; B/C meaning: 1.0, ready) | tuning |
| V10 | 4 | ಬಾಂಬೆ ರವ (Bombay rava) | vermicelli (match 0.68) | sooji / rava: wrong tagging to vermicelli (same error as V03 line 3) | test |

**What this shows:** 30 lines (with P04 line 1, maida) where the item isn't sold, yet the pre-fill gave a nearby product instead of "Not available". The same items come up across different households: sarson ka tel, whole ragi, ice cream, whole coconut and maida each appear twice. Test 2 (not-in-catalog fallback) checks exactly these lines. A2 milk and lal gajar were matched at 1.00 and marked ready, so they're confidently wrong: the type word (milk, carrot) matched and the qualifier (A2, lal) was ignored. The user's rule for all of them: say "Not available" and show the nearest product (bread, milk, carrot) as a suggestion, nothing pre-selected (FR14).

## Product rules suggested by the user

| Rule | Why | From | When |
|---|---|---|---|
| A category word ("Vegetables", "Fruits") is not one product: send the line to Check these and **show a few items from that catalog category** (the household's past orders first, then popular ones), nothing pre-selected, so the customer picks. | Today Match forces one product type (broccoli, kiwi). The catalog already has vegetables and fruits as categories. | P09 lines 4, 11 (user); also P07 line 2 "Fortune" = any cooking oil (user) | After the bake-off (P09 is a test list). |
| Brand on the list but not in the store ("Ganesha shavige"): recommend the product (vermicelli) from other brands and say "Ganesha not found, other brands shown". | Some households write brands; a missing brand shouldn't mean "not available". | P07 line 7 (user) | Future plan (brands are out of MVP scope; see below). |
| Brand names used as the product's name ("Bambino" = vermicelli) become also-called names. | Like "Xerox" for photocopy. | P07 line 8 (user) | Can go in now (P07 is tuning). |
| When the list gives a pack size and a count ("500 g x 2"), keep the 1 kg pack first but show the **written pack (500 g x 2) as the second pick**, so the customer can buy what was written or change the count. | Today the 3 picks are three different 1 kg apples; the 500 g pack the list asked for isn't shown. | P16 line 9 (user) | After the bake-off (P16 is a test list). Needs Understand to keep the pack size and count, not just the total. |

## Catalog additions asked for

**Decision (user, Day 5): add nothing before the bake-off.** Cherry tomato, pasta and Greek yogurt appear only on tuning lists, but ice cream, whole ragi and whole coconut are also on test lists, and adding them would quietly raise the test score. After the bake-off: sarson ka tel (mustard oil), maida, whole ragi, ice cream, whole coconut, chole, roasted chana, rice bran oil, dried ginger powder, cherry tomato, pasta, Greek yogurt, powdered jaggery.

## Suspected from the pre-fill (to confirm while labelling)

| Pattern | Examples (list, line) | Split |
|---|---|---|
| Brand name read as the product | Red label tea → red bell pepper (P07 22; label corrected to tea, 0.25 kg; red label is now an also-called name for tea); Deepa oil, Fortune (P07 1–2); Livesta (P07 14) | tuning |
| Modifier ignored, head word matched | ginger garlic paste → ginger (P07 35 tuning). (ice cream, Greek yogurt, sarson ka tel and pasta are now confirmed above.) | tuning |
| Close but different product | (chole, roasted chana and rava are now confirmed above.) | |

## Tests to run because of these errors

1. **Confidently-wrong rate.** Count lines Match marked "ready" (score ≥ 0.8) where the label disagrees. Green gram is the first example. These are the worst errors: nobody is asked to check them. Track it next to line accuracy, and use it when tuning the 0.8 threshold on Day 8.
2. **Not-in-catalog fallback.** For every line labelled not_in_catalog, check that the app shows "Not available in this store", not a lookalike product (maida must not become rice flour).
3. **Missing synonyms.** After the bake-off, add the missing names (green gram, maida, ...), rerun, and check they're fixed without breaking other lines.
4. **Brand names.** Lines that give only a brand (Red label, Fortune, Deepa, Livesta, Bambino) should map to that brand's product type.
5. **Modifiers.** "ice cream", "Greek yogurt", "ginger garlic paste", "sarson ka tel" must not collapse to cream, curd, ginger, mustard seeds.
6. **Generic words.** "Vegetables" or "Fruits" should go to Check these with no pick, not to one random item.
7. **Sideways photos.** P10 is rotated 90°, with a shadow and ink showing through; it was sent to Gemini as is (no rotation) and Gemini read 11/11 lines right. Check whether Sarvam OCR (Variants A and C) copes too; if not, add auto-rotation before OCR.
8. **Not-available cut-off checked too early.** "200 gm chenna" in Variant A: spelling score 0.63 passes the 0.6 cut-off, then the unknown-word penalty drops confidence to 0.47, but the line still shows sugar (in Check these) instead of "Not available". Check the cut-off after the penalty (Day 8 threshold work). Found in a made-up example, not a list.
9. **Variant comparison.** Compare A (spelling only), B and C on exactly these lines: B and C pick by meaning, so they should beat A on 3–6.
10. **Cancelled items.** V08 (tuning): the speaker says sakkare (sugar), then "sakkare beda" (no sugar). The right answer is no sugar line. Gemini's pre-fill handled it: 11 items, no sugar. But in V11 (tuning) peanut butter was cancelled at the end of the note and Gemini **kept** it, so cancellations are not reliably handled even by B. Variant A (speech-to-text, then splitting with no AI) will probably keep sugar. Scoring must count **extra lines** (a line in the cart that isn't in the labels, such as a cancelled item) as errors, not only check the labelled lines.
