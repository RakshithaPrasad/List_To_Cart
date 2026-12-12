"""Build the shopper's real Instamart cart from the thaili cart, through Swiggy's MCP (scripts/swiggy_mcp.py).

match(): one Instamart search per thaili cart item (side by side), plus one per list line thaili doesn't stock
("Not in this store", match_line: searched by the product as understood, nothing pre-selected). Ads are dropped, and a result is kept only if its
name carries one of the product type's names from our catalog (the same names Match uses), so "chilli" never offers
onion. Same brand + same pack size = pre-selected (closest product name first, so Toned Milk beats Shubham Milk); anything else waits for the shopper to pick.
fill(): reads the Instamart cart, keeps what is already there, sets the chosen items, and sends the whole list in one
update_cart call. It never checks out or pays (swiggy_mcp refuses those tools).

Swiggy data rules: Instamart data is used only for this order. Nothing from Instamart is written to disk; the demo
log keeps only the shopper's choices (exact / other / skipped) by thaili item ID. Searches and the address list are
remembered in memory for a few minutes (cached()) so reopening the sheet or rebuilding the same cart costs no new calls.

Rate limit: Swiggy caps calls per user (numbers not published). A 429 is never retried; call() then refuses every
call for a cool-off and the page says BUSY_MSG.
"""
import json, re, threading, time
from concurrent.futures import ThreadPoolExecutor
import match_recommend as mr
import swiggy_mcp as sm

OWN_BRANDS = {"fresho", "bb royal", "bb popular", "bb home"}       # BigBasket's own brands: never on Instamart
CART_URL = "https://www.swiggy.com/instamart/cart?l2c_fresh=1"   # extension/fresh.js clears the site's stale cart copy
_sess, _lock = None, threading.Lock()
BUSY_MSG = "Instamart is busy right now. Please try again in a few minutes."
COOL_OFF_S = 180            # after a 429, no Swiggy calls at all for this long (or Swiggy's Retry-After, if it sends one)
_busy_until = 0.0
TTL_S = {"search_products": 600, "get_addresses": 1800}   # read-only replies kept in memory only (never on disk, never logged)
_cache, _key_locks = {}, {}
WORKERS = 3                 # searches side by side: a steady trickle, not a burst


class Busy(RuntimeError):
    """Swiggy's rate limit: shown to the shopper as BUSY_MSG."""


def call(name, args):
    """One tool call on a shared MCP session; a dropped session is reopened once.
    A 429 is never retried: it starts a cool-off in which every call fails at once without touching Swiggy."""
    global _sess, _busy_until
    for attempt in (0, 1):
        if time.time() < _busy_until:
            raise Busy(BUSY_MSG)
        try:
            with _lock:
                if _sess is None:
                    _sess = sm.Session()        # the handshake can be rate-limited too
                s = _sess
            return s.call(name, args)
        except sm.RateLimited as e:
            _busy_until = time.time() + (e.retry_after or COOL_OFF_S)
            raise Busy(BUSY_MSG)
        except RuntimeError as e:
            if attempt or "not signed in" in str(e) or "expired" in str(e):
                raise
            with _lock:
                _sess = None


def cached(name, args):
    """call() for read-only tools, remembered in memory for TTL_S. The same search asked twice at once (two cart lines
    leading to one query) waits for the first and shares its reply, so each query reaches Swiggy once."""
    key = name + json.dumps(args, sort_keys=True)
    with _lock:
        key_lock = _key_locks.setdefault(key, threading.Lock())
    with key_lock:
        hit = _cache.get(key)
        if hit and time.time() - hit[0] < TTL_S[name]:
            return hit[1]
        r = call(name, args)
        with _lock:
            _cache[key] = (time.time(), r)
            while len(_cache) > 500:
                _key_locks.pop(next(iter(_cache)), None)
                _cache.pop(next(iter(_cache)))
        return r


def addresses():
    """Saved addresses as label + area only (no full address, no phone), default first."""
    r = cached("get_addresses", {})
    default = (r.get("resolution") or {}).get("defaultAddressId")
    out = []
    for a in r.get("addresses", []):
        parts = [p.strip() for p in (a.get("addressLine") or "").split(",") if p.strip() and not re.search(r"\d{6}", p)]
        area = ", ".join(parts[-3:-1]) if len(parts) > 2 else (parts[-1] if parts else "")
        out.append({"id": a["id"], "label": a.get("addressTag") or a.get("addressCategory") or "Address", "area": area,
                    "default": a["id"] == default})
    return sorted(out, key=lambda a: not a["default"])


