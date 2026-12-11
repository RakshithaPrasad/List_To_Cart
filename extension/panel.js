// List to Cart panel on Instamart.
// thaili's "Shop on Instamart" button opens Instamart with the list in the link (#l2c=...). This script keeps it for the
// tab (sessionStorage, so it survives page reloads) and shows it as a panel. Clicking a line runs Instamart's own search;
// the shopper picks and adds. Nothing here adds to the cart, reads the cart or touches checkout.
(() => {
  const KEY = "l2c_list";

  // 1. A new list arrives in the link: keep it (replacing any older one) and tidy the address bar.
  function readLink() {
    const m = location.hash.match(/l2c=([A-Za-z0-9_-]+)/);
    if (!m) return false;
    try {
      const b64 = m[1].replace(/-/g, "+").replace(/_/g, "/");
      const data = JSON.parse(decodeURIComponent(escape(atob(b64))));
      sessionStorage.setItem(KEY, JSON.stringify({ ...data, done: [], active: 0 }));
      history.replaceState(history.state, "", location.pathname + location.search);
      return true;
    } catch (e) { console.warn("[List to Cart] could not read the list from the link", e); return false; }
  }
  readLink();
  window.addEventListener("hashchange", () => { if (readLink()) render(); });   // same page, new list: no reload happens

  const load = () => { try { return JSON.parse(sessionStorage.getItem(KEY)); } catch (e) { return null; } };
  const save = (s) => sessionStorage.setItem(KEY, JSON.stringify(s));
  const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

  // 2. Search a line with Instamart's own search box (no page reload); if the box isn't on this page, go to the search page.
  function search(q) {
    const inp = document.querySelector('input[type="search"]');
    if (inp && inp.form) {
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(inp, q);
      inp.dispatchEvent(new Event("input", { bubbles: true }));
      if (inp.form.requestSubmit) { inp.form.requestSubmit(); return; }
    }
    location.href = "/instamart/search?custom_back=true&query=" + encodeURIComponent(q);
  }

  // 3. The panel.
  function render() {
    const s = load();
    let p = document.getElementById("l2c-panel");
    if (!s || !s.lines || !s.lines.length) { if (p) p.remove(); return; }
    if (!p) {
      p = document.createElement("div");
      p.id = "l2c-panel";
      p.style.cssText = "position:fixed;top:90px;right:14px;width:200px;max-height:calc(100vh - 120px);overflow:auto;z-index:2147483647;" +
        "background:#fff;border:2px solid #ff5200;border-radius:12px;box-shadow:0 6px 20px rgba(0,0,0,.18);font:13px/1.35 system-ui,sans-serif;color:#222";
      document.body.appendChild(p);
    }
    const done = new Set(s.done || []);
    p.innerHTML =
      `<div style="background:#ff5200;color:#fff;padding:8px 10px;position:relative">` +
      `<div style="font-weight:700">List to Cart${s.id ? ` · <span style="font-weight:400;font-size:11px">${esc(s.id)}</span>` : ""}</div>` +
      `<div style="font-size:11px;opacity:.9">${esc(s.source || "")}</div>` +
      `<button id="l2c-x" title="Close the list" style="position:absolute;top:4px;right:6px;background:none;border:0;color:#fff;font-size:16px;cursor:pointer">×</button></div>` +
      `<ol style="list-style:none;margin:0;padding:4px 0">` +
      s.lines.map((t, i) => {
        const d = done.has(i), a = i === s.active && d;
        return `<li data-i="${i}" style="padding:5px 10px;cursor:pointer;display:flex;gap:6px;${a ? "background:#fff1ea;font-weight:700;" : ""}${d && !a ? "color:#999;" : ""}">` +
          `<span style="width:16px;flex:none;text-align:center;color:${d ? "#1ba672" : "#bbb"}">${d ? "✓" : i + 1}</span><span>${esc(t)}</span></li>`;
      }).join("") +
      `</ol><div style="padding:6px 10px;font-size:11px;color:#666;border-top:1px solid #eee">Click a line to search it. You pick and add.</div>`;
    p.querySelector("#l2c-x").onclick = () => { sessionStorage.removeItem(KEY); p.remove(); };
    p.querySelectorAll("li").forEach((li) => {
      li.onclick = () => {
        const i = +li.dataset.i, st = load();
        st.done = [...new Set([...(st.done || []), i])];
        st.active = i;
        save(st);
        render();
        try { chrome.runtime.sendMessage({ type: "panel_search", call_id: st.id, line_no: i + 1, line: st.lines[i] }); } catch (e) {}
        search(st.lines[i]);
      };
    });
  }

  // 4. Draw once the page is there, and put the panel back if the page ever removes it.
  const start = () => {
    render();
    new MutationObserver(() => { if (load() && !document.getElementById("l2c-panel")) render(); })
      .observe(document.body, { childList: true });
  };
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
})();
