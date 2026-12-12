"""Labelling tool: builds the golden-set answer key, pre-filled so the user only corrects it.

1. Finds every list in data/lists/photos/ and data/lists/voice/ (sub-folder "different/" = edge cases; "debug/" is skipped),
   gives each a stable id (P01, V01, ...) in data/lists/index.csv, and spots duplicates by file content.
2. Asks Gemini to read each list: one row per item, the text as written or said, plus an English product
   name, quantity and unit. Answers are cached in data/labels/prefill/<id>.json, so reruns cost nothing.
   Splits the lists into tuning and test halves, half of each group (photo/voice x normal/edge case).
3. Maps each English product to a catalog product type with Match (spelling + meaning search).
4. Writes data/labels/labelling_sheet.csv for the user to check against the photo or voice note.
   Rows already in that sheet are never touched; only lists not yet in it are added.
   Also writes data/labels/product_types.csv: the 150 product types and their items, for reference.

Run:  /usr/bin/python3 -I scripts/make_labelling_sheet.py [--include-tests]
      --include-tests also adds the 4 inputs from data/experiments/test01-04 (useful before lists arrive).
"""
import base64, csv, hashlib, json, os, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import match_recommend as mr

LISTS = os.path.join(ROOT, "data/lists")
LABELS = os.path.join(ROOT, "data/labels")
INDEX = os.path.join(LISTS, "index.csv")
SHEET = os.path.join(LABELS, "labelling_sheet.csv")
MODEL = "gemini-4-hydrogen"
PHOTO = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".heic": "image/heic"}
VOICE = {".opus": "audio/ogg", ".ogg": "audio/ogg", ".m4a": "audio/mp4", ".mp3": "audio/mpeg", ".wav": "audio/wav", ".aac": "audio/aac"}
UNITS = {"kg", "g", "l", "ml", "pack", "dozen", "box", "piece", "bunch"}
COLUMNS = ["list_id", "split", "input_type", "edge_case", "line_no", "written_text", "product_type", "quantity", "unit",
           "not_in_catalog", "wanted_item_id", "check_status", "notes", "prefill_hint"]

PROMPT = """This is a household grocery list from India: a photo of a handwritten list or a voice note.
It may mix Kannada, Hindi and English, in Indian scripts or in English letters.
Return one entry per grocery item, in the order written or said. Split by meaning, not by pauses or punctuation.
For each item:
- written: the item exactly as written or said, in the original script and spelling (include its quantity words)
- product_en: the common English grocery name (e.g. akki = rice, hittu or atta = flour, dahi = curd, tuppa = ghee)
- kind: the word that makes it a specific variety a store's plain product may not cover (e.g. "brown" for brown bread,
  "A2" for A2 milk, "cherry" for cherry tomatoes, "low-fat" for low-fat curd, "organic", "liquid" for liquid
  detergent, "whole" for a whole grain or fruit rather than its flour or oil), or null for a plain item. Size, grade
  and how it is cut or ground are not a kind (thick or thin, fine or coarse, rock salt, curry cut: null)
- quantity: a number, or null if none was given (do not guess; "ondu" = 1, "eradu" = 2, "half" = 0.5)
- unit: one of kg, g, l, ml, pack, dozen, box, piece, bunch, or null ("kattu", "gaddi", "katta" = bunch)
- unsure: true if you cannot read or hear it clearly, or are guessing
Ignore names, phone numbers and addresses. Return JSON only: {"items": [ ... ]}"""
# Put before the list when it is typed text (the demo's paste box; the bake-off's B-typed variant)
TEXT_NOTE = "This time the list is typed text pasted from a phone notes app, not a photo or voice note.\n\nThe list:\n"


