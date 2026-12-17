// Quick CDP check for the composite full-character 3D view.
import fs from 'node:fs';
import path from 'node:path';
const BASE = 'http://127.0.0.1:8090/showcase/';
const OUT = path.resolve(import.meta.dirname, '..', 'logs');
const targets = await (await fetch('http://127.0.0.1:9222/json')).json();
const page = targets.find((t) => t.type === 'page' && t.url.includes('/showcase/'));
if (!page) throw new Error('no showcase page target');
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((resolve, reject) => { ws.addEventListener('open', resolve); ws.addEventListener('error', reject); });
let seq = 0; const pending = new Map(); const errors = [];
ws.addEventListener('message', (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.reject(new Error(JSON.stringify(m.error))) : p.resolve(m.result); }
  else if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.text + ' ' + (m.params.exceptionDetails.exception?.description || ''));
  else if (m.method === 'Log.entryAdded' && m.params.entry.level === 'error') errors.push(m.params.entry.text);
  else if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') errors.push(m.params.args.map((a) => a.value || a.description || '').join(' ').slice(0, 300));
});
function send(method, params = {}) { return new Promise((resolve, reject) => { const id = ++seq; pending.set(id, { resolve, reject }); ws.send(JSON.stringify({ id, method, params })); }); }
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function ev(expr) { const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 500)); return r.result.value; }
async function waitFor(expr, timeout = 60000) { const t = Date.now(); while (Date.now() - t < timeout) { try { if (await ev(expr)) return; } catch (e) { /* nav */ } await sleep(200); } throw new Error('timeout ' + expr); }
async function shot(name) { const r = await send('Page.captureScreenshot', { format: 'png' }); fs.writeFileSync(path.join(OUT, name), Buffer.from(r.data, 'base64')); }
await send('Runtime.enable'); await send('Log.enable'); await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1100, deviceScaleFactor: 1, mobile: false });
await send('Page.navigate', { url: BASE + 'viewer.html?c=Skink' });
await waitFor(`document.readyState === 'complete' && window.__viewerState && window.__viewerState.char === 'Skink'`, 20000);
await waitFor(`window.__viewerState && (window.__viewerState.ready || window.__viewerState.error)`, 90000);
const out = {};
out.state = await ev('window.__viewerState');
out.active = await ev(`document.querySelector('.part-btn.active')?.innerText.replace(/\\s+/g,' ')`);
out.parts = await ev(`[...document.querySelectorAll('.part-btn')].map(b=>b.innerText.replace(/\\s+/g,' '))`);
out.facts = await ev(`document.querySelector('#detail-facts').innerText.replace(/\\s+/g,' ')`);
out.fullname = await ev(`document.querySelector('#detail-fullname').textContent`);
out.url = await ev('location.search');
await sleep(1000);
await shot('viewer_skink_composite_cdp.png');
// switch to Body01 via p=0
await ev(`document.querySelector('.part-btn[data-view="0"]').click()`);
await waitFor(`window.__viewerState && window.__viewerState.part === 0 && (window.__viewerState.ready || window.__viewerState.error)`, 60000);
out.afterBody = await ev('({state:window.__viewerState,url:location.search,active:document.querySelector(".part-btn.active")?.innerText.replace(/\\s+/g," ")})');
out.errors = errors;
console.log(JSON.stringify(out, null, 2));
ws.close();
