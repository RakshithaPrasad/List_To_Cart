"""Transcription accuracy (the Read step) from a scored run: no API calls.

Usage: /usr/bin/python3 -I scripts/transcription_score.py <run_id>

Reads data/bakeoff/<run_id>/score/line_results.csv, where the scorer already paired each labelled line
(written_text, the user-checked text) with the app's transcript line (app_text), and compares the two.
  exact   = same text after ignoring case, punctuation, spaces and number words ("ಐದು ಕೆಜಿ" = "5 ಕೆಜಿ")
  close   = character similarity >= 0.8 (small spelling differences: "rava" / "ravaa")
  missing = a labelled line the app never wrote down
Also: of the lines the app got wrong, how many were read right (close) = errors that start after Read.
Lines whose label and transcript use different scripts ("crystal salt" / "ಕ್ರಿಸ್ಟಲ್ ಸಾಲ್ಟ್") are counted, not compared.
Caveat: written_text was pre-filled by Gemini and then checked by the user, so the comparison favours B.
Only variants with a Read step (A, B, C) are scored; typed variants have nothing to read.
Writes score/transcription.md.
"""
import csv, os, re, sys, unicodedata
from difflib import SequenceMatcher

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NUM = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8",
       "nine": "9", "ten": "10", "hundred": "100", "half": "½", "quarter": "¼",
       "ondu": "1", "eradu": "2", "mooru": "3", "nalku": "4", "aidu": "5", "ardha": "½", "kaal": "¼",
       "ಒಂದು": "1", "ಎರಡು": "2", "ಮೂರು": "3", "ನಾಲ್ಕು": "4", "ಐದು": "5", "ಆರು": "6", "ಏಳು": "7", "ಎಂಟು": "8",
       "ಹತ್ತು": "10", "ನೂರು": "100", "ಅರ್ಧ": "½", "ಕಾಲ್": "¼",
       "ek": "1", "do": "2", "teen": "3", "char": "4", "paanch": "5", "aadha": "½", "pav": "¼",
       "एक": "1", "दो": "2", "तीन": "3", "चार": "4", "पांच": "5", "पाँच": "5", "आधा": "½", "पाव": "¼"}


def norm(s):
    s = unicodedata.normalize("NFC", (s or "").lower())
    words = re.findall(r"[^\s\-–,.;:()!?'\"]+", s)    # split on spaces and punctuation (Indian vowel signs aren't \w)
    return "".join(NUM.get(w, w) for w in words)


def scripts(s):
    """Which scripts a line's letters are in, beyond number words: a voice note's English word can be written
    in Kannada letters by one side and English letters by the other, which is the same word, not a misread."""
    out = set()
    for w in re.findall(r"[^\s\-–,.;:()!?'\"]+", (s or "").lower()):
        if w in NUM:
            continue
        for ch in w:
            if ch.isascii() and ch.isalpha():
                out.add("latin")
            elif not ch.isascii() and unicodedata.category(ch)[0] == "L":
                out.add("indic")
    return out


def sim(a, b):
    return SequenceMatcher(None, a, b).ratio() if a and b else 0.0


def main(run):
    path = os.path.join(ROOT, "data", "bakeoff", run, "score", "line_results.csv")
    rows = [r for r in csv.DictReader(open(path, encoding="utf-8")) if r["variant"] in ("A", "B", "C") and r["written_text"]]
    out = {}
    for v in ("B", "C", "A"):
        for kind in ("photo", "voice", "all"):
            R = [r for r in rows if r["variant"] == v and (kind == "all" or r["input_type"] == kind)]
            if not R:
                continue
            diff = [bool(r["app_text"]) and scripts(r["written_text"]) != scripts(r["app_text"]) for r in R]
            C = [r for r, d in zip(R, diff) if not d]                  # comparable: same script(s), or missing
            s = [sim(norm(r["written_text"]), norm(r["app_text"])) for r in C]
            wrong = [x for r, x in zip(C, s) if r["right"] != "yes"]
            out[v, kind] = dict(n=len(R), script=sum(diff), comp=len(C), exact=sum(x == 1.0 for x in s),
                                close=sum(x >= 0.8 for x in s), missing=sum(not r["app_text"] for r in R),
                                wrong=sum(r["right"] != "yes" for r in R), wrong_comp=len(wrong),
                                wrong_read_ok=sum(x >= 0.8 for x in wrong))
    pct = lambda a, b: f"{100 * a / b:.0f}%" if b else "-"
    md = [f"# Transcription accuracy: {run}", "",
          "Labelled line (user-checked written_text) against the app's transcript line. Exact = same after ignoring case,",
          "punctuation, spaces and number words; close = character similarity >= 0.8. Caveat: the labels were pre-filled",
          "by Gemini, then checked by the user, so the comparison favours B. Lines written in a different script by the",
          "app and the label (a spoken English word in Kannada letters on one side, English letters on the other) are the",
          "same words and can't be compared letter by letter: they are counted, then left out of Exact and Close.", "",
          "| Variant | Input | Lines | Script differs | Compared | Exact | Close (>= 0.8) | Missing | Wrong lines (compared) | ...of those, read right |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for (v, kind), d in out.items():
        md.append(f"| {v} | {kind} | {d['n']} | {d['script']} | {d['comp']} | {pct(d['exact'], d['comp'])} | "
                  f"{pct(d['close'], d['comp'])} | {d['missing']} | {d['wrong']} ({d['wrong_comp']}) | {d['wrong_read_ok']} |")
    dest = os.path.join(os.path.dirname(path), "transcription.md")
    open(dest, "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "test1")
