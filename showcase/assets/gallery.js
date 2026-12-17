'use strict';

/* 白银之城 · 角色模型展示 — gallery (vanilla JS, no external requests) */

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

let DATA = null;
let cards = [];

function esc(value) {
  return String(value ?? '').replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
}
function fmt(n) { return Number(n || 0).toLocaleString('en-US'); }
function formatBytes(n) {
  const v = Number(n || 0);
  if (v >= 1024 ** 3) return (v / 1024 ** 3).toFixed(2) + ' GB';
  if (v >= 1024 ** 2) return (v / 1024 ** 2).toFixed(1) + ' MB';
  return (v / 1024).toFixed(0) + ' KB';
}
function chipLabel(part) {
  return String(part.short || part.name).replace(/^[CU]_/, '').replace(/_/g, ' ');
}
function breakdown(c) {
  const bits = [`${c.roleCount} 角色部件`];
  if (c.weaponCount) bits.push(`${c.weaponCount} 武器`);
  if (c.petCount) bits.push(`${c.petCount} 宠物`);
  if (c.propCount) bits.push(`${c.propCount} 道具`);
  return bits.join(' · ');
}

function renderStats(d) {
  const t = d.totals;
  $('#stat-characters').textContent = fmt(t.characters);
  $('#stat-parts').textContent = fmt(t.parts);
  $('#stat-textures').textContent = fmt(t.textures);
  $('#stat-bytes').textContent = formatBytes(t.glbBytes);
  $('#hero-footnote').textContent = `${fmt(t.vertices)} 顶点 · ${fmt(t.triangles)} 三角面 · ${fmt(t.materials)} 个材质 · ${t.parts} 个 GLB`;
}

function renderGallery() {
  const gallery = $('#gallery');
  cards = DATA.characters.map((c, i) => {
    const preview = c.parts.filter((p) => p.preview);
    const chips = preview.map((p) => {
      const cls = p.kind === 'role' ? 'gold' : 'blue';
      return `<span class="chip ${cls}">${esc(chipLabel(p))}</span>`;
    }).join('');
    const a = document.createElement('a');
    a.className = 'char-card';
    a.href = 'viewer.html?c=' + encodeURIComponent(c.id);
    a.setAttribute('aria-label', `查看 ${c.name} 的 3D 模型`);
    a.innerHTML = `
      <div class="char-visual">
        ${c.preview ? `<img src="${esc(c.preview)}" alt="${esc(c.name)} 角色模型预览" loading="lazy" draggable="false">` : ''}
        <span class="char-index">${String(i + 1).padStart(2, '0')} / ${String(DATA.characters.length).padStart(2, '0')}</span>
        <span class="char-open">3D 查看 <span aria-hidden="true">→</span></span>
      </div>
      <div class="char-body">
        <div class="char-top">
          <h3 class="char-name">${esc(c.name)}</h3>
          <span class="char-arrow" aria-hidden="true">→</span>
        </div>
        <p class="char-meta">${c.partCount} 个部件 · ${esc(breakdown(c))}</p>
        <div class="char-rule"></div>
        <div class="char-parts">${chips}${c.partCount > preview.length ? `<span class="chip">+${c.partCount - preview.length}</span>` : ''}</div>
      </div>`;
    gallery.appendChild(a);
    const haystack = [c.name, c.id, ...c.parts.map((p) => p.short + ' ' + p.name)].join(' ').toLowerCase();
    return { el: a, haystack };
  });
}

function applySearch() {
  const q = ($('#search').value || '').trim().toLowerCase();
  let shown = 0;
  for (const card of cards) {
    const ok = !q || card.haystack.includes(q);
    card.el.hidden = !ok;
    if (ok) shown++;
  }
  const total = cards.length;
  $('#gallery-count').textContent = q ? `显示 ${shown} / ${total} 位角色` : `${total} 位角色 · ALL CHARACTERS`;
  $('#no-results').hidden = shown > 0;
  $('#gallery').hidden = shown === 0;
}

async function init() {
  try {
    const res = await fetch('data/characters.json', { cache: 'no-store' });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    DATA = await res.json();
    if (!DATA.characters || !DATA.characters.length) throw new Error('角色数据为空');
    renderStats(DATA);
    renderGallery();
    applySearch();
    $('#search').addEventListener('input', applySearch);
    $('#random-nav').addEventListener('click', (ev) => {
      ev.preventDefault();
      const visible = cards.filter((c) => !c.el.hidden).map((c) => c.el.getAttribute('href'));
      if (visible.length) location.href = visible[Math.floor(Math.random() * visible.length)];
    });
  } catch (err) {
    $('#hero-footnote').textContent = '加载角色档案失败：' + (err && err.message ? err.message : err);
    $('#gallery').innerHTML = `<div class="no-results" style="grid-column:1/-1"><strong>角色档案加载失败</strong>请通过 start_showcase.cmd 启动本地服务，而不是直接双击 HTML。<br><span style="font-size:11px;color:var(--dim)">${esc(err && err.message ? err.message : err)}</span></div>`;
  }
}

document.addEventListener('DOMContentLoaded', init);
