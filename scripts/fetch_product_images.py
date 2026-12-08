"""Product photos for the demo store: one real photo per product type, from Wikimedia Commons (free licences).

Step 1  --candidates : searches Commons for each product type (query in QUERIES) and saves up to 6 usable
                        photos per type to data/image_candidates.json (title, thumbnail URL, author, licence).
Step 2  (no flag)    : downloads the chosen candidate per type (CHOICE, default 0) to demo/img/<slug>.jpg and
                        writes demo/img/credits.json (shown in the app's photo credits).
To swap a photo: look at the candidates, set CHOICE[type] = index (or change its query and rerun step 1).
Own photos: put the file in demo/img/own/ and set its credits.json entry to {"file": "img/own/<name>", "own": true};
step 2 keeps those and the app leaves them out of the Commons credits.

Run:  /usr/bin/python3 -I scripts/fetch_product_images.py --candidates
      /usr/bin/python3 -I scripts/fetch_product_images.py
"""
import csv, html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANDIDATES = os.path.join(ROOT, "data/image_candidates.json")
IMG = os.path.join(ROOT, "demo/img")
UA = {"User-Agent": "capstone-demo-image-fetch/1.0 (student project)"}
SKIP = re.compile(r"drawing|illustration|diagram|map|logo|label|herbarium|plate |stamp|icon|svg|cartoon|clipart|painting|"
                  r"poster|advert|chart|coat of arms|flag|menu|screenshot|\bmolecule|structure", re.I)

