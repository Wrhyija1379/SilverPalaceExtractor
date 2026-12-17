'use strict';

/* 白银之城 · 角色模型展示 — 单角色 3D 查看器 */

const $ = (sel, root = document) => root.querySelector(sel);

let DATA = null;
let char = null;
let selected = 0;          // -1 = composite (全貌预览), >= 0 = actual part index

function esc(value) {
  return String(value ?? '').replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
}
function fmt(n) { return Number(n || 0).toLocaleString('en-US'); }
function compact(n) {
  n = Number(n || 0);
  if (n >= 1000000) return (n / 1000000).toFixed(2) + 'M';
  if (n >= 10000) return (n / 1000).toFixed(1) + 'k';
  return n.toLocaleString('en-US');
}
function fmtBytes(n) {
  n = Number(n || 0);
  if (n >= 1024 ** 3) return (n / 1024 ** 3).toFixed(2) + ' GB';
  if (n >= 1024 ** 2) return (n / 1024 ** 2).toFixed(1) + ' MB';
  return (n / 1024).toFixed(0) + ' KB';
}
function cleanPart(short) {
  return String(short || '').replace(/^[CU]_/, '').replace(/_/g, ' ');
}
function previewPartsOf(c) {
  return (c.parts || []).filter((p) => p.preview);
}
function sumBy(arr, key) {
  return arr.reduce((a, p) => a + (Number(p[key]) || 0), 0);
}

window.__viewerState = { ready: false, error: null, char: null, part: null, src: null };

function showFatal(message) {
  $('#viewer-title').textContent = '无法读取角色档案';
  $('#viewer-sub').textContent = message;
  $('#loader-text').textContent = '无法读取角色档案';
  const err = $('#stage-error');
  err.hidden = false;
  err.textContent = message;
}

function showNotFound(id) {
  document.title = '未找到角色 · 白银之城';
  $('#viewer-title').textContent = '未找到角色';
  $('#viewer-sub').textContent = id ? `没有名为「${id}」的角色，请返回全部角色列表。` : '缺少角色参数，请返回全部角色列表。';
  $('#stage-loader').style.display = 'none';
  const stage = document.getElementById('mv');
  if (stage) stage.style.visibility = 'hidden';
}

function bindModelViewer() {
  const mv = $('#mv');
  const stage = $('#stage');
  mv.addEventListener('load', () => {
    stage.classList.add('loaded');
    $('#loader-text').textContent = '加载模型中…';
    $('#stage-error').hidden = true;
    window.__viewerState = { ready: true, error: null, char: char ? char.id : null, part: selected, src: mv.getAttribute('src') };
  });
  mv.addEventListener('progress', (e) => {
    const p = Math.round(Number((e.detail && e.detail.totalProgress) || 0) * 100);
    if (p > 0 && p < 100) $('#loader-text').textContent = '加载模型中… ' + p + '%';
  });
  mv.addEventListener('error', (e) => {
    const detail = e.detail || {};
    const msg = (detail.sourceError && detail.sourceError.message) || detail.type || '未知错误';
    const err = $('#stage-error');
    err.hidden = false;
    err.textContent = '模型加载失败：' + msg;
    stage.classList.add('loaded');
    window.__viewerState = { ready: false, error: String(msg), char: char ? char.id : null, part: selected, src: mv.getAttribute('src') };
  });
  $('#reset-btn').addEventListener('click', () => {
    try {
      mv.cameraOrbit = '0deg 75deg auto';
      mv.cameraTarget = 'auto auto auto';
      if (typeof mv.jumpCameraToGoal === 'function') mv.jumpCameraToGoal();
      if (typeof mv.resetTurntableRotation === 'function') mv.resetTurntableRotation();
    } catch (e) { /* camera controls unavailable */ }
  });
}

function setupCharacter() {
  document.title = char.name + ' · 角色 3D 查看 — 白银之城';
  $('#crumb-name').textContent = char.name;
  $('#viewer-title').textContent = char.name;

  const bits = [
    `角色代号取自游戏资源 · <b>${char.partCount}</b> 个独立部件`,
    `<b>${fmt(char.vertices)}</b> 顶点`,
    `<b>${fmt(char.triangles)}</b> 三角面`,
  ];
  $('#viewer-sub').innerHTML = bits.join(' · ');
  const resNote = $('#resource-note');
  if (char.resourceNote) { resNote.hidden = false; resNote.textContent = char.resourceNote; }
  else { resNote.hidden = true; resNote.textContent = ''; }

  $('#v-stat-parts').textContent = fmt(char.partCount);
  $('#v-stat-textures').textContent = fmt(char.textures);
  $('#v-stat-materials').textContent = fmt(char.materials);
  $('#v-stat-tris').textContent = compact(char.triangles);

  const list = $('#parts-list');
  list.innerHTML = '';
  const addButton = (view, pname, kindLabel, title) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'part-btn' + (view === -1 ? ' recap' : '');
    btn.dataset.view = String(view);
    btn.dataset.kind = view === -1 ? 'preview' : char.parts[view].kind;
    btn.title = title;
    btn.setAttribute('aria-pressed', 'false');
    btn.innerHTML = `<span class="pname">${esc(pname)}</span><span class="pkind"><span class="dot"></span>${esc(kindLabel)}</span>`;
    btn.addEventListener('click', () => selectView(view));
    list.appendChild(btn);
  };
  if (char.composite) {
    addButton(-1, '✦ 全貌预览', '预览合成 · ' + previewPartsOf(char).length + ' 部件', '由预览部件合成的完整角色（默认视图）');
  }
  char.parts.forEach((p, i) => addButton(i, cleanPart(p.short), p.kindLabel, p.name));

  const idx = DATA.characters.findIndex((c) => c.id === char.id);
  const n = DATA.characters.length;
  const prev = DATA.characters[(idx - 1 + n) % n];
  const next = DATA.characters[(idx + 1) % n];
  const prevEl = $('#prev-char');
  const nextEl = $('#next-char');
  prevEl.href = 'viewer.html?c=' + encodeURIComponent(prev.id);
  nextEl.href = 'viewer.html?c=' + encodeURIComponent(next.id);
  prevEl.querySelector('.adj-name').textContent = prev.name;
  nextEl.querySelector('.adj-name').textContent = next.name;

  $('#random-btn').addEventListener('click', () => {
    const others = DATA.characters.filter((c) => c.id !== char.id);
    const pick = others[Math.floor(Math.random() * others.length)] || char;
    location.href = 'viewer.html?c=' + encodeURIComponent(pick.id);
  });
}

