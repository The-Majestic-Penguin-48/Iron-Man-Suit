{
const D = window.SUIT;
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money = n => '$' + (+n || 0).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2});
const C = new Map(D.components.map(c => [c.id, c]));
const S = new Map(D.steps.map(s => [s.id, s]));
const PH = new Map(D.meta.phases.map(p => [p.id, p]));
const SUB = new Map(D.meta.subsystems.map(s => [s.id, s]));
const STATUSES = ['planned', 'ordered', 'received', 'installed', 'tested'];
const STATUS_COL = {planned: '#6b7280', ordered: '#3b82f6', received: '#f59e0b', installed: '#22c55e', tested: '#14b8a6'};
const REGIONS = [['helmet', 'Helmet'], ['torso', 'Torso'], ['back', 'Back'], ['arms', 'Arms'], ['legs', 'Legs']];
$('#rev').textContent = D.meta.revision;

// ---------------------------------------------------------------- state
const LS = 'suit.status.v1';
let local = {};
try { local = JSON.parse(localStorage.getItem(LS) || '{}') || {}; } catch (e) { local = {}; }
const statusOf = id => local[id] || C.get(id).status || 'planned';
function setStatus(id, v) {
  local[id] = v;
  try { localStorage.setItem(LS, JSON.stringify(local)); } catch (e) {}
  refreshStatus();
}
const st = {mode: 'exterior', explode: 0, sel: null, hidden: {}, regionsOff: {}, phase: '', bysub: false, bystatus: false, tab: 'A', stepHl: null, subHl: null};

// ---------------------------------------------------------------- views / routing
const views = ['model', 'bom', 'manual', 'budget'];
function show(view) {
  views.forEach(v => { $('#v-' + v).hidden = v !== view; });
  $$('.tabs a').forEach(a => a.classList.toggle('on', a.dataset.view === view));
  if (view === 'model') requestAnimationFrame(() => three && three.resize());
}
function route() {
  const h = decodeURIComponent(location.hash.slice(1));
  if (!h || h === 'model') return show('model');
  if (h === 'bom' || h === 'manual' || h === 'budget') return show(h);
  if (h.startsWith('c-') && C.has(h.slice(2))) { show('model'); return select(h.slice(2), {fly: true}); }
  if (h.startsWith('bom-') && C.has(h.slice(4))) { show('bom'); return flashRow(h.slice(4)); }
  if (h.startsWith('step-') && S.has(h.slice(5))) { show('manual'); return flashStep(h.slice(5)); }
  if (h.startsWith('show-') && S.has(h.slice(5))) { show('model'); return highlightStep(h.slice(5)); }
  show('model');
}
addEventListener('hashchange', route);

// ---------------------------------------------------------------- search
const PARTS_FLAT = Object.entries(D.parts || {}).flatMap(([cid, list]) => list.map(p => [...p, cid]));
const q = $('#q'), qres = $('#qres');
let qi = 0, qhits = [];
function doSearch() {
  const t = q.value.trim().toLowerCase();
  if (!t) { qres.hidden = true; return; }
  const words = t.split(/\s+/);
  qhits = D.components.filter(c => words.every(w => (c.id + ' ' + c.name + ' ' + c.subsystem + ' ' + (c.location || '')).toLowerCase().includes(w))).slice(0, 14);
  const steps = D.steps.filter(s => words.every(w => (s.id + ' ' + s.title).toLowerCase().includes(w))).slice(0, 5);
  const parts = qhits.length >= 8 ? [] : PARTS_FLAT.filter(p => words.every(w => (p[0] + ' ' + p[1]).toLowerCase().includes(w))).slice(0, 8 - qhits.length);
  qi = 0;
  qres.innerHTML = qhits.map((c, i) => `<button data-id="${esc(c.id)}" class="${i === 0 ? 'act' : ''}"><b>${esc(c.id)}</b> ${esc(c.name)}<small>${esc(SUB.get(c.subsystem).name)}</small></button>`).join('')
    + parts.map(p => `<button data-id="${esc(p[6])}" data-ptab="E"><b>${esc(p[0])}</b> ${esc(p[1])}<small>part of ${esc(p[6])}</small></button>`).join('')
    + steps.map(s => `<button data-step="${esc(s.id)}"><b>Step ${s.n}</b> ${esc(s.title)}<small>manual</small></button>`).join('')
    || '<p class="hint" style="padding:8px 12px">No match</p>';
  qres.hidden = false;
}
q.addEventListener('input', doSearch);
q.addEventListener('keydown', e => {
  const b = $$('button', qres);
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); if (!b.length) return; b[qi]?.classList.remove('act'); qi = (qi + (e.key === 'ArrowDown' ? 1 : b.length - 1)) % b.length; b[qi].classList.add('act'); b[qi].scrollIntoView({block: 'nearest'}); }
  if (e.key === 'Enter') { e.preventDefault(); b[qi]?.click(); }
  if (e.key === 'Escape') { qres.hidden = true; }
});
qres.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  qres.hidden = true; q.value = '';
  if (b.dataset.ptab) st.tab = b.dataset.ptab;
  location.hash = b.dataset.id ? 'c-' + b.dataset.id : 'step-' + b.dataset.step;
});
document.addEventListener('click', e => { if (!e.target.closest('.search')) qres.hidden = true; });

