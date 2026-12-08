"""Scores a bake-off run against the user's checked labels (data/labels/labels_checked.csv).

Rules (agreed with the user, Day 5; also in CLAUDE.md):
- Only labels with check_status = checked are scored.
- Product line: right when the app's product type AND quantity match the label (line accuracy). Brand is not scored.
- Top-3 hit (product lines only): one of the 3 picks is of the labelled type and its packs add up to the labelled
  quantity (no quantity on the label: any pick of that type). If the store can't make that quantity for that type
  (no in-stock pack size adds up, e.g. 500 g noodles from 70/280/560 g packs), the type alone is enough (user, Day 6).
- Not-in-catalog line: right only if the app says "Not available" (option a: the nearest product may be suggested).
- Category line (notes start "category:", e.g. Vegetables, Oil, Fortune): right only if it lands in Check these,
  nothing pre-selected. Top-3 hit for a cooking-oil line (user, Day 7): one of the 3 picks is groundnut, sunflower
  or coconut oil (packs adding up as for a product line). Other category lines (vegetables, fruits) have no top-3.
- An app line that matches no labelled line (a cancelled item kept, a split gone wrong) is an extra-line error and
  counts against line accuracy.
- Confidently wrong: a wrong line the app marked "ready" (pre-selected, nobody asked to check it).
Side metric: named brand shown (lines that name a brand: does a pick carry it?).

Which app line belongs to which labelled line is worked out from the text, the product type and the position.
The "stage" column is a hint for the error analysis, not a verdict.

  /usr/bin/python3 -I scripts/bakeoff_score.py <run_id>
Writes data/bakeoff/<run_id>/score/: summary.md, summary.json, line_results.csv
"""
import math, argparse, csv, json, os, re, sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import match_recommend as mr       # noqa: E402  (catalog, product-type names, pack sizes; no API calls)

OUT = os.path.join(ROOT, "data", "bakeoff")
LABELS = os.path.join(ROOT, "data", "labels", "labels_checked.csv")
LAUNCH = {"line_accuracy": 0.85, "top3": 0.90}
ITEM = {r["item_id"]: r for r in mr.CATALOG}
# Brands written on lists that the catalog doesn't sell (the catalog's own brands are added below).
EXTRA_BRANDS = {"fortune", "red label", "bambino", "ganesha", "livesta", "surf excel", "surf", "harpic", "dettol",
                "comfort"}           # not "deepa": on P07 it means lamp oil (deepa = lamp), not a brand
COUNT_UNITS = {"piece", "pack", "packet", "box", "bunch"}   # a bare number means this many of them
GENERIC = {"fresho", "bb royal", "organic", "bb popular", "natural", "fresh", "premium", "best", "gold", "pure", "royal"}


def norm(s):
    return re.sub(r"[^\w\s]", " ", (s or "").lower()).split()


def text_sim(a, b):
    a, b = " ".join(norm(a)), " ".join(norm(b))
    return SequenceMatcher(None, a, b).ratio() if a and b else 0.0


def qty_key(q, u):
    """Quantity in a comparable form; g and ml are treated alike (as Recommend does)."""
    if q in (None, ""):
        return None
    q, u = float(q), (u or "").lower()
    table = {"kg": (1000, "mass"), "g": (1, "mass"), "l": (1000, "mass"), "ml": (1, "mass"), "dozen": (12, "pc"), "piece": (1, "pc")}
    f, base = table.get(u, (1, u))
    return round(q * f, 3), base


def same_qty(label_q, label_u, app_q, app_u):
    a, b = qty_key(label_q, label_u), qty_key(app_q, app_u)
    if a is None or b is None:
        return a is None and b is None
    if not (label_u or "").strip():          # the list gave a number but no unit ("ardha toor dal"): compare numbers
        return abs(float(label_q) - float(app_q)) < 1e-6
    if not (app_u or "").strip() and label_u.lower() in COUNT_UNITS:   # "one candle" = 1 piece: a bare count
        return abs(float(label_q) - float(app_q)) < 1e-6
    return a == b


def pick_adds_up(pick, label_q, label_u):
    if not label_q.strip():
        return True
    want = mr.wanted(float(label_q), (label_u or None))
    it = ITEM.get(pick["item_id"])
    if it is None:
        return False
    if want is None:                         # pack / box / no unit: the count of packs must match
        return abs(pick.get("count", 1) - float(label_q)) < 1e-6
    size, base = mr.pack(it["pack_size"])
    total = size * pick.get("count", 1)
    if base == "bunch" and want[1] == "g" and it.get("pack_weight_g"):
        return True                          # greens by the bunch: "100 g coriander" = 1 bunch (weights are rough)
    if {base, want[1]} <= {"g", "ml"} or base == want[1]:
        return abs(total - want[0]) < 1e-6
    return False


