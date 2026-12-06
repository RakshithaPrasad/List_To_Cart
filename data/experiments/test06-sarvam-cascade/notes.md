# Test 6: Variant C cascade, all Sarvam (Read + Understand)

Read: Sarvam Document AI OCR for photos (outputs from test 5), Sarvam speech-to-text saaras:v4 for voice (language auto).
Understand: sarvam-105b, temperature 0.2, JSON output. Script: scripts/test06_sarvam_parse.py
Caveat: the prompt's local-word examples (akki, sakkare, jola, tuppa...) come from these same lists, so this is a friendly test.
Real unseen lists will be harder.

## Speech-to-text (about 1 s each)
- test03: every item right, but written fully in Kannada script, English words too (ಮಿಲ್ಕ್ = milk).
- test04: "jowar atta" heard as "sover atta". Rest right.

## Parse (0.6–1.1 s each, about 300 tokens in, 300–400 out)
| Test | Products right | Notes |
|---|---|---|
| test01 photo | 7/7 | quantities right; 4 missing quantities left empty, not guessed |
| test02 photo | run 1: broken (garbage until length limit); run 2: 5/8 (dropped dahi, paneer, line 1); run 3: 7/8 | line 1 (OCR'd in Telugu script) became "rice", not rice flour, with no flag |
| test03 voice | 8/8 | 5/5 quantities; flagged milk unsure for no reason |
| test04 voice | 6/8 | "sover atta" -> "atta" (should be jowar atta, unflagged); "sakkare" left untranslated despite the prompt example |

Best runs: 28/31 products (90%). Gemini (Variant B) on the same lists: 30/31.
Whole cascade about 2 s per list vs 8–57 s for Gemini. Parse cost about ₹0.01 per list; OCR about ₹0.5 per photo.
Main risks: unflagged wrong answers, and unstable output when the input is garbled (1 of 3 runs on test02 broke).

## Match + Recommend (scripts/match_recommend.py, no LLM, household H1)
Full review-screen output: match-recommend-output.txt (and .json).
- Right product type on 29/31 lines. "sakkare", left untranslated by Sarvam, still matched sugar through the catalog's also-called names.
- 2 wrong: test02 line 1 (OCR misread -> rice, not rice flour; went through as ready, silent) and test04 "sover atta" -> wheat atta (sent to Check these: word not recognised).
- Check these: 4/31 lines (13%): milk (Sarvam flagged it unsure), sover atta, half kg sugar and 500 g noodles (no pack adds up).
- Quantity rule (the user's decision): a quantity on the list means exactly that. Only packs that add up to it are offered
  (1 kg never becomes 5 kg). If none adds up, the nearest size is shown and the line goes to Check these.
  With no quantity: the usual pack first, then other sizes, so the customer chooses.
