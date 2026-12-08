"""Bake-off runner: puts lists through Variants A, B and C and logs every step.

Variants (the PRD's Experiment plan has the diagram):
  A  Read: Sarvam OCR (photo) or Saaras v4 (voice) -> Understand: rules, no AI -> Match: spelling only
  B  Read + Understand: ONE Gemini 4 Hydrogen call on the photo or audio  -> Match: spelling + meaning
  C  Read: the same Sarvam output as A -> Understand: Sarvam-105B         -> Match: spelling + meaning
  Typed list (input kind 3: typing a list in the app's search bar): A-typed, B-typed, C-typed get the list as typed
     text (the labels' written lines, one per line) instead of the photo or voice note; no Read step.
     A-typed: rules (split on line breaks, commas, semicolons). B-typed: Gemini. C-typed: Sarvam-105B. B-typed and
     C-typed get the same instructions (the typed-text note + the labelling prompt), so they differ only in the model.
     B minus B-typed = what Read costs B. Typed text built from labels is cleaner than what customers type.
  (C-local is planned: it needs the IndicOCR trial on the Mac first.)
Recommend is the same code for every variant (match_recommend.process). A and C share one Sarvam read per
list, so the difference between them is only Understand + Match.

Nothing calls an API unless --go is given. Without it the script prints the plan and an estimated cost.
A test-split run must name the tuning run it is frozen from (--frozen-from); it refuses if the code,
catalog, past orders, prompts or thresholds changed since that run.

  /usr/bin/python3 -I scripts/bakeoff_run.py --split tuning                          # plan only, no calls
  /usr/bin/python3 -I scripts/bakeoff_run.py --split tuning --go                     # A, B, C on the tuning lists
  /usr/bin/python3 -I scripts/bakeoff_run.py --split tuning --variants B --lists P07,V08 --go
  /usr/bin/python3 -I scripts/bakeoff_run.py --split test --frozen-from <tuning run id> --go
  /usr/bin/python3 -I scripts/bakeoff_run.py --split tuning --variants A-typed,B-typed,C-typed --go   # typed lists
  /usr/bin/python3 -I scripts/bakeoff_run.py --split tuning --self-test --go        # no API calls: labels as input

Output in data/bakeoff/<run_id>/: meta.json, run_log.csv (one row per stage per list per variant),
outputs/<variant>/<list_id>.json (transcript, parsed lines, matched rows), reads/<list_id>.json (the shared
Sarvam read). Score it with: /usr/bin/python3 -I scripts/bakeoff_score.py <run_id>
"""
import argparse, csv, datetime, hashlib, json, os, re, struct, subprocess, sys, time, uuid, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import match_recommend as mr                                                    # noqa: E402
from make_labelling_sheet import PROMPT, TEXT_NOTE, MODEL as GEMINI_MODEL, PHOTO, VOICE, gemini_key   # noqa: E402

OUT = os.path.join(ROOT, "data", "bakeoff")
LABELS = os.path.join(ROOT, "data", "labels", "labels_checked.csv")
INDEX = os.path.join(ROOT, "data", "lists", "index.csv")
HOUSEHOLD = "H1"
SARVAM = "https://api.sarvam.ai"

# Prices in ₹ (list prices; check before quoting). Gemini thinking tokens are billed as output.
INR_PER_USD = 88
GEMINI_USD_PER_M_IN, GEMINI_USD_PER_M_OUT = 1.50, 7.50
SARVAM_OCR_INR_PER_PAGE = 0.50
SARVAM_STT_INR_PER_MIN = 0.49          # pay as you go, billed per second (Sarvam pricing page, Dec 2026)
SARVAM_LLM_INR_PER_M_IN, SARVAM_LLM_INR_PER_M_OUT = 15, 60
SARVAM_LLM = "sarvam-105b"
STT_MODEL = "saaras:v4"
STT_REST_MAX_S = 29                    # the REST endpoint is for audio under 30 s; longer goes to the batch API

C_PROMPT = ("The text below came from OCR of a handwritten list or from speech-to-text of a voice note, so it may "
            "contain reading errors, and a voice note may have no punctuation between items.\n"
            # Day 6 fix (#6): C dropped or split off quantities ("baby corn chahiye 200 gram" -> a line "200 gram")
            "A quantity belongs to the item it is written or said next to, before or after it: \"200 gram baby corn\", "
            "\"baby corn chahiye 200 gram\" and \"chicken for curry - 1 kg\" each carry their quantity. Never return a "
            "quantity on its own as an item, and never leave out a quantity that is in the text.\n\n" + PROMPT)

