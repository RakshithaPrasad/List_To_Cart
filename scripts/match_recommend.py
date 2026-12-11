"""Pipeline steps 3 and 4: Match and Recommend.

Takes parsed lines ({original, product, quantity, unit, unsure}) and, for each one:
  Match:     finds the catalog product type, with a confidence score. Two searches are combined:
             spelling (fuzzy match on the type name, its also-called names and item names) and
             meaning (Gemini embeddings, scripts/semantic.py), so "panir", "पनीर" and "ಪನೀರ್" all find paneer.
             meaning=False keeps spelling only (Variant A baseline).
  Recommend: picks a top pick + up to 2 alternatives among in-stock items of that type.
             - Quantity on the list ("1 kg"): it means exactly that. Only packs that add up to it are offered
               (1 x 1 kg, 2 x 500 g), ranked by past orders, usual brand, catalog order, price per unit.
               If no pack adds up, the line goes to Check these with "<qty> isn't sold here; recommending the
               closest pack sizes" and the closest sizes as picks.
             - No quantity: the usual pack first, then other pack sizes, so the customer chooses.
             Each pick carries a reason.
Each line gets a status: "ready" (top pick pre-selected), "check" (Check these) or "not_available".
A line whose "kind" (from Understand: "sourdough", "A2", "organic") no product of the matched type carries is
"not_available" too, with the matched type's picks kept as suggestions, nothing pre-selected (FR14).

Run on the test 6 parses:  /usr/bin/python3 -I scripts/match_recommend.py
"""
import csv, json, math, os, re, sys
from difflib import SequenceMatcher

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # so semantic.py is found when run directly
CONFIDENT = 0.80   # match score needed to pre-select the top pick (starting value, tune on Day 8)
NOT_FOUND = 0.60   # below this, the line is "Not available in this store"
CLOSE = 0.05       # a second product type this close to the best makes the line ambiguous

CATALOG = list(csv.DictReader(open(os.path.join(ROOT, "data/catalog.csv"))))
PAST = list(csv.DictReader(open(os.path.join(ROOT, "data/past_orders.csv"))))
ORDER = {r["item_id"]: i for i, r in enumerate(CATALOG)}   # built ranked by preferred brand and rating