def qty_in_store(ptype, label_q, label_u):
    """Can the store make this exact quantity for this type? Same test as Recommend: n packs of one in-stock size."""
    if not label_q.strip() or mr.wanted(float(label_q), label_u or None) is None:
        return True                          # no quantity, or a pack count ("2 packet"): any size will do
    want = mr.wanted(float(label_q), label_u or None)
    for it in mr.CATALOG:
        if it["product_type"] == ptype and it["in_stock"] == "yes":
            n = max(1, math.ceil(want[0] / mr.pack(it["pack_size"])[0] - 1e-9))
            if pick_adds_up({"item_id": it["item_id"], "count": n}, label_q, label_u):
                return True
    return False


def brand_words():
    words = {r["brand"].lower().strip() for r in mr.CATALOG if len(r["brand"].strip()) > 2} | EXTRA_BRANDS
    types = {r["product_type"].lower() for r in mr.CATALOG}       # a brand called "Tofu" is not a brand on a list
    return {w for w in words if w not in GENERIC and w not in types}


def named_brand(text, brands):
    t = " " + " ".join(norm(text)) + " "
    hits = [b for b in brands if f" {' '.join(norm(b))} " in t]
    return max(hits, key=len) if hits else None


GROUPS = {"cooking oil": {"groundnut oil", "sunflower oil", "coconut oil"}}   # category lines with a top-3 (user, Day 7)


def group_of(r):
    """The group a category line names ("category: cooking oil (...)" -> "cooking oil"), if it has a top-3 rule."""
    g = r["notes"].split(":", 1)[1].split("(")[0].strip().lower()
    return g if g in GROUPS else None


def label_kind(r):
    if r["notes"].strip().lower().startswith("category"):
        return "category"
    if r["not_in_catalog"].strip().lower() == "yes":
        return "not_in_catalog"
    return "product"


def align(labels, rows):
    """Greedy pairing of labelled lines with app lines by text, product type and position."""
    cands = []
    nl, nr = len(labels), len(rows)
    for i, l in enumerate(labels):
        for j, r in enumerate(rows):
            ts = max(text_sim(l["written_text"], r.get("original")), text_sim(l["written_text"], r.get("parsed")))
            tm = 1.0 if l["product_type"] and r.get("match") == l["product_type"] and r.get("status") != "not_available" else 0.0
            pos = 1 - abs(i / max(1, nl - 1) - j / max(1, nr - 1)) if nl > 1 and nr > 1 else 1.0
            s = 0.6 * ts + 0.3 * tm + 0.1 * pos
            if ts >= 0.35 or tm:
                cands.append((s, i, j))
    pairs, used_l, used_r = {}, set(), set()
    for s, i, j in sorted(cands, reverse=True):
        if s >= 0.3 and i not in used_l and j not in used_r:
            pairs[i] = j
            used_l.add(i)
            used_r.add(j)
    # Text in two scripts can't be compared ("ondu kg akki hittu" vs "1 ಕೆಜಿ ಅಕ್ಕಿ ಹಿಟ್ಟು"), so such a line would count
    # twice, as missing and as extra. Pair what is left in order, between lines already paired, when the scripts differ.
    # These lines are wrong either way (a right product type would have paired above); this only stops double counting.
    anchors = [(-1, -1)] + sorted(pairs.items()) + [(nl, nr)]
    for (a_i, a_j), (b_i, b_j) in zip(anchors, anchors[1:]):
        free_r = [j for j in range(a_j + 1, b_j) if j not in used_r]
        for i in (i for i in range(a_i + 1, b_i) if i not in used_l):
            j = next((j for j in free_r if indic(labels[i]["written_text"]) != indic(rows[j].get("original"))), None)
            if j is None:
                continue
            pairs[i] = j
            used_l.add(i)
            used_r.add(j)
            free_r = [x for x in free_r if x > j]
    extra = [j for j in range(nr) if j not in used_r]
    return pairs, extra


def indic(text):
    """True if the text is mostly in an Indian script rather than English letters."""
    letters = [c for c in (text or "") if c.isalpha()]
    return bool(letters) and sum(ord(c) > 0x900 for c in letters) * 2 > len(letters)