VARIANTS = ("A", "B", "C", "A-typed", "B-typed", "C-typed")
TYPED = ("A-typed", "B-typed", "C-typed")
LOG_COLUMNS = ["run_id", "variant", "list_id", "split", "input_type", "edge_case", "stage", "model", "route",
               "seconds", "audio_seconds", "pages", "tokens_in", "tokens_out", "new_embeddings", "cost_inr",
               "shared", "retries", "ok", "error"]


# ---------- small helpers ----------

def env_key(name):
    for line in open(os.path.join(ROOT, ".env")):
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip()
    raise SystemExit(f"{name} missing from .env")


def sha1_file(path):
    return hashlib.sha1(open(path, "rb").read()).hexdigest()


def http_json(url, data=None, headers=None, method=None, timeout=180):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    return json.loads(raw) if raw else {}


def with_retries(fn, tries=3, wait=10):
    """Retries rate limits, server errors and network errors. Returns (result, retries used)."""
    for attempt in range(tries):
        try:
            return fn(), attempt
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == tries - 1:
                raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")
        except (TimeoutError, OSError) as e:
            if attempt == tries - 1:
                raise RuntimeError(f"network: {e}")
        time.sleep(wait * (attempt + 1))


def multipart(fields, path, mime):
    b = "----bakeoff" + uuid.uuid4().hex
    parts = [f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items()]
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{os.path.basename(path)}"\r\n'
                 f"Content-Type: {mime}\r\n\r\n".encode() + open(path, "rb").read() + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={b}"


def mime_of(path):
    ext = os.path.splitext(path)[1].lower()
    return PHOTO.get(ext) or VOICE.get(ext)


def audio_seconds(path):
    """Length of a voice note, read locally (Ogg Opus parsed directly; other formats via macOS afinfo)."""
    ext = os.path.splitext(path)[1].lower()
    if ext in (".opus", ".ogg"):
        data = open(path, "rb").read()
        last = data.rfind(b"OggS")
        head = data.find(b"OpusHead")
        if last < 0 or head < 0:
            return None
        granule = struct.unpack_from("<q", data, last + 6)[0]
        pre_skip = struct.unpack_from("<H", data, head + 10)[0]
        return round(max(0.0, (granule - pre_skip) / 48000), 1)
    try:
        out = subprocess.run(["afinfo", path], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"estimated duration: ([\d.]+)", out)
    return round(float(m.group(1)), 1) if m else None


# ---------- Read ----------

def sarvam_ocr(path):
    """Sarvam Document AI: submit a job, poll, fetch the blocks. Language left to auto (lists are mixed)."""
    h = {"api-subscription-key": env_key("SARVAM_API_KEY")}
    body, ctype = multipart({"output_format": "md"}, path, mime_of(path))
    job = http_json(f"{SARVAM}/doc-ai/v1/job/parse", body, {**h, "Content-Type": ctype})["job_id"]
    for _ in range(90):
        st = http_json(f"{SARVAM}/doc-ai/v1/job/{job}/status", headers=h)
        if st.get("status") in ("completed", "partially_completed", "failed", "rejected"):
            break
        time.sleep(2)
    else:
        raise RuntimeError("OCR job did not finish in 3 minutes")
    if st["status"] in ("failed", "rejected"):
        raise RuntimeError(f"OCR job {st['status']}")
    res = http_json(f"{SARVAM}/doc-ai/v1/job/{job}/results", headers=h)
    pages = [p for doc in res.get("documents", []) for p in doc.get("pages", [])]
    blocks = sorted((b for p in pages for b in p.get("blocks", [])), key=lambda b: b.get("reading_order", 0))
    return {"text": "\n".join(b.get("text", "") for b in blocks), "pages": max(1, len(pages)), "route": "doc-ai job",
            "model": "sarvam document ai", "raw": res}


def sarvam_stt(path):
    secs = audio_seconds(path)
    if secs is not None and secs <= STT_REST_MAX_S:
        h = {"api-subscription-key": env_key("SARVAM_API_KEY")}
        body, ctype = multipart({"model": STT_MODEL, "mode": "transcribe"}, path, mime_of(path))
        r = http_json(f"{SARVAM}/speech-to-text", body, {**h, "Content-Type": ctype})
        return {"text": r.get("transcript", ""), "audio_seconds": secs, "route": "rest", "model": STT_MODEL, "raw": r}
    return sarvam_stt_batch(path, secs)


