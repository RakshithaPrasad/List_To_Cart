# Test 5: Sarvam Document AI (OCR) on the test 1 and test 2 photos

Endpoint: POST /doc-ai/v1/job/parse (async), output_format=md. About ₹0.5 per page.
Inputs: ../test01-gemini-handwritten/input-list-photo.jpg (language en-IN), ../test02-gemini-kannada-script/input-list-photo.jpg (language kn-IN).

## Test 1 photo (Kannada words in English letters), about 1 s
ondu kg akki / half. kg sugar / jola / peanut butter / clarified butter / kottambari soppu / Jeerige - 200 gms
7/7 lines read correctly.

## Test 2 photo (Kannada script + English), about 1 s
అక్క బరువు - 2 kg. / 3 pack - dahi / Groundnut oil - five litre / Tuppa - 2 litre / పనీర్ - 200 gms / Tofu. / Coffee powder - 500 gms / 1 kg - poha
6/6 English-letter lines right. Both Kannada-script lines came out in Telugu script.
Line 1 (ಅಕ್ಕಿ ಹಿಟ್ಟು, rice flour) was read as "akka baruvu": wrong, and not flagged.
Line 5 (paneer) sounds right but is in the wrong script.

## Rerun: test 2 photo with automatic language (no language set, so "indic")
Output identical to the kn-IN run: same Telugu-script lines, same "akka baruvu" misread.
So the problem is the model, not the language setting.