def gemini_key():
    if os.environ.get("GEMINI_API_KEY"):          # hosted (Render): set in the service's settings, never in git
        return os.environ["GEMINI_API_KEY"].strip()
    for line in open(os.path.join(ROOT, ".env")):
        if line.startswith("GEMINI_API_KEY="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("GEMINI_API_KEY missing from .env")


def sha1(path):
    return hashlib.sha1(open(path, "rb").read()).hexdigest()


def find_inputs(include_tests):
    found = []
    for kind, folder, types in (("photo", "photos", PHOTO), ("voice", "voice", VOICE)):
        base = os.path.join(LISTS, folder)
        for dirpath, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d != "debug"]     # debug/ = demo test files, not dataset lists
            for f in sorted(files):
                if os.path.splitext(f)[1].lower() in types:
                    p = os.path.join(dirpath, f)
                    found.append((kind, p, "yes" if "different" in os.path.relpath(p, base).split(os.sep) else "no"))
    if include_tests:
        for t in ("test01-gemini-handwritten", "test02-gemini-kannada-script"):
            found.append(("photo", os.path.join(ROOT, "data/experiments", t, "input-list-photo.jpg"), "no"))
        for t in ("test03-gemini-voice", "test04-gemini-voice-fast"):
            found.append(("voice", os.path.join(ROOT, "data/experiments", t, "input-voice-note.opus"), "no"))
    return found


TESTED = {}   # sha1 -> test name, for lists already used in tests 1-6 (they must go in the tuning half)
for t in ("test01-gemini-handwritten", "test02-gemini-kannada-script", "test03-gemini-voice", "test04-gemini-voice-fast"):
    for f in ("input-list-photo.jpg", "input-voice-note.opus"):
        p = os.path.join(ROOT, "data/experiments", t, f)
        if os.path.exists(p):
            TESTED[sha1(p)] = t


def update_index(inputs):
    rows = list(csv.DictReader(open(INDEX))) if os.path.exists(INDEX) else []
    by_hash = {r["sha1"]: r for r in rows}
    counters = {"photo": 0, "voice": 0}
    for r in rows:
        counters[r["input_type"]] = max(counters[r["input_type"]], int(r["list_id"][1:]))
    duplicates = []
    for kind, path, edge in inputs:
        h = sha1(path)
        rel = os.path.relpath(path, ROOT)
        if h in by_hash:
            known = by_hash[h]
            if known["file"] != rel and not os.path.exists(os.path.join(ROOT, known["file"])):
                known["file"] = rel                       # same file, moved or renamed: follow it
                known["edge_case"] = edge                 # moved into or out of different/ (the split never changes)
            elif known["file"] != rel:
                duplicates.append((rel, known["file"]))
            continue
        counters[kind] += 1
        r = {"list_id": f"{'P' if kind == 'photo' else 'V'}{counters[kind]:02d}", "input_type": kind, "edge_case": edge,
             "file": rel, "sha1": h, "already_tested": TESTED.get(h, ""),
             "split": "tuning" if h in TESTED else "", "notes": ""}
        rows.append(r)
        by_hash[h] = r
    os.makedirs(LISTS, exist_ok=True)
    with open(INDEX, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["list_id", "input_type", "edge_case", "file", "sha1", "already_tested", "split", "notes"])
        w.writeheader()
        w.writerows(rows)
    return rows, duplicates


def rename_to_ids(rows, duplicates):
    """Rename each list file in data/lists to its ID (P07.jpeg), so the file and the sheet can be matched by eye.
    The original name is kept in the notes column of index.csv. A copy of an already-tested file becomes P01-duplicate.jpeg."""
    for r in rows:
        if not r["file"].startswith("data/lists/"):
            continue
        old = os.path.join(ROOT, r["file"])
        new = os.path.join(os.path.dirname(old), r["list_id"] + os.path.splitext(old)[1].lower())
        if old != new and os.path.exists(old) and not os.path.exists(new):
            os.rename(old, new)
            r["notes"] = (r["notes"] + "; " if r["notes"] else "") + "original name: " + os.path.basename(old)
            r["file"] = os.path.relpath(new, ROOT)
    by_file = {r["file"]: r for r in rows}
    for dup, orig in duplicates:
        old = os.path.join(ROOT, dup)
        if orig in by_file and os.path.exists(old) and not os.path.basename(old).startswith(by_file[orig]["list_id"]):
            new = os.path.join(os.path.dirname(old), by_file[orig]["list_id"] + "-duplicate" + os.path.splitext(old)[1].lower())
            if not os.path.exists(new):
                os.rename(old, new)
    with open(INDEX, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["list_id", "input_type", "edge_case", "file", "sha1", "already_tested", "split", "notes"])
        w.writeheader()
        w.writerows(rows)


