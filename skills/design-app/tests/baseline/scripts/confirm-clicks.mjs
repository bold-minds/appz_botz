// Confirm a design's click map against its screens, in headless Chrome: each row is one click.
//
// Usage: node confirm.mjs <screens.html> <rows.json>
//   rows.json: [{"from": "<screen>", "click": "<element id>" or "wait", "to": "<screen>" or null, "at": "<screen>"}]
//   (to null: the screen stays; at, when given, is the screen to press it on, as for the bar above the frames)
// Prints JSON: {"rows": [{..., got, ok}], "errors": [script errors the page threw]}.
//
// For each row: open the file at #<from>; for a click, press the visible element with that id; let any wait play
// out, reading the address all the while: the row holds when the page showed #<to> on the way or at the end (a row
// that stays ends where it started; a `wait` row is a wait screen that moves on by itself). Nothing is guessed: the
// click map names each element by its id. Rows run in several tabs at once. No network: the page is a local file,
// Chrome has no proxy and a throwaway profile.
import { spawn } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const [file, rowsFile] = process.argv.slice(2);
if (!file || !rowsFile) {
  console.error("usage: node confirm.mjs <screens.html> <rows.json>");
  process.exit(2);
}
const rows = JSON.parse(readFileSync(rowsFile, "utf8"));
const TABS = 8;
const url = "file://" + resolve(file);
const profile = mkdtempSync(join(tmpdir(), "confirm-"));
const chrome = spawn("google-chrome", ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`,
  "--no-first-run", "--no-proxy-server", "--window-size=1800,1000", "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
const sleep = (ms) => new Promise((ok) => setTimeout(ok, ms));
const wsUrl = await new Promise((ok, fail) => {
  let err = "";
  chrome.stderr.on("data", (d) => {
    err += d;
    const m = err.match(/ws:\/\/[^\s]+/);
    if (m) ok(m[0]);
  });
  setTimeout(() => fail(new Error("chrome did not start")), 15000);
});
const ws = new WebSocket(wsUrl);
await new Promise((ok) => ws.addEventListener("open", ok));
let seq = 0;
const waiting = new Map();
const errors = new Set();
ws.addEventListener("message", (e) => {
  const m = JSON.parse(e.data);
  if (m.id && waiting.has(m.id)) { waiting.get(m.id)(m); waiting.delete(m.id); }
  if (m.method === "Runtime.exceptionThrown") {
    const d = m.params.exceptionDetails;
    errors.add((d.exception && d.exception.description || d.text || "error").split("\n")[0]);
  }
});
const send = (method, params = {}, sessionId) => new Promise((ok) => {
  const id = ++seq;
  waiting.set(id, ok);
  ws.send(JSON.stringify({ id, method, params, sessionId }));
});

// the page's timers of 10 s or less are counted, so a wait that plays out is waited for
const COUNT_TIMERS = `(() => {
  const set = window.setTimeout, clear = window.clearTimeout, pending = new Set();
  window.__pending = pending;
  window.setTimeout = function (f, d, ...a) {
    if ((d || 0) > 10000) return set(f, d, ...a);
    const id = set(() => { pending.delete(id); typeof f === "function" ? f(...a) : (0, eval)(f); }, d);
    pending.add(id);
    return id;
  };
  window.clearTimeout = function (id) { pending.delete(id); return clear(id); };
})();`;

// press the first visible element with the id the click map names (a screen drawn in both frames may hold it twice;
// a frame may be an iframe of the page)
const press = (id) => `(() => {
  const docs = [document, ...[...document.querySelectorAll("iframe")].map((f) => { try { return f.contentDocument; } catch (x) { return null; } })];
  const e = docs.filter(Boolean).flatMap((d) => [...d.querySelectorAll('[id="' + ${JSON.stringify(id)} + '"]')])
    .find((e) => e.getClientRects().length);
  if (!e) return false;
  e.click();
  return true;
})()`;

async function tab() {
  const { result: { targetId } } = await send("Target.createTarget", { url: "about:blank" });
  const { result: { sessionId } } = await send("Target.attachToTarget", { targetId, flatten: true });
  await send("Page.enable", {}, sessionId);
  await send("Runtime.enable", {}, sessionId);
  await send("Page.addScriptToEvaluateOnNewDocument", { source: COUNT_TIMERS }, sessionId);
  const run = async (expression) =>
    (await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }, sessionId)).result?.result?.value;
  const hash = async () => decodeURIComponent((await run("location.hash")) || "").slice(1);
  const text = () => run("document.body ? document.body.innerText : ''");
  return {
    run, hash,
    async load(id) {
      await send("Page.navigate", { url: "about:blank" }, sessionId);
      await sleep(80);
      await send("Page.navigate", { url: `${url}#${id}` }, sessionId);
      await sleep(250);
    },
    async settle() { // every address shown until no short timer is pending and the text holds still, at most 12 s
      let last = await text(), still = 0;
      const seen = [await hash()];
      for (let ms = 0; ms < 12000; ms += 150) {
        await sleep(150);
        const now = await text();
        seen.push(await hash());
        still = now === last ? still + 150 : 0;
        last = now;
        if (still >= 450 && (await run("window.__pending ? window.__pending.size : 0")) === 0) break;
      }
      return seen;
    },
  };
}

const tabs = await Promise.all(Array.from({ length: TABS }, tab));
const out = rows.map((r) => ({ ...r, got: null, ok: false }));
let next = 0;
await Promise.all(tabs.map(async (t) => {
  while (next < out.length) {
    const r = out[next++];
    await t.load(r.at || r.from);
    let seen;
    if (r.click === "wait") seen = await t.settle();
    else {
      // pressed as soon as it shows, since a wait screen moves on by itself; else once the page settles
      let pressed = await t.run(press(r.click));
      if (!pressed) { await t.settle(); pressed = await t.run(press(r.click)); }
      if (!pressed) { r.got = "no visible element with that id"; continue; }
      seen = await t.settle();
    }
    r.got = seen.at(-1);
    r.ok = r.to ? seen.includes(r.to) : r.got === (r.at || r.from);
  }
}));
console.log(JSON.stringify({ rows: out, errors: [...errors] }));
ws.close();
chrome.kill();
await sleep(300);
rmSync(profile, { recursive: true, force: true });
process.exit(0);
