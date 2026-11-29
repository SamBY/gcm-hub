const $ = s => document.querySelector(s);
const $$ = s => Array.from(document.querySelectorAll(s));
const api = (p, o) => fetch(p, o).then(r => r.json());
const post = (p, b) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b || {}) });

const SRC = { fling: 'FLiNG', community: '社区', cheat_table: '作弊表', xiaoxing: '小幸', gcm: 'GCM', fling_main: 'FLiNG', fling_archive: 'FLiNG' };
const SRC_CLS = { fling: 'fling', community: 'gcm', cheat_table: 'cheat_table', xiaoxing: 'xiaoxing', gcm: 'gcm', fling_main: 'fling', fling_archive: 'fling' };
const TITLES = {
  library: ['修改器库', '已安装的修改器会出现在这里，双击卡片即可启动'],
  catalog: ['在线目录', '实时同步官方公共目录，共 4038 款游戏修改器'],
  updates: ['更新中心', '检查应用版本与目录数据是否为最新'],
  settings: ['设置', '路径与外观偏好']
};

const state = {
  view: 'library', lib: [], libQ: '', gcm: {}, cat: { q: '', src: '', offset: 0, total: 0, loading: false, done: false }
};

function toast(msg, kind = 'ok', ttl = 3200) {
  const el = document.createElement('div');
  el.className = 'toast ' + kind;
  el.textContent = msg;
  $('#toasts').appendChild(el);
  setTimeout(() => { el.classList.add('out'); setTimeout(() => el.remove(), 320); }, ttl);
  return el;
}

function esc(s) {
  return String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
}

function countUp(el, to, suffix) {
  const from = parseInt((el.textContent || '0').replace(/[^\d]/g, ''), 10) || 0;
  const t0 = performance.now(), dur = 700;
  (function tick(t) {
    const k = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - k, 3);
    el.textContent = Math.round(from + (to - from) * e) + (suffix || '');
    if (k < 1) requestAnimationFrame(tick);
  })(t0);
}

/* ---------------- navigation ---------------- */
function movePill(el) {
  const pill = $('.nav-pill');
  if (!pill || !el) return;
  pill.style.transform = 'translateY(' + el.offsetTop + 'px)';
  pill.style.height = el.offsetHeight + 'px';
}

function switchView(v) {
  if (state.view === v) return;
  state.view = v;
  $$('.nav-item').forEach(b => b.classList.toggle('active', b.dataset.view === v));
  movePill($('.nav-item.active'));
  $$('.view').forEach(s => s.classList.remove('active'));
  const view = $('#view-' + v);
  void view.offsetWidth;
  view.classList.add('active');
  $('#pageTitle').textContent = TITLES[v][0];
  $('#pageSub').textContent = TITLES[v][1];
  $('#main').scrollTop = 0;
  if (location.hash !== '#' + v) history.replaceState(null, '', '#' + v);
  if (v === 'catalog' && !$('#catList').children.length) loadCatalog(true);
  if (v === 'updates') checkUpdate();
}

$$('.nav-item').forEach(b => b.addEventListener('click', () => switchView(b.dataset.view)));

/* ---------------- stats ---------------- */
async function loadState() {
  const s = await api('/api/state');
  state.gcm = s.gcm;
  $('#gcmVer').textContent = s.gcm.version || '—';
  $('#statLib').setAttribute('data-v', s.library.count);
  countUp($('#statLib'), s.library.count);
  $('#statSize').textContent = fmtSize(s.library.size);
  countUp($('#statCat'), s.catalog.count);
  state.catalogCount = s.catalog.count;
  $('#setPath').value = s.downloadPath;
  $('#setExe').value = s.gcm.path;
  if ($('#aboutGcm')) $('#aboutGcm').textContent = 'v' + (s.gcm.version || '—');
  if ($('#aboutCat')) $('#aboutCat').textContent = s.catalog.count + ' 款';
  if ($('#aboutLib')) $('#aboutLib').textContent = s.library.count + ' 个';
  return s;
}

function fmtSize(n) {
  if (!n) return '0 B';
  const u = ['B', 'KB', 'MB', 'GB']; let i = 0;
  while (n >= 1024 && i < 3) { n /= 1024; i++; }
  return (i ? n.toFixed(1) : n) + ' ' + u[i];
}