def sarvam_stt_batch(path, secs):
    """Batch API for audio over 30 s: create job, upload to the presigned URL, start, poll, download.
    Built from Sarvam's docs (Dec 2026). Tried on V08 (60 s, Day 5): worked, 8 s end to end."""
    h = {"api-subscription-key": env_key("SARVAM_API_KEY"), "Content-Type": "application/json"}
    job = http_json(f"{SARVAM}/speech-to-text/job/v1",
                    json.dumps({"job_parameters": {"model": STT_MODEL, "mode": "transcribe"}}).encode(), h)["job_id"]
    name = os.path.basename(path)
    up = http_json(f"{SARVAM}/speech-to-text/job/v1/upload-files", json.dumps({"job_id": job, "files": [name]}).encode(), h)
    url = up["upload_urls"][name]["file_url"]
    put = urllib.request.Request(url, data=open(path, "rb").read(), method="PUT",
                                 headers={"x-ms-blob-type": "BlockBlob", "Content-Type": mime_of(path)})
    urllib.request.urlopen(put, timeout=180).read()
    http_json(f"{SARVAM}/speech-to-text/job/v1/{job}/start", b"", h, method="POST")
    for _ in range(120):
        st = http_json(f"{SARVAM}/speech-to-text/job/v1/{job}/status", headers=h)
        if st.get("job_state") in ("Completed", "Failed", "PartiallyCompleted"):
            break
        time.sleep(5)
    else:
        raise RuntimeError("batch speech-to-text did not finish in 10 minutes")
    if st["job_state"] == "Failed":
        raise RuntimeError(f"batch speech-to-text failed: {st.get('error_message')}")
    outs = [o["file_name"] for d in st.get("job_details", []) for o in d.get("outputs", [])]
    dl = http_json(f"{SARVAM}/speech-to-text/job/v1/download-files", json.dumps({"job_id": job, "files": outs}).encode(), h)
    texts = [http_json(v["file_url"]).get("transcript", "") for v in dl.get("download_urls", {}).values()]
    return {"text": " ".join(texts), "audio_seconds": secs, "route": "batch", "model": STT_MODEL, "job_id": job}


def sarvam_read(entry):
    path = os.path.join(ROOT, entry["file"])
    t0 = time.time()
    r, retries = with_retries(lambda: sarvam_ocr(path) if entry["input_type"] == "photo" else sarvam_stt(path))
    r["seconds"] = round(time.time() - t0, 2)
    r["retries"] = retries
    if entry["input_type"] == "photo":
        r["cost_inr"] = round(r["pages"] * SARVAM_OCR_INR_PER_PAGE, 3)
    else:
        r["cost_inr"] = round((r["audio_seconds"] or 0) / 60 * SARVAM_STT_INR_PER_MIN, 3)
    return r


# ---------- Understand ----------

def items_to_lines(items):
    return [{"original": it.get("written"), "product": it.get("product_en"), "quantity": it.get("quantity"),
             "unit": (it.get("unit") or "").lower() or None, "unsure": bool(it.get("unsure")), "kind": it.get("kind")}
            for it in items]


def gemini_read_understand(entry, text=None):
    """Variant B: the photo or audio and the labelling tool's prompt in one call (no cache: every run is fresh).
    B-typed: text is the list as typed text instead of the file."""
    import base64
    if text is None:
        path = os.path.join(ROOT, entry["file"])
        first = {"inline_data": {"mime_type": mime_of(path), "data": base64.b64encode(open(path, "rb").read()).decode()}}
    else:
        first = {"text": TEXT_NOTE + text}
    body = {"contents": [{"parts": [first, {"text": PROMPT}]}],
            "generationConfig": {"responseMimeType": "application/json", "thinkingConfig": {"thinkingLevel": "low"}}}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    tok_in = tok_out = 0
    t0 = time.time()
    for attempt in range(3):          # a malformed reply is asked again (and billed again)
        resp, _ = with_retries(lambda: http_json(url, json.dumps(body).encode(),
                                                 {"x-goog-api-key": gemini_key(), "Content-Type": "application/json"}, timeout=420))
        u = resp.get("usageMetadata", {})
        tok_in += u.get("promptTokenCount", 0)
        tok_out += u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0)
        try:
            items = json.loads(resp["candidates"][0]["content"]["parts"][-1]["text"])["items"]
            break
        except (ValueError, KeyError, IndexError, TypeError):
            if attempt == 2:
                raise RuntimeError("Gemini did not return a readable list")
    cost = (tok_in * GEMINI_USD_PER_M_IN + tok_out * GEMINI_USD_PER_M_OUT) / 1e6 * INR_PER_USD
    return {"items": items, "seconds": round(time.time() - t0, 2), "tokens_in": tok_in, "tokens_out": tok_out,
            "cost_inr": round(cost, 3), "retries": attempt, "model": GEMINI_MODEL}


SEPARATORS = r"[,\n;]|\b(?:and|aur|mattu|matte|amele|aamele|phir)\b|और|ಮತ್ತು|ಮತ್ತೆ|ಆಮೇಲೆ"