def assign_split(rows):
    """Half of each group (photo/voice x normal/edge case) to tuning, half to test. Lists already used in tests
    are tuning; a split already in index.csv (set by hand or an earlier run) is never changed. In a group with an
    odd count the extra list goes to tuning for normal lists and to test for edge cases (rare hard cases matter most
    in the final score). Random but repeatable: the order comes from each file's content hash."""
    import random
    groups = {}
    for r in rows:
        groups.setdefault((r["input_type"], r["edge_case"]), []).append(r)
    for (kind, edge), members in groups.items():
        todo = [r for r in members if not r["split"]]
        random.Random(2026).shuffle(todo := sorted(todo, key=lambda r: r["sha1"]))
        for r in todo:
            tuning = sum(m["split"] == "tuning" for m in members)
            test = sum(m["split"] == "test" for m in members)
            if tuning < test or (tuning == test and edge == "no"):
                r["split"] = "tuning"
            else:
                r["split"] = "test"
    with open(INDEX, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["list_id", "input_type", "edge_case", "file", "sha1", "already_tested", "split", "notes"])
        w.writeheader()
        w.writerows(rows)
    print("\nSplit (edit the split column in data/lists/index.csv to move a list, then rerun):")
    print(f"  {'group':24} {'total':>5} {'tuning':>7} {'test':>5}")
    for (kind, edge), members in sorted(groups.items()):
        name = f"{'edge-case' if edge == 'yes' else 'normal'} {kind}"
        print(f"  {name:24} {len(members):5} {sum(m['split'] == 'tuning' for m in members):7} {sum(m['split'] == 'test' for m in members):5}")
    print()


def read_with_gemini(entry):
    cache = os.path.join(LABELS, "prefill", entry["list_id"] + ".json")
    if os.path.exists(cache):
        return json.load(open(cache))
    path = os.path.join(ROOT, entry["file"])
    ext = os.path.splitext(path)[1].lower()
    mime = PHOTO.get(ext) or VOICE.get(ext)
    body = {"contents": [{"parts": [{"inline_data": {"mime_type": mime, "data": base64.b64encode(open(path, "rb").read()).decode()}},
                                    {"text": PROMPT}]}],
            "generationConfig": {"responseMimeType": "application/json", "thinkingConfig": {"thinkingLevel": "low"}}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
                                 data=json.dumps(body).encode(),
                                 headers={"x-goog-api-key": gemini_key(), "Content-Type": "application/json"})
    for attempt in range(5):
        t0 = time.time()
        try:
            resp = json.load(urllib.request.urlopen(req, timeout=420))
            text = resp["candidates"][0]["content"]["parts"][-1]["text"]
            items = json.loads(text)["items"]   # a malformed reply is retried like a network error
            break
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 503) or attempt == 4:
                raise
            time.sleep(30)
        except (TimeoutError, OSError, ValueError, KeyError, IndexError):
            if attempt == 4:
                raise
    result = {"items": items, "seconds": round(time.time() - t0, 1),
              "usage": resp.get("usageMetadata", {}), "model": MODEL}
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    json.dump(result, open(cache, "w"), ensure_ascii=False, indent=1)
    return result


def safe_read(entry):
    """One list failing must not stop the others; it is left out of the sheet and retried on the next run."""
    try:
        return read_with_gemini(entry)
    except Exception as e:
        print(f"  {entry['list_id']}: Gemini read failed ({type(e).__name__}: {str(e)[:120]})")
        return None