/* ---------------- library ---------------- */
const EMPTY_LIB = '<div class="empty"><div class="glyph"><svg viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><path d="M14 17.5h7M17.5 14v7"/></svg></div>' +
  '<h3>还没有安装任何修改器</h3><p>去「在线目录」挑一款游戏，或直接打开官方 GCM 从官方渠道一键安装。</p>' +
  '<button class="btn primary" data-empty="catalog">前往在线目录</button></div>';

function cardHTML(it, i) {
  const initials = (it.name || '?').replace(/[^\w\u4e00-\u9fff]/g, '').slice(0, 2).toUpperCase() || 'G';
  const srcKey = it.src || '';
  const badge = srcKey ? '<span class="tag ' + (SRC_CLS[srcKey] || '') + '">' + esc(SRC[srcKey] || srcKey) + '</span>' : '';
  return '<article class="card" style="--d:' + Math.min(i * 35, 400) + 'ms" data-path="' + esc(it.path) + '" data-exe="' + esc(it.exe || '') + '">' +
    '<div class="card-top"><div class="avatar">' + esc(initials) + '</div>' +
    '<div class="meta"><h3>' + esc(it.name) + '</h3><p>' + esc(it.zh || (it.kind === 'dir' ? it.files + ' 个文件' : '单文件')) + '</p></div></div>' +
    '<div class="tags">' + badge + '<span class="tag">' + fmtSize(it.size) + '</span>' +
    (it.exe ? '<span class="tag">可执行</span>' : '') + '</div>' +
    '<div class="card-actions">' +
    '<button class="btn primary" data-act="launch">启动</button>' +
    '<button class="btn ghost" data-act="reveal">目录</button>' +
    '<button class="btn danger" data-act="delete">删除</button>' +
    '</div></article>';
}

function renderLib() {
  const q = state.libQ.trim().toLowerCase();
  const items = state.lib.filter(x => !q || (x.name + ' ' + (x.zh || '')).toLowerCase().includes(q));
  const grid = $('#libGrid');
  grid.innerHTML = items.length ? items.map(cardHTML).join('') : EMPTY_LIB;
  $('#statLib').textContent = state.lib.length;
}

async function loadLibrary() {
  const d = await api('/api/library');
  state.lib = d.items || [];
  renderLib();
}

$('#libGrid').addEventListener('click', async e => {
  const empty = e.target.closest('[data-empty]');
  if (empty) {
    if (empty.dataset.empty === 'open_gcm') return post('/api/action', { type: 'open_gcm' });
    return switchView(empty.dataset.empty);
  }
  const btn = e.target.closest('[data-act]');
  const card = e.target.closest('.card');
  if (!btn || !card) return;
  const path = card.dataset.path, act = btn.dataset.act;
  try {
    if (act === 'launch') {
      const target = card.dataset.exe || path;
      await post('/api/action', { type: 'launch', path: target });
      toast('已启动：' + card.querySelector('h3').textContent, 'ok');
    } else if (act === 'reveal') {
      await post('/api/action', { type: 'reveal', path: path });
    } else if (act === 'delete') {
      if (!confirm('确定删除「' + card.querySelector('h3').textContent + '」？此操作不可撤销。')) return;
      await post('/api/action', { type: 'delete', path: path });
      card.style.transition = 'opacity .25s, transform .25s';
      card.style.opacity = 0; card.style.transform = 'scale(.9)';
      setTimeout(loadLibrary, 260);
      toast('已删除', 'ok');
    }
  } catch (err) {
    toast('操作失败：' + (err.message || err), 'err');
  }
});

$('#libGrid').addEventListener('dblclick', e => {
  const card = e.target.closest('.card');
  if (!card) return;
  post('/api/action', { type: 'launch', path: card.dataset.exe || card.dataset.path })
    .then(() => toast('已启动：' + card.querySelector('h3').textContent))
    .catch(err => toast('启动失败：' + err.message, 'err'));
});