function selectView(view, updateUrl = true) {
  if (!char) return;
  const isComposite = view === -1;
  if (isComposite && !char.composite) return;
  if (!isComposite && (view < 0 || view >= char.parts.length)) return;
  selected = view;
  const p = isComposite ? null : char.parts[view];
  const mv = $('#mv');
  const stage = $('#stage');

  document.querySelectorAll('.part-btn').forEach((b) => {
    const active = Number(b.dataset.view) === view;
    b.classList.toggle('active', active);
    b.setAttribute('aria-pressed', String(active));
  });

  if (isComposite) {
    const pv = previewPartsOf(char);
    $('#stage-partname').textContent = '全貌预览 · 预览合成';
    $('#stage-fullname').textContent = char.name + ' · 全貌预览';
    $('#detail-fullname').textContent = char.name + ' · 全貌预览（预览合成）';
    $('#detail-facts').innerHTML =
      `<span><b>${pv.length}</b> 个预览部件</span>` +
      `<span><b>${fmt(sumBy(pv, 'vertices'))}</b> 顶点</span>` +
      `<span><b>${fmt(sumBy(pv, 'triangles'))}</b> 三角面</span>` +
      `<span><b>${fmtBytes(char.compositeBytes || 0)}</b></span>`;
    const dl = $('#download-glb');
    dl.href = char.composite;
    dl.setAttribute('download', char.name + '_preview.glb');
    mv.setAttribute('alt', char.name + ' 全貌 3D 模型');
    mv.setAttribute('src', char.composite);
    window.__viewerState = { ready: false, error: null, char: char.id, part: -1, src: char.composite };
  } else {
    $('#stage-partname').textContent = cleanPart(p.short) + ' · ' + p.kindLabel;
    $('#stage-fullname').textContent = p.name;
    $('#detail-fullname').textContent = p.name;
    $('#detail-facts').innerHTML =
      `<span><b>${fmt(p.vertices)}</b> 顶点</span>` +
      `<span><b>${fmt(p.triangles)}</b> 三角面</span>` +
      `<span><b>${fmt(p.joints)}</b> 骨骼</span>` +
      `<span><b>${fmt(p.materials)}</b> 材质</span>` +
      `<span><b>${fmt(p.images)}</b> 贴图</span>` +
      `<span><b>${fmtBytes(p.bytes)}</b></span>`;
    const dl = $('#download-glb');
    dl.href = p.glb;
    dl.setAttribute('download', p.name + '.glb');
    mv.setAttribute('alt', char.name + ' · ' + cleanPart(p.short) + ' 3D 模型');
    mv.setAttribute('src', p.glb);
    window.__viewerState = { ready: false, error: null, char: char.id, part: view, src: p.glb };
  }

  stage.classList.remove('loaded');
  $('#stage-error').hidden = true;
  $('#loader-text').textContent = '加载模型中…';
  mv.setAttribute('poster', char.preview || '');

  if (updateUrl) {
    const u = new URL(location.href);
    u.searchParams.set('c', char.id);
    if (isComposite) u.searchParams.delete('p');
    else u.searchParams.set('p', String(view));
    history.replaceState(null, '', u.pathname + u.search + u.hash);
  }
}

async function init() {
  bindModelViewer();
  try {
    const res = await fetch('data/characters.json', { cache: 'no-store' });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    DATA = await res.json();
  } catch (err) {
    showFatal('加载角色档案失败：' + (err && err.message ? err.message : err) + '（请用 start_showcase.cmd 启动本地服务）');
    return;
  }
  if (!DATA || !DATA.characters || !DATA.characters.length) {
    showFatal('角色档案为空。');
    return;
  }
  const params = new URLSearchParams(location.search);
  const wanted = params.get('c') || '';
  char = DATA.characters.find((c) => c.id.toLowerCase() === wanted.toLowerCase());
  if (!char) { showNotFound(wanted); return; }

  setupCharacter();
  let start = char.composite ? -1 : (char.defaultPart || 0);
  if (params.has('p')) {
    const n = Number(params.get('p'));
    if (Number.isInteger(n) && n >= 0 && n < char.parts.length) start = n;
  }
  selectView(start, params.has('c') || params.has('p'));
}

document.addEventListener('DOMContentLoaded', init);
