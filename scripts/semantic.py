"""Meaning search for the Match step: Gemini embeddings of catalog product types and list lines.

Each product type becomes one short text (name, also-called names, example items, category) and is
embedded once; the vectors are cached in data/embeddings_cache.json, so only new texts cost an API call.
A list line ("panir", "पनीर", "ಅಕ್ಕಿ ಹಿಟ್ಟು") is embedded the same way and compared by cosine similarity.
Uses GEMINI_API_KEY from .env. Free tier: about 100 embeddings a minute, so batches wait and retry on 429.
"""
import csv, hashlib, json, math, os, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = "gemini-embedding-2"
CACHE_PATH = os.path.join(ROOT, "data/embeddings_cache.json")
_cache = None


def _key():
    if os.environ.get("GEMINI_API_KEY"):          # hosted (Render): set in the service's settings
        return os.environ["GEMINI_API_KEY"].strip()
    for line in open(os.path.join(ROOT, ".env")):
        if line.startswith("GEMINI_API_KEY="):
            return line.split("=", 1)[1].strip()
    raise RuntimeError("GEMINI_API_KEY missing from .env")


def _load():
    global _cache
    if _cache is None:
        _cache = json.load(open(CACHE_PATH)) if os.path.exists(CACHE_PATH) else {}
    return _cache


def embed(texts, task):
    """task: RETRIEVAL_DOCUMENT for catalog texts, RETRIEVAL_QUERY for list lines."""
    cache = _load()
    keys = [hashlib.md5(f"{MODEL}|{task}|{t}".encode()).hexdigest() for t in texts]
    first = {}
    for i, k in enumerate(keys):
        first.setdefault(k, i)                     # embed each distinct text once
    todo = [i for k, i in first.items() if k not in cache]
    for start in range(0, len(todo), 50):
        chunk = todo[start:start + 50]
        body = {"requests": [{"model": f"models/{MODEL}", "content": {"parts": [{"text": texts[i]}]}, "taskType": task}
                             for i in chunk]}
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:batchEmbedContents",
            data=json.dumps(body).encode(), headers={"x-goog-api-key": _key(), "Content-Type": "application/json"})
        for attempt in range(8):
            try:
                resp = json.load(urllib.request.urlopen(req, timeout=120))
                break
            except urllib.error.HTTPError as e:
                if e.code != 429 or attempt == 7:
                    raise
                time.sleep(30)   # free-tier per-minute limit
        for i, e in zip(chunk, resp["embeddings"]):
            cache[keys[i]] = e["values"]
        json.dump(cache, open(CACHE_PATH, "w"))
    return [cache[k] for k in keys]


def _cos(a, b):
    return sum(x * y for x, y in zip(a, b)) / math.sqrt(sum(x * x for x in a) * sum(y * y for y in b))


_type_vecs = None


def type_vectors(catalog_rows):
    global _type_vecs
    if _type_vecs is None:
        types = {}
        for r in catalog_rows:
            t = types.setdefault(r["product_type"], {"aka": r["also_called"], "names": [], "cat": r["category"]})
            if r["name"] not in t["names"]:      # one product is listed in several pack sizes
                t["names"].append(r["name"])
        docs = {k: f"{k}. Also called: {v['aka']}. Examples: {'; '.join(v['names'][:3])}. Category: {v['cat']}."
                for k, v in types.items()}
        _type_vecs = dict(zip(docs, embed(list(docs.values()), "RETRIEVAL_DOCUMENT")))
    return _type_vecs


def scores(query_texts, catalog_rows):
    """For each query text: {product_type: cosine similarity}."""
    tv = type_vectors(catalog_rows)
    out = []
    for v in embed(query_texts, "RETRIEVAL_QUERY"):
        out.append({k: _cos(v, d) for k, d in tv.items()})
    return out