def norm(s):
    s = (s or "").lower()
    s = re.sub(r"\(.*?\)", lambda m: " " + m.group(0)[1:-1] + " ", s)       # keep text inside brackets
    s = re.sub(r"\d+(\.\d+)?", " ", s)
    s = re.sub(r"\b(kg|kgs|g|gm|gms|grams?|l|ltr|litres?|liters?|ml|pack|packs|packet|pc|pcs|dozen|box|"
               r"bunch|bunches|kattu|katta|gaddi|one|two|three|four|five|half|ondu|eradu|mooru)\b", " ", s)
    s = re.sub(r"[^\w\s/&]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


TERMS = {}
for r in CATALOG:
    t = TERMS.setdefault(r["product_type"], set())
    t.add(norm(r["product_type"]))
    t.update(norm(a) for a in r["also_called"].split(","))
    t.add(norm(r["name"]))
    for part in r["product_type"].split("/"):
        t.add(norm(part))
TERMS = {k: {x for x in v if x} for k, v in TERMS.items()}
VOCAB = {w for terms in TERMS.values() for t in terms for w in t.split()} | {
    "and", "of", "the", "for", "big", "small", "fresh", "loose", "packet", "powder", "leaves", "seeds",
    "piece", "pieces", "kilo", "kilos", "packets", "each"}    # quantity words: never a reason to doubt a match


KIND_WORDS = {}      # every word in a type's names, brands and also-called names, digits kept ("a2")
for r in CATALOG:
    KIND_WORDS.setdefault(r["product_type"], set()).update(
        re.findall(r"[a-z0-9]+", f"{r['product_type']} {r['name']} {r['brand']} {r['also_called']}".lower()))


BRANDS_FILE = os.path.join(ROOT, "data/brands.txt")      # every BigBasket brand (written by build_catalog.py)
BRANDS = {b.strip().lower() for b in open(BRANDS_FILE, encoding="utf-8")} if os.path.exists(BRANDS_FILE) else set()


def kind_missing(kind, ptype):
    """Words of the line's kind ("sourdough", "A2") that no product of this type carries; [] = the store has it."""
    have = KIND_WORDS.get(ptype, set())
    return [w for w in re.findall(r"[a-z0-9]+", (kind or "").lower()) if len(w) > 1 and w not in have
            and not any(len(w) > 3 and SequenceMatcher(None, w, x).ratio() >= 0.85 for x in have)]


def unknown_words(text):
    """English-letter words in the original that no catalog name or local name contains (e.g. a misheard 'sover')."""
    return [w for w in norm(text).split() if w.isascii() and w.isalpha() and len(w) > 2 and w not in VOCAB]


def similarity(q, term):
    if not q or not term:
        return 0.0
    if q == term:
        return 1.0
    if re.search(rf"\b{re.escape(term)}\b", q) or re.search(rf"\b{re.escape(q)}\b", term):
        short, long_ = sorted((q, term), key=len)
        return 0.85 + 0.1 * len(short) / len(long_)    # whole-word containment
    return SequenceMatcher(None, q, term).ratio() * 0.95


def fuzzy_scores(line):
    queries = [q for q in {norm(line.get("product")), norm(line.get("original"))} if q]
    return {ptype: max((similarity(q, t) for q in queries for t in terms), default=0.0) for ptype, terms in TERMS.items()}


def meaning_scores(lines):
    """One dict per line: product type -> best cosine similarity over the line's product and original text."""
    import semantic
    texts = [[t for t in dict.fromkeys([line.get("product"), line.get("original")]) if t] for line in lines]
    flat = [t for ts in texts for t in ts]
    sims = semantic.scores(flat, CATALOG) if flat else []
    out, i = [], 0
    for line, ts in zip(lines, texts):
        merged = {}
        for s in sims[i:i + len(ts)]:
            for k, v in s.items():
                merged[k] = max(merged.get(k, 0.0), v)
        original_only = sims[i + ts.index(line["original"])] if line.get("original") in ts else {}
        out.append((merged, original_only))
        i += len(ts)
    return out


def match(line, sem=None):
    """Returns ((score, type), (score, runner-up type)).
    Spelling match (fuzzy) and meaning match (embeddings) each rank the product types; the two rankings are
    fused (reciprocal rank), and the confidence comes from whichever signal is strongest for the chosen type."""
    f = fuzzy_scores(line)
    if not sem:
        ranked = sorted(((v, k) for k, v in f.items()), reverse=True)
        return ranked[0], ranked[1]
    f_rank = {k: i for i, (_, k) in enumerate(sorted(((v, k) for k, v in f.items()), reverse=True))}
    s_sorted = sorted(((v, k) for k, v in sem.items()), reverse=True)
    s_rank = {k: i for i, (_, k) in enumerate(s_sorted)}
    if max(f.values()) >= 0.95:                  # exact name or local name: spelling decides
        fused = {k: 1 / (1 + f_rank[k]) for k in f}
    else:
        fused = {k: 1 / (3 + f_rank[k]) + 1 / (3 + s_rank[k]) * 1.5 for k in f}   # meaning weighs more for odd spellings
    order = sorted(fused, key=fused.get, reverse=True)

    def conf(k):
        g = min(1.0, max(0.0, (sem[k] - 0.45) / 0.3))                # cosine 0.45 -> 0, 0.75 -> 1
        c = max(f[k], g)
        if f_rank[k] == 0 and s_rank[k] == 0:
            c = min(1.0, c + 0.1)                                    # both searches agree
        return c

    t1, t2 = order[0], order[1]
    c1, c2 = conf(t1), conf(t2)
    if max(f.values()) >= 0.95:
        c2 = f[t2]          # exact name match: a type that only means something similar (tofu vs paneer) is not a tie
    s_margin = s_sorted[0][0] - s_sorted[1][0]
    if f[t1] < 0.85 and s_sorted[0][0] < 0.66 and s_margin < 0.01:
        c1 = min(c1, 0.5)                        # nothing stands out in either search: likely not in this store
    return (round(c1, 2), t1), (round(c2, 2), t2)


def pack(size):
    v, u = size.split()
    v = float(v)
    return {"kg": (v * 1000, "g"), "g": (v, "g"), "l": (v * 1000, "ml"), "ml": (v, "ml"), "pc": (v, "pc"), "bunch": (v, "bunch")}[u]


def label(r):
    """Pack size as shown to the customer: '1 bunch (about 100 g)' for greens sold by the bunch."""
    if r["pack_size"].endswith("bunch") and r.get("pack_weight_g"):
        return f"{r['pack_size']} (about {r['pack_weight_g']} g)"
    return r["pack_size"]


def wanted(qty, unit):
    if qty is None or unit is None:
        return None
    u = unit.lower()
    table = {"kg": (1000, "g"), "g": (1, "g"), "l": (1000, "ml"), "ml": (1, "ml"), "dozen": (12, "pc"), "piece": (1, "pc"), "bunch": (1, "bunch")}
    if u not in table:
        return None
    f, base = table[u]
    return qty * f, base


def recommend(ptype, line, household):
    items = [r for r in CATALOG if r["product_type"] == ptype]
    past = {p["item_id"]: int(p["times_ordered"]) for p in PAST if p["household_id"] == household}
    past_brands = {r["brand"] for r in items if r["item_id"] in past}
    want = wanted(line.get("quantity"), line.get("unit"))

    def count_and_fit(r):
        size, base = pack(r["pack_size"])
        if want and base == "bunch" and want[1] == "g" and r.get("pack_weight_g"):
            return max(1, round(want[0] / float(r["pack_weight_g"]))), 0    # "100 g coriander" = 1 bunch (weights are rough)
        if want and {want[1], base} <= {"g", "ml"} | {want[1]} and (want[1] == base or {want[1], base} == {"g", "ml"}):
            n = max(1, math.ceil(want[0] / size - 1e-9))        # g and ml treated alike (500 g ghee = 500 ml pack)
            return n, abs(n * size - want[0]) / want[0]          # 0 = adds up exactly
        n = int(line["quantity"]) if line.get("quantity") and line.get("unit") in ("pack", "box", None) else 1
        return n, None

    def usual(r):
        per_unit = float(r["price_inr"]) / pack(r["pack_size"])[0]
        return (-past.get(r["item_id"], 0), r["brand"] not in past_brands, ORDER[r["item_id"]], per_unit)

    in_stock = [r for r in items if r["in_stock"] == "yes"]
    exact_qty = want is not None and any(count_and_fit(r)[1] is not None for r in in_stock)
    note, force_check = None, False
    if exact_qty:
        # The list gave a quantity: it means exactly that. Only offer packs that add up to it.
        # usual brand first, then the fewest packs (one 1 kg pack before 2 x 500 g), one pick per brand where possible
        exact = sorted((r for r in in_stock if count_and_fit(r)[1] == 0),
                       key=lambda r: (r["brand"] not in past_brands, count_and_fit(r)[0], usual(r)))
        chosen = []
        for r in exact:
            if len(chosen) < 3 and r["brand"] not in {c["brand"] for c in chosen}:
                chosen.append(r)
        for r in exact:
            if len(chosen) < 3 and r not in chosen:
                chosen.append(r)
        if not chosen:
            fit_of = {r["item_id"]: count_and_fit(r)[1] for r in in_stock if count_and_fit(r)[1] is not None}
            best = min(fit_of.values())
            chosen = sorted((r for r in in_stock if fit_of.get(r["item_id"]) == best), key=usual)[:3]  # nearest size only
            note = f"{line['quantity']:g} {line['unit']} isn't sold here; recommending the closest pack sizes"
            force_check = True
    else:
        # No quantity (or only "2 packets"): usual pack first, then other pack sizes so the customer can choose.
        ranked = sorted(in_stock, key=usual)
        chosen = ranked[:1]
        for r in ranked[1:]:
            if len(chosen) < 3 and r["pack_size"] not in {c["pack_size"] for c in chosen}:
                chosen.append(r)
        for r in ranked[1:]:
            if len(chosen) < 3 and r not in chosen:
                chosen.append(r)

    picks = []
    for i, r in enumerate(chosen):
        n, waste = count_and_fit(r)
        if exact_qty and waste == 0:
            fit = f"{n} x {label(r)} = {line['quantity']:g} {line['unit']}"
            why = (f"you ordered this before ({past[r['item_id']]}x); " if r["item_id"] in past else
                   f"your usual brand; " if r["brand"] in past_brands else "") + fit
        elif r["item_id"] in past:
            why = f"you ordered this before ({past[r['item_id']]}x)"
        elif r["brand"] in past_brands:
            why = f"your usual brand ({r['brand']})"
        elif exact_qty:
            why = "closest size"
        else:
            why = "popular choice" if i == 0 else "another size" if r["pack_size"] != chosen[0]["pack_size"] else "another brand"
        if line.get("quantity") is None and i == 0:
            why += "; no quantity on the list" + (", other sizes shown" if len({c["pack_size"] for c in chosen}) > 1 else "")
        picks.append({"item_id": r["item_id"], "name": r["name"], "brand": r["brand"], "pack_size": label(r),
                      "count": n, "price_inr": int(r["price_inr"]) * n, "reason": why})
    out_stock = [r for r in items if r["in_stock"] != "yes"]
    if out_stock and any(r["item_id"] in past or r["brand"] in past_brands for r in out_stock):
        note = (note + "; " if note else "") + "usual item is out of stock"
    return picks, note, force_check


def as_number(q):
    """Quantity as a number, or None if it isn't one ("1" -> 1.0, "1/2" -> 0.5, "some" -> None)."""
    if q is None or isinstance(q, (int, float)):
        return q
    s = str(q).strip().replace("½", "0.5")
    try:
        return float(s.split("/")[0]) / float(s.split("/")[1]) if "/" in s else float(s)
    except (ValueError, ZeroDivisionError):
        return None


def process(lines, household="H1", meaning=True):
    """meaning=False gives spelling-only matching (Variant A, the no-AI baseline)."""
    out = []
    lines = [{**l, "quantity": as_number(l.get("quantity"))} for l in lines]   # a model may send "1" or "½" as text
    sems = meaning_scores(lines) if meaning else [(None, None)] * len(lines)
    for line, (sem, orig_sem) in zip(lines, sems):
        (s1, t1), (s2, t2) = match(line, sem)
        odd = unknown_words(line.get("original"))
        if orig_sem and max(orig_sem, key=orig_sem.get) == t1 and orig_sem[t1] >= 0.66:
            odd = []                              # meaning of what was WRITTEN clearly backs this match ("panir" -> paneer)
        conf = round(s1 * (0.7 if line.get("unsure") else 1.0) * (0.75 if odd else 1.0), 2)
        row = {"original": line.get("original") or line.get("product"), "parsed": line.get("product"),
               "quantity": line.get("quantity"), "unit": line.get("unit"), "match": t1, "confidence": conf,
               "runner_up": t2 if s1 - s2 < CLOSE else None}
        kind = line.get("kind")
        if kind and kind.strip().lower() in BRANDS:
            kind = None             # a brand ("Fortune"), not a variety: brand handling is a future plan
        missing = kind_missing(kind, t1) if s1 >= NOT_FOUND else []
        if missing:                 # the store may sell that variety as another type: "basmati" + rice -> basmati rice
            (k1, kt), _ = match({**line, "product": f"{kind} {line.get('product') or ''}".strip(), "original": None})
            if k1 >= CONFIDENT and not kind_missing(kind, kt):
                s1, t1, missing = k1, kt, []
                row.update(match=kt, confidence=round(min(conf, k1), 2), runner_up=None)
        if s1 < NOT_FOUND:
            row.update(status="not_available", picks=[], why="no close product in this store")
        elif missing:       # a variety the store doesn't sell: say so, suggest the plain product, select nothing
            row["picks"], row["note"], _ = recommend(t1, line, household)
            row.update(status="not_available", kind=kind,
                       why=f"{line.get('product') or line.get('original')} isn't sold here; closest we have: {t1}")
        else:
            row["picks"], row["note"], force_check = recommend(t1, line, household)
            if conf < CONFIDENT or row["runner_up"] or force_check:
                row["status"] = "check"
                row["why"] = ("could also be " + t2) if row["runner_up"] else (
                    "unsure reading" if line.get("unsure") else
                    f"word not recognised: {', '.join(odd)}" if odd else
                    row["note"] if force_check else "weak match")
            else:
                row["status"] = "ready"
        out.append(row)
    # low-confidence lines first, as on the review screen
    return sorted(out, key=lambda r: {"check": 0, "not_available": 1, "ready": 2}[r["status"]])


def show(rows):
    for r in rows:
        tag = {"ready": "READY", "check": "CHECK", "not_available": "N/A  "}[r["status"]]
        q = f"{r['quantity']:g} {r['unit'] or ''}".strip() if r["quantity"] is not None else "-"
        print(f" {tag} {str(r['original'])[:28]:28} -> {r['match']:20} conf {r['confidence']:.2f}  qty {q}"
              + (f"  ({r['why']})" if r["status"] != "ready" else ""))
        for i, p in enumerate(r["picks"]):
            print(f"        {'*' if i == 0 else ' '} {p['count']} x {p['brand']} {p['name'][:30]} {p['pack_size']}  Rs {p['price_inr']}  - {p['reason']}")
        if r.get("note"):
            print("        note:", r["note"])


if __name__ == "__main__":
    D = os.path.join(ROOT, "data/experiments/test06-sarvam-cascade")
    parses = json.load(open(os.path.join(D, "sarvam-105b-parse.json")))
    rerun = json.load(open(os.path.join(D, "sarvam-105b-parse-test02-rerun2.json")))
    parses.update(rerun)                      # the first test02 run broke; use the complete rerun
    results = {}
    for name in sorted(parses):
        lines = json.loads(parses[name]["content"])["items"]
        rows = process(lines, "H1")
        results[name] = rows
        n = {s: sum(r["status"] == s for r in rows) for s in ("ready", "check", "not_available")}
        print(f"\n== {name}: {n['ready']} ready, {n['check']} check these, {n['not_available']} not available")
        show(rows)
    json.dump(results, open(os.path.join(D, "match-recommend-output.json"), "w"), ensure_ascii=False, indent=1)
