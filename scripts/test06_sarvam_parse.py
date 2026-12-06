"""Test 6: Variant C "Understand" step with Sarvam-105B.

Input: what Sarvam's Read step produced (OCR text for photos, speech-to-text for voice).
Output: one JSON line per item (product, quantity, unit, unsure flag), saved next to the inputs.
Run: /usr/bin/python3 -I scripts/test06_sarvam_parse.py
"""
import json, os, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data/experiments/test06-sarvam-cascade")
EXP = os.path.join(ROOT, "data/experiments")

key = next(l.split("=", 1)[1].strip() for l in open(os.path.join(ROOT, ".env")) if l.startswith("SARVAM_API_KEY="))

def ocr_text(name):
    d = json.load(open(os.path.join(EXP, "test05-sarvam-ocr", name)))
    return "\n".join(b["text"] for doc in d["documents"] for p in doc["pages"] for b in p["blocks"])

def stt_text(name):
    return json.load(open(os.path.join(D, name)))["transcript"]

INPUTS = {
    "test01 (photo, English letters)": ocr_text("sarvam-output-test01-photo.json"),
    "test02 (photo, Kannada script + English)": ocr_text("sarvam-output-test02-photo.json"),
    "test03 (voice, Kannada + English)": stt_text("stt-test03-gemini-voice.json"),
    "test04 (voice, fast English)": stt_text("stt-test04-gemini-voice-fast.json"),
}

SYSTEM = """You turn an Indian household grocery list into structured lines.
The text came from OCR of a handwritten list or speech-to-text of a voice note, so it may contain
reading errors, Kannada/Hindi words in English letters, Indian scripts, or English words written in an Indian script.
Split it into one item per line by meaning (a voice note may have no punctuation between items).
For each item return:
- original: the text for that item as given
- product: the common English grocery name (e.g. akki = rice, hittu/atta = flour, dahi = curd, tuppa = ghee, sakkare = sugar,
  jola = jowar, kottambari soppu = coriander leaves, jeerige = cumin seeds)
- quantity: a number, or null if none was given (do not guess)
- unit: kg, g, l, ml, pack, dozen, box, piece, or null
- unsure: true if the text is garbled or you are guessing the product
Reply with JSON only: {"items": [ ... ]}"""

out = {}
for name, text in INPUTS.items():
    body = {
        "model": "sarvam-105b",
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}],
        "temperature": 0.2,
        "max_tokens": 4096,
        "response_format": {"type": "json_object"},
    }
    req = urllib.request.Request(
        "https://api.sarvam.ai/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"api-subscription-key": key, "Content-Type": "application/json"},
    )
    t0 = time.time()
    try:
        resp = json.load(urllib.request.urlopen(req, timeout=120))
    except urllib.error.HTTPError as e:
        print(name, "HTTP", e.code, e.read()[:500]); continue
    secs = round(time.time() - t0, 1)
    msg = resp["choices"][0]["message"]
    u = resp.get("usage", {})
    out[name] = {"input": text, "seconds": secs, "usage": u, "finish": resp["choices"][0].get("finish_reason"), "content": msg.get("content")}
    print(f"\n== {name}  ({secs} s, in {u.get('prompt_tokens')} / out {u.get('completion_tokens')} tokens, finish {out[name]['finish']})")
    print("input:", text.replace("\n", " / "))
    try:
        for it in json.loads(msg["content"])["items"]:
            print(f"  {it.get('original')!s:32} -> {it.get('product')!s:24} {it.get('quantity')!s:>5} {it.get('unit')!s:6} {'UNSURE' if it.get('unsure') else ''}")
    except Exception as e:
        print("  could not parse JSON:", e, (msg.get("content") or "")[:400])

json.dump(out, open(os.path.join(D, "sarvam-105b-parse.json"), "w"), ensure_ascii=False, indent=1)
