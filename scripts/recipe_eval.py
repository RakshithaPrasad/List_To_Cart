"""Score the recipe step (scripts/recipes.py) against the answer key in data/recipes_eval.json.

Per case: dish + servings + diet -> recipes.expand() (cached replies are free; new ones are one Gemini call each),
then, with no model involved:
  diet violations  ingredient lines the diet forbids (data/diet_rules.json); target 0
  recall           essential ingredients present / essential ingredients expected
  precision        lines that are essential or optional / all lines
  amounts          main ingredients whose scaled amount ("need") is inside the expected range
  store coverage   lines with a catalog product type / all lines (diagnostic)

Rules, as for the bake-off: fixes come only from the tuning split; the test split is run once, after the fixes,
and needs --frozen-from <tuning run> with the same fingerprint (recipes.py, diet_rules.json, the answer key).

Run from the project root:
  /usr/bin/python3 -I scripts/recipe_eval.py --self-test                 scorer check on made-up lines, no API calls
  /usr/bin/python3 -I scripts/recipe_eval.py --split tuning              plan only: which cases would call Gemini, cost
  /usr/bin/python3 -I scripts/recipe_eval.py --split tuning --go         run and score -> data/recipes/eval/<run>/
  /usr/bin/python3 -I scripts/recipe_eval.py --split test --frozen-from <tuning run> --go
"""
import argparse, datetime, hashlib, json, os, re, statistics, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recipes as rc

ROOT = rc.ROOT
KEY = os.path.join(ROOT, "data", "recipes_eval.json")
OUT = os.path.join(ROOT, "data", "recipes", "eval")
EST_INR = 1.5                      # per new dish, measured on the first dishes (₹1.2-1.7)
ALWAYS_OK = ["water", "salt", "ice"]


def fingerprint():
    h = hashlib.sha256()
    for p in (os.path.join(ROOT, "scripts", "recipes.py"), os.path.join(ROOT, "data", "diet_rules.json"), KEY):
        h.update(open(p, "rb").read())
    return h.hexdigest()[:12]


def has(text, words):
    """Any of the words in text as whole words (a plural s/es allowed)."""
    return any(re.search(rf"\b{re.escape(w)}(s|es)?\b", text) for w in words)


def line_text(l):
    return f"{l.get('name') or ''} | {l.get('product_type') or ''}".lower()


def finds(e, l):
    t = line_text(l)
    return has(t, e["match"]) and not has(t, e.get("exclude", []))


def in_range(e, l):
    """True / False if the scaled amount can be compared with the expected range, else None."""
    rng, need, unit = e.get("amount"), l.get("need"), l.get("unit")
    if not rng or not need:
        return None
    if unit in ("g", "ml") and "g" in rng:
        lo, hi = rng["g"]
    elif unit in rng:
        lo, hi = rng[unit]
    elif unit == "bunch" and "g" in rng and l.get("product_type"):
        w = [b for _, u, b in rc.packs(l["product_type"]) if u == "bunch" and b]
        if not w:
            return None
        need, (lo, hi) = need * w[0], rng["g"]
    else:
        return None
    return lo <= need <= hi


def score(case, lines):
    found, missing, amounts = [], [], []
    for e in case["essential"]:
        hit = [l for l in lines if finds(e, l)]
        (found if hit else missing).append(e["name"])
        if hit and e.get("amount"):
            ok = in_range(e, hit[0])
            amounts.append({"name": e["name"], "need": hit[0].get("need"), "unit": hit[0].get("unit"),
                            "expected": e["amount"], "ok": ok})
    allowed = case.get("optional", []) + ALWAYS_OK
    extras = [l["name"] for l in lines
              if not any(finds(e, l) for e in case["essential"]) and not has(line_text(l), allowed)]
    violations = rc.diet_problems(lines, case["diet"])
    n = len(lines)
    return {"found": found, "missing": missing, "extras": extras, "amounts": amounts,
            "violations": [f"{a} ({w})" for a, w in violations],
            "recall": round(len(found) / len(case["essential"]), 3),
            "precision": round((n - len(extras)) / n, 3) if n else 0,
            "coverage": round(sum(1 for l in lines if l.get("product_type")) / n, 3) if n else 0}