QUERIES = {
    # dairy, plant-based
    "milk": "milk drink", "curd": "dahi", "paneer": "paneer", "butter": "butter block",
    "cheese slices": "processed cheese slices", "ghee": "ghee", "buttermilk": "buttermilk glass", "lassi": "lassi glass",
    "cream": "fresh cream bowl", "tofu": "tofu block",
    # eggs, meat & fish
    "eggs": "brown eggs", "seer fish": "seer fish king mackerel", "rohu": "rohu fish", "mackerel": "Indian mackerel fish",
    "prawns": "raw prawns", "basa": "basa fish fillet", "mutton": "lamb meat", "mutton keema": "minced meat",
    "mutton liver": "lamb liver", "chicken": "raw chicken",
    # staples
    "rice (sona masoori)": "raw white rice grains", "basmati rice": "basmati rice grains", "wheat atta": "wheat flour atta",
    "rice flour": "rice flour", "jowar flour": "sorghum flour", "ragi flour": "ragi finger millet flour",
    "besan": "chickpea flour", "sooji / rava": "semolina sooji", "poha": "poha flattened rice", "toor dal": "split pigeon peas",
    "moong dal": "moong dal", "chana dal": "chana dal", "urad dal": "urad dal", "sugar": "white sugar bowl",
    "jaggery": "jaggery", "salt": "salt crystals", "sunflower oil": "sunflower oil bottle", "groundnut oil": "peanut oil",
    "olive oil": "olive oil bottle", "coconut oil": "coconut oil", "tea": "black tea leaves", "coffee powder": "ground coffee powder",
    "honey": "honey jar", "peanut butter": "peanut butter", "noodles": "instant noodles uncooked", "bread": "sliced white bread",
    "masoor dal": "masoor dal red lentils", "rajma": "rajma red kidney beans", "tamarind": "tamarind pods",
    "garlic pickle": "garlic pickle", "mixed veg pickle": "Indian pickle achar", "vinegar": "white vinegar",
    "soy sauce": "soy sauce", "chilli sauce": "chili sauce", "tomato sauce": "tomato sauce", "ketchup": "tomato ketchup",
    "vermicelli": "semiya vermicelli", "murmura": "puffed rice", "papad": "papad papadum", "sabudana": "sabudana sago pearls",
    "oats": "rolled oats",
    # masalas
    "turmeric powder": "turmeric powder", "chilli powder": "red chilli powder", "coriander powder": "coriander powder",
    "cumin seeds": "cumin seeds", "mustard seeds": "mustard seeds", "garam masala": "garam masala", "sambar powder": "spice powder",
    "jeera powder": "ground cumin spice", "hing": "hing powder", "methi seeds": "fenugreek seeds spice", "ajwain": "carom seeds",
    "fennel seeds": "fennel seeds", "cardamom": "green cardamom", "cinnamon": "cinnamon sticks", "cloves": "cloves spice",
    "bay leaves": "dried bay leaves", "black pepper": "black peppercorns", "pepper powder": "ground black pepper",
    "chaat masala": "chaat masala", "amchur powder": "amchur", "oregano": "dried oregano",
    "chilli flakes": "red chili flakes", "kala namak": "kala namak black salt",
    # vegetables
    "onion": "red onions", "tomato": "tomatoes", "potato": "potatoes", "green chilli": "green chillies", "ginger": "ginger rhizome",
    "garlic": "garlic bulbs", "lemon": "lemons", "carrot": "carrots", "beans": "french beans", "broccoli": "broccoli",
    "ladies finger": "okra ladies finger", "capsicum": "green bell pepper", "red bell pepper": "red bell pepper",
    "yellow bell pepper": "yellow bell pepper", "sweet corn": "sweet corn cob", "baby corn": "baby corn", "brinjal": "eggplants vegetable",
    "cauliflower": "cauliflower", "cabbage": "cabbage vegetable", "green peas": "green peas pods", "lauki": "bottle gourd",
    "radish": "daikon", "beetroot": "beetroot",
    # green leafy vegetables
    "coriander leaves": "coriander leaves bunch", "curry leaves": "curry leaves", "mint": "mint leaves", "basil": "basil leaves",
    "spring onion": "spring onions", "spinach": "spinach leaves", "methi": "fenugreek leaves methi", "amaranthus": "Amaranthus mangostanus vegetable",
    # fruits
    "banana": "bananas", "apple": "red apples", "pomegranate": "pomegranate", "mosambi": "mosambi sweet lime", "orange": "oranges fruit",
    "papaya": "papaya fruit", "watermelon": "watermelon slices", "muskmelon": "muskmelon cantaloupe", "grapes": "green grapes",
    "guava": "guava fruit", "pineapple": "pineapple", "sapota": "sapodilla fruit", "mango": "mangoes", "kiwi": "kiwi fruit",
    "pear": "pears fruit", "avocado": "avocado",
    # snacks & drinks, personal care
    "health drink": "malted milk drink", "biscuits": "biscuits tea", "bath soap": "bar of soap",
    # household
    "candles": "white candles", "dishwash bar": "dish soap bar", "dishwash liquid": "dishwashing liquid",
    "detergent powder": "laundry detergent powder", "floor cleaner": "mopping floor", "toilet cleaner": "toilet cleaner bottle",
    "garbage bags": "garbage bag", "scrub pad": "scouring pad", "kitchen towel": "paper towel roll",
    "butter paper": "parchment paper", "aluminium foil": "aluminum foil", "ziplock bags": "ziploc bag",
    "fabric conditioner": "fabric softener", "air freshener": "air freshener", "mosquito vaporiser refill": "mosquito repellent device",
    "mosquito coil": "mosquito coil", "cockroach gel": "cockroach bait", "cockroach chalk": "insecticide chalk",
    "tissues": "facial tissues box", "batteries": "AA batteries", "matchbox": "matchbox matches",
    # dry fruits & seeds
    "cashews": "cashew nuts", "almonds": "almonds", "raisins": "raisins", "walnuts": "walnuts", "pistachios": "pistachios",
    "dates": "dried dates fruit", "figs": "dried figs", "makhana": "makhana fox nuts", "pumpkin seeds": "pumpkin seeds",
    "sunflower seeds": "sunflower seeds", "chia seeds": "chia seeds", "melon seeds": "melon seeds", "flaxseeds": "flax seeds",
    "sabja": "basil seeds sabja", "dry apricots": "dried apricots",
}