// ---------------------------------------------------------------- side controls
$$('.seg button').forEach(b => b.addEventListener('click', () => { st.mode = b.dataset.mode; $$('.seg button').forEach(x => x.classList.toggle('on', x === b)); applyVis(); }));
$('#explode').addEventListener('input', e => { st.explode = e.target.value / 100; three && three.layout(); });
$('#bysub').addEventListener('change', e => { st.bysub = e.target.checked; applyVis(); });
$('#bystatus').addEventListener('change', e => { st.bystatus = e.target.checked; applyVis(); });
$('#regions').innerHTML = REGIONS.map(([k, n]) => `<button class="chip" data-r="${k}">${n}</button>`).join('');
$('#regions').addEventListener('click', e => {
  const b = e.target.closest('[data-r]'); if (!b) return;
  st.regionsOff[b.dataset.r] = !st.regionsOff[b.dataset.r];
  b.classList.toggle('off', st.regionsOff[b.dataset.r]); applyVis();
});
$('#phase').innerHTML += D.meta.phases.map(p => `<option value="${p.id}">${p.id} ${esc(p.name)}</option>`).join('');
$('#phase').addEventListener('change', e => { st.phase = e.target.value; st.stepHl = null; st.subHl = null; phaseHint(); applyVis(); });
function phaseHint() {
  if (!st.phase) { $('#phasehint').textContent = ''; return; }
  const ids = D.components.filter(c => c.phase === st.phase);
  const stp = D.steps.filter(s => s.phase === st.phase);
  $('#phasehint').innerHTML = `${ids.length} components installed in steps ${stp.map(s => `<a href="#step-${s.id}">${s.n}</a>`).join(', ')}.`;
}
$('#reset').addEventListener('click', () => three && three.home());
$('#clear').addEventListener('click', () => { st.phase = ''; $('#phase').value = ''; st.stepHl = null; st.subHl = null; phaseHint(); select(null); applyVis(); });

function buildTree() {
  $('#tree').innerHTML = D.meta.subsystems.map(s => {
    const list = D.components.filter(c => c.subsystem === s.id);
    if (!list.length) return '';
    return `<details ${['ARMOR', 'COMPUTE', 'HELMET'].includes(s.id) ? '' : ''}><summary><span class="dot" style="background:${s.color}"></span>${esc(s.name)}<span class="n">${list.length}</span><button class="hl" data-sub="${s.id}" title="Highlight this subsystem">Show</button></summary><ul>`
      + list.map(c => `<li><button data-id="${c.id}"><span class="id">${c.id}</span><span>${esc(c.name)}</span><span class="st" data-st="${c.id}"></span></button></li>`).join('') + '</ul></details>';
  }).join('');
}
buildTree();
$('#tree').addEventListener('click', e => {
  const h = e.target.closest('[data-sub]');
  if (h) { e.preventDefault(); st.subHl = st.subHl === h.dataset.sub ? null : h.dataset.sub; st.phase = ''; $('#phase').value = ''; st.stepHl = null; phaseHint(); applyVis(); return; }
  const b = e.target.closest('[data-id]'); if (b) location.hash = 'c-' + b.dataset.id;
});

function refreshStatus() {
  const onSuit = D.components.filter(c => !['TOOLS', 'FAB'].includes(c.subsystem));
  const bought = onSuit.filter(c => statusOf(c.id) !== 'planned').length;
  const inst = onSuit.filter(c => ['installed', 'tested'].includes(statusOf(c.id))).length;
  $('#progbar').style.width = (inst / onSuit.length * 100) + '%';
  $('#progtxt').textContent = `${bought} of ${onSuit.length} suit components purchased or further; ${inst} installed.`;
  $$('[data-st]').forEach(e => { const s = statusOf(e.dataset.st); e.textContent = s === 'planned' ? '' : s; });
  $$('select[data-status]').forEach(s => { s.value = statusOf(s.dataset.status); });
  if (st.sel) renderPanel();
  applyVis();
}

// ---------------------------------------------------------------- info panel
function chip(id) { const c = C.get(id); return c ? `<a class="chip" href="#c-${id}"><b>${id}</b> ${esc(c.name.length > 34 ? c.name.slice(0, 32) + '…' : c.name)}</a>` : ''; }
function stepLink(id) { const s = S.get(id); return `<a href="#step-${id}">Step ${s.n} (${id}) – ${esc(s.title)}</a>`; }
function diagBtn(k) { return `<button class="diagthumb" data-diag="${k}" title="${esc(D.diagrams[k].title)}">${D.diagrams[k].svg}</button>`; }

