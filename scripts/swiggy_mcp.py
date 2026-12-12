"""Swiggy Instamart MCP client for the demo (standard library only).

Sign-in is OAuth 2.1 with PKCE and Dynamic Client Registration (Swiggy builders docs: personal use and local
prototyping need no approval). The shopper signs in on Swiggy's own page with phone + OTP; the client and token
are saved in data/swiggy/ (git-ignored) and refreshed automatically.

Safety: only the tools in ALLOWED can be called. Checkout, payment and order tools are refused in code, so this
client can never place an order or pay.

Run from the project root:
  /usr/bin/python3 -I scripts/swiggy_mcp.py login        sign in once (opens the browser), then lists the tools
  /usr/bin/python3 -I scripts/swiggy_mcp.py tools        list Instamart tools (checks the token works)
"""
import base64, hashlib, http.server, json, os, re, secrets, sys, threading, time, urllib.error, urllib.parse, urllib.request, webbrowser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "data", "swiggy")
CLIENT_FILE, TOKEN_FILE = os.path.join(DIR, "client.json"), os.path.join(DIR, "token.json")
SECRETS = os.environ.get("SWIGGY_SECRETS", "/etc/secrets")      # Render's secret files (read-only); unused on the Mac
for _name, _dst in (("client.json", CLIENT_FILE), ("token.json", TOKEN_FILE)):
    if os.path.isfile(os.path.join(SECRETS, _name)) and not os.path.exists(_dst):
        os.makedirs(DIR, exist_ok=True)
        with open(os.path.join(SECRETS, _name)) as _s, open(_dst, "w") as _d:
            _d.write(_s.read())
        os.chmod(_dst, 0o600)
AUTH = "https://mcp.swiggy.com/auth"
RESOURCE = "https://mcp.swiggy.com"
SERVER = "https://mcp.swiggy.com/im"
REDIRECT_PORT = 8766
REDIRECT = f"http://localhost:{REDIRECT_PORT}/callback"
ALLOWED = {"search_products", "get_addresses", "get_cart", "update_cart", "clear_cart",   # clear: the extension's button
           "your_go_to_items"}                                                                 # never checkout/payment


def _save(path, obj):
    os.makedirs(DIR, exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=1)
    os.chmod(path, 0o600)


def _load(path):
    return json.load(open(path)) if os.path.exists(path) else None


def _post_form(url, data):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode(),
                                 headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=30))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{url} said {e.code}: {e.read().decode()[:300]}")


def register():
    """Dynamic Client Registration, once; the client id is reused after that."""
    c = _load(CLIENT_FILE)
    if c and REDIRECT in c.get("redirect_uris", []):
        return c
    body = {"client_name": "thaili list-to-cart demo (local)", "redirect_uris": [REDIRECT],
            "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"],
            "token_endpoint_auth_method": "none", "scope": "mcp:tools"}
    req = urllib.request.Request(AUTH + "/register", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "Accept": "application/json"})
    try:
        c = json.load(urllib.request.urlopen(req, timeout=30))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"registration refused ({e.code}): {e.read().decode()[:300]}")
    _save(CLIENT_FILE, c)
    return c