CHOICE = {"tofu": 3, "butter": 5, "cheese slices": 0, "ghee": 3, "buttermilk": 2, "lassi": 1, "cream": 2, "eggs": 4, "seer fish": 0, "rohu": 1, "mackerel": 1, "prawns": 3, "basa": 0, "rice (sona masoori)": 0, "basmati rice": 0, "wheat atta": 0, "rice flour": 2, "ragi flour": 0, "sooji / rava": 1, "poha": 0, "moong dal": 3, "chana dal": 3, "urad dal": 3, "sugar": 2, "jaggery": 2, "sunflower oil": 4, "olive oil": 2, "coconut oil": 4, "tea": 4, "coffee powder": 3, "honey": 3, "bread": 5, "masoor dal": 1, "rajma": 4, "tamarind": 5, "mixed veg pickle": 2, "soy sauce": 0, "chilli sauce": 5, "tomato sauce": 0, "ketchup": 2, "vermicelli": 4, "papad": 1, "sabudana": 2, "oats": 1, "turmeric powder": 5, "chilli powder": 5, "coriander powder": 3, "cumin seeds": 0, "mustard seeds": 4, "garam masala": 5, "fennel seeds": 4, "cardamom": 0, "cinnamon": 1, "cloves": 1, "bay leaves": 2, "black pepper": 1, "pepper powder": 0, "chaat masala": 0, "oregano": 3, "chilli flakes": 0, "kala namak": 2, "onion": 4, "tomato": 3, "potato": 5, "green chilli": 5, "garlic": 1, "lemon": 0, "carrot": 3, "beans": 4, "coriander leaves": 0, "curry leaves": 0, "mint": 3, "basil": 3, "spring onion": 2, "spinach": 3, "methi": 0, "broccoli": 0, "ladies finger": 2, "red bell pepper": 2, "yellow bell pepper": 4, "sweet corn": 2, "baby corn": 0, "cauliflower": 0, "green peas": 1, "beetroot": 1, "banana": 1, "apple": 0, "pomegranate": 0, "mosambi": 2, "orange": 0, "papaya": 1, "muskmelon": 2, "grapes": 4, "guava": 0, "mango": 0, "kiwi": 0, "pear": 0, "avocado": 0, "health drink": 0, "bath soap": 3, "candles": 0, "dishwash liquid": 5, "detergent powder": 3, "toilet cleaner": 0, "kitchen towel": 0, "butter paper": 1, "air freshener": 1, "mosquito coil": 4, "cockroach chalk": 1, "tissues": 0, "batteries": 1, "matchbox": 0, "cashews": 1, "almonds": 0, "raisins": 3, "walnuts": 1, "pistachios": 3, "dates": 0, "figs": 5, "makhana": 0, "pumpkin seeds": 1, "sunflower seeds": 2, "chia seeds": 3, "melon seeds": 1, "flaxseeds": 2, "sabja": 0, "dry apricots": 0, "paneer": 1, "mutton keema": 4, "besan": 0, "salt": 2, "groundnut oil": 5, "peanut butter": 3, "noodles": 1, "murmura": 1, "methi seeds": 2, "ajwain": 2, "ginger": 2, "capsicum": 4, "brinjal": 4, "cabbage": 3, "lauki": 5, "radish": 0, "watermelon": 0, "sapota": 1, "biscuits": 0, "garbage bags": 1, "aluminium foil": 4, "fabric conditioner": 4, "cockroach gel": 0, "chicken": 2, "jowar flour": 3, "scrub pad": 0, "milk": 0, "curd": 0, "mutton": 0, "garlic pickle": 3, "vinegar": 4, "sambar powder": 0, "hing": 2, "amchur powder": 2, "pineapple": 3, "floor cleaner": 3, "mutton liver": 0, "toor dal": 5, "jeera powder": 1, "amaranthus": 0, "ziplock bags": 5, "dishwash bar": 3, "mosquito vaporiser refill": 1}   # product type -> candidate index, set after looking at the candidates


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def get(url):
    for attempt in range(6):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except urllib.error.HTTPError as e:     # Commons rate-limits bursts: wait and retry
            if e.code != 429 or attempt == 5:
                raise
            time.sleep(int(e.headers.get("Retry-After") or 0) or 10 * (attempt + 1))


