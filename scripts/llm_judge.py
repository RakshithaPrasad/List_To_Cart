"""LLM-as-judge for variant B's answers, checked against the user's labels with Cohen's Kappa.

A second model (default: Qwen 2.5 3B, run locally with Ollama: free, nothing leaves the laptop) grades each line the
app produced: right or wrong. It sees only text (the line as the app wrote it down, and what the app did with it),
never the photo or audio, so it checks Understand + Match + the status, not Read (B reads 100% of photo and 95% of
voice lines right on the test run: scripts/transcription_score.py).

The model answers factual questions (what the line asks for, a group?, does the store sell it?, same product?,
quantity right?) and the code applies the rules of bakeoff_score.py: a product line is right when the product type is what the line asks for and the
quantity was understood as written (status Ready or Check these both fine); an item the store doesn't sell is right
only as "Not available"; a category line (vegetables, any oil, a brand standing for several products) only as
"Check these". Examples in the prompt come from TUNING lists only, so the test-run Kappa is fair.

  /usr/bin/python3 -I scripts/llm_judge.py tuning3          # practice: fix the prompt here
  /usr/bin/python3 -I scripts/llm_judge.py test1            # the reported Kappa (run once, prompt frozen)
  /usr/bin/python3 -I scripts/llm_judge.py demo_log         # no labels: the judge's verdicts only
  options: --model qwen2.5:3b  --limit N (first N lines, for a quick look)
Needs `ollama serve` running and the model pulled (`ollama pull qwen2.5:3b`).
Writes data/bakeoff/<run>/judge/<model>.csv and summary.md (demo_log: data/demo_log/judge/).
"""
import argparse, csv, json, os, sys, time, urllib.request
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import match_recommend as mr       # noqa: E402  (catalog only; no API calls)

def _store():
    names = {}
    for r in mr.CATALOG:
        names.setdefault(r["product_type"], set()).update(a.strip() for a in r["also_called"].split(",") if a.strip())
    return "\n".join(f"- {t}" + (f" (also called: {', '.join(sorted(n)[:6])})" if n else "") for t, n in sorted(names.items()))


ITEM = {r["item_id"]: r for r in mr.CATALOG}
VERSION = "v3"     # v3: the whole list shown (group quantities), softer variety rule, general names; tuning examples only
# v2 (after the v1 practice run on tuning lists, Kappa 0.23): the model answers simple factual questions and the code
# applies the scoring rules; no top pick shown (v1 judged pick names); the store's local names included.
# Every example below comes from a TUNING list (P01, P07, P08, V05, V11), never from the test lists.
RULES = f"""You help check a grocery app. A customer's shopping-list line was turned by the app into a product type, a quantity and a status. You see the whole list for context; the line to judge is marked >>. Answer simple factual questions about that line only.

The store sells only these product types (with local names):
{_store()}

Questions:
- asks_for: what the line asks for, in plain English (translate local-language words).
- general_group: true if the line names a group, not one product: "vegetables", "fruits", "oil" or "cooking oil" with no kind, or a brand that makes several kinds (for example "Fortune - 3 l" means some cooking oil). Otherwise false.
- store_sells: true if the store sells the product the line asks for. A describing word still means the plain product: size or grade ("ದಪ್ಪ ಅಕ್ಕಿ" = thick rice = rice: true; "sanna rave" = fine rava: true), form or flavour ("ಕಲ್ಲು ಉಪ್ಪು" = rock salt = salt: true; "salted benne" = butter: true; "Lime dishwash liquid" = dishwash liquid: true), a pack count ("Maggi - pack of 8": true). False only when the line asks for a different kind of product the store doesn't list. Examples: "jola" = jowar: true; "avalakki" = poha: true; "makhan" = butter: true; "Bambino" (a vermicelli brand) = vermicelli: true. "A2 Milk" or "Sourdough bread" or "Greek yogurt" or "organic ghee": false (the store has the plain product, not that variety). "Coconut 2" (whole coconuts): false (the store sells coconut oil, not coconuts).
- type_matches: true if the app's product type is the same thing the line asks for (local names and brand names count). If the line names a general product and the app picked a common kind of it, true ("Mirch" -> green chilli; "achaar" -> mixed veg pickle). If one list line names several products ("beans & carrot 1/4 kg each"), the app makes one line per product: judge only the product the app understood here.
- quantity_ok: true if the quantity the app understood is the quantity written (number words count: "eradu kg" = 2 kg, "half kg" = "aada kilo" = 0.5 kg = 500 g; "pack of 8" = 8). A quantity written once for several lines (a heading such as "1 kg each" above a group, or "1/4 kg each" for two products on one line) applies to each of them: true. You see only a transcript, not the photo: a quantity can come from a mark the transcript doesn't show (a bracket drawn around a group of lines with one quantity), so if the line shows no quantity, count any quantity the app understood as true unless the list shows a different quantity for that line.

Answer only JSON: {{"asks_for": "...", "general_group": true/false, "store_sells": true/false, "type_matches": true/false, "quantity_ok": true/false}}"""


