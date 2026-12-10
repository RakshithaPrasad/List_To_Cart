# Transcription accuracy: test1

Labelled line (user-checked written_text) against the app's transcript line. Exact = same after ignoring case,
punctuation, spaces and number words; close = character similarity >= 0.8. Caveat: the labels were pre-filled
by Gemini, then checked by the user, so the comparison favours B. Lines written in a different script by the
app and the label (a spoken English word in Kannada letters on one side, English letters on the other) are the
same words and can't be compared letter by letter: they are counted, then left out of Exact and Close.

| Variant | Input | Lines | Script differs | Compared | Exact | Close (>= 0.8) | Missing | Wrong lines (compared) | ...of those, read right |
|---|---|---|---|---|---|---|---|---|---|
| B | photo | 113 | 0 | 113 | 95% | 100% | 0 | 14 (14) | 14 |
| B | voice | 94 | 17 | 77 | 84% | 95% | 0 | 10 (8) | 8 |
| B | all | 207 | 17 | 190 | 91% | 98% | 0 | 24 (22) | 22 |
| C | photo | 113 | 0 | 113 | 64% | 73% | 20 | 44 (44) | 19 |
| C | voice | 94 | 9 | 85 | 39% | 54% | 23 | 38 (36) | 10 |
| C | all | 207 | 9 | 198 | 53% | 65% | 43 | 82 (80) | 29 |
| A | photo | 113 | 0 | 113 | 61% | 81% | 9 | 40 (40) | 22 |
| A | voice | 94 | 2 | 92 | 38% | 59% | 12 | 84 (84) | 48 |
| A | all | 207 | 2 | 205 | 51% | 71% | 21 | 124 (124) | 70 |