def summary(run, results):
    rows = [r for r in results if "score" in r]
    ess = sum(len(r["score"]["found"]) + len(r["score"]["missing"]) for r in rows)
    fnd = sum(len(r["score"]["found"]) for r in rows)
    lines = sum(r["n_lines"] for r in rows)
    extra = sum(len(r["score"]["extras"]) for r in rows)
    amt = [a["ok"] for r in rows for a in r["score"]["amounts"] if a["ok"] is not None]
    cov = sum(r["score"]["coverage"] * r["n_lines"] for r in rows)
    viol = sum(len(r["score"]["violations"]) for r in rows)
    paid = [r for r in rows if not r["cached"]]
    secs = sorted(r["seconds"] for r in paid)
    out = [f"# Recipe eval: {run['run_id']} ({run['split']})", "",
           f"Fingerprint {run['fingerprint']}, recipes.py VERSION {run['version']}, {run['when']}."
           + (f" Frozen from {run['frozen_from']}." if run.get("frozen_from") else ""), "",
           "| Measure | Result |", "| --- | --- |",
           f"| Diet violations (target 0) | **{viol}** |",
           f"| Essential ingredients present (recall) | {fnd}/{ess} = {fnd / ess:.0%} |" if ess else "",
           f"| Lines that belong (precision) | {lines - extra}/{lines} = {(lines - extra) / lines:.0%} |" if lines else "",
           f"| Main amounts in range | {sum(amt)}/{len(amt)} = {sum(amt) / len(amt):.0%} |" if amt else "| Main amounts in range | none comparable |",
           f"| Lines the store carries (diagnostic) | {cov / lines:.0%} |" if lines else "",
           f"| Gemini calls this run | {len(paid)}, ₹{sum(r['cost_inr'] for r in paid):.2f}"
           + (f", median {statistics.median(secs)} s, max {secs[-1]} s" if secs else "") + " |", "",
           "| Case | Dish | Viol. | Recall | Precision | Amounts | Missing | Extra lines |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in results:
        if "error" in r:
            out.append(f"| {r['id']} | {r['label']} | error: {r['error']} | | | | | |")
            continue
        s = r["score"]
        am = ", ".join(f"{a['name']} {a['need']:g} {a['unit']} {'ok' if a['ok'] else 'n/a' if a['ok'] is None else 'OUT'}"
                       for a in s["amounts"])
        out.append(f"| {r['id']} | {r['label']} | {len(s['violations']) or ''} {', '.join(s['violations'])} | "
                   f"{s['recall']:.0%} | {s['precision']:.0%} | {am} | {', '.join(s['missing'])} | {', '.join(s['extras'])} |")
    return "\n".join(x for x in out if x != "") + "\n"


def self_test():
    """Made-up lines built from the key: every case should score 100% with no violations."""
    key = json.load(open(KEY))["cases"]
    bad = 0
    for c in key:
        lines = []
        for e in c["essential"]:
            rng = e.get("amount", {})
            unit, (lo, hi) = next(iter(rng.items())) if rng else ("g", (10, 10))
            lines.append({"name": e["match"][0], "product_type": None, "need": (lo + hi) / 2, "unit": unit})
        s = score(c, lines)
        ok = s["recall"] == 1 and not s["extras"] and all(a["ok"] for a in s["amounts"])
        if not ok or s["violations"]:
            bad += 1
            print(c["id"], "self-test fails:", s["missing"], s["extras"], s["violations"], s["amounts"])
    trap = score(key[1], [{"name": "onion", "product_type": "onion", "need": 100, "unit": "g"},
                          {"name": "boiled potatoes", "product_type": "potato", "need": 100, "unit": "g"}])
    print("Jain trap (onion, potato) -> violations:", trap["violations"], "| 'boiled' is not oil:",
          "oil" not in " ".join(trap["found"]))
    print(f"self-test: {len(key) - bad}/{len(key)} cases score 100% on their own key")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["tuning", "test"])
    ap.add_argument("--cases", help="comma-separated ids, e.g. T1,T4")
    ap.add_argument("--run", help="run id (default <split>-<time>)")
    ap.add_argument("--frozen-from", help="the tuning run this test run is frozen from")
    ap.add_argument("--go", action="store_true", help="actually call Gemini for cases not in the cache")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.split:
        sys.exit("give --split tuning|test (or --self-test)")
    cases = [c for c in json.load(open(KEY))["cases"] if c["split"] == a.split]
    if a.cases:
        want = set(a.cases.split(","))
        cases = [c for c in cases if c["id"] in want]
    fp = fingerprint()
    if a.split == "test":
        if not a.frozen_from:
            sys.exit("a test run needs --frozen-from <tuning run>")
        prev = json.load(open(os.path.join(OUT, a.frozen_from, "results.json")))["run"]
        if prev["fingerprint"] != fp:
            sys.exit(f"refused: code, diet rules or answer key changed since {a.frozen_from} "
                     f"({prev['fingerprint']} -> {fp})")
    new = [c for c in cases if not os.path.exists(rc.cache_path(c["dish"], c["servings"], c["diet"]))]
    print(f"{len(cases)} {a.split} cases; {len(cases) - len(new)} cached (free), {len(new)} need a Gemini call "
          f"(~₹{len(new) * EST_INR:.0f}): {', '.join(c['id'] + ' ' + c['dish'] for c in new) or 'none'}")
    if not a.go:
        print("Plan only. Add --go to run.")
        return
    run = {"run_id": a.run or f"{a.split}-{datetime.datetime.now():%Y%m%d-%H%M}", "split": a.split,
           "fingerprint": fp, "version": rc.VERSION, "when": f"{datetime.datetime.now():%Y-%m-%d %H:%M}",
           "frozen_from": a.frozen_from, "cases": [c["id"] for c in cases]}
    results = []
    for c in cases:
        label = f"{c['dish']}, {c['servings']}" + (f", {rc.DIETS[c['diet']]['label']}" if c["diet"] else "")
        print(f"  {c['id']} {label} ...", flush=True)
        try:
            x = rc.expand(c["dish"], c["servings"], c["diet"])
        except Exception as e:
            results.append({"id": c["id"], "label": label, "error": str(e)[:200]})
            continue
        lines = [{k: l[k] for k in ("name", "product_type", "need", "unit", "pantry")} for l in x["lines"]]
        results.append({"id": c["id"], "label": label, "cached": x["cached"], "n_lines": len(lines),
                        "seconds": 0 if x["cached"] else sum(k["seconds"] for k in x["calls"]),
                        "cost_inr": 0 if x["cached"] else round(sum(k["cost_inr"] for k in x["calls"]), 2),
                        "retried": len(x["calls"]) > 1, "kg": x["kg"], "lines": lines,
                        "steps": x["recipe"].get("steps", []), "score": score(c, lines)})
    d = os.path.join(OUT, run["run_id"])
    os.makedirs(d, exist_ok=True)
    json.dump({"run": run, "results": results}, open(os.path.join(d, "results.json"), "w"), indent=1, ensure_ascii=False)
    md = summary(run, results)
    open(os.path.join(d, "summary.md"), "w").write(md)
    print("\n" + md + f"\nWritten to {os.path.relpath(d, ROOT)}/")


if __name__ == "__main__":
    main()
