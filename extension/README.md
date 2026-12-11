# List to Cart: Instamart list panel (Chrome extension)

After a list is confirmed in the demo store (thaili), **Shop on Instamart** opens Instamart with the list as a panel on
the right. Click a line to search it on Instamart; you pick and add. The extension never adds to the cart, reads the
cart or goes near checkout. Panel clicks are logged by the demo server to `data/demo_log/instamart.jsonl`.

**Load (once):** Chrome → `chrome://extensions` → turn on **Developer mode** → **Load unpacked** → choose this
`extension/` folder. After editing a file here, click the reload icon on the extension's card.

**Remove:** `chrome://extensions` → **Remove** on its card (and turn Developer mode off if you like).

No cost: it isn't published and makes no AI or API calls; it only talks to the local demo server at 127.0.0.1:8765.
