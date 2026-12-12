# List to Cart: Instamart helper (Chrome extension)

After a list is confirmed in the demo store (thaili), **Shop on Instamart** opens Instamart with the list as a panel on
the right. Click a line to search it on Instamart; you pick and add. The extension never adds to the cart, reads the
cart or goes near checkout. Panel clicks are logged by the demo server to `data/demo_log/instamart.jsonl`.

**Fresh cart (`fresh.js`):** after **Build my Instamart cart** fills your real Instamart cart (Swiggy MCP), thaili's
**Open Instamart cart** button adds `?l2c_fresh=<time>` to the link. On that page load only, the extension deletes the
website's saved copy of the Instamart cart (browser IndexedDB `keyval-store`, key `instacart`) before the page's scripts
run. Without this, the website sends its old copy back to Swiggy and overwrites the cart thaili just built. Nothing else
is touched: not your login, not the food cart.

**Clear cart (`clear.js`):** a small "Clear cart" button at the bottom left of Instamart pages, for resetting the real
cart between demo runs. After a confirm box, the demo server empties the cart through Swiggy's MCP (`clear_cart`), and
the page reloads with `?l2c_fresh` so the website's old saved copy can't put the items back. Needs the demo server
running and the Swiggy sign-in (`scripts/swiggy_mcp.py login`).

**Load (once):** Chrome → `chrome://extensions` → turn on **Developer mode** → **Load unpacked** → choose this
`extension/` folder. After editing a file here, click the reload icon on the extension's card.

**Remove:** `chrome://extensions` → **Remove** on its card (and turn Developer mode off if you like).

No cost: it isn't published and makes no AI or API calls; it only talks to the local demo server at 127.0.0.1:8765.
