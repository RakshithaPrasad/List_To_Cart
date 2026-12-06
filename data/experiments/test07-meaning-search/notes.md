# Test 7: meaning search in Match (spelling only vs spelling + meaning)

Embeddings: gemini-embedding-2 (Gemini key, free tier, about 100 a minute). The 150 product types are embedded once and cached in data/embeddings_cache.json.
Match ranks product types by spelling (fuzzy) and by meaning (cosine similarity), fuses the two rankings, and takes confidence from the stronger signal.
Script: scripts/test07_meaning_search.py. Full table: spelling-vs-meaning.txt

31 written words (misspellings, Kannada and Hindi script, local names, 2 items not in the store):
- Right product, of 27 store items: spelling only 18; spelling + meaning 26 (dahee finds curd but is too unsure, so it shows as not available).
- Ready (pre-selected): 9 -> 19.
- Indian-script words (ಪನೀರ್, पनीर, दही, ಹಾಲು, दूध, ಸಕ್ಕರೆ, ಅಕ್ಕಿ ಹಿಟ್ಟು): 0/7 -> 7/7.
- Not in the store (toothpaste, biscuits): not available in both.
- Unclear or misheard text (akka baruvu, sover atta): still not available or Check these, as it should be.
The 4 real lists come out unchanged.
Variant A (the no-AI baseline) keeps spelling only: process(..., meaning=False).
