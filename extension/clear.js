// List to Cart: a "Clear cart" button on Instamart pages, for resetting the real cart between demo runs.
// Click -> a confirm box -> the demo server empties the cart through Swiggy's MCP (clear_cart) -> the page reloads with
// ?l2c_fresh so fresh.js drops the website's saved copy first (otherwise the page would send the old cart back).
// Nothing happens without the confirm. It never checks out or pays.
(() => {
  function add() {
    if (document.getElementById("l2c-clear") || !document.body) return;
    const b = document.createElement("button");
    b.id = "l2c-clear";
    b.textContent = "Clear cart";
    b.title = "List to Cart demo: empty your Instamart cart";
    b.style.cssText = "position:fixed;left:14px;bottom:14px;z-index:2147483647;background:#fff;color:#ff5200;border:2px solid #ff5200;" +
      "border-radius:20px;padding:7px 14px;font:600 13px system-ui,sans-serif;cursor:pointer;box-shadow:0 4px 14px rgba(0,0,0,.15)";
    b.onclick = () => {
      if (!confirm("Remove every item from your Instamart cart?\n\nThis can't be undone.")) return;
      b.disabled = true; b.textContent = "Clearing…";
      chrome.runtime.sendMessage({ type: "im_clear_request" }, (res) => {
        if (!res || res.error) {
          alert("Couldn't clear the cart: " + ((res && res.error) || "no answer from the extension"));
          b.disabled = false; b.textContent = "Clear cart"; return;
        }
        const u = new URL(location.href);
        u.searchParams.set("l2c_fresh", Date.now());
        location.href = u.toString();      // reload; fresh.js clears the saved copy before the page runs
      });
    };
    document.body.appendChild(b);
  }
  const start = () => { add(); new MutationObserver(add).observe(document.body, { childList: true }); };
  document.body ? start() : document.addEventListener("DOMContentLoaded", start);
})();
