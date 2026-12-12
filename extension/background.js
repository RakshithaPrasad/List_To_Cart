// Runs here and not in the page because the Instamart page itself may not call 127.0.0.1 (the local demo server).
// - Panel and clean-up events: logged by the demo server to data/demo_log/instamart.jsonl.
// - "im_clear_request" (the Clear cart button): asks the demo server to empty the Instamart cart through Swiggy's MCP.
chrome.runtime.onMessage.addListener((ev, _sender, reply) => {
  if (ev && ev.type === "im_clear_request") {
    fetch("http://127.0.0.1:8765/api/im/clear", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" })
      .then(async r => { const j = await r.json(); reply(r.ok ? j : { error: j.error || r.statusText }); })
      .catch(() => reply({ error: "thaili's demo server isn't running (start scripts/demo_server.py)" }));
    return true;           // reply comes later
  }
  fetch("http://127.0.0.1:8765/api/event", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(ev),
  }).catch(() => {});      // demo server not running: the panel still works, the click just isn't logged
});
