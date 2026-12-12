"""Phase 2, Expand step: a dish + servings + diet becomes ingredient lines sized to the servings.

One Gemini 4 Hydrogen call (its own knowledge, no web search: user's choice, Day 11; the tried search tool was
never used by the model, and its source links were made up) returns a recipe: ingredients named with the catalog's
product types, in the unit the store sells each one in, amounts, and short steps in its own words. The dish card
says "Recipe by Gemini", with no source link. Then plain code:
  - checks the diet against data/diet_rules.json (never left to the model); on a violation it asks once more,
    naming the forbidden ingredient; if that also fails, the recipe is marked as breaking the diet;
  - scales amounts to the servings (cakes go by weight: about 10 people per kg, rounded up to 0.5 kg, and the
    recipe is asked for at that weight instead of being multiplied);
  - rounds each amount up to packs the store sells ("needs ~150 g; smallest pack 200 g").
Replies are cached in data/recipes/cache/ (git-ignored) per dish + diet + cake weight, so a dish is paid for once;
changing the servings of a non-cake dish is free (code rescales the cached recipe).

Run from the project root (the first run of a dish calls Gemini; repeats are free):
  /usr/bin/python3 -I scripts/recipes.py "paneer butter masala" 4
  /usr/bin/python3 -I scripts/recipes.py "pav bhaji" 4 --diet jain
  /usr/bin/python3 -I scripts/recipes.py "chocolate cake" 10 --diet eggless
"""
import json, math, os, re, sys, time, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import match_recommend as mr
from make_labelling_sheet import MODEL, gemini_key

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data", "recipes", "cache")
DIETS = {k: v for k, v in json.load(open(os.path.join(ROOT, "data", "diet_rules.json"))).items() if not k.startswith("_")}
USD_PER_M_IN, USD_PER_M_OUT, INR_PER_USD = 1.50, 7.50, 88   # Gemini 4 Hydrogen list price (as demo_server.py)
PEOPLE_PER_KG = 10        # cakes: about 1 kg feeds 8 to 10
TYPES = sorted({r["product_type"] for r in mr.CATALOG})
UNITS = {t: sorted({mr.pack(r["pack_size"])[1] for r in mr.CATALOG if r["product_type"] == t}) for t in TYPES}
NAMES = {}                # every type name and also-called name -> type (for recipes saved before a type existed)
for _r in mr.CATALOG:
    for _n in [_r["product_type"]] + (_r.get("also_called") or "").split(","):
        if _n.strip():
            NAMES.setdefault(_n.strip().lower(), _r["product_type"])
VERSION = "v3"            # in the cache key: bump when the prompt changes, so old replies aren't reused

PROMPT = """You help an Indian grocery app turn a dish into a shopping list.

Dish: {dish}
People to feed: {servings}
Diet: {diet}
{cake}
Give a popular, well-rated home recipe for this dish that strictly meets the diet. Prefer a recipe whose
ingredients are easy to buy in an Indian grocery store.
{redo}
Reply with one JSON object only, no other text:
{{
  "dish": "the dish's usual name in English",
  "base_servings": number of people the amounts below feed,
  "makes_kg": for a cake, its weight in kg; otherwise null,
  "ingredients": [
    {{"name": "ingredient in plain English", "product_type": "a name copied exactly from the list below, or null",
      "amount": number, "unit": "g" | "ml" | "pc" | "bunch",
      "pantry": true if most Indian kitchens already have it (salt, oil, sugar, everyday spices), else false}}
  ],
  "steps": ["short cooking steps in your own words, at most 8"]
}}

Rules:
- Amounts are for base_servings. Turn cups and spoons into g or ml.
- Give each amount in the unit the store sells that product in, shown in brackets after each product type in
  the list below: "cauliflower (pc)" means count cauliflowers, "bread (g)" means the bread's weight in g.
  For an ingredient with no product type, use g, ml or pc.
- Leave out water. One line per ingredient; add up an ingredient used twice.
- List every ingredient the recipe needs, including ones the store does not sell (give those product_type null).
  Do not drop or swap an ingredient because it is missing from the store list.
- product_type: the store's product type for the ingredient, copied exactly from this list. Use null if none
  fits; never pick a different product that only sounds close.
Store product types (unit): {types}
"""


def diet_problems(ingredients, diet):
    """Ingredients the diet forbids, as (ingredient name, forbidden word)."""
    if not diet:
        return []
    rule, out = DIETS[diet], []
    for ing in ingredients:
        text = f"{ing.get('name') or ''} | {ing.get('product_type') or ''}".lower()
        if any(a in text for a in rule["allow"]):
            continue
        for w in rule["forbid"]:
            if re.search(rf"\b{re.escape(w)}(e?s)?\b", text):
                out.append((ing.get("name"), w))
                break
    return out


