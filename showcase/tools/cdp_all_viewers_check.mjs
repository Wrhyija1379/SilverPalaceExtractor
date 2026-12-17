// QA: load every character's default "全貌预览" composite in the 3D viewer,
// record state, screenshot the stage, then make a contact sheet with PIL later.
import fs from 'node:fs';
import path from 'node:path';

const BASE = 'http://127.0.0.1:8090/showcase/';
const OUT = path.resolve(import.meta.dirname, '..', 'logs');
const SHOTS = path.join(OUT, 'all_viewers');
fs.mkdirSync(SHOTS, { recursive: true });
const chars = JSON.parse(fs.readFileSync(path.resolve(import.meta.dirname, '..', 'data', 'characters.json'), 'utf8')).characters;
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
  else if (m.method === 'Log.entryAdded' && m.params.entry.level === 'error') errors.push(m.params.entry.text.slice(0, 400));
});
function send(method, params = {}) { return new Promise((resolve, reject) => { const id = ++seq; pending.set(id, { resolve, reject }); ws.send(JSON.stringify({ id, method, params })); }); }
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function ev(expr) { const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 400)); return r.result.value; }
async function waitFor(expr, timeout = 60000) { const t = Date.now(); while (Date.now() - t < timeout) { try { if (await ev(expr)) return true; } catch (e) { /* nav */ } await sleep(200); } throw new Error('timeout waiting for ' + expr); }

await send('Runtime.enable'); await send('Log.enable'); await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1100, deviceScaleFactor: 1, mobile: false });
const results = [];
for (const c of chars) {
  const t0 = Date.now();
  let rec = { id: c.id, ok: false, error: null };
  try {
    await send('Page.navigate', { url: BASE + 'viewer.html?c=' + encodeURIComponent(c.id) });
    await waitFor(`document.readyState === 'complete' && window.__viewerState && window.__viewerState.char === ${JSON.stringify(c.id)}`, 30000);
    await waitFor(`window.__viewerState && (window.__viewerState.ready || window.__viewerState.error)`, 150000);
    rec.state = await ev('JSON.parse(JSON.stringify(window.__viewerState))');
    rec.ok = !!(rec.state.ready && !rec.state.error);
    rec.error = rec.state.error || null;
    rec.active = await ev(`document.querySelector('.part-btn.active')?.innerText.replace(/\\s+/g,' ') || ''`);
    rec.partCount = await ev(`document.querySelectorAll('.part-btn').length`);
    rec.facts = await ev(`document.querySelector('#detail-facts').innerText.replace(/\\s+/g,' ') || ''`);
    rec.rect = await ev(`(() => { const r = document.querySelector('#stage').getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; })()`);
    if (rec.ok) {
      await ev(`(() => { const mv = document.querySelector('#mv'); mv.autoRotate = false; mv.removeAttribute('auto-rotate'); })()`);
      await sleep(700);
      const s = await send('Page.captureScreenshot', { format: 'png' });
      fs.writeFileSync(path.join(SHOTS, c.id + '.png'), Buffer.from(s.data, 'base64'));
    }
  } catch (e) {
    rec.error = String(e && e.message ? e.message : e);
  }
  rec.ms = Date.now() - t0;
  results.push(rec);
  console.log(`${c.id}: ${rec.ok ? 'OK' : 'FAIL'} ${rec.ms}ms ${rec.error || ''}`);
}
const report = { checkedAt: new Date().toISOString(), okCount: results.filter(r => r.ok).length, total: results.length, results, errors };
fs.writeFileSync(path.join(OUT, 'all_viewers_report.json'), JSON.stringify(report, null, 2));
console.log(JSON.stringify({ okCount: report.okCount, total: report.total, errors }, null, 2));
ws.close();