$('#libSearch').addEventListener('input', e => { state.libQ = e.target.value; renderLib(); });
$('#libRefresh').addEventListener('click', async () => { await loadLibrary(); await loadState(); toast('已刷新修改器库'); });
$('#libOpenDir').addEventListener('click', () => post('/api/action', { type: 'reveal' }));
$('#openGcm').addEventListener('click', () => { post('/api/action', { type: 'open_gcm' }); toast('正在启动官方 GCM…'); });

/* ---------------- catalog ---------------- */
const CHIPS = [['', '全部'], ['fling', 'FLiNG'], ['community', '社区'], ['cheat_table', '作弊表'], ['xiaoxing', '小幸'], ['gcm', 'GCM']];

function renderChips() {
  $('#chips').innerHTML = CHIPS.map(c =>
    '<button class="chip ' + (state.cat.src === c[0] ? 'on' : '') + '" data-src="' + c[0] + '">' + c[1] + '</button>').join('');
}

function rowHTML(it, i) {
  const srcKey = it.src || '';
  const canInstall = (it.url || '').includes('flingtrainer.com');
  return '<div class="row" style="--d:' + Math.min(i * 18, 300) + 'ms">' +
    '<div class="row-main"><div class="row-title">' + esc(it.name) +
    (it.zh ? '<span class="t-zh">' + esc(it.zh) + '</span>' : '') + '</div>' +
    '<div class="row-sub"><span class="tag ' + (SRC_CLS[srcKey] || '') + '">' + esc(SRC[srcKey] || srcKey) + '</span>' +
    (it.ver ? '<span>v' + esc(it.ver) + '</span>' : '') +
    (it.author ? '<span>' + esc(it.author) + '</span>' : '') + '</div></div>' +
    '<div class="row-actions">' +
    (canInstall ? '<button class="btn primary" data-inst="1" title="从 flingtrainer.com 直接下载并解压到修改器目录">安装</button>'
                : '<button class="btn ghost" data-gcm="1" title="该来源的文件走官方签名下载（S3 签名地址/网盘），只有官方 GCM 有权限，点此打开官方 GCM 安装">官方安装</button>') +
    (it.url ? '<button class="btn ghost" data-page="' + esc(it.url) + '">页面</button>' : '') +
    '<button class="btn ghost" data-copy="' + esc(it.name) + '">复制</button>' +
    '</div></div>';
}

async function loadCatalog(reset) {
  const c = state.cat;
  if (c.loading || (c.done && !reset)) return;
  c.loading = true;
  if (reset) { c.offset = 0; c.done = false; $('#catList').innerHTML = '<div class="sk"></div><div class="sk"></div><div class="sk"></div><div class="sk"></div>'; }
  const qs = '?q=' + encodeURIComponent(c.q) + '&src=' + encodeURIComponent(c.src) + '&offset=' + c.offset + '&limit=60';
  try {
    const d = await api('/api/catalog' + qs);
    c.total = d.total;
    if (reset) $('#catList').innerHTML = '';
    if (!d.items.length && reset) {
      $('#catList').innerHTML = '<div class="empty"><div class="glyph"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg></div><h3>没有找到「' + esc(state.cat.q) + '」</h3><p>换个更短的关键词、试试英文名，或切回「全部」来源。目录共 ' + (state.catalogCount || 4038) + ' 条，也可打开官方 GCM 搜索更多来源。</p><button class="btn ghost" data-empty="open_gcm">打开官方 GCM 搜索</button></div>';
    } else {
      $('#catList').insertAdjacentHTML('beforeend', d.items.map(rowHTML).join(''));
    }
    c.offset += d.items.length;
    c.done = d.items.length < 60;
    $('#catFoot').textContent = c.done ? (c.total ? '共 ' + c.total + ' 条 · 已全部加载' : '') : '继续向下滚动加载更多…';
  } finally { c.loading = false; }
}

$('#chips').addEventListener('click', e => {
  const chip = e.target.closest('.chip');
  if (!chip) return;
  state.cat.src = chip.dataset.src;
  renderChips();
  loadCatalog(true);
});

let searchTimer = null;
$('#catSearch').addEventListener('input', e => {
  clearTimeout(searchTimer);
  const v = e.target.value;
  searchTimer = setTimeout(() => { state.cat.q = v.trim().toLowerCase(); loadCatalog(true); }, 180);
});

