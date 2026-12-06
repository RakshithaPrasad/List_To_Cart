# Handwritten & Voice List to Cart

AI PM capstone (2026). A photo of a handwritten grocery list, or a voice note, becomes a quick-commerce cart ready for review. For each line the app recommends a top pick plus 2 alternatives, and nothing is added to the cart until the user confirms it. The project compares three pipelines, scored against a hand-labelled golden set (34 real lists, 422 lines):
- **A:** OCR or speech-to-text, then rules.
- **B:** one Gemini call.
- **C:** Sarvam OCR or speech-to-text, then Sarvam-105B.

- **PRD (source of truth):** Claude Docs, https://claude.ai/artifact/8A6zLgnCVZEEExDeMqZmHc. A snapshot of every tab is in [docs/](docs/) (PRD, work log, to-do, version history, presentation ideas).
- **Working notes for Claude sessions:** [CLAUDE.md](CLAUDE.md) records every decision made so far.

## Layout

| Path | What |
|---|---|
| `scripts/` | All code (plain Python 3, standard library only) |
| `scripts/build_catalog.py` | Builds `data/catalog.csv` (1,413 items, 170 product types) and `data/past_orders.csv` |
| `scripts/match_recommend.py`, `scripts/semantic.py` | Match (spelling + meaning search) and Recommend |
| `scripts/make_labelling_sheet.py` | Indexes lists, sets the tuning/test split, pre-fills labels with Gemini |
| `scripts/bakeoff_run.py`, `scripts/bakeoff_score.py` | The A/B/C bake-off runner and scorer |
| `scripts/demo_server.py`, `demo/` | Local demo store (http://127.0.0.1:8765) |
| `data/lists/` | The real lists (photos and voice notes), collected with consent |
| `data/labels/` | Golden-set labels (`labels_checked.csv`) and labelling findings |
| `data/bakeoff/<run>/` | Bake-off runs: run log, outputs, scores |
| `data/experiments/` | Tests 1–8 (inputs and outputs) |
| `data/competitor-check/` | Instamart, Zepto, Blinkit, FirstClub screenshots |

## Running it

Keys go in a `.env` file in the project root (never committed):

```
GEMINI_API_KEY=...
SARVAM_API_KEY=...
```

```
/usr/bin/python3 -I scripts/demo_server.py                          # demo store
/usr/bin/python3 -I scripts/bakeoff_run.py --split tuning           # plan and cost only; add --go to run
/usr/bin/python3 -I scripts/bakeoff_score.py <run_id>               # score a run
```

Rebuilding the catalog needs the Kaggle dataset "BigBasket Entire Product List" saved as `data/raw/BigBasket Products.csv`. It isn't in this repo.

## Privacy

The real lists (handwritten photos and voice notes from friends and family) are **not** in this repository: consent covered this project, not publishing. Labels, transcripts, findings and bake-off results are included, so every number can be checked. To rerun the pipeline, put your own photos and voice notes in `data/lists/photos/` and `data/lists/voice/` (edge cases in a `different/` sub-folder).
