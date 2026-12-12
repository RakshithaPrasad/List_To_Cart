"""Demo web app: a quick-commerce store page where a list (pasted text, photo, voice note or mic) becomes a cart.

Pipeline per request: Read + Understand (Gemini, same prompt as the labelling tool) -> Match + Recommend
(match_recommend.process, spelling + meaning search) -> the page shows a top pick + 2 alternatives per line.
Uploads are processed in memory and never written to disk (privacy rule: don't keep images after processing).
Every call is logged to data/demo_log/calls.jsonl (what was read, the lines, picks, time, tokens, cost; never the
photo or audio), and what the shopper finally chose to data/demo_log/feedback.jsonl (kept / swapped / skipped per
line, for top-pick acceptance in the user test). "Shop on Instamart" taps and the Instamart panel's line
clicks go to data/demo_log/instamart.jsonl, with "Build my Instamart cart" (Swiggy MCP, scripts/instamart.py):
the shopper's choices only (exact / other / skipped by thaili item ID), never Instamart's products or prices.
Debug lists: a photo or voice note uploaded with the same bytes as a file in data/lists/photos/debug/ or
data/lists/voice/debug/ is read by Gemini once; the reply is saved to debug/cache/<name>.json and reused on
every later upload (no Gemini call, ₹0; Match + Recommend still run fresh). Delete the .json to re-read it.

Run:  /usr/bin/python3 -I scripts/demo_server.py        then open http://127.0.0.1:8765
      PORT=9000 /usr/bin/python3 -I scripts/demo_server.py   to use another port
"""
import base64, csv, re, hashlib, hmac, datetime, math, json, os, sys, threading, time, urllib.error, urllib.request, uuid
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import match_recommend as mr
import instamart as im          # Swiggy Instamart MCP: search + fill the real cart
import recipes as rc            # Phase 2: a dish on the list -> recipe -> ingredient lines
from make_labelling_sheet import PROMPT, MODEL, TEXT_NOTE, gemini_key

WEB = os.path.join(ROOT, "demo")
LOG_DIR = os.path.join(ROOT, "data", "demo_log")
_log_lock = threading.Lock()


HOSTED = bool(os.environ.get("RENDER"))      # Render sets RENDER=true; the Mac never does
HOST = os.environ.get("HOST", "0.0.0.0" if HOSTED else "127.0.0.1")
ACCESS_CODE = os.environ.get("ACCESS_CODE", "").strip()     # hosted: list building, rescale and Instamart need it
DAILY_CAP_INR = float(os.environ.get("DAILY_CAP_INR") or 0)    # hosted: Gemini spend per day (IST); 0 = no cap
CAP_MSG = "Today's demo limit is reached. Please try again tomorrow."
_spend = {"day": None, "inr": 0.0}           # in memory: a restart starts the day's count again


