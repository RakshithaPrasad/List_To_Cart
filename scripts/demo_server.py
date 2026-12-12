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
import base64, csv, hashlib, datetime, math, json, os, sys, threading, time, urllib.error, urllib.request, uuid
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import match_recommend as mr
import instamart as im          # Swiggy Instamart MCP: search + fill the real cart
from make_labelling_sheet import PROMPT, MODEL, TEXT_NOTE, gemini_key

WEB = os.path.join(ROOT, "demo")
LOG_DIR = os.path.join(ROOT, "data", "demo_log")
_log_lock = threading.Lock()


def log(name, rec):
    """Append one JSON line to data/demo_log/<name>.jsonl."""
    os.makedirs(LOG_DIR, exist_ok=True)
    rec = {"time": datetime.datetime.now().isoformat(timespec="seconds"), **rec}
    with _log_lock, open(os.path.join(LOG_DIR, name + ".jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
PORT = int(os.environ.get("PORT", 8765))
USD_PER_M_IN, USD_PER_M_OUT, INR_PER_USD = 1.50, 7.50, 88     # Gemini 4 Hydrogen list price; thinking billed as output


def read_list(kind, data=None, mime=None, text=None):
    """Read + Understand in one Gemini call. Returns (items, seconds, usage)."""
    if kind == "text":
        parts = [{"text": TEXT_NOTE + text}, {"text": PROMPT}]
    else:
        parts = [{"inline_data": {"mime_type": mime, "data": data}}, {"text": PROMPT}]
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


def build_cart(payload):
    t0 = time.time()
    items, read_s, usage, cached_as = cached_read(payload)
    lines = [{"original": it.get("written"), "product": it.get("product_en"), "quantity": it.get("quantity"),
              "unit": (it.get("unit") or "").lower() or None, "unsure": it.get("unsure"), "kind": it.get("kind")} for it in items]
    t1 = time.time()
    rows = mr.process(lines, household=payload.get("household", "H1"), meaning=True) if lines else []
    for r in rows:                      # carousel: the rest of the type, then (Check these) the second guess's products
        if r["status"] in ("check", "ready") and r.get("match"):
            shown = {p["item_id"] for p in r["picks"]}
            r["more"] = more_options(r["match"], r, payload.get("household", "H1"), shown)
            if r["status"] == "check" and r.get("runner_up"):
                r["more"] += more_options(r["runner_up"], r, payload.get("household", "H1"), shown)
    match_s = round(time.time() - t1, 1)
    tok_in = usage.get("promptTokenCount", 0)
    tok_out = usage.get("candidatesTokenCount", 0) + usage.get("thoughtsTokenCount", 0)
    cost = (tok_in * USD_PER_M_IN + tok_out * USD_PER_M_OUT) / 1e6 * INR_PER_USD
    return {"lines": rows, "transcript": [it.get("written") for it in items],
            "stats": {"read_s": read_s, "match_s": match_s, "total_s": round(time.time() - t0, 1),
                      "tokens_in": tok_in, "tokens_out": tok_out, "cost_inr": round(cost, 2), "model": MODEL,
                      **({"cached": cached_as} if cached_as else {})}}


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


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/catalog":
            return self._send(200, catalog_payload())
        if path == "/api/im/addresses":         # Swiggy Instamart (MCP): saved addresses as label + area
            try:
                return self._send(200, {"addresses": im.addresses()})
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
        if self.path == "/api/im/clear":         # the extension's Clear cart button on Instamart (after a confirm)
            try:
                res = im.clear()
                log("instamart", {"type": "im_clear", "removed": res["removed"]})
                return self._send(200, res)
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
            except Exception as e:
                print("  instamart error:", str(e)[:200])
                log("instamart", {"type": "im_error", "path": self.path, "error": str(e)[:300]})
                return self._send(502, {"error": str(e)[:300]})
        if self.path == "/api/feedback":
            try:
                fb = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                log("feedback", {"call_id": fb.get("call_id"), "household": fb.get("household"), "choices": fb.get("choices", [])})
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
            result = build_cart(payload)
            result["call_id"] = call_id
            print(f"  {payload['kind']:5} {len(result['lines']):2} lines  {result['stats']['total_s']} s  ₹{result['stats']['cost_inr']}")
            log("calls", {"call_id": call_id, **meta(payload), "ok": True, "transcript": result["transcript"],
                          "lines": [{k: r.get(k) for k in ("original", "parsed", "match", "quantity", "unit", "status",
                                                           "confidence", "runner_up", "why", "note")} |
                                    {"picks": [(p["item_id"], p["count"]) for p in r.get("picks", [])],
                                     "more": [(p["item_id"], p["count"]) for p in r.get("more", [])]} for r in result["lines"]],
                          "stats": result["stats"]})
            self._send(200, result)
        except Exception as e:
            print("  error:", type(e).__name__, str(e)[:200])
            log("calls", {"call_id": call_id, **meta(payload), "ok": False, "error": str(e)[:300] or type(e).__name__})
            self._send(502, {"error": str(e)[:300] or type(e).__name__})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"List to Cart demo: http://127.0.0.1:{PORT}  ({len(mr.CATALOG)} catalog items)")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
