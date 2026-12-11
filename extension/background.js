// Sends panel events (a line clicked) to the local demo server, which logs them to data/demo_log/instamart.jsonl.
// Runs here and not in the page because the Instamart page itself may not call 127.0.0.1.
chrome.runtime.onMessage.addListener((ev) => {
  fetch("http://127.0.0.1:8765/api/event", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(ev),
  }).catch(() => {});      // demo server not running: the panel still works, the click just isn't logged
});