def log(name, rec):
    """Append one JSON line to data/demo_log/<name>.jsonl; hosted, print it to the host's log viewer instead
    (Render's disk is wiped on every restart). Same fields either way; never the photo or audio."""
    rec = {"time": datetime.datetime.now().isoformat(timespec="seconds"), **rec}
    line = json.dumps(rec, ensure_ascii=False)
    if HOSTED:
        print(f"LOG {name} {line}", flush=True)
        return
    os.makedirs(LOG_DIR, exist_ok=True)
    with _log_lock, open(os.path.join(LOG_DIR, name + ".jsonl"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def _today():
    return (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).date().isoformat()


def over_cap():
    if _spend["day"] != _today():
        _spend.update(day=_today(), inr=0.0)
    return DAILY_CAP_INR > 0 and _spend["inr"] >= DAILY_CAP_INR


def spent(inr):
    over_cap()
    with _log_lock:
        _spend["inr"] += inr or 0
PORT = int(os.environ.get("PORT", 8765))
USD_PER_M_IN, USD_PER_M_OUT, INR_PER_USD = 1.50, 7.50, 88     # Gemini 4 Hydrogen list price; thinking billed as output


# Phase 2 (demo only; the shared PROMPT and the bake-off stay as they were): a dish to cook becomes one entry
# with servings and diet, which scripts/recipes.py expands into ingredient lines.
DISH_NOTE = """
Some entries may be a dish to cook rather than a grocery item: "paneer butter masala for 4", "aaj rajma chawal
banana hai, 6 log", "eggless cake for 10". A dish is something the household will cook from several ingredients;
a ready product to buy (bread, chips, ice cream, a masala mix, ready-made batter, a store-bought cake) is an item.
For a dish, return one entry with:
- dish: true (leave it out for grocery items)
- written: the dish exactly as written or said, with its servings and diet words
- product_en: the dish's usual English name, without servings or diet words ("paneer butter masala", "chocolate cake")
- servings: the number of people it should feed ("for 4", "4 log", "4 logon ke liye", "naalku jana" = 4), or null
- diet: "jain", "eggless", "no_onion_garlic", "vegan", or null ("Jain" = jain; "no egg", "without egg", "anda nahi" =
  eggless; "bina pyaaz lehsun", "no onion garlic" = no_onion_garlic; "vegan" = vegan)
- quantity, unit, kind: null; unsure as for items"""


def read_list(kind, data=None, mime=None, text=None, dishes=True):
    """Read + Understand in one Gemini call. Returns (items, seconds, usage)."""
    prompt = PROMPT + (DISH_NOTE if dishes else "")
    if kind == "text":
        parts = [{"text": TEXT_NOTE + text}, {"text": prompt}]
    else:
        parts = [{"inline_data": {"mime_type": mime, "data": data}}, {"text": prompt}]
    body = {"contents": [{"parts": parts}],
            "generationConfig": {"responseMimeType": "application/json", "thinkingConfig": {"thinkingLevel": "low"}}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
                                 data=json.dumps(body).encode(),
                                 headers={"x-goog-api-key": gemini_key(), "Content-Type": "application/json"})
    t0 = time.time()
    for attempt in range(3):
        try:
            resp = json.load(urllib.request.urlopen(req, timeout=180))
            items = json.loads(resp["candidates"][0]["content"]["parts"][-1]["text"])["items"]
            return items, round(time.time() - t0, 1), resp.get("usageMetadata", {})
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 503) or attempt == 2:
                raise RuntimeError(f"Gemini said {e.code}: {e.read().decode()[:200]}")
            time.sleep(5)
        except (ValueError, KeyError, IndexError):      # malformed reply: ask again
            if attempt == 2:
                raise RuntimeError("Gemini did not return a readable list")


DEBUG_DIRS = [os.path.join(ROOT, "data", "lists", d, "debug") for d in ("photos", "voice")]


def debug_match(data_b64):
    """Path of the debug list file with exactly these bytes, or None."""
    digest = hashlib.sha256(base64.b64decode(data_b64)).hexdigest()
    for d in DEBUG_DIRS:
        for name in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            f = os.path.join(d, name)
            if os.path.isfile(f) and not name.startswith("."):
                with open(f, "rb") as fh:
                    if hashlib.sha256(fh.read()).hexdigest() == digest:
                        return f
    return None


def cached_read(payload):
    """read_list, but a debug list's Gemini reply is saved once and reused. Returns (items, seconds, usage, cached_as)."""
    src = debug_match(payload["data"]) if payload["kind"] != "text" else None
    if not src:
        return (*read_list(payload["kind"], payload.get("data"), payload.get("mime"), payload.get("text")), None)
    name = os.path.basename(src)
    cache = os.path.join(os.path.dirname(src), "cache", os.path.splitext(name)[0] + ".json")
    if os.path.exists(cache):
        with open(cache, encoding="utf-8") as f:
            return json.load(f)["items"], 0.0, {}, name
    items, secs, usage = read_list(payload["kind"], payload.get("data"), payload.get("mime"))
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    with open(cache, "w", encoding="utf-8") as f:
        json.dump({"file": name, "model": MODEL, "saved": datetime.datetime.now().isoformat(timespec="seconds"),
                   "read_s": secs, "usage": usage, "items": items}, f, ensure_ascii=False, indent=1)
    return items, secs, usage, None                     # this call was real; the next one is cached


def more_options(ptype, row, household, skip_ids):
    """Carousel cards after the top 3 (demo only; top-3 hit rate is still scored on the 3 picks): every other in-stock
    item of the type, packs that make the written quantity first, then past orders and usual brands, then cheapest per unit.
    Mirrors count_and_fit in match_recommend.recommend without changing that file (the bake-off fingerprints it)."""
    items = [r for r in mr.CATALOG if r["product_type"] == ptype]
    past = {p["item_id"]: int(p["times_ordered"]) for p in mr.PAST if p["household_id"] == household}
    past_brands = {r["brand"] for r in items if r["item_id"] in past}
    want, qty, unit = mr.wanted(row.get("quantity"), row.get("unit")), row.get("quantity"), row.get("unit")
    out = []
    for r in items:
        if r["in_stock"] != "yes" or r["item_id"] in skip_ids:
            continue
        size, base = mr.pack(r["pack_size"])
        if want and base == "bunch" and want[1] == "g" and r.get("pack_weight_g"):
            n, waste = max(1, round(want[0] / float(r["pack_weight_g"]))), 0
        elif want and (want[1] == base or {want[1], base} == {"g", "ml"}):
            n = max(1, math.ceil(want[0] / size - 1e-9))
            waste = abs(n * size - want[0]) / want[0]
        else:
            n, waste = (int(qty) if qty and unit in ("pack", "box", None) else 1), None
        why = (f"{n} x {mr.label(r)} = {qty:g} {unit}" if waste == 0 else
               f"you ordered this before ({past[r['item_id']]}x)" if r["item_id"] in past else
               f"your usual brand ({r['brand']})" if r["brand"] in past_brands else "")
        key = (waste != 0, -past.get(r["item_id"], 0), r["brand"] not in past_brands, float(r["price_inr"]) / size)
        out.append((key, {"item_id": r["item_id"], "name": r["name"], "brand": r["brand"], "pack_size": mr.label(r),
                          "count": n, "price_inr": int(r["price_inr"]) * n, "reason": why, "group": ptype}))
    return [c for _, c in sorted(out, key=lambda x: x[0])]


DEFAULT_SERVINGS = 4             # a dish with no "for N" on the list; the dish card says it was assumed
UNIT_WORD = {"g": "g", "ml": "ml", "pc": "piece", "bunch": "bunch"}     # recipes.py units -> Recommend's units


def dish_rows(entry, n, household):
    """A dish from the read -> (dish card, ingredient rows). Rows carry "dish": n; pantry rows carry "pantry".
    Gemini names each ingredient's exact product type, so rows go straight to Recommend (no Match, no lookalikes);
    an ingredient with no product type is "not in this store". Amounts are already rounded up to packs."""
    servings = int(entry.get("servings") or DEFAULT_SERVINGS)
    diet = entry.get("diet") if entry.get("diet") in rc.DIETS else None
    name = entry.get("product_en") or entry.get("written")
    card = {"n": n, "written": entry.get("written"), "dish": name, "servings": servings,
            "servings_given": bool(entry.get("servings")), "diet": diet,
            "diet_label": rc.DIETS[diet]["label"] if diet else None, "diet_rule": rc.DIETS[diet]["rule"] if diet else None}
    if not card["servings_given"] and re.search(r"\bcake\b", name or "", re.I):
        # a cake's size is its recipe: ask how many people first, then make one recipe (no paid call on a guess)
        card.update(is_cake=True, kg=None, steps=[], ingredients=[], ask=True)
        return card, []
    try:
        x = rc.expand(name, servings, diet)
    except Exception as e:
        card["error"] = str(e)[:200]
        return card, [{"original": entry.get("written"), "parsed": name, "dish": n, "quantity": None, "unit": None,
                       "match": None, "confidence": 0, "runner_up": None, "picks": [], "status": "not_available",
                       "why": "couldn't get a recipe for this dish"}]
    rec = x["recipe"]
    bad = {nm: w for nm, w in x["diet_problems"]}
    card.update(dish=x["dish"], is_cake=bool(rec.get("makes_kg")), kg=x["kg"], steps=rec.get("steps", []),
                recipe_by="Gemini", cached=x["cached"], diet_ok=not bad,
                ingredients=[{"name": l["name"], "need": l["need"], "unit": l["unit"], "pantry": l["pantry"],
                              "in_store": bool(l["product_type"])} for l in x["lines"]],
                cost_inr=0 if x["cached"] else round(sum(c["cost_inr"] for c in x["calls"]), 2),
                seconds=0 if x["cached"] else round(sum(c["seconds"] for c in x["calls"]), 1))
    rows = []
    for l in x["lines"]:
        need = f"{l['need']:g} {l['unit']}" if l["need"] else None
        row = {"original": l["name"], "parsed": l["name"], "dish": n, "pantry": l["pantry"], "need": need,
               "need_q": l["need"], "need_u": l["unit"],
               "match": l["product_type"], "confidence": 1.0 if l["product_type"] else 0, "runner_up": None}
        if l["buy"]:
            cnt, v, u = l["buy"]
            q = cnt * v
            row.update(quantity=int(q) if q == int(q) else q, unit=UNIT_WORD[u])
        else:
            q = l["need"] or None
            row.update(quantity=int(q) if q and q == int(q) else q, unit=UNIT_WORD.get(l["unit"]))
        if not l["product_type"]:
            row.update(status="not_available", picks=[], why="not in this store")
        else:
            row["picks"], row["note"], force = mr.recommend(l["product_type"], row, household)
            if not row["picks"]:
                row.update(status="not_available", why="out of stock")
            elif l["name"] in bad:
                row.update(status="check", why=f"{card['diet_label']}: {bad[l['name']]} is not allowed")
            elif force:
                row.update(status="check", why=row["note"])
            else:
                row["status"] = "ready"
        rows.append(row)
    return card, rows


SESSIONS = {}        # call_id -> the list as read (items, household): the servings stepper rebuilds from it, no new read


def merge_rows(rows, dishes, household):
    """One line per product type when a dish needs what the list (or another dish) already has: the amounts are
    added and rounded up to packs ("tomato 1 kg" + 400 g for a dish -> 1.5 kg, "also for <dish>"). Two plain list
    lines are never merged (as before). Units that can't be added (pc + g) stay separate lines."""
    out, seen = [], {}
    for r in rows:
        key = (r.get("match") if r.get("match") and r["status"] != "not_available"
               else "na:" + (r.get("parsed") or r.get("original") or "").lower())
        e = seen.get(key)
        if e is None or "dish" not in r:
            seen.setdefault(key, r)
            out.append(r)
            continue
        if "dish" in e:                                   # dish + dish: raw recipe amounts add up
            a = (e.get("need_q") or 0, e.get("need_u"))
        else:                                             # list + dish: the list's own quantity, kept unrounded
            e.setdefault("_base", mr.wanted(e.get("quantity"), e.get("unit")) or (0, r.get("need_u")))
            a = (e["_base"][0] + e.get("_dish_q", 0), e["_base"][1])
        b = (r.get("need_q") or 0, r.get("need_u"))
        if not ({a[1], b[1]} <= {"g", "ml"} or a[1] == b[1]):
            out.append(r)
            continue
        total, unit = a[0] + b[0], a[1] or b[1]
        e.setdefault("also_for", []).append(r["dish"])
        if "dish" in e:
            e["pantry"] = e.get("pantry", False) and r.get("pantry", False)
            e.update(need_q=total, need=f"{total:g} {unit}")
        else:
            e["_dish_q"] = e.get("_dish_q", 0) + b[0]
            e["need"] = f"{e['_dish_q']:g} {b[1]} for the dish" + ("es" if len(e["also_for"]) > 1 else "")
        if e.get("match") and e["status"] != "not_available":
            buy = rc.round_up(total, unit, e["match"])
            if buy:
                q = buy[0] * buy[1]
                e.update(quantity=int(q) if q == int(q) else q, unit=UNIT_WORD[buy[2]])
                e["picks"], e["note"], force = mr.recommend(e["match"], e, household)
                if force and e["status"] == "ready":
                    e.update(status="check", why=e["note"])
        else:
            e.update(quantity=int(total) if total == int(total) else total, unit=UNIT_WORD.get(unit, unit))
    for r in out:
        r.pop("_base", None), r.pop("_dish_q", None)
    return out


def assemble(items, household, servings=None):
    """Read items -> review lines (list items through Match + Recommend, dishes through recipes.py), merged."""
    servings = servings or {}
    dish_items = [it for it in items if it.get("dish")]
    plain = [it for it in items if not it.get("dish")]
    lines = [{"original": it.get("written"), "product": it.get("product_en"), "quantity": it.get("quantity"),
              "unit": (it.get("unit") or "").lower() or None, "unsure": it.get("unsure"), "kind": it.get("kind")} for it in plain]
    rows = mr.process(lines, household=household, meaning=True) if lines else []
    dishes = []
    for n, entry in enumerate(dish_items):
        if str(n) in servings:
            entry = {**entry, "servings": int(servings[str(n)])}
        card, drows = dish_rows(entry, n, household)
        dishes.append(card)
        rows += drows
    rows = merge_rows(rows, dishes, household)
    for r in rows:                      # carousel: the rest of the type, then (Check these) the second guess's products
        if r["status"] in ("check", "ready") and r.get("match"):
            shown = {p["item_id"] for p in r["picks"]}
            r["more"] = more_options(r["match"], r, household, shown)
            if r["status"] == "check" and r.get("runner_up"):
                r["more"] += more_options(r["runner_up"], r, household, shown)
    return rows, dishes, [it.get("written") for it in plain + dish_items]


def build_cart(payload, call_id=None):
    t0 = time.time()
    items, read_s, usage, cached_as = cached_read(payload)
    household = payload.get("household", "H1")
    if call_id and any(it.get("dish") for it in items):
        SESSIONS[call_id] = {"items": items, "household": household}
        while len(SESSIONS) > 200:
            SESSIONS.pop(next(iter(SESSIONS)))
    t1 = time.time()
    rows, dishes, transcript = assemble(items, household)
    match_s = round(time.time() - t1, 1)
    tok_in = usage.get("promptTokenCount", 0)
    tok_out = usage.get("candidatesTokenCount", 0) + usage.get("thoughtsTokenCount", 0)
    recipe_inr = sum(d.get("cost_inr", 0) for d in dishes)
    cost = (tok_in * USD_PER_M_IN + tok_out * USD_PER_M_OUT) / 1e6 * INR_PER_USD + recipe_inr
    return {"lines": rows, "dishes": dishes, "transcript": transcript,
            "stats": {"read_s": read_s, "match_s": match_s, "total_s": round(time.time() - t0, 1),
                      "tokens_in": tok_in, "tokens_out": tok_out, "cost_inr": round(cost, 2), "model": MODEL,
                      **({"recipe_inr": round(recipe_inr, 2), "recipe_s": round(sum(d.get("seconds", 0) for d in dishes), 1)}
                         if dishes else {}),
                      **({"cached": cached_as} if cached_as else {})}}


def rebuild(body):
    """Servings stepper: the same list with new servings for a dish. No new read; only a cake that changes weight
    (a new recipe) calls Gemini. Logged to dishes.jsonl."""
    sess = SESSIONS.get(body.get("call_id"))
    if not sess:
        raise KeyError("this list has expired (the server restarted); build it again")
    t0 = time.time()
    rows, dishes, transcript = assemble(sess["items"], sess["household"], body.get("servings"))
    inr = round(sum(d.get("cost_inr", 0) for d in dishes), 2)
    log("dishes", {"type": "rescale", "call_id": body.get("call_id"), "servings": body.get("servings"),
                   "dishes": [{k: d.get(k) for k in ("dish", "servings", "diet", "kg", "cached", "cost_inr")} for d in dishes]})
    return {"lines": rows, "dishes": dishes, "transcript": transcript,
            "stats": {"total_s": round(time.time() - t0, 1), "cost_inr": inr}}


def meta(payload):
    """What the call was, without the upload itself."""
    m = {"kind": payload.get("kind"), "source": payload.get("source"), "household": payload.get("household")}
    if payload.get("kind") == "text":
        m["text"] = payload.get("text")
    else:
        m |= {"mime": payload.get("mime"), "upload_kb": round(len(payload.get("data") or "") * 3 / 4 / 1024),
              "image_px": payload.get("image_px")}
    return m


def catalog_payload():
    households = {}
    for p in mr.PAST:
        h = households.setdefault(p["household_id"], {"id": p["household_id"], "name": p["household"], "items": {}})
        h["items"][p["item_id"]] = int(p["times_ordered"])
    return {"items": mr.CATALOG, "households": list(households.values())}


GATED = ("/api/list", "/api/rebuild", "/api/feedback", "/api/event", "/api/im/")   # need the access code when one is set


class Handler(BaseHTTPRequestHandler):
    def _locked(self, path):
        """True (and a 401 sent) when an access code is set and this call needs it but lacks it."""
        if not ACCESS_CODE or not path.startswith(GATED):
            return False
        if hmac.compare_digest(self.headers.get("X-Access-Code", "").strip(), ACCESS_CODE):
            return False
        self._send(401, {"error": "This demo needs an access code.", "need_code": True})
        return True

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if self._locked(path):
            return
        if path == "/api/catalog":
            return self._send(200, catalog_payload())
        if path == "/api/im/addresses":         # Swiggy Instamart (MCP): saved addresses as label + area
            try:
                return self._send(200, {"addresses": im.addresses()})
            except im.Busy as e:
                log("instamart", {"type": "im_error", "path": path, "error": "rate_limited"})
                return self._send(429, {"error": str(e), "busy": True})
            except Exception as e:
                return self._send(502, {"error": str(e)[:300]})
        name = "index.html" if path == "/" else path.lstrip("/")
        full = os.path.realpath(os.path.join(WEB, name))
        if not full.startswith(os.path.realpath(WEB) + os.sep) or not os.path.isfile(full):
            return self._send(404, {"error": "not found"})
        ctype = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json",
                 ".jpg": "image/jpeg", ".png": "image/png"}.get(
            os.path.splitext(full)[1], "application/octet-stream")
        self._send(200, open(full, "rb").read(), ctype)

    def do_POST(self):
        if self._locked(self.path):
            return
        if self.path in ("/api/list", "/api/rebuild") and over_cap():
            return self._send(429, {"error": CAP_MSG, "cap": True})
        if self.path == "/api/im/clear":         # the extension's Clear cart button on Instamart (after a confirm)
            try:
                res = im.clear()
                log("instamart", {"type": "im_clear", "removed": res["removed"]})
                return self._send(200, res)
            except im.Busy as e:
                log("instamart", {"type": "im_error", "path": self.path, "error": "rate_limited"})
                return self._send(429, {"error": str(e), "busy": True})
            except Exception as e:
                log("instamart", {"type": "im_error", "path": self.path, "error": str(e)[:300]})
                return self._send(502, {"error": str(e)[:300]})
        if self.path in ("/api/im/match", "/api/im/fill"):      # build the real Instamart cart (never checkout)
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                if self.path == "/api/im/match":
                    out, lines, secs = im.match(body["items"], body["address_id"], body.get("lines", []))
                    log("instamart", {"type": "im_match", "n_items": len(out), "seconds": secs,
                                      "n_exact": sum(o["selected"] is not None for o in out),
                                      "n_no_close_match": sum(bool(o.get("loose")) for o in out),
                                      "n_failed": sum("error" in o for o in out + lines),
                                      "n_not_in_catalog": len(lines),
                                      "n_not_in_catalog_found": sum(bool(o["options"]) and not o.get("loose") for o in lines)})
                    return self._send(200, {"items": out, "lines": lines, "seconds": secs})
                res = im.fill(body["address_id"], body["picks"])
                log("instamart", {"type": "im_fill", "choices": body.get("choices", []), "n_sent": len(body["picks"]),
                                  "kept_existing": res["kept_existing"], "n_out_of_stock": len(res["out_of_stock"]),
                                  "n_reduced": len(res["reduced"])})
                return self._send(200, res)
            except im.Busy as e:
                print("  instamart: rate-limited by Swiggy (cooling off)")
                log("instamart", {"type": "im_error", "path": self.path, "error": "rate_limited"})
                return self._send(429, {"error": str(e), "busy": True})
            except Exception as e:
                print("  instamart error:", str(e)[:200])
                log("instamart", {"type": "im_error", "path": self.path, "error": str(e)[:300]})
                return self._send(502, {"error": str(e)[:300]})
        if self.path == "/api/rebuild":         # dish servings stepper (Phase 2)
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                out = rebuild(body)
                spent(out["stats"].get("cost_inr"))
                return self._send(200, out)
            except KeyError as e:
                return self._send(410, {"error": str(e.args[0]) if e.args else "expired"})
            except Exception as e:
                return self._send(502, {"error": str(e)[:300] or type(e).__name__})
        if self.path == "/api/feedback":
            try:
                fb = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                log("feedback", {"call_id": fb.get("call_id"), "household": fb.get("household"), "choices": fb.get("choices", []),
                                 **({"dishes": fb["dishes"]} if fb.get("dishes") else {})})
                return self._send(200, {"ok": True})
            except Exception as e:
                return self._send(400, {"error": str(e)[:200]})
        if self.path == "/api/event":          # "Shop on Instamart" taps and panel line clicks -> instamart.jsonl
            try:
                ev = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                log("instamart", {k: ev.get(k) for k in ("type", "call_id", "source", "line", "line_no", "lines") if k in ev})
                return self._send(200, {"ok": True})
            except Exception as e:
                return self._send(400, {"error": str(e)[:200]})
        if self.path != "/api/list":
            return self._send(404, {"error": "not found"})
        call_id, payload = uuid.uuid4().hex[:10], {}
        try:
            payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            if payload.get("kind") not in ("text", "image", "audio"):
                return self._send(400, {"error": "kind must be text, image or audio"})
            if payload["kind"] == "text" and not (payload.get("text") or "").strip():
                return self._send(400, {"error": "the list is empty"})
            if payload["kind"] != "text":
                base64.b64decode(payload.get("data") or "", validate=True)
            result = build_cart(payload, call_id)
            result["call_id"] = call_id
            spent(result["stats"].get("cost_inr"))
            print(f"  {payload['kind']:5} {len(result['lines']):2} lines  {result['stats']['total_s']} s  ₹{result['stats']['cost_inr']}")
            log("calls", {"call_id": call_id, **meta(payload), "ok": True, "transcript": result["transcript"],
                          "lines": [{k: r.get(k) for k in ("original", "parsed", "match", "quantity", "unit", "status",
                                                           "confidence", "runner_up", "why", "note")} |
                                    {k: r[k] for k in ("dish", "pantry", "need") if k in r} |
                                    {"picks": [(p["item_id"], p["count"]) for p in r.get("picks", [])],
                                     "more": [(p["item_id"], p["count"]) for p in r.get("more", [])]} for r in result["lines"]],
                          **({"dishes": [{k: d.get(k) for k in ("dish", "servings", "servings_given", "diet", "kg", "cached",
                                                                  "cost_inr", "diet_ok", "error")} for d in result["dishes"]]}
                             if result["dishes"] else {}),
                          "stats": result["stats"]})
            self._send(200, result)
        except Exception as e:
            print("  error:", type(e).__name__, str(e)[:200])
            log("calls", {"call_id": call_id, **meta(payload), "ok": False, "error": str(e)[:300] or type(e).__name__})
            self._send(502, {"error": str(e)[:300] or type(e).__name__})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"List to Cart demo: http://{HOST}:{PORT}  ({len(mr.CATALOG)} catalog items)"
          + (f"  hosted: access code {'on' if ACCESS_CODE else 'OFF'}, daily cap ₹{DAILY_CAP_INR:g}" if HOSTED else ""), flush=True)
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