def stage_hint(variant, l, r, tags):
    if "missing_line" in tags:
        return "understand (line not found)" if variant.endswith("-typed") else "read or understand (line not found)"
    if "wrong_quantity" in tags and "wrong_product" not in tags:
        return "understand (quantity)"
    if {"lookalike_picked", "category_forced"} & set(tags):
        return "match"
    if "wrong_product" in tags or "said_not_available" in tags:
        terms = mr.TERMS.get(l["product_type"], set())
        parsed = mr.norm(r.get("parsed") or r.get("original") or "")
        if parsed and any(mr.similarity(parsed, t) >= 0.85 for t in terms):
            return "match"
        return {"B": "read+understand"}.get(variant, "understand (typed list: no read step)" if variant.endswith("-typed") else "read or understand")
    return ""


def pct(n, d):
    return n / d if d else None


def fmt(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def percentile(vals, p):
    vals = sorted(vals)
    if not vals:
        return None
    k = max(0, min(len(vals) - 1, math.ceil(p / 100 * len(vals)) - 1))   # nearest rank
    return vals[k]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_id")
    ap.add_argument("--labels", default=LABELS)
    a = ap.parse_args()
    rdir = os.path.join(OUT, a.run_id)
    meta = json.load(open(os.path.join(rdir, "meta.json")))
    labels = defaultdict(list)
    for r in csv.DictReader(open(a.labels, encoding="utf-8-sig")):
        if r["check_status"] == "checked" and r["list_id"] in meta["lists"]:
            labels[r["list_id"]].append(r)
    for v in labels.values():
        v.sort(key=lambda r: int(r["line_no"]))
    brands = brand_words()

    results, per_list = [], []
    for v in meta["variants"]:
        for lid in meta["lists"]:
            p = os.path.join(rdir, "outputs", v, lid + ".json")
            if not os.path.exists(p):
                continue
            o = json.load(open(p))
            rows = o["rows"]
            per_list.append({"variant": v, "list_id": lid, "input_type": o["input_type"], "edge_case": o["edge_case"],
                             "seconds": o.get("seconds", 0), "cost_inr": o.get("cost_inr", 0), "error": o.get("error"),
                             "app_lines": len(rows), "check": sum(r["status"] == "check" for r in rows)})
            pairs, extra = align(labels[lid], rows)
            for i, l in enumerate(labels[lid]):
                r = rows[pairs[i]] if i in pairs else None
                kind = label_kind(l)
                tags, top3, qty_sold = [], None, None
                if r is None:
                    right = False
                    tags.append("missing_line")
                elif kind == "category":
                    right = r["status"] == "check"
                    if not right:
                        tags.append("category_forced" if r["status"] == "ready" else "category_said_not_available")
                    if group_of(l):
                        top3 = any(t in GROUPS[group_of(l)] and
                                   (not qty_in_store(t, l["quantity"], l["unit"]) or pick_adds_up(pk, l["quantity"], l["unit"]))
                                   for pk in r.get("picks", [])[:3] for t in [ITEM.get(pk["item_id"], {}).get("product_type")])
                elif kind == "not_in_catalog":
                    right = r["status"] == "not_available"
                    if not right:
                        tags.append("lookalike_picked")
                else:
                    type_ok = r["status"] != "not_available" and r["match"] == l["product_type"]
                    qty_ok = same_qty(l["quantity"], l["unit"], r.get("quantity"), r.get("unit"))
                    right = type_ok and qty_ok
                    if r["status"] == "not_available":
                        tags.append("said_not_available")
                    elif not type_ok:
                        tags.append("wrong_product")
                    if not qty_ok:
                        tags.append("wrong_quantity")
                    qty_sold = qty_in_store(l["product_type"], l["quantity"], l["unit"])
                    top3 = any(ITEM.get(pk["item_id"], {}).get("product_type") == l["product_type"] and
                               (not qty_sold or pick_adds_up(pk, l["quantity"], l["unit"])) for pk in r.get("picks", [])[:3])
                if kind == "category" and group_of(l) and top3 is None:
                    top3 = False                     # a missing cooking-oil line is a top-3 miss, like a product line
                confident_wrong = (not right) and r is not None and r["status"] == "ready"
                brand = named_brand(l["written_text"], brands)
                brand_shown = None
                if brand and r is not None:
                    brand_shown = any(brand in f"{pk.get('brand') or ''} {pk.get('name') or ''}".lower() or
                                      (pk.get("brand") and pk["brand"].lower() in brand)
                                      for pk in r.get("picks", [])[:3])    # Red Label's brand field is Brooke Bond
                results.append({
                    "variant": v, "list_id": lid, "line_no": l["line_no"], "input_type": o["input_type"], "edge_case": o["edge_case"],
                    "kind": kind, "written_text": l["written_text"], "label_type": l["product_type"],
                    "label_qty": f"{l['quantity']} {l['unit']}".strip(), "label_notes": l["notes"],
                    "app_text": (r or {}).get("original", ""), "app_parsed": (r or {}).get("parsed", ""),
                    "app_type": (r or {}).get("match", ""), "app_qty": "" if r is None else f"{r.get('quantity') if r.get('quantity') is not None else ''} {r.get('unit') or ''}".strip(),
                    "app_status": (r or {}).get("status", "missing"), "app_confidence": (r or {}).get("confidence", ""),
                    "right": "yes" if right else "no", "top3_hit": "" if top3 is None else ("yes" if top3 else "no"),
                    "qty_in_store": "" if qty_sold is None else ("yes" if qty_sold else "no"),
                    "confidently_wrong": "yes" if confident_wrong else "no", "tags": ";".join(tags),
                    "stage_hint": "" if right else stage_hint(v, l, r or {}, tags),
                    "named_brand": brand or "", "brand_shown": "" if brand_shown is None else ("yes" if brand_shown else "no")})
            for j in extra:
                r = rows[j]
                results.append({
                    "variant": v, "list_id": lid, "line_no": "", "input_type": o["input_type"], "edge_case": o["edge_case"],
                    "kind": "extra", "written_text": "", "label_type": "", "label_qty": "", "label_notes": "",
                    "app_text": r.get("original", ""), "app_parsed": r.get("parsed", ""), "app_type": r.get("match", ""),
                    "app_qty": f"{r.get('quantity') if r.get('quantity') is not None else ''} {r.get('unit') or ''}".strip(),
                    "app_status": r["status"], "app_confidence": r.get("confidence", ""), "right": "no", "top3_hit": "", "qty_in_store": "",
                    "confidently_wrong": "yes" if r["status"] == "ready" else "no", "tags": "extra_line",
                    "stage_hint": "understand (extra or cancelled item, or a bad split)", "named_brand": "", "brand_shown": ""})

    sdir = os.path.join(rdir, "score")
    os.makedirs(sdir, exist_ok=True)
    cols = list(results[0].keys()) if results else []
    with open(os.path.join(sdir, "line_results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(results)

    summary = {}
    for v in meta["variants"]:
        R = [x for x in results if x["variant"] == v]
        L = [x for x in R if x["kind"] != "extra"]
        P = [x for x in L if x["kind"] == "product"]
        N = [x for x in L if x["kind"] == "not_in_catalog"]
        C = [x for x in L if x["kind"] == "category"]
        T = P + [x for x in C if x["top3_hit"]]          # top-3 counts product lines and cooking-oil lines
        X = [x for x in R if x["kind"] == "extra"]
        B = [x for x in L if x["named_brand"]]
        lists = [x for x in per_list if x["variant"] == v]
        app_lines = sum(x["app_lines"] for x in lists)
        right = sum(x["right"] == "yes" for x in L)
        s = {
            "lists": len(lists), "failed_lists": [x["list_id"] for x in lists if x["error"]],
            "labelled_lines": len(L), "extra_lines": len(X), "missing_lines": sum("missing_line" in x["tags"] for x in L),
            "line_accuracy": pct(right, len(L) + len(X)), "labelled_lines_right": right,
            "product_type_right": pct(sum(x["app_type"] == x["label_type"] and x["app_status"] != "not_available" for x in P), len(P)),
            "top3_hit": pct(sum(x["top3_hit"] == "yes" for x in T), len(T)), "product_lines": len(P),
            "not_available_handled": f"{sum(x['right'] == 'yes' for x in N)} of {len(N)}",
            "category_handled": f"{sum(x['right'] == 'yes' for x in C)} of {len(C)}",
            "confidently_wrong": sum(x["confidently_wrong"] == "yes" for x in R),
            "ask_back_rate": pct(sum(x["check"] for x in lists), app_lines),
            "named_brand_shown": f"{sum(x['brand_shown'] == 'yes' for x in B)} of {len(B)}",
            "cost_per_list_inr": round(sum(x["cost_inr"] for x in lists) / len(lists), 3) if lists else None,
            "cost_per_photo_inr": round(sum(x["cost_inr"] for x in lists if x["input_type"] == "photo") / max(1, sum(x["input_type"] == "photo" for x in lists)), 3),
            "cost_per_voice_inr": round(sum(x["cost_inr"] for x in lists if x["input_type"] == "voice") / max(1, sum(x["input_type"] == "voice" for x in lists)), 3),
            "p50_seconds": percentile([x["seconds"] for x in lists], 50), "p95_seconds": percentile([x["seconds"] for x in lists], 95),
            "tags": dict(Counter(t for x in R for t in x["tags"].split(";") if t)),
            "stage_hints": dict(Counter(x["stage_hint"] for x in R if x["stage_hint"])),
            "by_group": {},
        }
        for it in ("photo", "voice"):
            for ec in ("no", "yes"):
                g = [x for x in R if x["input_type"] == it and x["edge_case"] == ec]
                gl = [x for x in g if x["kind"] != "extra"]
                if g:
                    s["by_group"][f"{it}, {'edge case' if ec == 'yes' else 'normal'}"] = {
                        "lines": len(gl), "line_accuracy": pct(sum(x["right"] == "yes" for x in gl), len(g))}
        s["meets_launch_threshold"] = bool(s["line_accuracy"] is not None and s["top3_hit"] is not None and
                                           s["line_accuracy"] >= LAUNCH["line_accuracy"] and s["top3_hit"] >= LAUNCH["top3"])
        summary[v] = s
    json.dump({"run_id": a.run_id, "split": meta["split"], "variants": summary}, open(os.path.join(sdir, "summary.json"), "w"), indent=1)

    vs = meta["variants"]
    md = [f"# Bake-off score: {a.run_id} ({meta['split']} lists)", "",
          f"{len(meta['lists'])} lists. Scored against data/labels/labels_checked.csv (checked rows only).", "",
          "| Metric | " + " | ".join(vs) + " |", "|---|" + "---|" * len(vs)]
    rowsmd = [("Line accuracy (target 85%; extra lines count against it)", lambda s: fmt(s["line_accuracy"])),
              ("Labelled lines right", lambda s: f"{s['labelled_lines_right']} of {s['labelled_lines']}"),
              ("Product type right (product lines)", lambda s: fmt(s["product_type_right"])),
              ("Top-3 hit (target 90%)", lambda s: fmt(s["top3_hit"])),
              ("\"Not available\" handled", lambda s: s["not_available_handled"]),
              ("Category lines handled", lambda s: s["category_handled"]),
              ("Extra lines (e.g. cancelled item kept)", lambda s: str(s["extra_lines"])),
              ("Missing lines", lambda s: str(s["missing_lines"])),
              ("Confidently wrong (ready but wrong)", lambda s: str(s["confidently_wrong"])),
              ("Ask-back rate (Check these; target ≤ 20%)", lambda s: fmt(s["ask_back_rate"])),
              ("Cost per list, ₹ (photo / voice)", lambda s: f"{s['cost_per_list_inr']} ({s['cost_per_photo_inr']} / {s['cost_per_voice_inr']})"),
              ("Time per list, p50 / p95 (s)", lambda s: f"{s['p50_seconds']} / {s['p95_seconds']}"),
              ("Named brand shown (side metric)", lambda s: s["named_brand_shown"]),
              ("Failed lists", lambda s: ", ".join(s["failed_lists"]) or "none"),
              ("Meets launch threshold", lambda s: "yes" if s["meets_launch_threshold"] else "no")]
    for name, f in rowsmd:
        md.append(f"| {name} | " + " | ".join(f(summary[v]) for v in vs) + " |")
    md += ["", "## Line accuracy by group", "", "| Group | " + " | ".join(vs) + " |", "|---|" + "---|" * len(vs)]
    groups = sorted({g for v in vs for g in summary[v]["by_group"]})
    for g in groups:
        md.append(f"| {g} | " + " | ".join(
            (f"{fmt(summary[v]['by_group'][g]['line_accuracy'])} ({summary[v]['by_group'][g]['lines']} lines)" if g in summary[v]["by_group"] else "") for v in vs) + " |")
    md += ["", "## Error types", "", "| Error | " + " | ".join(vs) + " |", "|---|" + "---|" * len(vs)]
    for t in sorted({t for v in vs for t in summary[v]["tags"]}):
        md.append(f"| {t} | " + " | ".join(str(summary[v]["tags"].get(t, 0)) for v in vs) + " |")
    md += ["", "## Where it went wrong (hint)", "", "| Step | " + " | ".join(vs) + " |", "|---|" + "---|" * len(vs)]
    for t in sorted({t for v in vs for t in summary[v]["stage_hints"]}):
        md.append(f"| {t} | " + " | ".join(str(summary[v]["stage_hints"].get(t, 0)) for v in vs) + " |")
    md += ["", "Every line, with the label and each variant's answer: line_results.csv (filter right = no)."]
    open(os.path.join(sdir, "summary.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))
    print(f"\nsaved in {os.path.relpath(sdir, ROOT)}")


if __name__ == "__main__":
    main()