def cake_kg(servings):
    return max(0.5, math.ceil(servings / PEOPLE_PER_KG * 2) / 2)


def ask_gemini(dish, servings, diet, kg, redo=""):
    """One Gemini call. Returns (recipe dict, seconds, cost_inr, usage)."""
    rule = DIETS[diet] if diet else None
    text = PROMPT.format(dish=dish, servings=servings,
                         diet=f"{rule['label']}: {rule['rule']}. Allowed substitutes: {rule['substitutes']}." if rule else "none",
                         cake=f"If this dish is a cake, give the recipe for a {kg} kg cake.\n", redo=redo,
                         types=", ".join(f"{t} ({'/'.join(UNITS[t])})" for t in TYPES))
    body = {"contents": [{"parts": [{"text": text}]}],
            "generationConfig": {"responseMimeType": "application/json", "thinkingConfig": {"thinkingLevel": "low"}}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
                                 data=json.dumps(body).encode(),
                                 headers={"x-goog-api-key": gemini_key(), "Content-Type": "application/json"})
    t0 = time.time()
    for attempt in range(3):
        try:
            resp = json.load(urllib.request.urlopen(req, timeout=180))
            cand = resp["candidates"][0]
            reply = "".join(p.get("text", "") for p in cand["content"]["parts"] if not p.get("thought"))
            recipe = json.loads(reply[reply.index("{"):reply.rindex("}") + 1])
            break
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 503) or attempt == 2:
                raise RuntimeError(f"Gemini said {e.code}: {e.read().decode()[:300]}")
            time.sleep(5)
        except (ValueError, KeyError, IndexError):          # no readable JSON: ask again
            if attempt == 2:
                raise RuntimeError("Gemini did not return a readable recipe")
    u = resp.get("usageMetadata", {})
    tok_in, tok_out = u.get("promptTokenCount", 0), u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0)
    cost = (tok_in * USD_PER_M_IN + tok_out * USD_PER_M_OUT) / 1e6 * INR_PER_USD
    return recipe, round(time.time() - t0, 1), round(cost, 2), {"in": tok_in, "out": tok_out}


def cache_path(dish, servings, diet=None):
    key = re.sub(r"[^a-z0-9]+", "-", f"{dish}-{diet or 'any'}-{cake_kg(servings)}kg-{VERSION}".lower()).strip("-")
    return os.path.join(CACHE, key + ".json")


def get_recipe(dish, servings, diet=None):
    """The recipe for dish + diet (cached), with diet check and one retry on a violation."""
    kg = cake_kg(servings)
    path = cache_path(dish, servings, diet)
    if os.path.exists(path):
        return {**json.load(open(path)), "cached": True}
    other = re.sub(r"[0-9.-]+kg-" + VERSION + r"\.json$", "", os.path.basename(path))   # same dish + diet, any cake size
    for f in sorted(os.listdir(CACHE)) if os.path.isdir(CACHE) else []:
        if f.startswith(other) and f.endswith(f"kg-{VERSION}.json") and re.fullmatch(r"[0-9-]+kg-" + VERSION + r"\.json", f[len(other):]):
            hit = json.load(open(os.path.join(CACHE, f)))
            if not hit["recipe"].get("makes_kg"):          # not a cake: servings rescale freely, no new call
                return {**hit, "kg": kg, "cached": True}
    calls, redo = [], ""
    for _ in range(2):
        recipe, secs, cost, usage = ask_gemini(dish, servings, diet, kg, redo)
        calls.append({"seconds": secs, "cost_inr": cost, **usage})
        problems = diet_problems(recipe.get("ingredients", []), diet)
        if not problems:
            break
        bad = ", ".join(n for n, _ in problems)
        redo = f"\nA recipe you gave before used {bad}, which this diet does not allow. Use a recipe without them.\n"
    for ing in recipe.get("ingredients", []):          # only exact catalog type names survive
        if isinstance(ing.get("product_type"), str):     # the model sometimes copies the unit too: "tomato (g)"
            ing["product_type"] = re.sub(r"\s*\([a-z/]+\)\s*$", "", ing["product_type"]).strip()
        if ing.get("product_type") not in TYPES:
            ing["product_type"] = None
    out = {"dish": recipe.get("dish") or dish, "diet": diet, "kg": kg, "recipe": recipe,
           "diet_problems": problems, "calls": calls}
    os.makedirs(CACHE, exist_ok=True)
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    return {**out, "cached": False}