def describe(r, context=()):
    """The app's answer for one line, in words (no top pick: the scoring doesn't use it)."""
    status = {"ready": "Ready (pre-selected)", "check": "Check these (the customer chooses)",
              "not_available": "Not available"}[r["status"]]
    q = f'{r["quantity"]:g} {r["unit"] or ""}'.strip() if isinstance(r.get("quantity"), (int, float)) else "none"
    whole = "".join(f'{">> " if t == r["original"] else "   "}{t}\n' for t in context)
    return ((f'Whole list:\n{whole}\n' if whole else "") + f'List line: {r["original"]}\nApp understood: product "{r.get("parsed") or ""}", quantity {q}\n'
            f'App\'s product type: {r.get("match")}\nApp\'s status: {status}')


def decide(a, status):
    """The scoring rules (bakeoff_score.py), applied by code to the model's answers."""
    if a["general_group"]:
        return "right" if status == "check" else "wrong"
    if not a["store_sells"]:
        return "right" if status == "not_available" else "wrong"
    return "right" if status != "not_available" and a["type_matches"] and a["quantity_ok"] else "wrong"


def ask(model, text, status):
    body = {"model": model, "stream": False, "format": "json", "keep_alive": "30m", "options": {"temperature": 0},
            "messages": [{"role": "system", "content": RULES}, {"role": "user", "content": text}]}
    if model.startswith("qwen3"):
        body["think"] = False      # Qwen 3.x thinks by default: slower, and the reply is no longer plain JSON
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    keys = ("general_group", "store_sells", "type_matches", "quantity_ok")
    for _ in range(3):
        try:
            out = json.loads(json.load(urllib.request.urlopen(req, timeout=600))["message"]["content"])
            a = {k: out[k] if isinstance(out[k], bool) else str(out[k]).strip().lower() == "true" for k in keys}
            why = f'asks for {out.get("asks_for", "?")}; ' + ", ".join(f"{k}={a[k]}" for k in keys)
            return decide(a, status), why
        except (ValueError, KeyError, OSError, TypeError):
            pass
    return "unclear", ""


def kappa(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ha, hb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ha[k] / n * hb[k] / n for k in ("right", "wrong"))
    return (po - pe) / (1 - pe) if pe < 1 else float("nan"), po