def expected_items(text):
    """Rough number of items in a transcript: separators + 1 (commas, line breaks, "and"/"aur"/"mattu").
    Sarvam OCR wraps photo text in HTML table tags: only lines with text count."""
    lines = [l.strip() for l in re.sub(r"<[^>]+>", "\n", text or "").split("\n") if l.strip()]
    return len(re.findall(SEPARATORS, "\n".join(lines), re.I)) + 1


def usable(items, text):
    """Day 6 fix (#2): 105B sometimes returned an empty or cut-short list (V01: 0 of 8, V05: 2 of 15) that
    still parsed as JSON. A reply is usable if every item names something and the count isn't far below the text's."""
    if not isinstance(items, list) or not items:
        return False
    if any(not isinstance(it, dict) or not (it.get("product_en") or it.get("written")) for it in items):
        return False
    return len(items) >= 0.5 * expected_items(text)


def named(items):
    return [it for it in (items if isinstance(items, list) else []) if isinstance(it, dict) and (it.get("product_en") or it.get("written"))]


def salvage(content):
    """The complete item objects at the start of a reply that was cut off or went wrong partway."""
    pos, out, dec = content.find("[") + 1, [], json.JSONDecoder()
    if pos == 0:
        return out
    while True:
        while pos < len(content) and content[pos] in " \n\r\t,":
            pos += 1
        if pos >= len(content) or content[pos] != "{":
            return out
        try:
            obj, pos = dec.raw_decode(content, pos)
        except ValueError:
            return out
        out += obj["items"] if isinstance(obj.get("items"), list) else [obj]    # some replies nest a second "items" list


def sarvam_understand(text, typed=False):
    """Variant C: Sarvam-105B splits and parses the Sarvam text with the same instructions as B.
    Up to 3 tries; a reply that isn't usable is asked again, and if none is, the reply with the most named items is
    kept. From a cut-off or broken reply, the complete items before the break are kept (salvage); nameless items are dropped."""
    content = (TEXT_NOTE + text + "\n\n" + PROMPT) if typed else (C_PROMPT + "\n\nThe text:\n" + text)   # typed: same words as B-typed
    body = {"model": SARVAM_LLM, "messages": [{"role": "user", "content": content}],
            "temperature": 0.2, "max_tokens": 8192, "response_format": {"type": "json_object"}}   # not 0: a retry must be able to differ
    h = {"api-subscription-key": env_key("SARVAM_API_KEY"), "Content-Type": "application/json"}
    tok_in = tok_out = 0
    t0 = time.time()
    best, best_whole, raws = None, True, []
    for attempt in range(3):
        resp, _ = with_retries(lambda: http_json(f"{SARVAM}/v1/chat/completions", json.dumps(body).encode(), h, timeout=180))
        u = resp.get("usage", {})
        tok_in += u.get("prompt_tokens", 0)
        tok_out += u.get("completion_tokens", 0)
        choice = (resp.get("choices") or [{}])[0]
        raws.append({"finish_reason": choice.get("finish_reason"), "content": (choice.get("message") or {}).get("content")})
        content = (choice.get("message") or {}).get("content") or ""
        try:
            items, whole = json.loads(content)["items"], True
        except (ValueError, KeyError, IndexError, TypeError):
            items, whole = salvage(content), False      # cut off or broken: keep the items that did come through
        ok = whole and usable(items, text)
        items = named(items)                            # an item with no name never becomes a line
        if items and (best is None or len(items) > len(best)):
            best, best_whole = items, whole
        if ok:
            break
    if not best:
        raise RuntimeError("Sarvam-105B did not return a readable list; replies: " + json.dumps(raws, ensure_ascii=False)[:1500])
    cost = (tok_in * SARVAM_LLM_INR_PER_M_IN + tok_out * SARVAM_LLM_INR_PER_M_OUT) / 1e6
    return {"items": best, "seconds": round(time.time() - t0, 2), "tokens_in": tok_in, "tokens_out": tok_out,
            "cost_inr": round(cost, 4), "retries": attempt, "model": SARVAM_LLM, "raw": raws,
            "usable": best_whole and usable(best, text), "salvaged": not best_whole, "expected_items": expected_items(text)}


