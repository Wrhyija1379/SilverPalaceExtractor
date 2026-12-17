// CDP-driven QA for the Silver Palace character showcase (gallery + 3D viewer).
import fs from 'node:fs';
import path from 'node:path';

const BASE = 'http://127.0.0.1:8090/showcase/';
const OUT = path.resolve(import.meta.dirname, '..', 'logs');
const targets = await (await fetch('http://127.0.0.1:9222/json')).json();
const page = targets.find((t) => t.type === 'page' && t.url.includes('/showcase/'));
if (!page) throw new Error('no showcase page target');
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((resolve, reject) => { ws.addEventListener('open', resolve); ws.addEventListener('error', reject); });
let seq = 0;
const pending = new Map();
const exceptions = [];
const consoleErrors = [];
ws.addEventListener('message', (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) {
    const { resolve, reject } = pending.get(m.id); pending.delete(m.id);
    if (m.error) reject(new Error(JSON.stringify(m.error))); else resolve(m.result);
  } else if (m.method === 'Runtime.exceptionThrown') {
    exceptions.push(m.params.exceptionDetails.text + ' ' + (m.params.exceptionDetails.exception?.description || ''));
  } else if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') {
    consoleErrors.push(m.params.args.map((a) => a.value || a.description || '').join(' ').slice(0, 500));
  } else if (m.method === 'Log.entryAdded' && m.params.entry.level === 'error') {
    consoleErrors.push(m.params.entry.text);
  }
});
function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++seq; pending.set(id, { resolve, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function ev(expr) {
  const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error('eval error: ' + JSON.stringify(r.exceptionDetails).slice(0, 800));
  return r.result.value;
}
async function waitFor(expr, timeout = 30000) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeout) {
    try { if (await ev(expr)) return true; } catch (e) { /* navigation in progress */ }
    await sleep(200);
  }
  throw new Error('timeout waiting for: ' + expr);
}
async function shot(name) {
  const r = await send('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(path.join(OUT, name), Buffer.from(r.data, 'base64'));
}
await send('Runtime.enable'); await send('Log.enable'); await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1100, deviceScaleFactor: 1, mobile: false });
await send('Page.navigate', { url: BASE });
await waitFor(`document.querySelectorAll('.char-card').length === 16`, 20000);
await sleep(500);
const out = {};
out.title = await ev('document.title');
out.stats = await ev(`({characters:document.querySelector('#stat-characters').textContent, parts:document.querySelector('#stat-parts').textContent, textures:document.querySelector('#stat-textures').textContent, bytes:document.querySelector('#stat-bytes').textContent, footnote:document.querySelector('#hero-footnote').textContent})`);
out.cards = await ev(`[...document.querySelectorAll('.char-card')].map(a => ({name:a.querySelector('.char-name').textContent, href:a.getAttribute('href'), img:a.querySelector('img')?.getAttribute('src')}))`);
out.countText = await ev(`document.querySelector('#gallery-count').textContent`);
out.firstCardText = await ev(`document.querySelector('.char-card').innerText.replace(/\\s+/g,' ').slice(0,160)`);
await shot('gallery_cdp_1440.png');

// search filter
out.searchSkink = await ev(`(()=>{const i=document.querySelector('#search'); i.value='skink'; i.dispatchEvent(new Event('input',{bubbles:true})); return ({visible:[...document.querySelectorAll('.char-card')].filter(a=>!a.hidden).map(a=>a.querySelector('.char-name').textContent), count:document.querySelector('#gallery-count').textContent, noResults:document.querySelector('#no-results').hidden})})()`);
out.searchNoMatch = await ev(`(()=>{const i=document.querySelector('#search'); i.value='zzzz_no_such'; i.dispatchEvent(new Event('input',{bubbles:true})); return ({visible:[...document.querySelectorAll('.char-card')].filter(a=>!a.hidden).length, noResults:document.querySelector('#no-results').hidden, galleryHidden:document.querySelector('#gallery').hidden})})()`);
await ev(`(()=>{const i=document.querySelector('#search'); i.value=''; i.dispatchEvent(new Event('input',{bubbles:true}));})()`);

// navigate to viewer for Skink and wait for model load
await send('Page.navigate', { url: BASE + 'viewer.html?c=Skink' });
await waitFor(`document.readyState === 'complete' && window.__viewerState && window.__viewerState.char === 'Skink'`, 20000);
await waitFor(`window.__viewerState && (window.__viewerState.ready || window.__viewerState.error)`, 60000);
out.viewer = await ev(`({title:document.title, h1:document.querySelector('#viewer-title').textContent, sub:document.querySelector('#viewer-sub').textContent, state:window.__viewerState, partCount:document.querySelectorAll('.part-btn').length, active:document.querySelector('.part-btn.active')?.querySelector('.pname').textContent, fact:document.querySelector('#detail-facts').innerText.replace(/\\s+/g,' '), fullname:document.querySelector('#detail-fullname').textContent, stat:document.querySelector('#v-stat-parts').textContent+'|'+document.querySelector('#v-stat-tris').textContent})`);
await sleep(700);
await shot('viewer_skink_body_cdp.png');

// switch to Hair
let hairView = -1;
for (let i = 0; i < 30; i++) {
  const nm = await ev(`document.querySelectorAll('.part-btn')[${i}]?.querySelector('.pname')?.textContent || ''`);
  if (!nm) break;
  if (/hair/i.test(nm)) { hairView = Number(await ev(`document.querySelectorAll('.part-btn')[${i}].dataset.view`)); break; }
}
out.hairView = hairView;
if (hairView >= 0) {
  await ev(`document.querySelector('.part-btn[data-view="${hairView}"]').click()`);
  await waitFor(`window.__viewerState && window.__viewerState.part === ${hairView} && (window.__viewerState.ready || window.__viewerState.error)`, 60000);
  out.switchHair = await ev(`({state:window.__viewerState, partName:document.querySelector('#stage-partname').textContent, fullname:document.querySelector('#detail-fullname').textContent, url:location.search, facts:document.querySelector('#detail-facts').innerText.replace(/\\s+/g,' ')})`);
  await sleep(500);
  await shot('viewer_skink_hair_cdp.png');
}

// heavy character Munin: default Body part
await send('Page.navigate', { url: BASE + 'viewer.html?c=Munin' });
await waitFor(`document.readyState === 'complete' && window.__viewerState && window.__viewerState.char === 'Munin'`, 20000);
await waitFor(`window.__viewerState && (window.__viewerState.ready || window.__viewerState.error)`, 60000);
out.munin = await ev(`({title:document.title, state:window.__viewerState, partCount:document.querySelectorAll('.part-btn').length, active:document.querySelector('.part-btn.active')?.querySelector('.pname').textContent})`);
await shot('viewer_munin_cdp.png');

// missing character
await send('Page.navigate', { url: BASE + 'viewer.html?c=NopeNoSuch' });
await waitFor(`document.readyState === 'complete' && document.querySelector('#viewer-title') && document.querySelector('#viewer-title').textContent.includes('未找到')`, 10000);
out.notfound = await ev(`({title:document.title, h1:document.querySelector('#viewer-title').textContent, sub:document.querySelector('#viewer-sub').textContent})`);

out.exceptions = exceptions; out.consoleErrors = consoleErrors;
console.log(JSON.stringify(out, null, 2));
ws.close();