function renderPanel() {
  const c = C.get(st.sel), P = $('#panel');
  if (!c) { P.innerHTML = $('#panel').dataset.empty; return; }
  const sub = SUB.get(c.subsystem), inst = c.install_steps[0] ? S.get(c.install_steps[0]) : null;
  const plist = (D.parts || {})[c.id] || [];
  const tabs = [['A', 'Identify'], ['B', 'Assembly'], ['C', 'Purchase'], ['D', 'Tech']].concat(plist.length ? [['E', `Parts (${plist.length})`]] : []);
  if (st.tab === 'E' && !plist.length) st.tab = 'A';
  let body = '';
  if (st.tab === 'A') {
    body = `<dl class="kv"><dt>Component</dt><dd><b>${esc(c.name)}</b></dd><dt>ID</dt><dd>${c.id}</dd><dt>Subsystem</dt><dd><span class="dot" style="background:${sub.color}"></span> ${esc(sub.name)}</dd><dt>Location</dt><dd>${esc(c.location)}</dd><dt>Status</dt><dd>${statusSelect(c.id)}</dd></dl>
      <h3 style="margin-top:14px">What it does</h3><p>${esc(c.function)}</p><h3>How it works</h3><p>${esc(c.how)}</p>
      ${c.subsystem === 'DECOR' ? '<div class="callout warn">Decorative only. No projectile, laser or energy-emitting function is designed or permitted (see SAFETY.md).</div>' : ''}
      ${c.verify ? `<div class="callout warn"><b>Verify before buying:</b> ${esc(c.verify)}</div>` : ''}`;
  } else if (st.tab === 'B') {
    const ph = c.phase ? PH.get(c.phase) : null;
    body = inst ? `<div class="callout"><b>Component:</b> ${esc(c.name)}. <b>Assembly phase:</b> ${esc(ph.id + ' ' + ph.name)}. <b>Instruction manual:</b> Step ${inst.n} (${inst.id}). This component is installed during “${esc(inst.title)}”. See Step ${inst.n} for its installation and integration instructions.</div>`
      : `<div class="callout">Not installed on the suit${c.used_in_steps.length ? ' – used in the steps below' : ''}.</div>`;
    body += `<dl class="kv">${c.install_steps.length ? `<dt>Installed in</dt><dd>${c.install_steps.map(stepLink).join('<br>')}</dd>` : ''}
      ${c.used_in_steps.length ? `<dt>Also used in</dt><dd>${c.used_in_steps.map(stepLink).join('<br>')}</dd>` : ''}
      <dt>Complete first</dt><dd>${c.prereq_steps.length ? c.prereq_steps.map(stepLink).join('<br>') : 'Nothing – can start any time'}</dd></dl>
      <h3 style="margin-top:14px">Connects to</h3><div class="chips">${(c.connects || []).map(chip).join('') || '<span class="hint">No direct connections</span>'}</div>`;
    const dg = [...new Set([...c.install_steps, ...c.used_in_steps].flatMap(s => S.get(s).diagrams))];
    if (dg.length) body += `<h3 style="margin-top:14px">Installation diagrams</h3>` + dg.map(diagBtn).join('');
    if (inst) body += `<div class="btnrow"><a class="pri" href="#step-${inst.id}">Open Step ${inst.n} in the manual</a><a href="#show-${inst.id}">Highlight Step ${inst.n} parts</a></div>`;
  } else if (st.tab === 'C') {
    const unit = +c.unit_price || 0;
    body = `<div class="btnrow" style="align-items:flex-end"><div><div class="hint">${c.price_basis === 'fabricated' ? 'Fabricated in-house' : 'Unit price'}</div><div class="price">${c.price_basis === 'fabricated' ? 'Made' : money(unit)}</div></div><span class="badge ${c.price_basis}">${c.price_basis}</span></div>
      <dl class="kv"><dt>Quantity</dt><dd>${c.qty}</dd><dt>Total</dt><dd><b>${money(c.ext_cost)}</b>${c.price_basis === 'fabricated' ? ' (material counted under FAB-*)' : ''}</dd>
      <dt>Supplier</dt><dd>${esc(c.supplier || '–')}</dd>
      ${c.url ? `<dt>Product link</dt><dd><a href="${esc(c.url)}" target="_blank" rel="noopener">${esc(c.url.replace(/^https?:\/\//, '').slice(0, 60))}</a></dd>` : ''}
      ${c.search ? `<dt>Search for</dt><dd>“${esc(c.search)}” (generic part – no single product pinned)</dd>` : ''}
      ${c.price_source ? `<dt>Price source</dt><dd>${esc(c.price_source)}</dd>` : ''}
      ${c.price_checked ? `<dt>Checked</dt><dd>${esc(c.price_checked)} (availability not guaranteed)</dd>` : ''}
      <dt>Status</dt><dd>${statusSelect(c.id)}</dd></dl>
      ${(c.alternatives || []).length ? `<h3 style="margin-top:14px">Compatible alternatives</h3><ul>${c.alternatives.map(a => `<li><b>${esc(a.name)}</b>${a.note ? ' – ' + esc(a.note) : ''}</li>`).join('')}</ul>` : ''}
      <div class="btnrow"><a href="#bom-${c.id}">Open in parts list</a></div>`;
  } else if (st.tab === 'E') {
    const pcs = plist.filter(p => p[4] === 'pcs').reduce((a, p) => a + p[3], 0);
    body = `<p class="hint">${plist.length} part lines, ${pcs} pieces for the whole suit (wire, elastic and hook-and-loop by length). Generated from the design data – see docs/PARTS.md.</p>
      <table class="ptable"><thead><tr><th>Part</th><th>Name</th><th>Kind</th><th class="num">Qty</th><th class="num">g each</th></tr></thead><tbody>${plist.map(p => `<tr><td><code>${esc(p[0].replace(c.id + '.', ''))}</code></td><td>${esc(p[1])}</td><td>${esc(p[2])}</td><td class="num">${p[4] === 'pcs' ? p[3] : p[3] + ' ' + esc(p[4])}</td><td class="num">${p[5] === '' ? '' : p[5]}</td></tr>`).join('')}</tbody></table>
      <div class="btnrow"><a href="https://github.com/The-Majestic-Penguin-48/Iron-Man-Suit/blob/main/docs/PARTS.md#${c.id.toLowerCase()}---${c.name.toLowerCase().replace(/[^a-z0-9 -]/g, '').replace(/ /g, '-')}" target="_blank" rel="noopener">Open in PARTS.md</a></div>`;
  } else {
    const el = c.electrical;
    body = `<dl class="kv">${c.dims_mm ? `<dt>Dimensions</dt><dd>${esc(c.dims_mm)} mm</dd>` : ''}
      <dt>Mass</dt><dd>${c.mass_g ? c.mass_g + ' g (listing/report)' : c.mass_g_est ? c.mass_g_est + ' g each (area estimate)' : 'not yet weighed'}</dd>
      ${c.materials ? `<dt>Materials</dt><dd>${esc(c.materials)}</dd>` : ''}
      ${el && el.rail && !['source', 'conv'].includes(el.rail) ? `<dt>Electrical</dt><dd>Rail ${esc(el.rail)} · ${el.avg_w} W avg / ${el.peak_w} W peak${el.per_unit ? ' per unit' : ''} (estimate)</dd>` : ''}
      ${el && el.wh ? `<dt>Energy</dt><dd>${el.wh} Wh</dd>` : ''}
      ${Object.entries(c.specs || {}).map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl>
      <h3 style="margin-top:14px">Connections</h3><div class="chips">${(c.connects || []).map(chip).join('') || '<span class="hint">None</span>'}</div>`;
    const dg = [...new Set([...c.install_steps, ...c.used_in_steps].flatMap(s => S.get(s).diagrams))];
    body += dg.length ? `<h3 style="margin-top:14px">Engineering drawings</h3>${dg.map(diagBtn).join('')}` : '';
    const REPO = 'https://github.com/The-Majestic-Penguin-48/Iron-Man-Suit/blob/main/';
    if (c.cad && c.cad.length) body += `<h3 style="margin-top:14px">Printable CAD</h3><ul class="cadlist">${c.cad.map(f => `<li><a href="${REPO}cad/${esc(f.file)}" target="_blank" rel="noopener">${esc(f.file)}</a> · ${f.parts.map(x => `<a href="${REPO}cad/stl/${esc(x)}.stl" target="_blank" rel="noopener">${esc(x)}.stl</a>`).join(', ')}</li>`).join('')}</ul>`;
    else if (!dg.length) body += '<p class="hint">Fabricated to the fitted armor CAD (step S04).</p>';
  }
  P.innerHTML = `<div class="ptitle"><div><div class="pid">${c.id}</div><h2>${esc(c.name)}</h2></div><button id="hidebtn" title="Hide this component in the model">${st.hidden[c.id] ? 'Show' : 'Hide'}</button></div>
    <div class="ptabs" role="tablist">${tabs.map(([k, n]) => `<button role="tab" data-tab="${k}" class="${st.tab === k ? 'on' : ''}">${k}. ${n}</button>`).join('')}</div>${body}`;
}
$('#panel').dataset.empty = $('#panel').innerHTML;
function statusSelect(id) { return `<select data-status="${id}" aria-label="Status of ${id}">${STATUSES.map(s => `<option ${statusOf(id) === s ? 'selected' : ''}>${s}</option>`).join('')}</select>`; }
document.addEventListener('change', e => { const s = e.target.closest('select[data-status]'); if (s) setStatus(s.dataset.status, s.value); });
$('#panel').addEventListener('click', e => {
  const t = e.target.closest('[data-tab]'); if (t) { st.tab = t.dataset.tab; renderPanel(); return; }
  if (e.target.closest('#hidebtn')) { st.hidden[st.sel] = !st.hidden[st.sel]; renderPanel(); applyVis(); }
});
document.addEventListener('click', e => {
  const d = e.target.closest('[data-diag]');
  if (d) { openDiag(d.dataset.diag); return; }
  const g = e.target.closest('svg .dg-link');
  if (g) { $('#dlg').open && $('#dlg').close(); location.hash = 'c-' + g.dataset.id; }
});
function openDiag(k) { $('#dlgt').textContent = k + ' – ' + D.diagrams[k].title; $('#dlgb').innerHTML = D.diagrams[k].svg; $('#dlg').showModal(); }
$('#dlgx').addEventListener('click', () => $('#dlg').close());

function select(id, opt = {}) {
  st.sel = id;
  $$('.tree li button').forEach(b => b.classList.toggle('sel', b.dataset.id === id));
  if (id) { const li = $(`.tree li button[data-id="${id}"]`); if (li) { li.closest('details').open = true; } }
  $('#hudsel').textContent = id ? `${id} · ${C.get(id).name}` : 'Click any part of the suit';
  renderPanel();
  applyVis();
  if (id && opt.fly && three) three.focus(id);
  if (id && !C.get(id).model) $('#hudsel').textContent = `${id} · not shown in 3D (consumable, tool or distributed part)`;
}
function highlightStep(sid) {
  st.stepHl = sid; st.phase = ''; $('#phase').value = ''; st.subHl = null; phaseHint();
  const s = S.get(sid);
  $('#hudsel').textContent = `Step ${s.n}: ${s.title} – installs ${s.installs.length}, uses ${s.uses.length}`;
  applyVis();
}

// ---------------------------------------------------------------- BOM view
function buildBom() {
  const f = $('#bomfilter').value;
  $('#bomtables').innerHTML = D.meta.subsystems.map(s => {
    const list = D.components.filter(c => c.subsystem === s.id && (!f || statusOf(c.id) === f));
    if (!list.length) return '';
    const tot = list.reduce((a, c) => a + c.ext_cost, 0);
    return `<div class="sub"><span class="dot" style="background:${s.color}"></span><h2>${esc(s.name)}</h2><span class="tot">${money(tot)}</span></div>
    <table class="stack"><thead><tr><th>ID</th><th>Component</th><th class="num">Qty</th><th class="num">Unit</th><th class="num">Total</th><th>Basis</th><th>Buy</th><th>Install</th><th>Status</th></tr></thead><tbody>`
      + list.map(c => `<tr id="row-${c.id}"><td><a href="#c-${c.id}"><b>${c.id}</b></a></td><td>${esc(c.name)}</td><td class="num">${c.qty}</td><td class="num">${c.price_basis === 'fabricated' ? '–' : money(c.unit_price)}</td><td class="num">${money(c.ext_cost)}</td><td><span class="badge ${c.price_basis}">${c.price_basis}</span></td>
      <td>${c.url ? `<a href="${esc(c.url)}" target="_blank" rel="noopener">${esc((c.supplier || 'link').split(/[(/]/)[0].trim())}</a>` : esc(c.search ? 'search: ' + c.search : c.supplier || '–')}</td>
      <td>${c.install_steps.map(s => `<a href="#step-${s}">${S.get(s).n}</a>`).join(', ') || (c.used_in_steps.length ? 'uses ' + c.used_in_steps.map(s => `<a href="#step-${s}">${S.get(s).n}</a>`).join(', ') : '–')}</td><td>${statusSelect(c.id)}</td></tr>`).join('') + '</tbody></table>';
  }).join('');
}
$('#bomfilter').addEventListener('change', buildBom);
$('#copystatus').addEventListener('click', async () => {
  const items = {}; D.components.forEach(c => { const s = statusOf(c.id); if (s !== 'planned') items[c.id] = {status: s}; });
  const txt = JSON.stringify({updated: new Date().toLocaleDateString('en-CA'), items}, null, 2);
  try { await navigator.clipboard.writeText(txt); $('#copied').textContent = 'Copied – paste into data/status.json'; }
  catch (e) { $('#dlgt').textContent = 'Status JSON'; $('#dlgb').innerHTML = `<pre style="white-space:pre-wrap">${esc(txt)}</pre>`; $('#dlg').showModal(); }
});
function flashRow(id) { requestAnimationFrame(() => { const r = $('#row-' + id); if (!r) return; $$('tr.hit').forEach(x => x.classList.remove('hit')); r.classList.add('hit'); r.scrollIntoView({block: 'center'}); }); }

// ---------------------------------------------------------------- manual view
function buildManual() {
  $('#phasenav').innerHTML = D.meta.phases.map(p => `<a class="chip" href="#step-${D.steps.find(s => s.phase === p.id).id}"><b>${p.id}</b> ${esc(p.name)}</a>`).join('');
  $('#steps').innerHTML = '<h1>Assembly manual</h1><p class="hint">48 steps from bare components to a tested suit. Every component ID links to the 3D model; “Highlight in 3D” lights up exactly the parts a step installs. Read SAFETY.md before any powered or worn test.</p>'
    + D.meta.phases.map(p => `<div class="phase"><h2>${p.id} · ${esc(p.name)}</h2></div>` + D.steps.filter(s => s.phase === p.id).map(s => `
    <article class="step" id="st-${s.id}"><h3><span class="no">Step ${s.n}</span> · ${esc(s.title)}</h3><p><b>Objective:</b> ${esc(s.objective)}</p>
    <p class="hint">Time (estimate): ~${s.hands_h} h hands-on${s.print_h ? ` + ~${s.print_h} h printer` : ''}</p>
    <div class="cols"><div><b>Complete first</b><br>${s.requires.length ? s.requires.map(r => `<a href="#step-${r}">Step ${S.get(r).n}</a>`).join(', ') : 'Nothing'}</div>
    <div><b>Installs</b><div class="chips">${s.installs.map(chip).join('') || '<span class="hint">–</span>'}</div></div>
    <div><b>Uses / tests</b><div class="chips">${s.uses.map(chip).join('') || '<span class="hint">–</span>'}</div></div>
    <div><b>Tools &amp; materials</b><br>${s.tools.map(t => `<a href="#c-${t}">${t}</a>`).join(', ')}${s.tools.length ? '; ' : ''}${esc(s.materials || '')}</div></div>
    <ol>${s.instructions.map(i => `<li>${esc(i)}</li>`).join('')}</ol>
    ${s.diagrams.length ? `<div class="diags">${s.diagrams.map(diagBtn).join('')}</div>` : ''}
    <p><b>Expected result:</b> ${esc(s.expected)}</p>
    ${s.safety.length ? `<div class="callout warn"><b>Safety checks</b><ul>${s.safety.map(x => `<li>${esc(x)}</li>`).join('')}</ul></div>` : ''}
    <div class="btnrow"><a class="pri" href="#show-${s.id}">Highlight in 3D</a></div></article>`).join('')).join('');
}
function flashStep(id) { requestAnimationFrame(() => { const e = $('#st-' + id); if (!e) return; $$('.step.hit').forEach(x => x.classList.remove('hit')); e.classList.add('hit'); e.scrollIntoView({block: 'start'}); }); }

// ---------------------------------------------------------------- budget view
function buildBudget() {
  const B = D.budget, K = D.calcs;
  const subs = Object.entries(B.by_sub).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]);
  const max = subs[0][1];
  const rails = K.rails.filter(r => r.id !== 'USB');
  $('#budgetwrap').innerHTML = `<h1>${money(B.total + B.shipping)} planning budget, ${K.mass_kg} kg worn, ~${Math.min(K.run_a, K.run_b).toFixed(1)} h battery</h1>
  <p class="hint">All figures are generated from the same component data as the model, BOM and manual. Detailed equations: docs/ENGINEERING_CALCS.md in the repository.</p>
  <div class="cards">
   <div class="card"><div class="lab">Parts + tools</div><div class="big">${money(B.total)}</div><div class="lab">suit only ${money(B.suit)}</div></div>
   <div class="card"><div class="lab">Backed by a real listing</div><div class="big">${Math.round(B.listing / B.total * 100)}%</div><div class="lab">${money(B.listing)}; ${money(B.estimate)} estimated</div></div>
   <div class="card"><div class="lab">Worn mass (estimate)</div><div class="big">${K.mass_kg} kg</div><div class="lab">armor ${K.armor_kg} kg · head-borne ${K.head_kg} kg</div></div>
   <div class="card"><div class="lab">Battery runtime</div><div class="big">${K.run_a.toFixed(1)} h</div><div class="lab">compute bank; other bank ${K.run_b.toFixed(1)} h</div></div>
   <div class="card"><div class="lab">Faceplate max closing force</div><div class="big">${K.pinch_n} N</div><div class="lab">at 25% servo torque limit</div></div>
   <div class="card"><div class="lab">CAN bus load</div><div class="big">${K.can_load}%</div><div class="lab">of 500 kbit/s</div></div>
  </div>
  <h2>Cost by subsystem</h2><div class="bars">${subs.map(([k, v]) => `<div class="bar"><span>${esc(SUB.get(k).name)}</span><span class="tr"><i style="width:${v / max * 100}%;background:${SUB.get(k).color}"></i></span><span class="v">${money(v)}</span></div>`).join('')}
   <div class="bar"><span>Shipping allowance (8%)</span><span class="tr"><i style="width:${B.shipping / max * 100}%;background:#888"></i></span><span class="v">${money(B.shipping)}</span></div></div>
  <h2>Power rails: average and peak vs capacity</h2><div class="bars">${rails.map(r => `<div class="bar"><span>${esc(r.id)} · ${esc(r.name)}</span><span class="tr"><i style="width:${Math.min(100, r.avg / r.limit_w * 100)}%;background:#f59e0b"></i><em style="left:${Math.min(100, r.peak / r.limit_w * 100)}%"></em></span><span class="v">${r.avg} / ${r.peak} W</span></div>`).join('')}</div>
  <p class="hint">Bar = average load, dashed line = peak, full width = rail capacity.</p>
  <h2>Mass by body segment</h2><div class="bars">${Object.entries(K.seg).sort((a, b) => b[1] - a[1]).map(([k, v]) => `<div class="bar"><span>${esc(k)}</span><span class="tr"><i style="width:${v / K.mass_kg * 100}%;background:#b3121d"></i></span><span class="v">${v} kg</span></div>`).join('')}</div>
  <h2>Helmet CO₂ with faceplate closed (fan-only model)</h2><div class="bars">${K.co2.map(([k, v]) => `<div class="bar"><span>${esc(k)}</span><span class="tr"><i style="width:${Math.min(100, v / 10000 * 100)}%;background:${v > 2500 ? '#b3121d' : '#0b7a8f'}"></i><em style="left:25%"></em></span><span class="v">${v} ppm</span></div>`).join('')}</div>
  <p class="hint">Dashed line = 2500 ppm auto-open threshold. Conclusion: with fans alone, a closed faceplate is acceptable only while seated or resting; standing poses and walking need the passive mouth grille and are policed by the CO₂ monitor (auto-open at 2500 ppm, measured in S38).</p>`;
}

// ---------------------------------------------------------------- 3D
let three = null;
function applyVis() { three && three.vis(); }

async function init3d() {
  let THREE, OrbitControls, RoundedBoxGeometry, RoomEnvironment;
  try {
    THREE = await import('three');
    ({OrbitControls} = await import('three/addons/controls/OrbitControls.js'));
    ({RoundedBoxGeometry} = await import('three/addons/geometries/RoundedBoxGeometry.js'));
    ({RoomEnvironment} = await import('three/addons/environments/RoomEnvironment.js'));
  } catch (e) {
    $('#loading').textContent = '3D engine could not load (offline?). The parts list, manual and budget still work.';
    return;
  }
  $('#loading').remove();
  const host = $('#canvas');
  const renderer = new THREE.WebGLRenderer({antialias: true});
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  host.appendChild(renderer.domElement);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x090b10);
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
  const cam = new THREE.PerspectiveCamera(35, 1, 0.01, 50);
  const ctl = new OrbitControls(cam, renderer.domElement);
  ctl.enableDamping = true; ctl.minDistance = 0.25; ctl.maxDistance = 8;
  scene.add(new THREE.HemisphereLight(0xdde8ff, 0x202020, 0.6));
  const key = new THREE.DirectionalLight(0xffffff, 1.6); key.position.set(2, 3, 2.5); scene.add(key);
  const rim = new THREE.DirectionalLight(0x66ccff, 0.8); rim.position.set(-2, 2, -2); scene.add(rim);
  const grid = new THREE.GridHelper(4, 40, 0x1f5f6f, 0x16303a); scene.add(grid);
  const disc = new THREE.Mesh(new THREE.CircleGeometry(0.9, 64), new THREE.MeshBasicMaterial({color: 0x0f3540, transparent: true, opacity: 0.35}));
  disc.rotation.x = -Math.PI / 2; disc.position.y = 0.001; scene.add(disc);

  const MAT = {
    red: {color: 0x8e1219, metalness: 0.75, roughness: 0.32}, gold: {color: 0xc9a227, metalness: 0.9, roughness: 0.25},
    dark: {color: 0x3b3d45, metalness: 0.7, roughness: 0.4}, lens: {color: 0x9fdcff, metalness: 0.1, roughness: 0.05, emissive: 0x2b6f88, emissiveIntensity: 0.6},
    skin: {color: 0x6b7280, metalness: 0, roughness: 0.9}, webbing: {color: 0x4a4f3c, metalness: 0, roughness: 0.9}, frame: {color: 0x9ca3af, metalness: 0.2, roughness: 0.6},
    battery: {color: 0x23262d, metalness: 0.3, roughness: 0.5}, pcb: {color: 0x1d6b3a, metalness: 0.2, roughness: 0.6}, compute: {color: 0x2b3340, metalness: 0.6, roughness: 0.4},
    cable: {color: 0x111111, metalness: 0.1, roughness: 0.7}, led: {color: 0xddf6ff, metalness: 0.1, roughness: 0.3, emissive: 0x7fe3ff, emissiveIntensity: 1.4},
    black: {color: 0x1a1a1a, metalness: 0.3, roughness: 0.6}, estop: {color: 0xd11a1a, metalness: 0.1, roughness: 0.4}, servo: {color: 0x1e3a8a, metalness: 0.3, roughness: 0.5},
    fan: {color: 0x8b5e3c, metalness: 0.1, roughness: 0.6}, metal: {color: 0xb8bcc4, metalness: 1, roughness: 0.3}, cool: {color: 0x38bdf8, metalness: 0, roughness: 0.8},
  };
  const rad = d => d * Math.PI / 180;
  function geo(m) {
    const s = m.size || [0.05, 0.05, 0.05];
    switch (m.shape) {
      case 'box': return new THREE.BoxGeometry(s[0], s[1], s[2]);
      case 'rbox': return new RoundedBoxGeometry(s[0], s[1], s[2], 4, Math.min(s[0], s[1], s[2]) * 0.3);
      case 'sphere': return new THREE.SphereGeometry(s[0], 32, 20);
      case 'ellipsoid': { const g = new THREE.SphereGeometry(1, 36, 24); g.scale(s[0], s[1], s[2]); return g; }
      case 'capsule': return new THREE.CapsuleGeometry(s[0], s[1], 8, 24);
      case 'cyl': return new THREE.CylinderGeometry(s[0], s[0], s[1], 28);
      case 'torus': { const g = new THREE.TorusGeometry(s[0], s[1], 16, 48); g.rotateX(Math.PI / 2); return g; }
      case 'helmet': { const g = new THREE.SphereGeometry(1, 48, 32, 0, Math.PI * 2, 0, Math.PI * 0.78); g.scale(s[0], s[1], s[2]); return g; }
      case 'faceplate': { const g = new THREE.SphereGeometry(1, 40, 28, Math.PI / 2 - 1.05, 2.1, Math.PI * 0.2, Math.PI * 0.62); g.scale(s[0], s[1], s[2]); return g; }
      case 'chest': {
        // rounded slab with a pectoral bulge pushed forward on the front face
        const g = new RoundedBoxGeometry(s[0] * 2, s[1] * 2, s[2], 6, Math.min(s[0], s[1], s[2]) * 0.45);
        const p = g.attributes.position;
        for (let i = 0; i < p.count; i++) {
          const x = p.getX(i) / s[0], y = p.getY(i) / s[1], z = p.getZ(i);
          if (z > 0) p.setZ(i, z + s[2] * 0.45 * Math.max(0, 1 - x * x) * Math.max(0, 1 - y * y));
          p.setX(i, p.getX(i) * (1 - 0.12 * Math.max(0, -y)));
        }
        g.computeVertexNormals(); return g;
      }
      default: return new THREE.BoxGeometry(s[0], s[1], s[2] || s[0]);
    }
  }
  function special(m, mat) {
    const s = m.size || [];
    if (m.shape === 'reactor') {
      const g = new THREE.Group();
      const ring = new THREE.Mesh(new THREE.TorusGeometry(s[0], s[0] * 0.18, 16, 48), mat);
      const core = new THREE.Mesh(new THREE.CylinderGeometry(s[0] * 0.8, s[0] * 0.8, s[1], 32).rotateX(Math.PI / 2), mat);
      ring.rotation.x = Math.PI / 2; core.rotation.x = Math.PI / 2;
      g.add(ring, core); return g;
    }
    if (m.shape === 'bands') {
      const g = new THREE.Group();
      for (let i = 0; i < 3; i++) { const b = new THREE.Mesh(new RoundedBoxGeometry(s[0] * (1 - i * 0.03), s[1] / 3.2, s[2] * (1 - i * 0.03), 3, 0.03), mat); b.position.y = (1 - i) * s[1] / 3; g.add(b); }
      return g;
    }
    if (m.shape === 'glasses') {
      const g = new THREE.Group();
      [-1, 1].forEach(k => { const l = new THREE.Mesh(new THREE.BoxGeometry(s[0] * 0.4, s[1], s[2]), mat); l.position.x = k * s[0] * 0.27; g.add(l); });
      const br = new THREE.Mesh(new THREE.BoxGeometry(s[0] * 1.15, s[1] * 0.15, s[2] * 0.6), mat); br.position.y = s[1] * 0.42; g.add(br);
      [-1, 1].forEach(k => { const t = new THREE.Mesh(new THREE.BoxGeometry(0.004, 0.008, 0.14), mat); t.position.set(k * s[0] * 0.58, s[1] * 0.4, -0.07); g.add(t); });
      return g;
    }
    if (m.shape === 'path') {
      const g = new THREE.Group();
      (m.paths || []).forEach(p => { const curve = new THREE.CatmullRomCurve3(p.map(v => new THREE.Vector3(...v))); g.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 48, s[0], 8, false), mat)); });
      g.userData.absolute = true; return g;
    }
    if (m.shape === 'mannequin') {
      const g = new THREE.Group();
      const add = (geom, x, y, z, sx = 1, sy = 1, sz = 1, rz = 0) => { const k = new THREE.Mesh(geom, mat); k.position.set(x, y, z); k.scale.set(sx, sy, sz); k.rotation.z = rz; g.add(k); };
      add(new THREE.SphereGeometry(1, 24, 16), 0, 1.665, 0.005, 0.085, 0.11, 0.1);
      add(new THREE.CapsuleGeometry(0.05, 0.08), 0, 1.53, -0.01);
      add(new THREE.SphereGeometry(1, 32, 20), 0, 1.3, 0, 0.17, 0.25, 0.11);
      add(new THREE.SphereGeometry(1, 32, 20), 0, 0.98, 0, 0.165, 0.12, 0.11);
      [-1, 1].forEach(k => {
        add(new THREE.CapsuleGeometry(0.042, 0.2), k * 0.255, 1.28, -0.005, 1, 1, 1, k * 0.06);
        add(new THREE.CapsuleGeometry(0.036, 0.21), k * 0.275, 1.0, 0.005, 1, 1, 1, k * 0.03);
        add(new THREE.SphereGeometry(1, 16, 12), k * 0.285, 0.83, 0.02, 0.035, 0.07, 0.05);
        add(new THREE.CapsuleGeometry(0.07, 0.3), k * 0.11, 0.7, 0);
        add(new THREE.CapsuleGeometry(0.05, 0.32), k * 0.11, 0.3, 0);
        add(new THREE.BoxGeometry(0.09, 0.07, 0.25), k * 0.11, 0.04, 0.04);
      });
      g.userData.absolute = true; return g;
    }
    return null;
  }

  const meshes = []; // {obj, id, home:Vector3, dir:Vector3, region, layer, mats:[]}
  const root = new THREE.Group(); scene.add(root);
  const centre = new THREE.Vector3(0, 1.15, -0.02);
  for (const c of D.components) {
    const m = c.model; if (!m) continue;
    let places = [];
    if (m.instances) places = m.instances.map(p => ({p, mir: p[0] < 0 ? -1 : 1}));
    else if (m.pos) { places = [{p: m.pos, mir: 1}]; if (m.mirror) places.push({p: [-m.pos[0], m.pos[1], m.pos[2]], mir: -1}); }
    else places = [{p: [0, 0, 0], mir: 1}];
    places.forEach(({p, mir}, idx) => {
      const base = MAT[m.color] || MAT.frame;
      const mat = new THREE.MeshStandardMaterial({...base, transparent: true, side: ['helmet', 'faceplate', 'chest'].includes(m.shape) ? THREE.DoubleSide : THREE.FrontSide});
      mat.userData.base = {...base};
      let obj = special(m, mat);
      if (!obj) obj = new THREE.Mesh(geo(m), mat);
      if (!obj.userData.absolute) {
        obj.position.set(...p);
        if (m.rot) obj.rotation.set(rad(m.rot[0]), rad(m.rot[1]) * mir, rad(m.rot[2]) * mir);
        if (m.scale) obj.scale.set(...m.scale);
      }
      obj.traverse(o => { if (o.isMesh) { o.userData.cid = c.id; } });
      root.add(obj);
      const home = obj.position.clone();
      let dir;
      if (m.explode) dir = new THREE.Vector3(m.explode[0] * (mir < 0 && m.mirror ? -1 : 1), m.explode[1], m.explode[2]);
      else if (obj.userData.absolute) dir = new THREE.Vector3();
      else {
        const v = new THREE.Vector3(...p).sub(centre); v.y *= 0.5;
        dir = v.lengthSq() < 1e-6 ? new THREE.Vector3(0, 0, 0.1) : v.normalize().multiplyScalar(m.layer === 'armor' ? 0.22 : 0.12);
        if (m.region === 'back') dir.z -= 0.18;
      }
      meshes.push({obj, id: c.id, home, dir, region: m.region, layer: m.layer, mat, sub: c.subsystem, label: (m.instance_names || [])[idx]});
    });
  }

  function regionOf(e) {
    if (e.region !== 'multi') return e.region;
    const y = e.home.y, x = Math.abs(e.home.x);
    return y > 1.55 ? 'helmet' : x > 0.2 ? 'arms' : e.home.z < -0.1 ? 'back' : 'torso';
  }
  function vis() {
    const stepIds = st.stepHl ? new Set(S.get(st.stepHl).installs) : null;
    const stepUses = st.stepHl ? new Set(S.get(st.stepHl).uses) : null;
    const phaseIds = st.phase ? new Set(D.components.filter(c => c.phase === st.phase).map(c => c.id)) : null;
    const subIds = st.subHl ? new Set(D.components.filter(c => c.subsystem === st.subHl).map(c => c.id)) : null;
    const focus = stepIds || phaseIds || subIds;
    for (const e of meshes) {
      const b = e.mat.userData.base, m = e.mat;
      let show = !st.hidden[e.id];
      const armorish = e.layer === 'armor';
      if (armorish && st.regionsOff[regionOf(e)]) show = false;
      if (st.mode === 'exterior' && e.layer === 'internal') show = false;
      if (st.mode === 'internal' && armorish && !(focus && focus.has(e.id)) && st.sel !== e.id) show = false;
      let op = 1;
      if (st.mode === 'xray' && armorish) op = 0.14;
      if (e.layer === 'body') op = st.mode === 'exterior' ? 1 : 0.18;
      if (e.id === 'CLG-001') op = st.mode === 'exterior' ? 1 : 0.25;
      m.color.setHex(b.color);
      if (st.bysub && e.layer === 'internal') m.color.set(SUB.get(e.sub).color);
      if (st.bystatus) m.color.set(STATUS_COL[statusOf(e.id)]);
      m.emissive.setHex(b.emissive || 0); m.emissiveIntensity = b.emissiveIntensity ?? 1;
      if (focus) {
        if (focus.has(e.id)) { m.emissive.set(stepIds || phaseIds ? 0xffa000 : SUB.get(st.subHl).color); m.emissiveIntensity = 0.55; op = Math.max(op, 0.95); show = !st.hidden[e.id]; }
        else if (stepUses && stepUses.has(e.id)) { m.emissive.set(0x3fd4ec); m.emissiveIntensity = 0.3; }
        else op = Math.min(op, 0.1);
      }
      if (st.sel === e.id) { m.emissive.set(0x3fd4ec); m.emissiveIntensity = 0.9; op = 1; show = !st.hidden[e.id]; }
      m.opacity = op; m.depthWrite = op > 0.5;
      e.obj.visible = show;
    }
  }
  function layout() {
    const t = st.explode;
    for (const e of meshes) e.obj.position.copy(e.home).addScaledVector(e.dir, t * 2.2);
  }
  const box3 = new THREE.Box3();
  function focus(id) {
    const list = meshes.filter(e => e.id === id && e.obj.visible !== false);
    if (!list.length) return;
    box3.makeEmpty(); list.forEach(e => box3.expandByObject(e.obj));
    const c = box3.getCenter(new THREE.Vector3()), r = Math.max(0.12, box3.getSize(new THREE.Vector3()).length());
    const dirv = cam.position.clone().sub(ctl.target).normalize();
    tween(c, c.clone().addScaledVector(dirv, Math.min(3.5, r * 2.6 + 0.35)));
  }
  let tw = null;
  function tween(target, pos) { tw = {t0: performance.now(), a: ctl.target.clone(), b: target, pa: cam.position.clone(), pb: pos}; }
  function home() { tween(new THREE.Vector3(0, 1.0, 0), new THREE.Vector3(1.6, 1.45, 3.1)); }
  cam.position.set(1.6, 1.45, 3.1); ctl.target.set(0, 1.0, 0);
  function resize() {
    const w = host.clientWidth, h = host.clientHeight; if (!w || !h) return;
    renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix();
  }
  const ro = new ResizeObserver(resize); ro.observe(host);
  const ray = new THREE.Raycaster(), ptr = new THREE.Vector2(); let down = null;
  renderer.domElement.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; });
  renderer.domElement.addEventListener('pointerup', e => {
    if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 5) return;
    const r = renderer.domElement.getBoundingClientRect();
    ptr.set((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1);
    ray.setFromCamera(ptr, cam);
    const hits = ray.intersectObjects(root.children, true).filter(h => h.object.visible && visibleChain(h.object) && h.object.material.opacity > 0.3);
    const hit = hits[0];
    if (hit) location.hash = 'c-' + hit.object.userData.cid; else select(null);
  });
  function visibleChain(o) { while (o) { if (!o.visible) return false; o = o.parent; } return true; }
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  renderer.setAnimationLoop(now => {
    if (tw) { const k = reduce ? 1 : Math.min(1, (now - tw.t0) / 600), s = k * k * (3 - 2 * k); ctl.target.lerpVectors(tw.a, tw.b, s); cam.position.lerpVectors(tw.pa, tw.pb, s); if (k >= 1) tw = null; }
    ctl.update(); renderer.render(scene, cam);
  });
  three = {vis, layout, focus, home, resize};
  resize(); layout(); vis();
  if (st.sel) focus(st.sel);
}

// ---------------------------------------------------------------- boot
function start(saved) {
  if (saved && typeof saved === 'object') Object.assign(st, saved.st || {});
  buildBom(); buildManual(); buildBudget(); refreshStatus(); phaseHint();
  $('#explode').value = Math.round(st.explode * 100);
  $$('.seg button').forEach(x => x.classList.toggle('on', x.dataset.mode === st.mode));
  route();
  init3d().then(() => { if (st.sel) renderPanel(); });
}
window.claude?.hot?.snapshot?.(() => ({st: {mode: st.mode, explode: st.explode, tab: st.tab}}));
window.claude?.hot?.ready ? window.claude.hot.ready(start) : start(window.claude?.hot?.data ?? {});
}