# Variant A: rules only. Photo text splits on line breaks; voice text splits on the punctuation speech-to-text
# puts at pauses (like Instamart, which splits on pauses). The first number (digits or a number word) is the
# quantity, a unit word is the unit, and what is left is the product.
NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "half": 0.5, "quarter": 0.25,
    "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "chhe": 6, "saat": 7, "aath": 8,
    "das": 10, "adha": 0.5, "aadha": 0.5, "aada": 0.5, "aadhi": 0.5, "adhi": 0.5, "pav": 0.25, "paav": 0.25,
    "dedh": 1.5, "dhai": 2.5,
    "ondu": 1, "eradu": 2, "mooru": 3, "muru": 3, "naalku": 4, "nalku": 4, "aidu": 5, "aaru": 6, "elu": 7,
    "entu": 8, "ombattu": 9, "hattu": 10, "ardha": 0.5, "arda": 0.5, "ardh": 0.5, "kaal": 0.25, "mukkal": 0.75,
    "ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲ್ಕು": 4, "ಐದು": 5, "ಹತ್ತು": 10, "ಅರ್ಧ": 0.5, "ಕಾಲ್": 0.25, "ಒಂದೊಂದು": 1,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "आधा": 0.5, "पाव": 0.25, "डेढ़": 1.5,
}
UNIT_WORDS = {
    "kg": "kg", "kgs": "kg", "kilo": "kg", "kilos": "kg", "kilogram": "kg", "kilograms": "kg", "ಕೆಜಿ": "kg", "ಕಿಲೋ": "kg",
    "किलो": "kg", "केजी": "kg",
    "g": "g", "gm": "g", "gms": "g", "gr": "g", "grm": "g", "gram": "g", "grams": "g", "ಗ್ರಾಂ": "g", "ಗ್ರಾಮ್": "g",
    "ಗ್ರಾಮ್ಸ್": "g", "ग्राम": "g",
    "l": "l", "lt": "l", "ltr": "l", "ltrs": "l", "litre": "l", "litres": "l", "liter": "l", "liters": "l", "ಲೀಟರ್": "l",
    "लीटर": "l",
    "ml": "ml",
    "pack": "pack", "packs": "pack", "packet": "pack", "packets": "pack", "pkt": "pack", "pkts": "pack",
    "ಪ್ಯಾಕೆಟ್": "pack", "ಪ್ಯಾಕ್": "pack", "पैकेट": "pack",
    "box": "box", "boxes": "box", "ಬಾಕ್ಸ್": "box",
    "piece": "piece", "pieces": "piece", "pc": "piece", "pcs": "piece", "ಪೀಸ್": "piece",
    "dozen": "dozen", "dz": "dozen",
    "bunch": "bunch", "bunches": "bunch", "kattu": "bunch", "katta": "bunch", "gaddi": "bunch", "kante": "bunch",
    "ಕಟ್ಟು": "bunch", "ಕಂತೆ": "bunch",
}


def number(tok):
    tok = tok.replace("½", ".5").replace("¼", ".25").replace("¾", ".75")
    if re.fullmatch(r"\d*\.\d+|\d+(\.\d+)?", tok):
        return float(tok)
    m = re.fullmatch(r"(\d+)/(\d+)", tok)
    if m and int(m.group(2)):
        return int(m.group(1)) / int(m.group(2))
    return NUMBER_WORDS.get(tok)


def rules_understand(text, input_type):
    t0 = time.time()
    if input_type == "photo":
        pieces = text.splitlines()
    elif input_type == "typed":
        pieces = re.split(r"[\n,;]+", text)
    else:
        pieces = re.split(r"(?<!\d)\.(?!\d)|[,;!?।\n]+", text)
    lines = []
    for p in pieces:
        p = re.sub(r"^[\s#*>|•·\-]+|[\s|*]+$", "", p)          # markdown bullets and table bars from OCR
        p = re.sub(r"^\d+[.)]\s+", "", p)                        # list numbering "1. " / "2) "
        if not re.search(r"[^\W\d_]", p):
            continue
        spaced = re.sub(r"(\d)([^\W\d_])", r"\1 \2", p)          # "500gm" -> "500 gm", "1kg" -> "1 kg"
        qty = unit = None
        rest = []
        for raw in spaced.split():
            tok = raw.strip("-–:.()").lower()
            n = number(tok) if tok else None
            if n is not None and qty is None:
                qty = n
            elif tok in UNIT_WORDS and unit is None:
                unit = UNIT_WORDS[tok]
            elif tok:
                rest.append(raw.strip("-–:()"))
        product = " ".join(rest).strip(" .") or p
        lines.append({"original": p, "product": product, "quantity": qty, "unit": unit, "unsure": False})
    return {"lines": lines, "seconds": round(time.time() - t0, 3), "model": "rules"}


# ---------- Match + Recommend ----------

def cache_size():
    try:
        return len(json.load(open(os.path.join(ROOT, "data", "embeddings_cache.json"))))
    except (OSError, ValueError):
        return 0