def plain(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def search(query):
    q = urllib.parse.urlencode({"action": "query", "generator": "search", "gsrsearch": query + " filetype:bitmap",
                                "gsrnamespace": 6, "gsrlimit": 20, "prop": "imageinfo",
                                "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 500, "format": "json"})
    pages = json.loads(get("https://commons.wikimedia.org/w/api.php?" + q)).get("query", {}).get("pages", {})
    out = []
    for p in sorted(pages.values(), key=lambda p: p.get("index", 99)):
        ii = (p.get("imageinfo") or [{}])[0]
        w, h, meta = ii.get("width", 0), ii.get("height", 1), ii.get("extmetadata", {})
        if ii.get("mime") not in ("image/jpeg", "image/png") or w < 500 or h < 350 or not 0.6 <= w / h <= 1.9:
            continue
        if SKIP.search(p["title"]):
            continue
        out.append({"title": p["title"], "thumb": ii.get("thumburl"), "page": ii.get("descriptionurl"),
                    "author": plain(meta.get("Artist", {}).get("value"))[:80],
                    "license": plain(meta.get("LicenseShortName", {}).get("value"))})
        if len(out) == 6:
            break
    return out


def types_in_catalog():
    return list(dict.fromkeys(r["product_type"] for r in csv.DictReader(open(os.path.join(ROOT, "data/catalog.csv")))))


def main():
    types = types_in_catalog()
    missing = [t for t in types if t not in QUERIES]
    if missing:
        print("no query for:", ", ".join(missing))
    if "--candidates" in sys.argv:
        cands = json.load(open(CANDIDATES)) if os.path.exists(CANDIDATES) else {}
        only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
        for t in types:
            if t in QUERIES and (only and t in only or not only and t not in cands):
                cands[t] = {"query": QUERIES[t], "options": search(QUERIES[t])}
                print(f"{t:28} {len(cands[t]['options'])} candidates", flush=True)
                json.dump(cands, open(CANDIDATES, "w"), ensure_ascii=False, indent=1)   # keep progress
                time.sleep(1.5)
        return
    cands = json.load(open(CANDIDATES))
    os.makedirs(IMG, exist_ok=True)
    credits = {}
    p = os.path.join(IMG, "credits.json")
    old = json.load(open(p)) if os.path.exists(p) else {}
    credits.update({k: v for k, v in old.items() if "|" in k})   # per-product pack photos ("type|brand|name"): always kept
    for t in types:
        if old.get(t, {}).get("own") or old.get(t, {}).get("keep"):   # own photo, or a hand-edited/hand-picked one: never replaced
            credits[t] = old[t]
            continue
        opts = (cands.get(t) or {}).get("options") or []
        if not opts or CHOICE.get(t, 0) is None:
            print("no photo:", t)
            continue
        c = opts[CHOICE.get(t, 0)]
        name = slug(t) + (".png" if c["thumb"].lower().endswith(".png") else ".jpg")
        path = os.path.join(IMG, name)
        if not os.path.exists(path) or credits_changed(t, c):
            open(path, "wb").write(get(c["thumb"]))
            time.sleep(1.5)
        credits[t] = {"file": "img/" + name, **{k: c[k] for k in ("title", "author", "license", "page")}}
    json.dump(credits, open(os.path.join(IMG, "credits.json"), "w"), ensure_ascii=False, indent=1)
    print(f"{len(credits)} photos in demo/img")


def credits_changed(t, c):
    p = os.path.join(IMG, "credits.json")
    old = json.load(open(p)).get(t) if os.path.exists(p) else None
    return not old or old.get("title") != c["title"]


if __name__ == "__main__":
    main()