UNITS = {"kg": (1000, "g"), "kgs": (1000, "g"), "g": (1, "g"), "gm": (1, "g"), "gms": (1, "g"), "gram": (1, "g"), "grams": (1, "g"),
         "l": (1000, "ml"), "ltr": (1000, "ml"), "litre": (1000, "ml"), "liter": (1000, "ml"), "ml": (1, "ml"),
         "pc": (1, "pc"), "pcs": (1, "pc"), "piece": (1, "pc"), "pieces": (1, "pc"), "bunch": (1, "bunch")}


def amount(desc):
    """'100 g x 2' -> (200, 'g'); '1 kg' -> (1000, 'g'); '1 Pack' -> None."""
    m = re.match(r"\s*(\d+(?:\.\d+)?)\s*([a-zA-Z]+)(?:\s*x\s*(\d+))?", desc or "")
    if not m or m.group(2).lower() not in UNITS:
        return None
    f, base = UNITS[m.group(2).lower()]
    return float(m.group(1)) * f * int(m.group(3) or 1), base


def relevant(ptype, name):
    """The Instamart product's name carries one of the type's names (all its words), as Match knows them."""
    words = set(mr.norm(name).split())
    return any(t and set(t.split()) <= words for t in mr.TERMS.get(ptype, ()))


def match_one(item, count, address_id):
    ptype, brand = item["product_type"], item["brand"]
    base = ptype.split(" / ")[0]
    query = base if brand.lower() in OWN_BRANDS else f"{brand} {base}"
    res = cached("search_products", {"query": query, "addressId": address_id})
    if not isinstance(res, dict):
        raise RuntimeError(f"search for {query!r} gave no products")
    want_each = mr.pack(item["pack_size"])
    name_words = set(mr.norm(item["name"]).split()) - set(mr.norm(brand).split())
    want = (want_each[0] * count, want_each[1])
    seen, products = set(), []
    for p in (res.get("products") or []) + (res.get("similarProducts") or []):
        if p.get("isPromoted") or p.get("productId") in seen:
            continue
        seen.add(p.get("productId"))
        products.append(p)
    close = [p for p in products if relevant(ptype, p.get("displayName", ""))]
    loose = not close
    options = []
    for rank, p in enumerate(close or products[:6]):
        for v in p.get("variations") or []:
            if not v.get("isInStockAndAvailable", True):
                continue
            a = amount(v.get("quantityDescription"))
            qty = max(1, round(want[0] / a[0])) if a and a[1] == want[1] and want[1] != "pc" else count
            if v.get("maxQuantity"):
                qty = min(qty, int(v["maxQuantity"]))
            same_brand = (v.get("brandName") or p.get("brand") or "").strip().lower() == brand.lower()
            same_pack = bool(a) and a == (want_each[0], want_each[1])
            price = v.get("price") or {}
            options.append({"spinId": v["spinId"], "skuId": v.get("skuId"), "name": v.get("displayName") or p.get("displayName"),
                            "brand": v.get("brandName") or p.get("brand"), "pack": v.get("quantityDescription"),
                            "price": price.get("offerPrice") or price.get("mrp"), "mrp": price.get("mrp"),
                            "image": v.get("imageUrl"), "qty": qty, "max": v.get("maxQuantity"), "exact": same_brand and same_pack,
                            "_key": (not (same_brand and same_pack), not same_brand, not same_pack,
                                     -len(name_words & set(mr.norm(v.get("displayName") or p.get("displayName", "")).split())), rank)})
    options.sort(key=lambda o: o.pop("_key"))
    options = options[:10]
    return {"item_id": item["item_id"], "query": query, "loose": loose, "options": options,
            "selected": 0 if options and options[0]["exact"] else None}


def _words(text):
    """Normalised words with a plural 's' dropped, so 'olives' matches 'Olive'."""
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z0-9]+", (text or "").lower())}   # digits kept: "A2"