$('#catList').addEventListener('click', async e => {
  const em = e.target.closest('[data-empty]');
  if (em) return post('/api/action', { type: em.dataset.empty === 'open_gcm' ? 'open_gcm' : 'reveal' });
  const b = e.target.closest('button');
  if (!b) return;
  if (b.dataset.gcm) {
    const row = b.closest('.row');
    const nm = row ? row.querySelector('.row-title').childNodes[0].textContent.trim() : '';
    if (nm) { try { await navigator.clipboard.writeText(nm); } catch {} }
    await post('/api/action', { type: 'open_gcm' });
    return toast('已复制「' + nm + '」并打开官方 GCM，粘贴到搜索框即可用官方签名通道下载', 'ok', 5600);
  }
  if (b.dataset.page) return post('/api/action', { type: 'open_url', url: b.dataset.page });
  if (b.dataset.copy) {
    try { await navigator.clipboard.writeText(b.dataset.copy); toast('已复制：' + b.dataset.copy); }
    catch { toast('复制失败，请手动选择', 'err'); }
    return;
  }
  if (b.dataset.inst) {
    const row = b.closest('.row');
    const name = row.querySelector('.row-title').childNodes[0].textContent.trim();
    const url = row.querySelector('[data-page]') ? row.querySelector('[data-page]').dataset.page : '';
    b.disabled = true; b.textContent = '安装中…';
    try {
      const r = await post('/api/install', { name: name, url: url });
      trackTask(r.task, name, b);
    } catch (err) { b.disabled = false; b.textContent = '安装'; toast('安装失败：' + err.message, 'err'); }
  }
});

function trackTask(tid, name, btn, kind) {
  const el = document.createElement('div');
  el.className = 'toast ok';
  el.innerHTML = '<div class="lbl">' + (kind === 'app' ? '正在更新' : '正在安装') + ' ' + esc(name) + '</div><div class="prog"><i></i></div>';
  $('#toasts').appendChild(el);
  const bar = el.querySelector('.prog i'), lbl = el.querySelector('.lbl');
  const timer = setInterval(async () => {
    let t;
    try { t = await api('/api/task/' + tid); } catch { return; }
    bar.style.width = (t.pct || 0) + '%';
    lbl.textContent = (t.message || '处理中') + ' · ' + (t.pct || 0) + '%';
    if (t.status === 'done' || t.status === 'error') {
      clearInterval(timer);
      setTimeout(() => { el.classList.add('out'); setTimeout(() => el.remove(), 320); }, 900);
      if (btn) { btn.disabled = false; btn.textContent = '安装'; }
      if (t.status === 'done') {
        if (kind === 'app') { toast('已更新到 v' + name + '，重新打开 GCM Hub 生效', 'ok', 6000); loadState(); checkUpdate(); }
        else { toast('安装完成：' + name, 'ok'); loadLibrary(); loadState(); }
      } else toast('操作失败：' + t.message, 'err', 5000);
    }
  }, 500);
}

/* ---------------- updates ---------------- */
async function checkUpdate() {
  $('#updBadge').textContent = '检查中';
  $('#updBadge').className = 'badge soft';
  try {
    const u = await api('/api/update');
    $('#verCur').textContent = 'v' + (u.current || '?');
    $('#verLatest').textContent = u.latest ? 'v' + u.latest : '—';
    if (u.error) {
      $('#updBadge').textContent = '查询失败';
      $('#updNotes').textContent = '无法连接 GitHub：' + u.error;
    } else if (u.newer) {
      $('#updBadge').textContent = '有新版本';
      $('#updBadge').className = 'badge';
      $('#updNotes').textContent = (u.notes || '（无更新说明）').trim();
    } else {
      $('#updBadge').textContent = '已是最新';
      $('#updBadge').className = 'badge ok';
      $('#updNotes').textContent = '当前版本 v' + u.current + ' 已是最新版本。\n' + (u.notes || '').trim();
    }
    $('#updOpen').onclick = () => post('/api/action', { type: 'open_url', url: u.page || 'https://github.com/dyang886/Game-Cheats-Manager/releases' });
    const bar = $('#updPanel').querySelector('.panel-f');
    let apply = $('#updApply');
    if (u.newer && u.assets && u.assets.length) {
      if (!apply) {
        apply = document.createElement('button');
        apply.id = 'updApply'; apply.className = 'btn primary';
        bar.insertBefore(apply, bar.firstChild);
      }
      apply.disabled = false;
      apply.textContent = '下载并安装 v' + u.latest;
      apply.onclick = () => {
        apply.disabled = true;
        post('/api/app/update', { url: u.assets[0].url, version: u.latest })
          .then(r => trackTask(r.task, u.latest, apply, 'app'))
          .catch(e => { apply.disabled = false; toast('更新失败：' + e.message, 'err'); });
      };
    } else if (apply) apply.remove();
  } catch (e) {
    $('#updBadge').textContent = '查询失败';
  }
}