def packs(ptype):
    """In-stock pack sizes of a type as (amount, unit, bunch weight in g or None)."""
    out = set()
    for r in mr.CATALOG:
        if r["product_type"] == ptype and r["in_stock"] == "yes":
            v, u = mr.pack(r["pack_size"])
            out.add((v, u, float(r["pack_weight_g"]) if u == "bunch" and r.get("pack_weight_g") else None))
    return sorted(out)


def round_up(need, unit, ptype):
    """Smallest total of one pack size that covers the need: (count, pack amount, pack unit) or None."""
    best = None
    for v, u, bunch_g in packs(ptype):
        n_need = need
        if u == "bunch" and unit == "g" and bunch_g:
            n_need = need / bunch_g                    # 100 g coriander -> bunches
            v_cmp = 1
        elif {u, unit} <= {"g", "ml"} or u == unit:     # g and ml treated alike, as in Recommend
            v_cmp = v
        else:
            continue
        n = max(1, math.ceil(n_need / v_cmp - 1e-9))
        key = (n * v_cmp, n)                           # least total first, then fewest packs
        if best is None or key < best[0]:
            best = (key, (n, v, u))
    return best[1] if best else None


def name_type(name):
    """An ingredient a recipe left without a product type, named exactly like a catalog type or one of its
    also-called names ("chickpeas", "all-purpose flour (maida)") -> that type. Exact names only, no lookalikes:
    lets recipes cached before a type was added use it, with no new call."""
    n = (name or "").lower().strip()
    for c in [n, re.sub(r"\s*\(.*?\)", "", n).strip(), *re.findall(r"\((.*?)\)", n)]:
        if c in NAMES:
            return NAMES[c]
    return None


def expand(dish, servings, diet=None):
    """Dish -> ingredient lines for the servings, each rounded up to the store's packs."""
    r = get_recipe(dish, servings, diet)
    rec = r["recipe"]
    if rec.get("makes_kg"):                            # cake: asked for at r["kg"]; scale only if it came back otherwise
        factor = r["kg"] / float(rec["makes_kg"])
    else:
        factor = servings / float(rec.get("base_servings") or servings)
    lines = []
    for ing in rec.get("ingredients", []):
        need = round(float(ing.get("amount") or 0) * factor, 1)
        unit = ing.get("unit")
        ptype = ing.get("product_type") or name_type(ing.get("name"))
        buy = round_up(need, unit, ptype) if ptype and need else None
        lines.append({"name": ing.get("name"), "product_type": ptype, "need": need, "unit": unit,
                      "buy": buy, "pantry": bool(ing.get("pantry"))})
    return {**r, "servings": servings, "factor": round(factor, 2), "lines": lines}


def show(x):
    rec = x["recipe"]
    head = f"{x['dish']} · {x['servings']} people" + (f" · {DIETS[x['diet']]['label']}" if x["diet"] else "")
    if rec.get("makes_kg"):
        head += f" · {x['kg']} kg cake"
    print(f"\n{head}\nRecipe serves {rec.get('base_servings')}" + (f", makes {rec.get('makes_kg')} kg" if rec.get("makes_kg") else "")
          + f"; scaled x{x['factor']}. Recipe by Gemini")
    print(f"Diet check: {'OK' if not x['diet_problems'] else 'BROKEN: ' + str(x['diet_problems'])}")
    for group, pantry in (("Main ingredients", False), ("You may already have these", True)):
        print(f"\n  {group}")
        for l in x["lines"]:
            if l["pantry"] != pantry:
                continue
            if l["buy"]:
                n, v, u = l["buy"]
                buy = f"{n} x {v:g} {u}"
            else:
                buy = "not in this store" if not l["product_type"] else "no pack fits"
            print(f"    {l['name'][:34]:34} {l['need']:>7g} {l['unit'] or '':5} -> {(l['product_type'] or '-')[:22]:22} {buy}")
    print("\n  Steps")
    for i, s in enumerate(rec.get("steps", []), 1):
        print(f"    {i}. {s}")
    if x["cached"]:
        print("\nFrom cache: ₹0")
    else:
        for c in x["calls"]:
            print(f"\nGemini call: {c['seconds']} s, {c['in']} tokens in, {c['out']} out, ~₹{c['cost_inr']}")


if __name__ == "__main__":
    args = sys.argv[1:]
    diet = None
    if "--diet" in args:
        i = args.index("--diet")
        diet = args[i + 1]
        del args[i:i + 2]
        if diet not in DIETS:
            sys.exit(f"diet must be one of {', '.join(DIETS)}")
    if len(args) != 2:
        sys.exit(__doc__)
    show(expand(args[0], int(args[1]), diet))
