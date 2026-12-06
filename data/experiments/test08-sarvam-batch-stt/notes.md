# Test 8: Sarvam batch speech-to-text (long voice notes)

- V08 (tuning, 60 s, .m4a) through the batch API (saaras:v4, transcribe, auto language): worked first try, 8 s end to end, ₹0.49 + GST.
- 11/11 items heard; the cancellation ("sakkare, sakkare beda") is in the transcript.
- Mishearing (user confirmed the audio says "spinach 2 kante, kothambari soppu 1 kante"): Sarvam wrote
  "ಸ್ಪಿನಾಚ್, 2 ಕಂತೆ ಕೊತ್ತಂಬರಿ. ಕರಿಮೆರೆ ಸೊಪ್ಪು ಒಂದು ಕಂತೆ" — the "2 kante" moved from spinach to coriander, and an
  invented word "karimere soppu" appeared. Labels stay as they are.
- Expect for A (rules): spinach with no quantity, coriander 2 bunch, an unknown "karimere soppu" line, and extra lines from
  talk ("aamele en beku?", "sakkare", "saaku ashte ivattige"). C's Understand may or may not repair this.