$('#updCheck').addEventListener('click', checkUpdate);

$('#catRefresh').addEventListener('click', async () => {
  const b = $('#catRefresh');
  b.disabled = true; b.textContent = '刷新中…';
  try {
    const r = await post('/api/catalog/refresh');
    $('#catCount').textContent = r.count;
    $('#catTime').textContent = new Date(r.updated * 1000).toLocaleString('zh-CN');
    toast('目录已更新，共 ' + r.count + ' 条');
    state.cat.done = false; state.cat.offset = 0;
    $('#catList').innerHTML = '';
    await loadState();
  } catch (e) { toast('刷新失败：' + e.message, 'err'); }
  b.disabled = false; b.textContent = '刷新目录';
});

/* ---------------- settings ---------------- */
$$('.sw').forEach(sw => sw.addEventListener('click', () => {
  $$('.sw').forEach(x => x.classList.remove('on'));
  sw.classList.add('on');
  document.documentElement.style.setProperty('--accent', sw.dataset.a);
  localStorage.setItem('accent', sw.dataset.a);
}));

$('#fxToggle').addEventListener('click', e => {
  const on = e.currentTarget.classList.toggle('on');
  document.body.classList.toggle('fx-off', !on);
  localStorage.setItem('fx', on ? '1' : '0');
});

$('#setReveal').addEventListener('click', () => post('/api/action', { type: 'reveal' }));

/* ---------------- init ---------------- */
document.addEventListener('keydown', e => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault(); switchView('catalog'); $('#catSearch').focus(); $('#catSearch').select();
  }
  if (e.key === 'Escape' && document.activeElement) document.activeElement.blur();
});

$('#main').addEventListener('scroll', () => {
  if (state.view !== 'catalog') return;
  const m = $('#main');
  if (m.scrollTop + m.clientHeight > m.scrollHeight - 400) loadCatalog(false);
});

(async function init() {
  const savedA = localStorage.getItem('accent');
  if (savedA) { document.documentElement.style.setProperty('--accent', savedA); $$('.sw').forEach(x => x.classList.toggle('on', x.dataset.a === savedA)); }
  if (localStorage.getItem('fx') === '0') { document.body.classList.add('fx-off'); $('#fxToggle').classList.remove('on'); }
  renderChips();
  await loadState();
  await loadLibrary();
  movePill($('.nav-item.active'));
  const s = await api('/api/state');
  $('#catCount').textContent = s.catalog.count;
  if (s.catalog.updated) $('#catTime').textContent = new Date(s.catalog.updated * 1000).toLocaleString('zh-CN');
  const hash = (location.hash || '').slice(1);
  const parts = hash.split('?');
  const startView = parts[0];
  if (parts[1]) {
    const q = new URLSearchParams(parts[1]).get('q');
    if (q) { $('#catSearch').value = q; state.cat.q = q.trim().toLowerCase(); }
  }
  if (startView && TITLES[startView] && startView !== 'library') switchView(startView);
  if (state.cat.q) { switchView('catalog'); loadCatalog(true); }
  else { $('#pageTitle').textContent = TITLES.library[0]; $('#pageSub').textContent = TITLES.library[1]; }
})();

window.addEventListener('resize', () => movePill($('.nav-item.active')));