def match_line(line, address_id):
    """A list line thaili doesn't stock ("Not in this store"): search Instamart for the product as understood.
    Nothing is pre-selected; results whose name carries every searched word come first."""
    query = line["text"]
    res = cached("search_products", {"query": query, "addressId": address_id})
    if not isinstance(res, dict):
        raise RuntimeError(f"search for {query!r} gave no products")
    seen, products = set(), []
    for p in (res.get("products") or []) + (res.get("similarProducts") or []):
        if p.get("isPromoted") or p.get("productId") in seen:
            continue
        seen.add(p.get("productId"))
        products.append(p)
    want_words = _words(query)
    close = [p for p in products if want_words and want_words <= _words(p.get("displayName", ""))]
    want = mr.wanted(line.get("quantity"), line.get("unit"))
    options = []
    for p in (close or products[:6]):
        for v in p.get("variations") or []:
            if not v.get("isInStockAndAvailable", True):
                continue
            a = amount(v.get("quantityDescription"))
            if want and a and a[1] == want[1] and want[1] != "pc":
                qty = max(1, round(want[0] / a[0]))
            elif line.get("quantity") and (line.get("unit") or "pack") in ("pack", "box", "pc", "piece"):
                qty = max(1, int(line["quantity"]))
            else:
                qty = 1
            if v.get("maxQuantity"):
                qty = min(qty, int(v["maxQuantity"]))          # Instamart's per-order cap
            fits = bool(want and a and a[1] == want[1] and abs(qty * a[0] - want[0]) < 1e-6)
            price = v.get("price") or {}
            options.append({"spinId": v["spinId"], "skuId": v.get("skuId"), "name": v.get("displayName") or p.get("displayName"),
                            "brand": v.get("brandName") or p.get("brand"), "pack": v.get("quantityDescription"),
                            "price": price.get("offerPrice") or price.get("mrp"), "mrp": price.get("mrp"),
                            "image": v.get("imageUrl"), "qty": qty, "max": v.get("maxQuantity"), "exact": False,
                            "_key": (not fits, qty, len(options))})
    options.sort(key=lambda o: o.pop("_key"))                   # packs that make the written quantity first, fewest packs
    return {"text": query, "query": query, "loose": not close, "options": options[:10], "selected": None}


def match(items, address_id, lines=()):
    """items: [{item_id, count}] from the thaili cart; lines: [{text, quantity, unit}] that thaili doesn't stock.
    Returns (items out, lines out, seconds), each in the order given."""
    by_id = {r["item_id"]: r for r in mr.CATALOG}
    items = [i for i in items if i["item_id"] in by_id]
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        f_items = [pool.submit(match_one, by_id[i["item_id"]], int(i["count"]), address_id) for i in items]
        f_lines = [pool.submit(match_line, l, address_id) for l in lines]

        def collect(futs, keys):
            out = []
            for f, key in zip(futs, keys):
                try:
                    out.append(f.result())
                except Busy:
                    raise                   # rate-limited: the whole sheet says BUSY_MSG, not an error per line
                except Exception as e:
                    out.append({**key, "error": str(e)[:200], "options": [], "selected": None})
            return out
        out_items = collect(f_items, [{"item_id": i["item_id"]} for i in items])
        out_lines = collect(f_lines, [{"text": l["text"]} for l in lines])
    return out_items, out_lines, round(time.time() - t0, 1)


def fill(address_id, picks):
    """picks: [{spinId, skuId, quantity}]. Keeps items already in the Instamart cart; the shopper's picks set their quantity."""
    cart = call("get_cart", {})
    merged = {i["spinId"]: {"spinId": i["spinId"], "skuId": i.get("skuId"), "quantity": int(i["quantity"])}
              for i in (cart.get("items") or []) if isinstance(cart, dict)}
    kept = len(merged)
    for p in picks:
        kept -= p["spinId"] in merged
        merged[p["spinId"]] = {"spinId": p["spinId"], "skuId": p.get("skuId"), "quantity": max(1, int(p["quantity"]))}
    items = [{k: v for k, v in m.items() if v is not None} for m in merged.values()]
    r = call("update_cart", {"selectedAddressId": address_id, "items": items})
    r = r if isinstance(r, dict) else {}
    to_pay = ((r.get("billBreakdown") or {}).get("toPay") or {}).get("value")
    return {"in_cart": len(r.get("items") or []), "kept_existing": kept, "to_pay": to_pay,
            "out_of_stock": [i.get("itemName") or i.get("spinId") for i in r.get("removedOutOfStockItems") or []],
            "reduced": [f"{i.get('itemName')}: {i.get('requestedQuantity')} -> {i.get('cappedQuantity')}" for i in r.get("reducedQuantityItems") or []],
            "cart_url": CART_URL}


def clear():
    """Empty the shopper's Instamart cart (the extension's Clear cart button, after a confirm). Returns how many were removed."""
    before = call("get_cart", {})
    n = len(before.get("items") or []) if isinstance(before, dict) else 0
    if n:
        call("clear_cart", {})
    return {"removed": n}
