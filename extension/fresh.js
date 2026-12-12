// List to Cart: show the real Instamart cart after thaili fills it (through Swiggy's MCP).
// The Instamart website keeps its own copy of the cart in the browser (IndexedDB "keyval-store", key "instacart") and
// sends that copy back to Swiggy when it loads, which overwrites the cart thaili just built. When thaili's "Open Instamart
// cart" button opens the page (it adds ?l2c_fresh=<time> to the link), this script deletes only that saved copy, before
// the page's own scripts run, so the page loads the cart Swiggy holds. Nothing else is read or changed: not the login,
// not the food cart, not the cart's contents on Swiggy.
(() => {
  const url = new URL(location.href);
  if (!url.searchParams.has("l2c_fresh")) return;
  url.searchParams.delete("l2c_fresh");
  history.replaceState(history.state, "", url.pathname + url.search + url.hash);     // tidy the address bar
  const rq = indexedDB.open("keyval-store");
  rq.onsuccess = () => {
    const db = rq.result;
    if (!db.objectStoreNames.contains("keyval")) { db.close(); return; }
    const tx = db.transaction("keyval", "readwrite");        // queued before the page's own reads of this store
    tx.objectStore("keyval").delete("instacart");
    tx.oncomplete = () => {
      db.close();
      try { chrome.runtime.sendMessage({ type: "im_fresh_cart" }); } catch (e) {}
    };
  };
})();