def labelled_lines(run):
    """B's rows paired with the user's verdict (right column of the scored run)."""
    base = os.path.join(ROOT, "data", "bakeoff", run)
    L = [x for x in csv.DictReader(open(os.path.join(base, "score", "line_results.csv"), encoding="utf-8"))
         if x["variant"] == "B" and x["written_text"] and x["app_text"]]
    rows, used, out = {}, set(), []
    for x in L:
        if x["list_id"] not in rows:
            rows[x["list_id"]] = json.load(open(os.path.join(base, "outputs", "B", x["list_id"] + ".json")))["rows"]
        i = next(i for i, r in enumerate(rows[x["list_id"]])
                 if (x["list_id"], i) not in used and r["original"] == x["app_text"])
        used.add((x["list_id"], i))
        out.append(dict(list_id=x["list_id"], line_no=x["line_no"], kind=x["kind"], written=x["written_text"],
                        human="right" if x["right"] == "yes" else "wrong", row=rows[x["list_id"]][i],
                        context=list(dict.fromkeys(r["original"] for r in rows[x["list_id"]]))))
    return out, os.path.join(base, "judge")


def demo_lines():
    out = []
    for c in map(json.loads, open(os.path.join(ROOT, "data", "demo_log", "calls.jsonl"), encoding="utf-8")):
        for n, l in enumerate(c.get("lines", []), 1):
            row = {**l, "picks": [{"item_id": p[0], "count": p[1]} for p in l.get("picks") or []]}
            out.append(dict(list_id=c["call_id"], line_no=n, kind="", written=l["original"], human="", row=row,
                            context=list(dict.fromkeys(m["original"] for m in c.get("lines", [])))))
    return out, os.path.join(ROOT, "data", "demo_log", "judge")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--model", default="qwen2.5:3b")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    lines, dest = demo_lines() if a.run == "demo_log" else labelled_lines(a.run)
    lines = lines[:a.limit] if a.limit else lines
    os.makedirs(dest, exist_ok=True)
    tag = a.model.replace(":", "-").replace("/", "-") + "-" + VERSION
    t0 = time.time()
    for i, x in enumerate(lines, 1):
        x["judge"], x["reason"] = ask(a.model, describe(x["row"], x["context"]), x["row"]["status"])
        print(f'{i}/{len(lines)} {x["list_id"]} {x["written"][:30]:30} judge {x["judge"]:7} human {x["human"]}', flush=True)
    secs = time.time() - t0
    with open(os.path.join(dest, tag + ".csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["list_id", "line_no", "kind", "written_text", "app_type", "app_status", "human", "judge", "agree", "judge_reason"])
        for x in lines:
            w.writerow([x["list_id"], x["line_no"], x["kind"], x["written"], x["row"].get("match"), x["row"]["status"],
                        x["human"], x["judge"], "" if not x["human"] else x["human"] == x["judge"], x["reason"]])
    md = [f"# LLM judge: {a.run}, judge model {a.model}", "",
          f"{len(lines)} lines, {secs / 60:.1f} min ({secs / max(len(lines), 1):.1f} s a line), cost Rs 0 (local).", ""]
    if lines and lines[0]["human"]:
        pairs = [(x["human"], x["judge"]) for x in lines]
        k, po = kappa(pairs)
        c = Counter(pairs)
        md += [f"**Cohen's Kappa: {k:.2f}** (agreement {po:.0%}; trust the judge only if Kappa >= 0.6).", "",
               "| | Judge: right | Judge: wrong | Judge: unclear |", "|---|---|---|---|"]
        for h in ("right", "wrong"):
            md.append(f"| Human: {h} ({sum(v for (hh, _), v in c.items() if hh == h)}) | {c[(h, 'right')]} | {c[(h, 'wrong')]} | {c[(h, 'unclear')]} |")
        md += ["", "Disagreements (human first, then judge):", ""]
        md += [f'- {x["list_id"]} line {x["line_no"]} ({x["kind"]}): "{x["written"]}" -> {x["row"].get("match")}, '
               f'{x["row"]["status"]}. Human {x["human"]}, judge {x["judge"]}: {x["reason"]}'
               for x in lines if x["human"] != x["judge"]]
    else:
        c = Counter(x["judge"] for x in lines)
        md += [f"No labels: judge says right {c['right']}, wrong {c['wrong']}, unclear {c['unclear']} "
               f"(estimated line accuracy {c['right'] / max(len(lines), 1):.0%})."]
    open(os.path.join(dest, tag + "-summary.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