def sheet_rows(entry, prefill):
    items = prefill["items"]
    lines = [{"original": it.get("written"), "product": it.get("product_en"), "quantity": it.get("quantity"),
              "unit": (it.get("unit") or "").lower() or None, "unsure": it.get("unsure")} for it in items]
    matched = {}
    for r in mr.process(lines, meaning=True):
        matched.setdefault(r["original"], []).append(r)
    out = []
    for n, (it, line) in enumerate(zip(items, lines), 1):
        same = matched.get(line["original"] or line["product"]) or []
        m = same.pop(0) if same else None
        hint = [f"Gemini: {it.get('product_en')}"]
        if it.get("unsure"):
            hint.append("Gemini unsure")
        not_in = ""
        ptype = ""
        if m:
            if m["status"] == "not_available":
                not_in, hint = "yes", hint + ["no close product in the catalog"]
            else:
                ptype = m["match"]
                hint.append(f"match {m['confidence']:.2f}" + (f", could be {m['runner_up']}" if m.get("runner_up") else ""))
        q = it.get("quantity")
        out.append({"list_id": entry["list_id"], "split": entry.get("split", ""), "input_type": entry["input_type"], "edge_case": entry["edge_case"],
                    "line_no": n, "written_text": it.get("written") or "", "product_type": ptype,
                    "quantity": "" if q is None else (int(q) if float(q).is_integer() else q),
                    "unit": line["unit"] if line["unit"] in UNITS else "", "not_in_catalog": not_in,
                    "wanted_item_id": "", "check_status": "to check", "notes": "", "prefill_hint": "; ".join(hint)})
    return out


def write_product_types():
    types = {}
    for r in mr.CATALOG:
        t = types.setdefault(r["product_type"], {"category": r["category"], "also_called": r["also_called"], "items": []})
        t["items"].append(f"{r['item_id']} {r['brand']} {r['name']} {r['pack_size']}")
    with open(os.path.join(LABELS, "product_types.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["product_type", "category", "also_called", "items (item_id brand name pack)"])
        for k in sorted(types):
            w.writerow([k, types[k]["category"], types[k]["also_called"], " | ".join(types[k]["items"])])


def main():
    include_tests = "--include-tests" in sys.argv
    rows, dups = update_index(find_inputs(include_tests))
    rename_to_ids(rows, dups)
    assign_split(rows)
    split_of = {r["list_id"]: r["split"] for r in rows}
    os.makedirs(LABELS, exist_ok=True)
    write_product_types()
    existing = list(csv.DictReader(open(SHEET))) if os.path.exists(SHEET) else []
    for r in existing:
        r["split"] = split_of.get(r["list_id"], r.get("split", ""))
    done = {r["list_id"] for r in existing}
    todo = [r for r in rows if r["list_id"] not in done and os.path.exists(os.path.join(ROOT, r["file"]))]
    if "--cached-only" in sys.argv:   # no Gemini calls: only lists already read (e.g. when the daily free limit is used up)
        todo = [r for r in todo if os.path.exists(os.path.join(LABELS, "prefill", r["list_id"] + ".json"))]
    print(f"{len(rows)} lists in the index, {len(done)} already in the sheet, {len(todo)} to pre-fill")
    for a, b in dups:
        print(f"  duplicate skipped: {a} is the same file as {b}")
    with ThreadPoolExecutor(max_workers=3) as pool:
        prefills = list(pool.map(safe_read, todo))
    failed = [e["list_id"] for e, p in zip(todo, prefills) if p is None]
    todo, prefills = [e for e, p in zip(todo, prefills) if p], [p for p in prefills if p]
    new_rows = []
    for entry, pre in zip(todo, prefills):
        rws = sheet_rows(entry, pre)
        new_rows += rws
        u = pre.get("usage", {})
        print(f"  {entry['list_id']} {entry['input_type']:5} {os.path.basename(entry['file'])[:40]:40} {len(rws):2} lines  "
              f"{pre['seconds']} s  tokens in {u.get('promptTokenCount')} out {u.get('candidatesTokenCount', 0) + u.get('thoughtsTokenCount', 0)}"
              + (f"  (already used in {entry['already_tested']})" if entry.get("already_tested") else ""))
    with open(SHEET, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(existing + new_rows)
    print(f"sheet: {os.path.relpath(SHEET, ROOT)}  ({len(existing) + len(new_rows)} rows)")
    if failed:
        print("  could not read (rerun to retry):", ", ".join(failed))


if __name__ == "__main__":
    main()