def match_stage(lines, meaning):
    t0, before = time.time(), cache_size()
    rows = mr.process(lines, household=HOUSEHOLD, meaning=meaning) if lines else []
    by_text = {}
    for r in rows:
        by_text.setdefault(r["original"], []).append(r)
    ordered = []
    for n, line in enumerate(lines, 1):                     # back to list order (process() sorts Check these first)
        same = by_text.get(line["original"] or line["product"]) or []
        if same:
            r = same.pop(0)
            r["line_no"] = n
            ordered.append(r)
    return {"rows": ordered, "seconds": round(time.time() - t0, 2), "new_embeddings": cache_size() - before,
            "model": "spelling + meaning (gemini-embedding-2)" if meaning else "spelling only"}


# ---------- the run ----------

def fingerprint():
    files = ["scripts/match_recommend.py", "scripts/semantic.py", "scripts/bakeoff_run.py", "data/catalog.csv", "data/past_orders.csv"]
    fp = {f: sha1_file(os.path.join(ROOT, f)) for f in files}
    fp["prompt_B"] = hashlib.sha1(PROMPT.encode()).hexdigest()
    fp["prompt_C"] = hashlib.sha1(C_PROMPT.encode()).hexdigest()
    fp["prompt_typed"] = hashlib.sha1(TEXT_NOTE.encode()).hexdigest()
    fp["thresholds"] = [mr.CONFIDENT, mr.NOT_FOUND, mr.CLOSE]
    return fp


def load_lists(split, only):
    labelled = {r["list_id"] for r in csv.DictReader(open(LABELS, encoding="utf-8-sig")) if r["check_status"] == "checked"}
    rows = [r for r in csv.DictReader(open(INDEX, encoding="utf-8-sig"))
            if r["split"] == split and r["list_id"] in labelled and os.path.exists(os.path.join(ROOT, r["file"]))]
    if only:
        rows = [r for r in rows if r["list_id"] in only]
    return rows


def label_lines(list_id):
    out = []
    for r in csv.DictReader(open(LABELS, encoding="utf-8-sig")):
        if r["list_id"] == list_id and r["check_status"] == "checked":
            q = float(r["quantity"]) if r["quantity"].strip() else None
            out.append({"original": r["written_text"], "product": r["product_type"] or r["written_text"], "quantity": q,
                        "unit": r["unit"] or None, "unsure": False})
    return out


def typed_text(list_id):
    """The list as a customer would type it: each labelled line as written, one per line."""
    return "\n".join(l["original"] for l in label_lines(list_id))