def login():
    """Open Swiggy's sign-in page; wait for the redirect back to localhost; save the token."""
    client = register()
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(16)
    url = AUTH + "/authorize?" + urllib.parse.urlencode({
        "response_type": "code", "client_id": client["client_id"], "redirect_uri": REDIRECT, "scope": "mcp:tools",
        "state": state, "code_challenge": challenge, "code_challenge_method": "S256", "resource": RESOURCE})
    got = {}

    class Callback(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if urllib.parse.urlparse(self.path).path != "/callback":
                self.send_response(404); self.end_headers(); return
            got.update({k: v[0] for k, v in q.items()})
            ok = "code" in got and got.get("state") == state
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
            self.wfile.write(("<h3>Signed in to Swiggy. You can close this tab.</h3>" if ok else
                              "<h3>Sign-in did not finish.</h3><p>Go back to the terminal.</p>").encode())

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", REDIRECT_PORT), Callback)
    t = threading.Thread(target=srv.serve_forever, daemon=True); t.start()
    print("Opening Swiggy's sign-in page. Enter your phone number and OTP there.\nIf it doesn't open, paste this link:\n" + url)
    webbrowser.open(url)
    t0 = time.time()
    while not got and time.time() - t0 < 300:
        time.sleep(0.5)
    srv.shutdown()
    if not got:
        raise RuntimeError("no sign-in within 5 minutes")
    if got.get("state") != state or "code" not in got:
        raise RuntimeError(f"sign-in failed: {got.get('error')} {got.get('error_description', '')}".strip())
    tok = _post_form(AUTH + "/token", {"grant_type": "authorization_code", "code": got["code"], "redirect_uri": REDIRECT,
                                       "client_id": client["client_id"], "code_verifier": verifier, "resource": RESOURCE})
    tok["expires_at"] = time.time() + int(tok.get("expires_in", 3600)) - 60
    _save(TOKEN_FILE, tok)
    print("Signed in. Token saved to data/swiggy/token.json (git-ignored).")


def access_token():
    tok = _load(TOKEN_FILE)
    if not tok:
        raise RuntimeError("not signed in: run  scripts/swiggy_mcp.py login")
    if time.time() < tok.get("expires_at", 0):
        return tok["access_token"]
    if not tok.get("refresh_token"):
        raise RuntimeError("sign-in expired: run  scripts/swiggy_mcp.py login")
    new = _post_form(AUTH + "/token", {"grant_type": "refresh_token", "refresh_token": tok["refresh_token"],
                                       "client_id": _load(CLIENT_FILE)["client_id"], "resource": RESOURCE})
    new.setdefault("refresh_token", tok["refresh_token"])               # refresh tokens rotate; keep the old one if none sent
    new["expires_at"] = time.time() + int(new.get("expires_in", 3600)) - 60
    _save(TOKEN_FILE, new)
    return new["access_token"]


class RateLimited(RuntimeError):
    """Swiggy's gateway said 429 Too Many Requests (per-user caps, numbers not published). Never retry at once."""

    def __init__(self, retry_after):
        try:
            self.retry_after = int(retry_after) if retry_after else None
        except ValueError:
            self.retry_after = None
        super().__init__("Swiggy MCP said 429: too many requests")


class Session:
    """One MCP session over Streamable HTTP (JSON-RPC; replies come as JSON or as server-sent events)."""

    def __init__(self):
        self.sid, self.n = None, 0
        self._rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                 "clientInfo": {"name": "thaili-demo", "version": "1"}})
        self._rpc("notifications/initialized", None, notify=True)

    def _rpc(self, method, params, notify=False):
        msg = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        if not notify:
            self.n += 1
            msg["id"] = self.n
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                   "Authorization": "Bearer " + access_token(), "MCP-Protocol-Version": "2025-06-18"}
        if self.sid:
            headers["Mcp-Session-Id"] = self.sid
        req = urllib.request.Request(SERVER, data=json.dumps(msg).encode(), headers=headers)
        try:
            resp = urllib.request.urlopen(req, timeout=60)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                raise RateLimited(e.headers.get("Retry-After"))
            raise RuntimeError(f"Swiggy MCP said {e.code}: {e.read().decode()[:300]}")
        self.sid = resp.headers.get("Mcp-Session-Id") or self.sid
        if notify:
            return None
        body = resp.read().decode()
        if "text/event-stream" in (resp.headers.get("Content-Type") or ""):
            for block in body.split("\n\n"):
                data = "\n".join(l[5:].lstrip() for l in block.splitlines() if l.startswith("data:"))
                if data:
                    m = json.loads(data)
                    if m.get("id") == msg["id"]:
                        body = data
                        break
        m = json.loads(body)
        if "error" in m:
            if re.search(r"(?i)too many|rate.?limit", str(m["error"])):     # the docs: 429 can also come as JSON-RPC -32000
                raise RateLimited(None)
            raise RuntimeError(f"Swiggy MCP error: {m['error']}")
        return m["result"]

    def tools(self):
        return self._rpc("tools/list", {})["tools"]

    def call(self, name, args):
        if name not in ALLOWED:
            raise PermissionError(f"{name} is not allowed (only {sorted(ALLOWED)}); this client never orders or pays")
        r = self._rpc("tools/call", {"name": name, "arguments": args})
        if r.get("structuredContent") is not None:
            return r["structuredContent"]
        text = "".join(c.get("text", "") for c in r.get("content", []) if c.get("type") == "text")
        try:
            return json.loads(text)
        except ValueError:
            return text


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "login":
        login()
        cmd = "tools"
    if cmd == "tools":
        for t in Session().tools():
            print(f"  {t['name']:22} {'(allowed)' if t['name'] in ALLOWED else '(blocked)'}  {(t.get('description') or '')[:70]}")
    else:
        print(__doc__)