def estimate(lists, variants):
    """Rough ₹ before running: B from the labelling pre-fill's real token counts, Sarvam from list prices."""
    total, notes = {}, []
    b_costs = []
    for e in lists:
        p = os.path.join(ROOT, "data", "labels", "prefill", e["list_id"] + ".json")
        if os.path.exists(p):
            u = json.load(open(p)).get("usage", {})
            b_costs.append((u.get("promptTokenCount", 0) * GEMINI_USD_PER_M_IN + (u.get("candidatesTokenCount", 0) +
                            u.get("thoughtsTokenCount", 0)) * GEMINI_USD_PER_M_OUT) / 1e6 * INR_PER_USD)
    b_avg = sum(b_costs) / len(b_costs) if b_costs else 1.0
    read = 0.0
    for e in lists:
        if e["input_type"] == "photo":
            read += SARVAM_OCR_INR_PER_PAGE
        else:
            s = audio_seconds(os.path.join(ROOT, e["file"])) or 60
            read += s / 60 * SARVAM_STT_INR_PER_MIN
            if s > STT_REST_MAX_S and {"A", "C"} & set(variants):
                notes.append(f"{e['list_id']} is {s:.0f} s: Sarvam batch speech-to-text")
    if "A" in variants or "C" in variants:
        total["Sarvam read (shared by A and C)"] = read
    if "C" in variants:
        total["Sarvam-105B (C)"] = 0.02 * len(lists)
    if "B" in variants:
        total["Gemini (B)"] = b_avg * len(lists)
    if "B-typed" in variants:
        total["Gemini (B-typed, at most)"] = b_avg * len(lists)       # text is fewer tokens than a photo or audio
    if "C-typed" in variants:
        total["Sarvam-105B (C-typed)"] = 0.02 * len(lists)
    return total, notes


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", choices=["tuning", "test"], required=True)
    ap.add_argument("--variants", default="A,B,C")
    ap.add_argument("--lists", default="", help="comma-separated list ids (default: every checked list in the split)")
    ap.add_argument("--run-id", default="")
    ap.add_argument("--frozen-from", default="", help="the tuning run a test run is frozen from")
    ap.add_argument("--self-test", action="store_true", help="no API calls: the labels themselves go into Match (spelling only)")
    ap.add_argument("--go", action="store_true", help="actually run (calls paid APIs unless --self-test)")
    a = ap.parse_args()

    variants = ["SELFTEST"] if a.self_test else [v.strip() for v in a.variants.split(",") if v.strip()]
    bad = [v for v in variants if v not in VARIANTS + ("SELFTEST",)]
    if bad:
        raise SystemExit(f"unknown variant(s) {bad}; C-local needs the IndicOCR trial first")
    lists = load_lists(a.split, {x.strip() for x in a.lists.split(",") if x.strip()})
    if not lists:
        raise SystemExit("no checked lists found for that split / selection")
    photos = sum(e["input_type"] == "photo" for e in lists)
    print(f"{a.split}: {len(lists)} lists ({photos} photos, {len(lists) - photos} voice notes) x variants {', '.join(variants)}")
    print("  lists:", " ".join(e["list_id"] for e in lists))

    fp = fingerprint()
    if a.split == "test" and not a.self_test:
        if not a.frozen_from:
            raise SystemExit("a test run must name the tuning run it is frozen from: --frozen-from <run id>")
        ref = json.load(open(os.path.join(OUT, a.frozen_from, "meta.json")))
        if ref.get("split") != "tuning":
            raise SystemExit(f"{a.frozen_from} is not a tuning run")
        changed = [k for k in fp if fp[k] != ref["fingerprint"].get(k)]
        if changed:
            raise SystemExit(f"not frozen: changed since {a.frozen_from}: {', '.join(changed)}")
        print(f"  frozen: code, catalog, prompts and thresholds are the same as tuning run {a.frozen_from}")

    if not a.self_test:
        est, notes = estimate(lists, variants)
        for k, v in est.items():
            print(f"  estimated {k:32} ₹{v:6.2f}")
        print(f"  estimated total                           ₹{sum(est.values()):6.2f}  (meaning-search embeddings not priced; a few calls)")
        for n in notes:
            print("  note:", n)
    if not a.go:
        print("\nPlan only: nothing was called. Add --go to run.")
        return

    run_id = a.run_id or f"{a.split}-{datetime.datetime.now():%Y%m%d-%H%M}" + ("-selftest" if a.self_test else "")
    rdir = os.path.join(OUT, run_id)
    if os.path.exists(rdir):
        raise SystemExit(f"{rdir} already exists; pick another --run-id")
    os.makedirs(os.path.join(rdir, "reads"))
    for v in variants:
        os.makedirs(os.path.join(rdir, "outputs", v))
    meta = {"run_id": run_id, "split": a.split, "variants": variants, "lists": [e["list_id"] for e in lists],
            "household": HOUSEHOLD, "started": datetime.datetime.now().isoformat(timespec="seconds"),
            "frozen_from": a.frozen_from or None, "fingerprint": fp,
            "models": {"B": GEMINI_MODEL, "C_understand": SARVAM_LLM, "stt": STT_MODEL, "ocr": "sarvam document ai"},
            "prices": {"inr_per_usd": INR_PER_USD, "gemini_usd_per_m": [GEMINI_USD_PER_M_IN, GEMINI_USD_PER_M_OUT],
                       "ocr_inr_per_page": SARVAM_OCR_INR_PER_PAGE, "stt_inr_per_min": SARVAM_STT_INR_PER_MIN,
                       "sarvam_llm_inr_per_m": [SARVAM_LLM_INR_PER_M_IN, SARVAM_LLM_INR_PER_M_OUT]}}
    json.dump(meta, open(os.path.join(rdir, "meta.json"), "w"), indent=1)
    logf = open(os.path.join(rdir, "run_log.csv"), "w", newline="", encoding="utf-8")
    log = csv.DictWriter(logf, fieldnames=LOG_COLUMNS)
    log.writeheader()

    def logrow(v, e, stage, **kw):
        row = {"run_id": run_id, "variant": v, "list_id": e["list_id"], "split": e["split"], "input_type": e["input_type"],
               "edge_case": e["edge_case"], "stage": stage, "ok": "yes", **kw}
        log.writerow({k: row.get(k, "") for k in LOG_COLUMNS})
        logf.flush()

    for e in lists:
        shared = None
        if {"A", "C"} & set(variants):
            try:
                shared = sarvam_read(e)
                json.dump({k: v for k, v in shared.items()}, open(os.path.join(rdir, "reads", e["list_id"] + ".json"), "w"),
                          ensure_ascii=False, indent=1)
            except Exception as ex:
                shared = {"error": str(ex)[:300]}
        for v in variants:
            out = {"variant": v, "list_id": e["list_id"], "input_type": e["input_type"], "edge_case": e["edge_case"],
                   "transcript": None, "lines": [], "rows": [], "stages": [], "error": None}
            try:
                if v == "SELFTEST":
                    out["lines"] = label_lines(e["list_id"])
                    meaning = False
                elif v == "A-typed":
                    u = rules_understand(typed_text(e["list_id"]), "typed")
                    out["lines"], out["transcript"] = u["lines"], typed_text(e["list_id"]).split("\n")
                    st = {"stage": "understand (typed)", "model": "rules", "seconds": u["seconds"], "cost_inr": 0}
                    out["stages"].append(st)
                    logrow(v, e, **st)
                    meaning = False
                elif v == "C-typed":
                    u = sarvam_understand(typed_text(e["list_id"]), typed=True)
                    out["lines"], out["transcript"] = items_to_lines(u["items"]), typed_text(e["list_id"]).split("\n")
                    out["understand_raw"] = u["raw"]
                    st = {"stage": "understand (typed)", "model": u["model"], "seconds": u["seconds"], "tokens_in": u["tokens_in"],
                          "tokens_out": u["tokens_out"], "cost_inr": u["cost_inr"], "retries": u["retries"],
                          "usable": u["usable"], "expected_items": u["expected_items"]}
                    out["stages"].append(st)
                    logrow(v, e, **st)
                    meaning = True
                elif v in ("B", "B-typed"):
                    typed = typed_text(e["list_id"]) if v == "B-typed" else None
                    g = gemini_read_understand(e, typed)
                    out["lines"] = items_to_lines(g["items"])
                    out["transcript"] = [it.get("written") for it in g["items"]]
                    st = {"stage": "understand (typed)" if typed else "read+understand", "model": g["model"], "seconds": g["seconds"], "tokens_in": g["tokens_in"],
                          "tokens_out": g["tokens_out"], "cost_inr": g["cost_inr"], "retries": g["retries"]}
                    out["stages"].append(st)
                    logrow(v, e, **st)
                    meaning = True
                else:   # A or C: the shared Sarvam read first
                    if "error" in shared:
                        raise RuntimeError("Sarvam read failed: " + shared["error"])
                    out["transcript"] = shared["text"]
                    st = {"stage": "read", "model": shared["model"], "route": shared["route"], "seconds": shared["seconds"],
                          "audio_seconds": shared.get("audio_seconds", ""), "pages": shared.get("pages", ""),
                          "cost_inr": shared["cost_inr"], "retries": shared["retries"], "shared": "A+C"}
                    out["stages"].append(st)
                    logrow(v, e, **st)
                    if v == "A":
                        u = rules_understand(shared["text"], e["input_type"])
                        out["lines"] = u["lines"]
                        st = {"stage": "understand", "model": "rules", "seconds": u["seconds"], "cost_inr": 0}
                        meaning = False
                    else:
                        u = sarvam_understand(shared["text"])
                        out["lines"] = items_to_lines(u["items"])
                        out["understand_raw"] = u["raw"]
                        st = {"stage": "understand", "model": u["model"], "seconds": u["seconds"], "tokens_in": u["tokens_in"],
                              "tokens_out": u["tokens_out"], "cost_inr": u["cost_inr"], "retries": u["retries"],
                              "usable": u["usable"], "expected_items": u["expected_items"]}
                        meaning = True
                    out["stages"].append(st)
                    logrow(v, e, **st)
                m = match_stage(out["lines"], meaning)
                out["rows"] = m["rows"]
                st = {"stage": "match+recommend", "model": m["model"], "seconds": m["seconds"], "new_embeddings": m["new_embeddings"], "cost_inr": 0}
                out["stages"].append(st)
                logrow(v, e, **st)
            except Exception as ex:
                out["error"] = f"{type(ex).__name__}: {str(ex)[:2000]}"
                logrow(v, e, "failed", ok="no", error=out["error"])
            out["seconds"] = round(sum(float(s.get("seconds") or 0) for s in out["stages"]), 2)
            out["cost_inr"] = round(sum(float(s.get("cost_inr") or 0) for s in out["stages"]), 3)
            json.dump(out, open(os.path.join(rdir, "outputs", v, e["list_id"] + ".json"), "w"), ensure_ascii=False, indent=1)
            print(f"  {e['list_id']} {v:8} {len(out['rows']):3} lines  {out['seconds']:6.1f} s  ₹{out['cost_inr']:.2f}"
                  + (f"  FAILED {out['error']}" if out["error"] else ""))
    logf.close()
    meta["finished"] = datetime.datetime.now().isoformat(timespec="seconds")
    json.dump(meta, open(os.path.join(rdir, "meta.json"), "w"), indent=1)
    print(f"\nrun {run_id} saved in {os.path.relpath(rdir, ROOT)}; score it with: /usr/bin/python3 -I scripts/bakeoff_score.py {run_id}")


if __name__ == "__main__":
    main()
