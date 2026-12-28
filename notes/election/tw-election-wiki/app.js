(() => {
  'use strict';

  const SVGNS = 'http://www.w3.org/2000/svg';
  const PARTY_COLORS = {
    '中國國民黨': '#4c8bf5', '民主進步黨': '#40c057', '台灣民眾黨': '#20c997',
    '親民黨': '#fd7e14', '新黨': '#fab005', '時代力量': '#ffd43b',
    '台灣團結聯盟': '#3bc9db', '台灣基進': '#ae3ec9', '綠黨': '#74b816',
    '社會民主黨': '#f06595', '無黨團結聯盟': '#adb5bd', '小民參政歐巴桑聯盟': '#ff8787',
    '無黨籍': '#8d96a5'
  };
  const BUCKET_META = {
    KMT: { name: '國民黨', color: '#4c8bf5' },
    DPP: { name: '民進黨', color: '#40c057' },
    TPP: { name: '民眾黨', color: '#20c997' },
    PFP: { name: '親民黨', color: '#fd7e14' },
    NP:  { name: '新黨',   color: '#fab005' },
    NPP: { name: '時力',   color: '#ffd43b' },
    TSU: { name: '台聯',   color: '#3bc9db' },
    IND: { name: '無黨籍', color: '#8d96a5' },
    OTH: { name: '其他',   color: '#9775fa' }
  };

  const hashHue = s => { let h = 0; for (const ch of String(s || '')) h = (h * 31 + ch.codePointAt(0)) % 360; return h; };
  const pcol = p => PARTY_COLORS[p] || `hsl(${hashHue(p)},55%,58%)`;
  const fmt = n => n == null ? '—' : Number(n).toLocaleString('en-US');
  const normSearch = s => String(s || '').toLowerCase().replace(/臺/g, '台').trim();
  const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const el = (t, a = {}, txt = null) => {
    const n = document.createElementNS(SVGNS, t);
    for (const [k, v] of Object.entries(a)) n.setAttribute(k, v);
    if (txt !== null) n.textContent = txt;
    return n;
  };
  const lsGet = (k, def) => { try { return localStorage.getItem(k) || def; } catch { return def; } };
  const lsSet = (k, v) => { try { localStorage.setItem(k, v); } catch {} };

  const isMobile = () => window.innerWidth <= 960;
  const tip = document.getElementById('tip');
  document.addEventListener('touchstart', e => {
    if (tip.style.display === 'block' && !e.target.closest('svg')) tip.style.display = 'none';
  }, { passive: true });
  function bindTip(node, htmlFn) {
    node.style.cursor = 'pointer';
    node.addEventListener('mouseenter', e => { tip.innerHTML = htmlFn(); tip.style.display = 'block'; moveTip(e); });
    node.addEventListener('mousemove', moveTip);
    node.addEventListener('mouseleave', () => { tip.style.display = 'none'; });
  }
  function moveTip(e) {
    const pad = 12;
    const tw = Math.min(310, Math.max(180, tip.offsetWidth || 260));
    const th = Math.max(80, tip.offsetHeight || 120);
    let x = e.clientX + pad, y = e.clientY + pad;
    if (x + tw + pad > window.innerWidth) x = e.clientX - tw - pad;
    if (y + th + pad > window.innerHeight) y = e.clientY - th - pad;
    x = Math.max(10, Math.min(x, window.innerWidth - tw - 10));
    y = Math.max(10, Math.min(y, window.innerHeight - th - 10));
    tip.style.left = x + 'px'; tip.style.top = y + 'px';
  }
  function sizeSvg(boxId, svgId, minW = 240, minH = 180) {
    const box = document.getElementById(boxId);
    const svg = document.getElementById(svgId);
    const cw = Math.floor(box.clientWidth || 0);
    const ch = Math.floor(box.clientHeight || 0);
    const W = Math.max(isMobile() ? 240 : minW, cw || minW);
    const H = Math.max(minH, ch || minH);
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    svg.innerHTML = '';
    return { svg, W, H };
  }

  // ===== Data Stores (Lazy + Cached) =====
  let INDEX = null, OFFICE_MAP = {}, REGION_MAP = {};
  let PEOPLE_RAW = null, PEOPLE_MAP = new Map();
  let TRENDS = null, RANKINGS = null, TW_MAP = null;
  const SHARD_CACHE = new Map();
  const UNIT_TREND_CACHE = new Map();

  async function fetchJson(path) {
    const res = await fetch(`./data/${path}`, { cache: 'no-cache' });
    if (!res.ok) throw new Error(`HTTP ${res.status}: ${path}`);
    return res.json();
  }
  async function loadShard(sid) {
    if (SHARD_CACHE.has(sid)) return SHARD_CACHE.get(sid);
    const data = await fetchJson(`races/${sid}.json`);
    SHARD_CACHE.set(sid, data);
    return data;
  }
  async function loadUnitTrends(geoId) {
    if (!geoId || geoId === 'national' || geoId === 'taiwan_prov') return null;
    if (UNIT_TREND_CACHE.has(geoId)) return UNIT_TREND_CACHE.get(geoId);
    try {
      const data = await fetchJson(`unit_trends/${geoId}.json`);
      UNIT_TREND_CACHE.set(geoId, data);
      return data;
    } catch {
      return null;
    }
  }
  async function ensurePeople() {
    if (PEOPLE_RAW) return PEOPLE_RAW;
    PEOPLE_RAW = await fetchJson('people.json');
    PEOPLE_MAP = new Map();
    PEOPLE_RAW.items.forEach(item => PEOPLE_MAP.set(item[0], item));
    return PEOPLE_RAW;
  }
  async function ensureTrends() { if (!TRENDS) TRENDS = await fetchJson('trends.json'); return TRENDS; }
  async function ensureRankings() { if (!RANKINGS) RANKINGS = await fetchJson('rankings.json'); return RANKINGS; }
  async function ensureTwMap() { if (!TW_MAP) TW_MAP = await fetchJson('tw_map.json'); return TW_MAP; }

  // ===== Browser History Manager (Back / Forward + ↩ 上一步) =====
  let activeView = 'scorecard';
  const viewInited = {};
  let isRestoring = false;
  const navTrail = [];
  let navIdx = -1;

  function stateSig(st) {
    if (!st) return '';
    return `${st.hash}|${st.mapGeo || ''}`;
  }
  function syncBackBtn() {
    const btn = document.getElementById('btnBack');
    if (!btn) return;
    const prev = navIdx > 0 ? navTrail[navIdx - 1] : null;
    btn.disabled = !prev;
    btn.title = prev ? `回到上一步：${prev.label}（也可用瀏覽器返回鍵）` : '尚無上一步';
  }
  function recordNav(st, mode = 'push') {
    if (!st || isRestoring) return;
    document.title = st.label ? `${st.label} · 台灣選舉百科` : '台灣選舉百科（1994–2026）';
    const cur = navIdx >= 0 ? navTrail[navIdx] : null;
    if (mode === 'replace' || navIdx < 0 || (cur && stateSig(cur) === stateSig(st))) {
      const idx = Math.max(0, navIdx);
      navTrail[idx] = st;
      navIdx = idx;
      try { history.replaceState({ ...st, _idx: idx }, '', st.hash); } catch {}
    } else {
      navTrail.splice(navIdx + 1);
      navIdx = navTrail.length;
      navTrail.push(st);
      try { history.pushState({ ...st, _idx: navIdx }, '', st.hash); } catch {}
    }
    syncBackBtn();
  }
  document.getElementById('btnBack').onclick = () => { if (navIdx > 0) history.back(); };

  function buildScorecardState() {
    if (!scCurrentContest || !scCurrentSid) return { view: 'scorecard', hash: '#scorecard', label: '成績單與地圖' };
    const c = scCurrentContest;
    const isNat = (c.office === 'president' || c.office === 'leg_party' || c.geo_id === 'national' || c.geo_id === 'taiwan_prov');
    const drilled = (isNat && c.sub_towns && scMapFocusGeo && c.sub_towns[scMapFocusGeo]) ? scMapFocusGeo : '';
    const offShort = OFFICE_MAP[c.office]?.short || c.office;
    const drillLbl = drilled ? `（${REGION_MAP[drilled]?.name || drilled}）` : '';
    const label = `${c.year} ${c.area_raw}${drillLbl}·${offShort}`;
    const hash = drilled
      ? `#scorecard/${encodeURIComponent(scCurrentSid)}/${encodeURIComponent(c.cid)}/${encodeURIComponent(drilled)}`
      : `#scorecard/${encodeURIComponent(scCurrentSid)}/${encodeURIComponent(c.cid)}`;
    return {
      view: 'scorecard', sid: scCurrentSid, cid: c.cid,
      scOffice, scYear, scRegion, mapGeo: drilled,
      hash, label
    };
  }
  function buildPersonState() {
    const nm = pplCurrent ? pplCurrent[0] : '';
    return {
      view: 'person', name: nm,
      hash: nm ? `#person/${encodeURIComponent(nm)}` : '#person',
      label: nm ? `${nm} · 人物履歷` : '人物履歷'
    };
  }
  function buildTrendState() {
    const g = document.getElementById('trRegionA')?.value || 'national';
    const o = document.getElementById('trOfficeA')?.value || 'president';
    const u = document.getElementById('trUnitA')?.value || '';
    const regName = REGION_MAP[g]?.name || g;
    const offName = OFFICE_MAP[o]?.short || o;
    const uObj = u ? trCurUnits.find(x => x.id === u) : null;
    const uLbl = uObj ? ` ${uObj.label.split('（')[0]}` : '';
    const hash = u
      ? `#trend/${encodeURIComponent(g)}/${encodeURIComponent(o)}/${encodeURIComponent(u)}`
      : `#trend/${encodeURIComponent(g)}/${encodeURIComponent(o)}`;
    return { view: 'trend', geo: g, office: o, unitId: u, hash, label: `${regName}${uLbl}·${offName}趨勢` };
  }
  function buildRankingState() {
    const names = { closest: '最驚險當選', highest_share: '最高得票率', turnout_hi: '最高投票率', turnout_lo: '最低投票率', veterans: '參選常勝軍', switchers: '跨黨參選' };
    return {
      view: 'ranking', kind: rkKind,
      rkRegion: document.getElementById('rkRegion')?.value || '',
      rkOffice: document.getElementById('rkOffice')?.value || '',
      rkYearMin: document.getElementById('rkYearMin')?.value || '0',
      hash: `#ranking/${encodeURIComponent(rkKind)}`,
      label: `全庫排行·${names[rkKind] || rkKind}`
    };
  }

  async function restoreAppState(st) {
    if (!st || !st.view) return;
    isRestoring = true;
    try {
      if (typeof st._idx === 'number' && st._idx >= 0) {
        navIdx = st._idx;
        navTrail[navIdx] = st;
      }
      document.title = st.label ? `${st.label} · 台灣選舉百科` : '台灣選舉百科（1994–2026）';

      if (st.view === 'scorecard') {
        await switchView('scorecard', false, true);
        if (st.scOffice !== undefined) {
          scOffice = st.scOffice; scYear = st.scYear || ''; scRegion = st.scRegion || '';
          syncScControls(); renderScList();
        }
        if (st.mapGeo !== undefined) {
          scMapFocusGeo = st.mapGeo;
          lsSet('tw_wiki_map_geo', scMapFocusGeo);
        }
        if (st.sid && st.cid) await openContest(st.sid, st.cid, 'none');
      } else if (st.view === 'person') {
        await switchView('person', false, true);
        await ensurePeople();
        if (st.name) {
          const hit = PEOPLE_MAP.get(st.name);
          if (hit) selectPerson(hit, 'none');
        }
      } else if (st.view === 'trend') {
        await switchView('trend', false, true);
        await ensureTrends();
        document.getElementById('trRegionA').value = TRENDS[st.geo] ? st.geo : 'national';
        document.getElementById('trOfficeA').value = st.office || 'president';
        await refreshTrUnits(st.unitId || '');
        renderTrend();
      } else if (st.view === 'ranking') {
        await switchView('ranking', false, true);
        if (st.kind) {
          rkKind = st.kind;
          document.querySelectorAll('#rkKindSeg button').forEach(x => x.classList.toggle('on', x.dataset.k === rkKind));
          const isPpl = (rkKind === 'veterans' || rkKind === 'switchers');
          document.getElementById('rkOffice').style.display = isPpl ? 'none' : 'inline-block';
          document.getElementById('rkYearMin').style.display = isPpl ? 'none' : 'inline-block';
        }
        if (st.rkRegion !== undefined) document.getElementById('rkRegion').value = st.rkRegion;
        if (st.rkOffice !== undefined) document.getElementById('rkOffice').value = st.rkOffice;
        if (st.rkYearMin !== undefined) document.getElementById('rkYearMin').value = st.rkYearMin;
        renderRankings();
      }
    } finally {
      isRestoring = false;
      syncBackBtn();
    }
  }

  window.addEventListener('popstate', e => {
    if (e.state && e.state.view) {
      restoreAppState(e.state);
    } else {
      // Fallback: parse hash if user edited URL directly
      const h = parseHashToState(location.hash);
      if (h) restoreAppState(h);
    }
  });

  async function switchView(v, record = true, skipDefault = false) {
    activeView = v;
    document.querySelectorAll('.nav-tab').forEach(b => b.classList.toggle('on', b.dataset.view === v));
    document.querySelectorAll('.view').forEach(sec => sec.classList.toggle('on', sec.id === `view-${v}`));
    if (!viewInited[v]) {
      viewInited[v] = true;
      if (v === 'scorecard') await initScorecard(skipDefault);
      if (v === 'person') await initPersonView(skipDefault);
      if (v === 'trend') await initTrendView(skipDefault);
      if (v === 'ranking') await initRankingView(skipDefault);
      if (record) {
        if (v === 'scorecard') recordNav(buildScorecardState());
        if (v === 'person') recordNav(buildPersonState());
        if (v === 'trend') recordNav(buildTrendState());
        if (v === 'ranking') recordNav(buildRankingState());
      }
    } else {
      requestAnimationFrame(rerenderCharts);
      if (record) {
        if (v === 'scorecard') recordNav(buildScorecardState());
        if (v === 'person') recordNav(buildPersonState());
        if (v === 'trend') recordNav(buildTrendState());
        if (v === 'ranking') recordNav(buildRankingState());
      }
    }
  }
  document.querySelectorAll('.nav-tab').forEach(b => b.onclick = () => switchView(b.dataset.view, true));

  function rerenderCharts() {
    if (activeView === 'scorecard' && scCurrentContest && getEffectiveScMode(scCurrentContest) !== 'map') renderScorecardChart();
    if (activeView === 'person' && pplCurrent) renderPersonChart(pplCurrent);
    if (activeView === 'trend' && TRENDS) renderTrend();
  }
  let rTimer = null;
  window.addEventListener('resize', () => { clearTimeout(rTimer); rTimer = setTimeout(rerenderCharts, 90); });

  // ===== Global Omni Search =====
  const omniInput = document.getElementById('omniInput');
  const omniDrop = document.getElementById('omniDrop');

  document.addEventListener('keydown', e => {
    if ((e.key === '/' && document.activeElement.tagName !== 'INPUT') || (e.ctrlKey && e.key.toLowerCase() === 'k')) {
      e.preventDefault(); omniInput.focus(); omniInput.select();
    } else if (e.key === 'Escape') {
      omniDrop.classList.remove('open'); omniInput.blur();
    }
  });
  document.addEventListener('click', e => { if (!e.target.closest('.omni-wrap')) omniDrop.classList.remove('open'); });

  omniInput.addEventListener('input', () => {
    const raw = omniInput.value.trim();
    if (!raw) { omniDrop.classList.remove('open'); return; }
    const tokens = normSearch(raw).split(/\s+/).filter(Boolean);
    const html = [];

    const regHits = INDEX.regions.filter(r => tokens.every(t => normSearch(r.name + ' ' + r.reform_note).includes(t))).slice(0, 4);
    if (regHits.length) {
      html.push('<div class="omni-sec">地區趨勢</div>');
      regHits.forEach(r => html.push(`<div class="omni-item" data-act="region" data-id="${esc(r.id)}"><b>${esc(r.name)}</b><small>查看 32 年趨勢 →</small></div>`));
    }
    if (PEOPLE_RAW) {
      const pHits = PEOPLE_RAW.items.filter(p => tokens.every(t => normSearch(p[0]).includes(t))).slice(0, 8);
      if (pHits.length) {
        html.push('<div class="omni-sec">人物參選履歷</div>');
        pHits.forEach(p => {
          const pName = PEOPLE_RAW.p_lut[p[3][0]] || '';
          html.push(`<div class="omni-item" data-act="person" data-name="${esc(p[0])}"><span><span class="dot" style="background:${pcol(pName)}"></span><b>${esc(p[0])}</b></span><small>${p[2]}/${p[1]} 勝</small></div>`);
        });
      }
    }
    const cHits = INDEX.contests.filter(c => {
      const hay = normSearch(`${c[3]} ${OFFICE_MAP[c[2]]?.name || ''} ${REGION_MAP[c[4]]?.name || ''} ${c[5]} ${c[6]} ${c[12]}`);
      return tokens.every(t => hay.includes(t));
    }).slice(0, 12);
    if (cHits.length) {
      html.push('<div class="omni-sec">選舉成績單</div>');
      cHits.forEach(c => html.push(`<div class="omni-item" data-act="contest" data-sid="${esc(c[0])}" data-cid="${esc(c[1])}"><span><b>${c[3]} ${esc(c[5])}</b> <span class="badge b-off">${esc(OFFICE_MAP[c[2]]?.short || c[2])}</span></span><small>${esc(c[6])}</small></div>`));
    }

    omniDrop.innerHTML = html.length ? html.join('') : '<div class="omni-item" style="color:var(--dim)">無符合結果</div>';
    omniDrop.classList.add('open');
    omniDrop.querySelectorAll('.omni-item[data-act]').forEach(node => {
      node.onclick = () => {
        omniDrop.classList.remove('open');
        const act = node.dataset.act;
        if (act === 'region') jumpToTrend(node.dataset.id, 'mayor');
        if (act === 'person') jumpToPerson(node.dataset.name);
        if (act === 'contest') jumpToContest(node.dataset.sid, node.dataset.cid);
      };
    });
  });

  // ===== Cross-View Jumps =====
  async function jumpToContest(sid, cid, navMode = 'push', mapGeoOverride) {
    await switchView('scorecard', false, true);
    const meta = INDEX.contests.find(c => c[0] === sid && c[1] === cid);
    if (meta) {
      scOffice = meta[2]; scYear = String(meta[3]); scRegion = ''; scFilter = '';
      document.getElementById('scFilterInput').value = '';
      syncScControls(); renderScList();
    }
    if (mapGeoOverride !== undefined) {
      scMapFocusGeo = mapGeoOverride;
      lsSet('tw_wiki_map_geo', scMapFocusGeo);
    }
    await openContest(sid, cid, navMode);
  }

  async function jumpToPerson(name, navMode = 'push') {
    await switchView('person', false, true);
    await ensurePeople();
    const clean = name.trim();
    document.getElementById('pplSearch').value = clean;
    pplQuery = clean; pplFilter = 'all';
    document.querySelectorAll('#pplFilter button').forEach(b => b.classList.toggle('on', b.dataset.f === 'all'));
    renderPeopleList();
    const hit = PEOPLE_MAP.get(clean) || PEOPLE_RAW.items.find(p => normSearch(p[0]).includes(normSearch(clean)));
    if (hit) selectPerson(hit, navMode);
  }

  async function jumpToTrend(geoId, office = 'mayor', unitId = '', navMode = 'push') {
    await switchView('trend', false, true);
    await ensureTrends();
    const g = TRENDS[geoId] ? geoId : 'national';
    document.getElementById('trRegionA').value = g;
    syncTrOfficeOptions(office);
    await refreshTrUnits(unitId);
    renderTrend();
    if (navMode !== 'none') recordNav(buildTrendState(), navMode);
  }

  // =========================================================================
  // VIEW 1: 扁平三欄（左目錄｜中表格｜右視覺）＋ 持久視圖記憶
  // =========================================================================
  let scOffice = 'president', scYear = '', scRegion = '', scFilter = '';
  let scCurrentContest = null, scCurrentSid = '';
  let scPrefMode = lsGet('tw_wiki_viz', 'map'); // 'donut' | 'bar' | 'map' (remembered!)
  let scMapFocusGeo = lsGet('tw_wiki_map_geo', ''); // '' = 全台 22 縣市, or geo_id e.g. 'taoyuan'
  let scChartGroup = lsGet('tw_wiki_grp', 'auto'); // 'auto' | 'cand' | 'party'
  let scCandSort = { k: 'votes', asc: false };
  let scSubSort = { k: 'valid', asc: false };

  // ── 勝負地圖適用資格（主次分層：嚴防複數選區／單區選區出現看不懂的畫面） ──
  function getMapEligibility(c) {
    if (!c) return { ok: false, reason: '', isPartial: false };
    if (c.uncontested) return { ok: false, reason: '同額競選無對手勝負差，不適用勝負地圖', isPartial: false };
    if (c.office === 'president' || c.office === 'leg_party' || (c.office === 'historic' && c.scope === '省長')) {
      const ok = !!(c.sub_areas && c.sub_areas.length >= 2);
      return { ok, reason: ok ? '' : '此場次無分區資料', isPartial: false };
    }
    if (c.office === 'mayor') {
      const ok = !!(c.sub_areas && c.sub_areas.length >= 2);
      return { ok, reason: ok ? '' : '此場次無鄉鎮分區資料', isPartial: false };
    }
    if (c.office === 'council') {
      return { ok: false, reason: '議員為複數選區（同黨多人分票），請看左側名單與右側政黨占比圖', isPartial: false };
    }
    if (c.office === 'town') {
      return { ok: false, reason: '鄉鎮市長無更細村里地圖，請看左表與占比圖', isPartial: false };
    }
    if (c.office === 'historic' || c.seats > 1) {
      return { ok: false, reason: '複數選區（多席次）不適用單一勝負版圖，請看政黨占比圖', isPartial: false };
    }
    // 單席次區域立委 / 單席次補選：僅跨 >=3 個行政區時開啟，並自動裁切聚焦本選區
    const nSub = (c.sub_areas || []).length;
    if (nSub >= 3) return { ok: true, reason: '', isPartial: true };
    return { ok: false, reason: '本選區僅涵蓋 1–2 個行政區，直接看左表與占比圖更清晰', isPartial: false };
  }

  function getEffectiveScMode(c) {
    if (scPrefMode === 'map' && !getMapEligibility(c).ok) return 'donut';
    return scPrefMode;
  }

  // ── 候選人 / 政黨彙總 呈現主次：單席次不顯多餘切換；複數選區環形圖鎖定政黨彙總 ──
  function getChartGroupPolicy(c, mode) {
    if (!c) return { group: 'cand', showToggle: false, note: '' };
    const isPartyList = c.office === 'leg_party' || (c.office === 'historic' && c.scope === '任務型國代');
    if (isPartyList) return { group: 'party', showToggle: false, note: '政黨票' };
    const isMulti = c.seats > 1 || c.n_cands > 8;
    if (!isMulti) return { group: 'cand', showToggle: false, note: '' };
    if (mode === 'donut') return { group: 'party', showToggle: false, note: '複數選區·政黨合計' };
    const grp = scChartGroup === 'cand' ? 'cand' : 'party';
    return { group: grp, showToggle: true, note: '' };
  }

  function getEffectiveGroup(c) {
    return getChartGroupPolicy(c, getEffectiveScMode(c)).group;
  }

  // 勝負深淺色階：平手(0pp) -> 幾乎純白 #f4f6f9；領先越多 -> 顏色越深越飽和 (45pp+ 最深)
  const TIE_RGB = [244, 246, 249];
  const PARTY_RAMPS = {
    '中國國民黨':   [[116, 170, 255], [14, 66, 178]],
    '民主進步黨':   [[98, 204, 122],  [10, 110, 42]],
    '台灣民眾黨':   [[78, 212, 192],  [8, 112, 98]],
    '親民黨':       [[255, 166, 88],  [172, 62, 0]],
    '新黨':         [[255, 216, 88],  [176, 118, 0]],
    '時代力量':     [[255, 222, 98],  [176, 124, 0]],
    '台灣團結聯盟': [[92, 210, 224],  [12, 114, 134]],
    '台灣基進':     [[194, 118, 216], [108, 28, 136]],
    '綠黨':         [[148, 212, 74],  [62, 114, 14]],
    '社會民主黨':   [[245, 132, 172], [156, 30, 78]],
    '無黨籍':       [[174, 182, 194], [68, 76, 90]],
  };
  function hslToRgb(h, s, l) {
    s /= 100; l /= 100;
    const k = n => (n + h / 30) % 12;
    const a = s * Math.min(l, 1 - l);
    const f = n => Math.round(255 * (l - a * Math.max(-1, Math.min(k(n) - 3, Math.min(9 - k(n), 1)))));
    return [f(0), f(8), f(4)];
  }
  function mixRgb(a, b, t) {
    return `rgb(${Math.round(a[0] + (b[0] - a[0]) * t)},${Math.round(a[1] + (b[1] - a[1]) * t)},${Math.round(a[2] + (b[2] - a[2]) * t)})`;
  }
  function marginColor(party, margin) {
    const v = Math.max(0, Math.abs(Number(margin) || 0));
    const t = Math.min(1, Math.pow(v / 45, 0.78));
    let ramp = PARTY_RAMPS[party];
    if (!ramp) {
      const h = hashHue(party);
      ramp = [hslToRgb(h, 66, 65), hslToRgb(h, 76, 28)];
    }
    const [mid, deep] = ramp;
    if (t <= 0.42) return mixRgb(TIE_RGB, mid, t / 0.42);
    return mixRgb(mid, deep, (t - 0.42) / 0.58);
  }
  const HIST_TOWN_ALIAS = { '三民鄉': '那瑪夏區', '三地鄉': '三地門鄉' };
  function normTownName(name) {
    const clean = String(name || '').trim().replace(/臺/g, '台');
    return HIST_TOWN_ALIAS[clean] || clean;
  }
  function normTownStem(name) {
    const n = normTownName(name);
    return n.length > 2 ? n.replace(/[鄉鎮市區]$/, '') : n;
  }

  async function initScorecard(silent = false) {
    const oSel = document.getElementById('scOfficeSel');
    oSel.innerHTML = '';
    [{ id: 'all', name: '全部職級' }, ...INDEX.offices].forEach(o => oSel.appendChild(new Option(o.name, o.id)));
    oSel.value = scOffice;
    oSel.onchange = () => {
      scOffice = oSel.value; scYear = ''; scRegion = '';
      syncScControls(); renderScList();
      const first = getFilteredContests()[0];
      if (first) openContest(first[0], first[1], 'push');
    };

    const rSel = document.getElementById('scRegionSel');
    INDEX.regions.forEach(r => rSel.appendChild(new Option(r.name, r.id)));
    rSel.onchange = () => { scRegion = rSel.value; renderScList(); };
    document.getElementById('scYearSel').onchange = e => { scYear = e.target.value; renderScList(); };
    document.getElementById('scFilterInput').oninput = e => { scFilter = e.target.value; renderScList(); };

    // Single flat 3-way switcher with localStorage memory
    document.querySelectorAll('#scVizMode button').forEach(b => {
      b.onclick = () => {
        if (b.disabled) return;
        scPrefMode = b.dataset.m;
        lsSet('tw_wiki_viz', scPrefMode);
        syncScVizButtons();
        renderScorecardBody();
      };
    });

    syncScControls();
    renderScList();
    if (!scCurrentContest && !silent) {
      const first = getFilteredContests()[0];
      if (first) await openContest(first[0], first[1], 'none');
    }
  }

  function syncScControls() {
    document.getElementById('scOfficeSel').value = scOffice;
    const ySel = document.getElementById('scYearSel');
    const years = [...new Set(INDEX.contests.filter(c => scOffice === 'all' || c[2] === scOffice).map(c => c[3]))].sort((a, b) => b - a);
    ySel.innerHTML = '<option value="">全部年份</option>';
    years.forEach(y => ySel.appendChild(new Option(`${y} 年`, String(y))));
    if (scYear && !years.includes(Number(scYear))) scYear = '';
    ySel.value = scYear;

    const rSel = document.getElementById('scRegionSel');
    const isNatOnly = (scOffice === 'president' || scOffice === 'leg_party');
    if (isNatOnly) {
      scRegion = '';
      rSel.innerHTML = '<option value="">全國單場（看地圖下鑽縣市）</option>';
      rSel.value = '';
      rSel.disabled = true;
      rSel.title = '總統與政黨票為全國單一場次，請從右側勝負地圖點擊各縣市展開';
    } else {
      rSel.disabled = false;
      rSel.title = '按縣市篩選';
      const availGeos = new Set(INDEX.contests.filter(c => scOffice === 'all' || c[2] === scOffice).map(c => c[4]));
      rSel.innerHTML = '<option value="">全部縣市</option>';
      INDEX.regions.filter(r => availGeos.has(r.id)).forEach(r => rSel.appendChild(new Option(r.name, r.id)));
      if (scRegion && !availGeos.has(scRegion)) scRegion = '';
      rSel.value = scRegion;
    }
  }

  function syncScVizButtons() {
    const c = scCurrentContest;
    const elig = getMapEligibility(c);
    const eff = getEffectiveScMode(c);
    document.querySelectorAll('#scVizMode button').forEach(b => {
      const isMap = b.dataset.m === 'map';
      b.disabled = isMap && !elig.ok;
      b.title = (isMap && !elig.ok) ? `${elig.reason}（偏好仍已記憶，切回總統／縣市長自動恢復地圖）` : '';
      b.classList.toggle('on', b.dataset.m === eff);
    });
  }

  function getFilteredContests() {
    const q = normSearch(scFilter);
    return INDEX.contests.filter(c => {
      if (scOffice !== 'all' && c[2] !== scOffice) return false;
      if (scYear && String(c[3]) !== scYear) return false;
      if (scRegion && c[4] !== scRegion) return false;
      if (q && !normSearch(`${c[3]} ${c[5]} ${c[6]} ${c[7]} ${c[12]}`).includes(q)) return false;
      return true;
    });
  }

  function renderScList() {
    const list = getFilteredContests();
    document.getElementById('scCount').textContent = `${fmt(list.length)} 場`;
    const box = document.getElementById('scList');
    const maxShow = 240;
    box.innerHTML = list.slice(0, maxShow).map(c => {
      const isOn = scCurrentContest && scCurrentContest.cid === c[1];
      return `
        <div class="list-item${isOn ? ' on' : ''}" data-sid="${esc(c[0])}" data-cid="${esc(c[1])}">
          <div class="list-row1">
            <b>${c[3]} ${esc(c[5])}</b>
            <span class="badge b-off">${esc(OFFICE_MAP[c[2]]?.short || c[2])}</span>
          </div>
          <div class="list-row2">
            <span><span class="dot" style="background:${pcol(c[7])}"></span>${esc(c[6])} (${c[8]}%)</span>
            <span>${c[9] != null ? c[9] + '%' : c[10] + '人'}</span>
          </div>
        </div>`;
    }).join('') + (list.length > maxShow ? `<div style="padding:8px;text-align:center;color:var(--dim);font-size:11px">顯示前 ${maxShow} 筆（共 ${fmt(list.length)} 筆）</div>` : '');

    box.querySelectorAll('.list-item').forEach(node => {
      node.onclick = async () => {
        await openContest(node.dataset.sid, node.dataset.cid);
        if (isMobile()) document.getElementById('scTitle')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      };
    });
  }

  async function openContest(sid, cid, navMode = 'push') {
    try {
      const shard = await loadShard(sid);
      const contest = shard.find(x => x.cid === cid) || shard[0];
      if (!contest) return;
      scCurrentSid = sid;
      scCurrentContest = contest;
      scCandSort = { k: 'votes', asc: false };
      // Notice: DO NOT reset scPrefMode! User's map/donut/bar choice stays remembered!
      document.querySelectorAll('#scList .list-item').forEach(n => n.classList.toggle('on', n.dataset.cid === contest.cid));
      renderScorecardHeader();
      syncScVizButtons();
      await renderScorecardBody();
      if (navMode !== 'none') recordNav(buildScorecardState(), navMode);
    } catch (err) {
      document.getElementById('scBody').innerHTML = `<div class="loading" style="color:var(--crimson)">讀取失敗：${esc(err.message)}</div>`;
    }
  }

  function renderScorecardHeader() {
    const c = scCurrentContest;
    const reg = REGION_MAP[c.geo_id];
    const off = OFFICE_MAP[c.office];
    const reformTip = (reg && reg.reform_note)
      ? `<span class="badge b-inc" title="${esc(reg.reform_note)}">沿革</span>` : '';
    const scTitleEl = document.getElementById('scTitle');
    scTitleEl.title = `${c.year} ${c.area_raw}（${off?.name || c.office}${c.scope ? '·' + c.scope : ''}）`;
    scTitleEl.innerHTML =
      `${c.year} ${esc(c.area_raw)} <small>${esc(off?.short || c.office)}${c.scope ? '·' + esc(c.scope) : ''}</small>${reformTip}`;

    const p = c.profile;
    const marginTxt = p.margin_v != null
      ? `<span>勝負差<b class="gold">+${fmt(p.margin_v)} (${p.margin_pct}pp)</b></span>`
      : (c.uncontested ? `<span><b class="gold">同額競選</b></span>` : '');
    document.getElementById('scStats').innerHTML = `
      <span>投票率<b class="jade">${p.turnout != null ? p.turnout.toFixed(1) + '%' : '—'}</b></span>
      <span>有效票<b>${fmt(p.valid)}</b></span>
      <span>應選/參選<b>${c.seats}/${c.n_cands}</b></span>
      ${p.thresh_pct != null ? `<span>門檻<b>${p.thresh_pct}%</b></span>` : ''}
      ${marginTxt}
    `;

    const uBtn = document.getElementById('scUnitHistBtn');
    if (c.unit_id && !['by_election', 'historic'].includes(c.office)) {
      uBtn.style.display = 'inline-block';
      uBtn.textContent = c.office === 'town' ? '📜 本鄉鎮歷史' : '📜 本選區歷史';
      uBtn.onclick = () => jumpToTrend(c.geo_id, c.office, c.unit_id);
    } else {
      uBtn.style.display = 'none';
    }

    const tBtn = document.getElementById('scTrendBtn');
    if (!['by_election', 'historic'].includes(c.office)) {
      tBtn.style.display = 'inline-block';
      tBtn.textContent = `📈 ${reg?.name || '全國'}趨勢`;
      tBtn.onclick = () => jumpToTrend(c.geo_id, c.office);
    } else {
      tBtn.style.display = 'none';
    }
  }

  async function renderScorecardBody() {
    const c = scCurrentContest;
    const body = document.getElementById('scBody');
    if (!c) return;
    const mode = getEffectiveScMode(c);

    if (mode === 'map') {
      body.className = 'sc-body map-mode';
      body.innerHTML = `
        <div class="sc-box nopad">
          <div class="tbl-scroll" id="scSubTblWrap"></div>
        </div>
        <div class="sc-box">
          <div class="sc-box-hd">
            <div class="map-ctrl">
              <b style="color:#faf6ee" id="scMapTitle">勝負色塊地圖</b>
              <select id="scMapGeoSel" style="display:none"></select>
              <button class="chip" id="scMapBackBtn" style="display:none">← 返回全台</button>
            </div>
            <span style="font-size:11px" id="scMapHint">懸停看詳情 · 與左表聯動</span>
          </div>
          <div class="svg-box" id="scMapBox"><svg id="scMapSvg"></svg></div>
          <div class="map-legend">
            <span>平手≈白 · 贏越多越深：</span>
            <span class="depth-ramps">
              <span class="depth-ramp"><small>0pp</small><i class="ramp-bar" style="background:linear-gradient(90deg,#f4f6f9,#74aaff,#0e42b2)"></i><small>藍+45pp</small></span>
              <span class="depth-ramp"><small>0pp</small><i class="ramp-bar" style="background:linear-gradient(90deg,#f4f6f9,#62cc7a,#0a6e2a)"></i><small>綠+45pp</small></span>
            </span>
          </div>
        </div>
      `;
      await renderSubAreasMapAndTable(c);
      return;
    }

    // Donut or Bar mode: Left Candidate Table | Right Chart
    body.className = 'sc-body';
    const isPartyList = c.office === 'leg_party' || (c.office === 'historic' && c.scope === '任務型國代');
    const pol = getChartGroupPolicy(c, mode);
    const titleLabel = mode === 'donut'
      ? (pol.group === 'party' ? '政黨得票占比' : '候選人得票占比')
      : (pol.group === 'party' ? '政黨得票率柱狀' : '候選人得票率柱狀');
    body.innerHTML = `
      <div class="sc-box nopad">
        <div class="tbl-scroll" id="scCandTblWrap"></div>
      </div>
      <div class="sc-box">
        <div class="sc-box-hd">
          <b style="color:#faf6ee">${titleLabel}</b>
          ${pol.showToggle ? `
            <div class="seg xs" id="scGrpSeg">
              <button class="${pol.group === 'party' ? 'on' : ''}" data-g="party">政黨彙總</button>
              <button class="${pol.group === 'cand' ? 'on' : ''}" data-g="cand">候選人</button>
            </div>
          ` : (pol.note ? `<span style="font-size:11px;color:var(--dim)">${esc(pol.note)}</span>` : '')}
        </div>
        <div class="svg-box" id="scVizBox"><svg id="scVizSvg"></svg></div>
        <div class="donut-leg" id="scVizLeg"></div>
      </div>
    `;
    document.querySelectorAll('#scGrpSeg button').forEach(b => {
      b.onclick = () => {
        scChartGroup = b.dataset.g;
        lsSet('tw_wiki_grp', scChartGroup);
        document.querySelectorAll('#scGrpSeg button').forEach(x => x.classList.toggle('on', x === b));
        renderScorecardChart();
      };
    });

    renderCandidateTableOnly(c, isPartyList);
    requestAnimationFrame(() => renderScorecardChart());
  }

  function renderCandidateTableOnly(c, isPartyList) {
    const wrap = document.getElementById('scCandTblWrap');
    if (!wrap) return;
    const { k, asc } = scCandSort;
    const rows = c.candidates.slice().sort((a, b) => {
      const va = k === 'seq' ? Number(a.seq) : a[k];
      const vb = k === 'seq' ? Number(b.seq) : b[k];
      if (va == null) return 1; if (vb == null) return -1;
      if (typeof va === 'string') return asc ? va.localeCompare(vb, 'zh-Hant') : vb.localeCompare(va, 'zh-Hant');
      return asc ? va - vb : vb - va;
    });
    const maxPct = Math.max(10, ...rows.map(r => r.pct));

    wrap.innerHTML = `
      <table>
        <colgroup>
          ${isPartyList
            ? '<col style="width:8%"><col style="width:38%"><col style="width:24%"><col style="width:30%">'
            : '<col style="width:7%"><col style="width:27%"><col style="width:17%"><col style="width:17%"><col style="width:24%"><col style="width:8%">'}
        </colgroup>
        <thead><tr>
          <th class="c" data-k="seq">號</th>
          <th class="l" data-k="name">${isPartyList ? '政黨' : '候選人'}</th>
          ${isPartyList ? '' : '<th class="l" data-k="party">政黨</th>'}
          <th data-k="votes">得票</th>
          <th data-k="pct">得票率</th>
          ${isPartyList ? '' : '<th class="c" data-k="age">齡</th>'}
        </tr></thead>
        <tbody>
          ${rows.map(r => {
            const nameCell = isPartyList
              ? `<span class="ellip" title="${esc(r.name)}"><span class="dot" style="background:${pcol(r.party)}"></span><b>${esc(r.name)}</b></span>`
              : (r.mate
                  ? `<span class="cand-link" data-ppl="${esc(r.main_name)}" title="${esc(r.main_name)}">${esc(r.main_name)}</span>／<span class="cand-link" data-ppl="${esc(r.mate)}" title="${esc(r.mate)}">${esc(r.mate)}</span>`
                  : `<span class="cand-link" data-ppl="${esc(r.name)}" title="${esc(r.name)}">${esc(r.name)}</span>`);
            return `
              <tr class="${r.el ? 'row-elected' : ''}">
                <td class="c mono" style="color:var(--dim)">${esc(r.seq)}</td>
                <td class="l" title="${esc(r.name)}"><span class="name-wrap">${nameCell}${r.el ? '<span class="badge b-won">當</span>' : ''}${r.inc ? '<span class="badge b-inc">現</span>' : ''}</span></td>
                ${isPartyList ? '' : `<td class="l" title="${esc(r.party)}"><span class="dot" style="background:${pcol(r.party)}"></span>${esc(r.party.replace('中國','').replace('民主',''))}</td>`}
                <td class="mono"><b>${fmt(r.votes)}</b></td>
                <td><span class="pct-cell"><span class="pct-track"><span class="pct-fill" style="width:${Math.min(100, r.pct / maxPct * 100).toFixed(1)}%;background:${pcol(r.party)}"></span></span><span class="mono" style="min-width:44px">${r.pct.toFixed(1)}%</span></span></td>
                ${isPartyList ? '' : `<td class="c mono" style="color:var(--muted)">${r.age || '—'}</td>`}
              </tr>`;
          }).join('')}
        </tbody>
      </table>
    `;
    wrap.querySelectorAll('th[data-k]').forEach(th => {
      th.onclick = () => {
        const nk = th.dataset.k;
        scCandSort = { k: nk, asc: scCandSort.k === nk ? !scCandSort.asc : (nk === 'seq') };
        renderCandidateTableOnly(c, isPartyList);
      };
    });
    wrap.querySelectorAll('.cand-link').forEach(sp => sp.onclick = () => jumpToPerson(sp.dataset.ppl));
  }

  function renderScorecardChart() {
    const c = scCurrentContest;
    if (!c || !document.getElementById('scVizBox')) return;
    const mode = getEffectiveScMode(c);
    const useParty = getEffectiveGroup(c) === 'party';
    const items = useParty
      ? c.party_summary.map(ps => ({ label: ps.party, sub: ps.seats ? `${ps.seats}席` : '', pct: ps.pct, votes: ps.votes, color: pcol(ps.party), el: ps.seats > 0 }))
      : c.candidates.map(x => ({ label: x.name, sub: x.party, pct: x.pct, votes: x.votes, color: pcol(x.party), el: x.el }));

    const legEl = document.getElementById('scVizLeg');
    const { svg, W, H } = sizeSvg('scVizBox', 'scVizSvg', 260, 220);

    if (mode === 'donut') {
      const main = [], rest = [];
      items.forEach((it, idx) => {
        if (idx < 7 && (it.pct >= 2 || items.length <= 7)) main.push(it);
        else rest.push(it);
      });
      if (rest.length) {
        main.push({
          label: `其他 (${rest.length})`, sub: '',
          pct: +rest.reduce((a, b) => a + b.pct, 0).toFixed(2),
          votes: rest.reduce((a, b) => a + b.votes, 0),
          color: '#525a69', el: false
        });
      }
      const cx = W / 2, cy = H / 2;
      const rOut = Math.max(60, Math.min(W, H) * 0.42);
      const rIn = rOut * 0.56;
      const totPct = main.reduce((a, b) => a + b.pct, 0) || 100;
      let ang = -Math.PI / 2;

      main.forEach(it => {
        const sweep = (it.pct / totPct) * Math.PI * 2;
        if (sweep <= 0.002) return;
        const a1 = ang, a2 = ang + sweep;
        ang = a2;
        let pathD;
        if (sweep >= Math.PI * 1.998) {
          pathD = `M ${cx} ${cy - rOut} A ${rOut} ${rOut} 0 1 1 ${cx - 0.1} ${cy - rOut} Z M ${cx} ${cy - rIn} A ${rIn} ${rIn} 0 1 0 ${cx - 0.1} ${cy - rIn} Z`;
        } else {
          const large = sweep > Math.PI ? 1 : 0;
          const x1 = cx + rOut * Math.cos(a1), y1 = cy + rOut * Math.sin(a1);
          const x2 = cx + rOut * Math.cos(a2), y2 = cy + rOut * Math.sin(a2);
          const x3 = cx + rIn * Math.cos(a2), y3 = cy + rIn * Math.sin(a2);
          const x4 = cx + rIn * Math.cos(a1), y4 = cy + rIn * Math.sin(a1);
          pathD = `M ${x1.toFixed(1)} ${y1.toFixed(1)} A ${rOut} ${rOut} 0 ${large} 1 ${x2.toFixed(1)} ${y2.toFixed(1)} L ${x3.toFixed(1)} ${y3.toFixed(1)} A ${rIn} ${rIn} 0 ${large} 0 ${x4.toFixed(1)} ${y4.toFixed(1)} Z`;
        }
        const slice = el('path', { d: pathD, fill: it.color, stroke: '#121620', 'stroke-width': 1.6, 'fill-rule': 'evenodd' });
        bindTip(slice, () => `<b>${esc(it.label)}</b>${it.sub ? '（' + esc(it.sub) + '）' : ''}<br>得票 ${fmt(it.votes)}（<b>${it.pct.toFixed(2)}%</b>）`);
        svg.appendChild(slice);
        if (it.pct >= 7) {
          const mid = (a1 + a2) / 2, lr = (rOut + rIn) / 2;
          svg.appendChild(el('text', {
            x: cx + lr * Math.cos(mid), y: cy + lr * Math.sin(mid) + 4,
            'text-anchor': 'middle', 'font-size': 11.5, 'font-weight': 700, fill: '#fff', 'pointer-events': 'none'
          }, `${it.pct.toFixed(1)}%`));
        }
      });

      svg.appendChild(el('text', { x: cx, y: cy - 6, 'text-anchor': 'middle', 'font-size': 11, fill: '#9ca3af' }, useParty ? '政黨占比' : '候選人占比'));
      svg.appendChild(el('text', { x: cx, y: cy + 14, 'text-anchor': 'middle', 'font-size': 16, 'font-weight': 700, fill: '#dbb674', 'font-family': 'var(--font-mono)' },
        c.profile.turnout != null ? `${c.profile.turnout.toFixed(1)}%` : fmt(c.profile.valid)));
      svg.appendChild(el('text', { x: cx, y: cy + 29, 'text-anchor': 'middle', 'font-size': 10, fill: '#7b756a' }, c.profile.turnout != null ? '投票率' : '有效票'));

      legEl.style.display = 'grid';
      legEl.innerHTML = main.map(it => `
        <div class="donut-leg-item">
          <span><span class="dot" style="background:${it.color}"></span>${esc(it.label)}</span>
          <b class="mono" style="color:#fff">${it.pct.toFixed(1)}%</b>
        </div>`).join('');
    } else {
      legEl.style.display = 'none';
      const show = items.slice(0, 15);
      const L = 76, R = W - 46, T = 12, B = H - 22;
      const maxP = Math.max(15, Math.ceil(Math.max(...show.map(x => x.pct)) / 10) * 10);
      const xOf = pct => L + (pct / maxP) * (R - L);
      const rowH = Math.min(32, Math.max(16, (B - T) / Math.max(1, show.length)));
      const bh = Math.max(9, rowH * 0.62);

      for (let g = 0; g <= maxP; g += (maxP > 50 ? 20 : 10)) {
        const x = xOf(g);
        svg.appendChild(el('line', { x1: x, y1: T, x2: x, y2: B, stroke: 'rgba(255,255,255,0.06)' }));
        svg.appendChild(el('text', { x, y: B + 14, 'text-anchor': 'middle', 'font-size': 10.5, fill: '#777' }, g + '%'));
      }
      if (!useParty && c.profile.thresh_pct != null && c.profile.thresh_pct <= maxP) {
        const tx = xOf(c.profile.thresh_pct);
        svg.appendChild(el('line', { x1: tx, y1: T, x2: tx, y2: B, stroke: '#dbb674', 'stroke-dasharray': '4 3', 'stroke-width': 1.3 }));
      }
      show.forEach((it, i) => {
        const y = T + i * rowH + (rowH - bh) / 2;
        const bw = Math.max(2, xOf(it.pct) - L);
        const shortLbl = it.label.length > 6 ? it.label.slice(0, 5) + '…' : it.label;
        svg.appendChild(el('text', { x: L - 6, y: y + bh * 0.78, 'text-anchor': 'end', 'font-size': 11.5, fill: it.el ? '#fff' : '#aaa', 'font-weight': it.el ? 600 : 400 }, shortLbl));
        const rect = el('rect', { x: L, y, width: bw, height: bh, rx: 3, fill: it.color, opacity: it.el ? 0.95 : 0.65 });
        bindTip(rect, () => `<b>${esc(it.label)}</b>${it.sub ? '（' + esc(it.sub) + '）' : ''}<br>得票 ${fmt(it.votes)}（<b>${it.pct.toFixed(2)}%</b>）`);
        svg.appendChild(rect);
        svg.appendChild(el('text', { x: L + bw + 5, y: y + bh * 0.78, 'font-size': 11, fill: '#ddd', 'font-family': 'var(--font-mono)' }, `${it.pct.toFixed(1)}%`));
      });
    }
  }

  async function renderSubAreasMapAndTable(c) {
    const mapSvg = document.getElementById('scMapSvg');
    const tblWrap = document.getElementById('scSubTblWrap');
    const geoSel = document.getElementById('scMapGeoSel');
    const backBtn = document.getElementById('scMapBackBtn');
    const hintEl = document.getElementById('scMapHint');
    mapSvg.innerHTML = '';

    let twMap = null;
    try { twMap = await ensureTwMap(); } catch {}

    const isNationalContest = (c.office === 'president' || c.office === 'leg_party' || c.geo_id === 'national' || c.geo_id === 'taiwan_prov');
    const hasTownDrill = !!(isNationalContest && c.sub_towns && Object.keys(c.sub_towns).length);
    const drilledGeo = (hasTownDrill && scMapFocusGeo && c.sub_towns[scMapFocusGeo]) ? scMapFocusGeo : '';
    const isNationalView = isNationalContest && !drilledGeo;

    // Populate county drilldown dropdown for national / provincial races
    if (hasTownDrill) {
      geoSel.style.display = 'inline-block';
      geoSel.innerHTML = '<option value="">全台 22 縣市</option>';
      INDEX.regions.filter(r => c.sub_towns[r.id]).forEach(r => {
        geoSel.appendChild(new Option(`${r.name}（各區）`, r.id));
      });
      geoSel.value = drilledGeo;
      geoSel.onchange = async () => {
        scMapFocusGeo = geoSel.value;
        lsSet('tw_wiki_map_geo', scMapFocusGeo);
        await renderSubAreasMapAndTable(c);
        recordNav(buildScorecardState(), 'push');
      };
      backBtn.style.display = drilledGeo ? 'inline-block' : 'none';
      backBtn.onclick = async () => {
        scMapFocusGeo = '';
        lsSet('tw_wiki_map_geo', '');
        await renderSubAreasMapAndTable(c);
        recordNav(buildScorecardState(), 'push');
      };
    } else {
      geoSel.style.display = 'none';
      backBtn.style.display = 'none';
    }

    // Update top-right Trend jump button to match drilled county when active
    const tBtn = document.getElementById('scTrendBtn');
    if (tBtn && !['by_election', 'historic'].includes(c.office)) {
      const targetGeo = drilledGeo || c.geo_id;
      tBtn.textContent = `📈 ${REGION_MAP[targetGeo]?.name || '全國'}趨勢`;
      tBtn.onclick = () => jumpToTrend(targetGeo, c.office);
    }

    const activeGeo = drilledGeo || c.geo_id;
    const activeRows = drilledGeo ? (c.sub_towns[drilledGeo] || []) : (c.sub_areas || []);
    const mapLayer = twMap ? (isNationalView ? twMap.counties : twMap.towns[activeGeo]) : null;

    document.getElementById('scMapTitle').textContent = isNationalView
      ? `全台 22 縣市（${c.year}）`
      : `${REGION_MAP[activeGeo]?.name || c.area_raw} 鄉鎮市區（${c.year}）`;
    if (hintEl) {
      hintEl.textContent = isNationalView && hasTownDrill
        ? '點縣市展開各區 · 懸停聯動'
        : `共 ${activeRows.length} 行政區 · 懸停聯動`;
    }

    const subByKey = new Map();
    activeRows.forEach(sa => {
      if (isNationalView) {
        const prev = subByKey.get(sa.geo_id);
        if (!prev || sa.valid > prev.valid) subByKey.set(sa.geo_id, sa);
      } else {
        const norm = normTownName(sa.name);
        subByKey.set(norm, sa);
        const stem = normTownStem(sa.name);
        if (!subByKey.has('stem:' + stem)) subByKey.set('stem:' + stem, sa);
      }
    });

    const polyNodes = new Map();
    if (mapLayer) {
      const [vw, vh] = mapLayer.vb;
      let vbStr = `0 0 ${vw} ${vh}`;
      // Auto-crop partial constituency maps (e.g. multi-township leg_area) to focus tightly on active districts
      const elig = getMapEligibility(c);
      if (!isNationalView && elig.isPartial) {
        let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
        mapLayer.items.forEach(item => {
          const sa = subByKey.get(normTownName(item.name)) || subByKey.get('stem:' + normTownStem(item.name));
          if (!sa || !item.d) return;
          const nums = item.d.match(/-?\d+(?:\.\d+)?/g);
          if (!nums) return;
          for (let i = 0; i + 1 < nums.length; i += 2) {
            const px = Number(nums[i]), py = Number(nums[i + 1]);
            if (px < x0) x0 = px; if (px > x1) x1 = px;
            if (py < y0) y0 = py; if (py > y1) y1 = py;
          }
        });
        if (x1 > x0 && y1 > y0) {
          const pad = Math.max(18, Math.max(x1 - x0, y1 - y0) * 0.14);
          const bx = Math.max(0, x0 - pad), by = Math.max(0, y0 - pad);
          const bw = Math.min(vw - bx, (x1 - x0) + pad * 2);
          const bh = Math.min(vh - by, (y1 - y0) + pad * 2);
          vbStr = `${bx.toFixed(1)} ${by.toFixed(1)} ${bw.toFixed(1)} ${bh.toFixed(1)}`;
        }
      }
      mapSvg.setAttribute('viewBox', vbStr);
      if (isNationalView && mapLayer.insets) {
        mapLayer.insets.forEach(bx => {
          mapSvg.appendChild(el('rect', {
            x: bx.x, y: bx.y, width: bx.w, height: bx.h, rx: 8,
            fill: 'rgba(255,255,255,0.025)', stroke: 'rgba(219,182,116,0.32)', 'stroke-dasharray': '4 3', 'stroke-width': 1.2
          }));
          mapSvg.appendChild(el('text', { x: bx.x + 8, y: bx.y + 16, 'font-size': 12, fill: '#dbb674' }, bx.label));
        });
      }

      mapLayer.items.forEach(item => {
        const sa = isNationalView
          ? subByKey.get(item.geo_id)
          : (subByKey.get(normTownName(item.name)) || subByKey.get('stem:' + normTownStem(item.name)));
        const path = el('path', {
          d: item.d,
          class: sa ? 'map-poly' : 'map-poly empty',
          fill: sa ? marginColor(sa.top_party, sa.margin) : '#181e2b'
        });
        if (sa) {
          polyNodes.set(sa.name, path);
          const mStr = sa.margin != null ? `+${sa.margin.toFixed(1)}pp` : '—';
          const pStr = ['KMT', 'DPP', 'TPP', 'PFP', 'IND']
            .filter(bk => sa.parties[bk])
            .map(bk => `${BUCKET_META[bk].name} ${sa.parties[bk].toFixed(1)}%`)
            .join(' · ');
          const drillHint = (isNationalView && hasTownDrill && c.sub_towns[item.geo_id])
            ? '<br><small style="color:#dbb674">點擊展開此縣市鄉鎮市區 →</small>' : '';
          bindTip(path, () =>
            `<b>${esc(sa.name)}</b>（領先 <b style="color:#fff3bf">${mStr}</b>）<br>` +
            `最高票：${esc(sa.top_name)}（${esc(sa.top_party)} ${sa.top_pct}%）<br>` +
            `${pStr}<br>有效票 ${fmt(sa.valid)}${sa.turnout != null ? '｜投票率 ' + sa.turnout.toFixed(1) + '%' : ''}${drillHint}`
          );
          path.addEventListener('mouseenter', () => highlightSubRow(sa.name, true));
          path.addEventListener('mouseleave', () => highlightSubRow(null, false));
          if (isNationalView && hasTownDrill && c.sub_towns[item.geo_id]) {
            path.onclick = async () => {
              scMapFocusGeo = item.geo_id;
              lsSet('tw_wiki_map_geo', scMapFocusGeo);
              await renderSubAreasMapAndTable(c);
              recordNav(buildScorecardState(), 'push');
            };
          }
        } else {
          bindTip(path, () => `<b>${esc(item.name)}</b><br><small style="color:#aaa">${c.office === 'leg_area' || c.office === 'council' ? '非本選區範圍' : '本場無此行政區資料'}</small>`);
        }
        mapSvg.appendChild(path);
      });
    }

    function highlightSubRow(subName, scroll) {
      polyNodes.forEach((pEl, nm) => pEl.classList.toggle('hi', nm === subName));
      tblWrap.querySelectorAll('tbody tr').forEach(tr => {
        const on = tr.dataset.sub === subName;
        tr.classList.toggle('row-hi', on);
        if (on && scroll) tr.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
      });
    }

    function drawSubTable() {
      const { k, asc } = scSubSort;
      const rows = activeRows.slice().sort((a, b) => {
        const getV = x => k.startsWith('p_') ? (x.parties[k.slice(2)] || 0) : x[k];
        const va = getV(a), vb = getV(b);
        if (va == null) return 1; if (vb == null) return -1;
        if (typeof va === 'string') return asc ? va.localeCompare(vb, 'zh-Hant') : vb.localeCompare(va, 'zh-Hant');
        return asc ? va - vb : vb - va;
      });
      tblWrap.innerHTML = `
        <table>
          <colgroup>
            <col style="width:17%"><col style="width:13%"><col style="width:10%"><col style="width:10%"><col style="width:10%"><col style="width:11%"><col style="width:29%">
          </colgroup>
          <thead><tr>
            <th class="l" data-k="name">${isNationalView ? '縣市' : '行政區'}</th>
            <th data-k="margin">領先</th>
            <th data-k="p_KMT">藍%</th>
            <th data-k="p_DPP">綠%</th>
            <th data-k="p_TPP">白%</th>
            <th data-k="turnout">投率</th>
            <th class="l" data-k="top_name">勝出</th>
          </tr></thead>
          <tbody>
            ${rows.map(r => `
              <tr class="clickable" data-sub="${esc(r.name)}" data-geo="${esc(r.geo_id)}">
                <td class="l" title="${esc(r.name)}"><b>${esc(r.name)}</b>${isNationalView && hasTownDrill && c.sub_towns[r.geo_id] ? ' <small style="color:var(--dim)">▸</small>' : ''}</td>
                <td class="mono" style="color:${pcol(r.top_party)};font-weight:700">${r.margin != null ? '+' + r.margin.toFixed(1) : '—'}</td>
                <td class="mono" style="color:var(--kmt)">${r.parties.KMT ? r.parties.KMT.toFixed(1) : '—'}</td>
                <td class="mono" style="color:var(--dpp)">${r.parties.DPP ? r.parties.DPP.toFixed(1) : '—'}</td>
                <td class="mono" style="color:var(--tpp)">${r.parties.TPP ? r.parties.TPP.toFixed(1) : '—'}</td>
                <td class="mono">${r.turnout != null ? r.turnout.toFixed(1) : '—'}</td>
                <td class="l" title="${esc(r.top_name)}（${esc(r.top_party)} ${r.top_pct}%）"><span class="dot" style="background:${pcol(r.top_party)}"></span>${esc(r.top_name)}</td>
              </tr>`).join('')}
          </tbody>
        </table>
      `;
      tblWrap.querySelectorAll('th[data-k]').forEach(th => {
        th.onclick = () => {
          const nk = th.dataset.k;
          scSubSort = { k: nk, asc: scSubSort.k === nk ? !scSubSort.asc : false };
          drawSubTable();
        };
      });
      tblWrap.querySelectorAll('tbody tr').forEach(tr => {
        tr.onmouseenter = () => highlightSubRow(tr.dataset.sub, false);
        tr.onmouseleave = () => highlightSubRow(null, false);
        if (isNationalView && hasTownDrill && c.sub_towns[tr.dataset.geo]) {
          tr.onclick = async () => {
            scMapFocusGeo = tr.dataset.geo;
            lsSet('tw_wiki_map_geo', scMapFocusGeo);
            await renderSubAreasMapAndTable(c);
            recordNav(buildScorecardState(), 'push');
          };
        } else if (!isNationalView && ['president', 'leg_party', 'mayor'].includes(c.office) && activeGeo && activeGeo !== 'national') {
          tr.title = '點擊查看此行政區歷屆趨勢';
          tr.onclick = () => jumpToTrend(activeGeo, c.office, `${c.office}:${normTownStem(tr.dataset.sub)}`);
        }
      });
    }
    drawSubTable();
  }

  // =========================================================================
  // VIEW 2: 人物履歷
  // =========================================================================
  let pplQuery = '', pplFilter = 'all', pplCurrent = null;

  async function initPersonView(silent = false) {
    document.getElementById('pplList').innerHTML = '<div class="loading">載入全庫人物索引…</div>';
    await ensurePeople();
    document.getElementById('pplSearch').oninput = e => { pplQuery = e.target.value; renderPeopleList(); };
    document.querySelectorAll('#pplFilter button').forEach(b => {
      b.onclick = () => {
        pplFilter = b.dataset.f;
        document.querySelectorAll('#pplFilter button').forEach(x => x.classList.toggle('on', x === b));
        renderPeopleList();
      };
    });
    document.querySelectorAll('[data-ppl]').forEach(b => b.onclick = () => jumpToPerson(b.dataset.ppl));
    renderPeopleList();
    if (!pplCurrent && !silent) {
      const def = PEOPLE_MAP.get('盧秀燕') || PEOPLE_RAW.items[0];
      if (def) selectPerson(def, 'none');
    }
  }

  function renderPeopleList() {
    if (!PEOPLE_RAW) return;
    const q = normSearch(pplQuery);
    const items = PEOPLE_RAW.items.filter(p => {
      if (pplFilter === 'multi' && p[1] < 3) return false;
      if (pplFilter === 'switch' && p[3].length < 2) return false;
      if (pplFilter === 'won' && p[2] < 1) return false;
      if (q && !normSearch(p[0]).includes(q)) return false;
      return true;
    });
    document.getElementById('pplCount').textContent = `${fmt(items.length)} 人`;
    const box = document.getElementById('pplList');
    box.innerHTML = items.slice(0, 180).map(p => {
      const mainP = PEOPLE_RAW.p_lut[p[3][0]] || '無黨籍';
      const geos = p[4].slice(0, 2).map(gi => REGION_MAP[PEOPLE_RAW.g_lut[gi]]?.name || '').filter(Boolean).join('·');
      const isOn = pplCurrent && pplCurrent[0] === p[0];
      return `
        <div class="list-item${isOn ? ' on' : ''}" data-name="${esc(p[0])}">
          <div class="list-row1">
            <b><span class="dot" style="background:${pcol(mainP)}"></span>${esc(p[0])}${p[5] ? '<span class="badge b-warn">重名</span>' : ''}</b>
            <small style="color:var(--gold)">${p[2]}/${p[1]} 勝</small>
          </div>
          <div class="list-row2">
            <span>${esc(mainP)}${p[3].length > 1 ? ` 等${p[3].length}黨` : ''}</span>
            <span>${esc(geos)}</span>
          </div>
        </div>`;
    }).join('');
    box.querySelectorAll('.list-item').forEach(n => {
      n.onclick = () => {
        const hit = PEOPLE_MAP.get(n.dataset.name);
        if (hit) {
          selectPerson(hit);
          if (isMobile()) document.getElementById('pplNameTitle')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      };
    });
  }

  function selectPerson(p, navMode = 'push') {
    pplCurrent = p;
    if (navMode !== 'none') recordNav(buildPersonState(), navMode);
    document.querySelectorAll('#pplList .list-item').forEach(n => n.classList.toggle('on', n.dataset.name === p[0]));
    const [name, cnt, won, pIdxs, gIdxs, amb, runs] = p;
    const parties = pIdxs.map(i => PEOPLE_RAW.p_lut[i]);
    const geos = gIdxs.map(i => REGION_MAP[PEOPLE_RAW.g_lut[i]]?.name || PEOPLE_RAW.g_lut[i]);
    const minY = runs[0][0], maxY = runs[runs.length - 1][0];
    const maxV = Math.max(...runs.map(r => r[7]));

    document.getElementById('pplNameTitle').textContent = name;
    document.getElementById('pplBadges').innerHTML =
      parties.map(pt => `<span class="badge b-off"><span class="dot" style="background:${pcol(pt)}"></span>${esc(pt)}</span>`).join('') +
      (amb ? '<span class="badge b-warn" title="偵測到不同性別或出生年差距 >2 歲">⚠ 含重名</span>' : '');
    document.getElementById('pplStats').innerHTML = `
      <span>年份<b>${minY}–${maxY}</b></span>
      <span>參選/當選<b class="jade">${cnt}/${won}</b> (${Math.round(won / cnt * 100)}%)</span>
      <span>最高得票<b class="gold">${fmt(maxV)}</b></span>
      <span>足跡<b>${esc(geos.join('、'))}</b></span>
    `;

    const tb = document.getElementById('pplRunTbody');
    tb.innerHTML = runs.slice().reverse().map(r => {
      const [y, oi, gi, area, sid, cid, pi, v, pct, elFlag] = r;
      const off = OFFICE_MAP[PEOPLE_RAW.o_lut[oi]]?.short || PEOPLE_RAW.o_lut[oi];
      const pt = PEOPLE_RAW.p_lut[pi];
      return `
        <tr class="clickable${elFlag ? ' row-elected' : ''}" data-sid="${esc(sid)}" data-cid="${esc(cid)}">
          <td class="mono"><b>${y}</b></td>
          <td class="l"><span class="badge b-off">${esc(off)}</span></td>
          <td class="l" title="${esc(area)}">${esc(area)}</td>
          <td class="l" title="${esc(pt)}"><span class="dot" style="background:${pcol(pt)}"></span>${esc(pt)}</td>
          <td class="mono">${fmt(v)}</td>
          <td class="mono"><b>${pct.toFixed(2)}%</b></td>
          <td>${elFlag ? '<span class="badge b-won">當選</span>' : '<span class="badge b-off">落選</span>'}</td>
        </tr>`;
    }).join('');
    tb.querySelectorAll('tr').forEach(tr => tr.onclick = () => jumpToContest(tr.dataset.sid, tr.dataset.cid));
    requestAnimationFrame(() => renderPersonChart(p));
  }

  function renderPersonChart(p) {
    const runs = p[6];
    const { svg, W, H } = sizeSvg('pplChartBox', 'pplChartSvg', 360, 160);
    const L = 48, R = W - 24, T = 24, B = H - 30;
    const minY = Math.min(...runs.map(r => r[0])), maxY = Math.max(...runs.map(r => r[0]));
    const spanY = Math.max(1, maxY - minY);
    const maxPct = Math.min(100, Math.ceil(Math.max(25, ...runs.map(r => r[8])) / 10) * 10 + 10);
    const xOf = r => runs.length === 1 ? (L + R) / 2 : L + ((r[0] - minY) / spanY) * (R - L);
    const yOf = pct => B - (pct / maxPct) * (B - T);

    for (let g = 0; g <= maxPct; g += (maxPct > 50 ? 20 : 10)) {
      const y = yOf(g);
      svg.appendChild(el('line', { x1: L, y1: y, x2: R, y2: y, stroke: 'rgba(255,255,255,0.07)' }));
      svg.appendChild(el('text', { x: L - 7, y: y + 4, 'text-anchor': 'end', 'font-size': 10.5, fill: '#888' }, g + '%'));
    }
    svg.appendChild(el('line', { x1: L, y1: B, x2: R, y2: B, stroke: 'rgba(255,255,255,0.2)' }));

    const pts = runs.map(r => [xOf(r), yOf(r[8]), r]);
    if (pts.length === 1) {
      svg.appendChild(el('text', { x: W / 2, y: T + 6, 'text-anchor': 'middle', 'font-size': 11, fill: '#7b756a' }, '僅 1 次參選紀錄'));
    }
    if (pts.length > 1) {
      svg.appendChild(el('polyline', { points: pts.map(x => `${x[0].toFixed(1)},${x[1].toFixed(1)}`).join(' '), fill: 'none', stroke: '#dbb674', 'stroke-width': 2.2, opacity: 0.75 }));
    }
    const compact = W < 480 && pts.length >= 4;
    let lastYrX = -999;
    pts.forEach(([x, y, r], idx) => {
      const pt = PEOPLE_RAW.p_lut[r[6]], off = OFFICE_MAP[PEOPLE_RAW.o_lut[r[1]]]?.short || '', col = pcol(pt);
      const dot = el('circle', { cx: x, cy: y, r: r[9] ? 5.5 : 4.5, fill: r[9] ? col : '#0c0e13', stroke: col, 'stroke-width': 2.2 });
      bindTip(dot, () => `<b>${r[0]} ${esc(r[3])}</b>（${esc(off)}）<br>政黨：${esc(pt)}<br>得票 ${fmt(r[7])}（<b>${r[8]}%</b>）· ${r[9] ? '當選' : '落選'}`);
      dot.onclick = () => jumpToContest(r[4], r[5]);
      svg.appendChild(dot);

      const lbl = compact ? `${Math.round(r[8])}%` : `${off} ${r[8]}%`;
      const prev = idx > 0 ? pts[idx - 1] : null;
      const crowded = compact && prev && (x - prev[0] < 44) && Math.abs(y - prev[1]) < 26;
      const ly = (crowded && idx % 2 === 1) ? Math.min(B - 4, y + 16) : Math.max(T + 8, y - 9);
      const anchor = (idx === pts.length - 1 && x > R - 18) ? 'end' : (idx === 0 && x < L + 18 ? 'start' : 'middle');
      svg.appendChild(el('text', { x, y: ly, 'text-anchor': anchor, 'font-size': compact ? 9.5 : 10, fill: '#ddd' }, lbl));

      if (!compact || idx === 0 || idx === pts.length - 1 || (x - lastYrX >= 32)) {
        const yrText = (compact && idx > 0 && idx < pts.length - 1) ? ("'" + String(r[0]).slice(2)) : String(r[0]);
        svg.appendChild(el('text', { x, y: B + 15, 'text-anchor': 'middle', 'font-size': 10, fill: '#aaa' }, yrText));
        lastYrX = x;
      }
    });
  }

  // =========================================================================
  // VIEW 3: 地區／選區／單一鄉鎮趨勢（折線 / 並排柱狀 / 堆疊版圖 ＋ 記憶）
  // =========================================================================
  let trChartType = lsGet('tw_wiki_tr', 'line');
  let trCurUnits = []; // units for current (trRegionA, trOfficeA)
  const TREND_OFFICES = ['president', 'leg_party', 'leg_area', 'mayor', 'council', 'town'];

  // Sync #trOfficeA options for selected county: disable offices that have no data (e.g. Taipei town)
  function syncTrOfficeOptions(preferredOffice) {
    const gA = document.getElementById('trRegionA').value;
    const oSel = document.getElementById('trOfficeA');
    const want = preferredOffice || oSel.value || 'president';
    const regData = TRENDS[gA] || {};
    let firstValid = '';
    oSel.innerHTML = '';
    TREND_OFFICES.forEach(oid => {
      if (!OFFICE_MAP[oid]) return;
      const has = Array.isArray(regData[oid]) && regData[oid].length > 0;
      const opt = new Option(has ? OFFICE_MAP[oid].name : `${OFFICE_MAP[oid].name}（無此選舉）`, oid);
      opt.disabled = !has;
      if (has && !firstValid) firstValid = oid;
      oSel.appendChild(opt);
    });
    if (Array.isArray(regData[want]) && regData[want].length > 0) {
      oSel.value = want;
    } else if (firstValid) {
      oSel.value = firstValid;
    }
  }

  async function refreshTrUnits(preserveUnitId = '') {
    syncTrOfficeOptions();
    const gA = document.getElementById('trRegionA').value;
    const oA = document.getElementById('trOfficeA').value;
    const uSel = document.getElementById('trUnitA');
    const prevVal = preserveUnitId !== undefined ? preserveUnitId : uSel.value;

    const uData = await loadUnitTrends(gA);
    trCurUnits = uData ? uData.units.filter(u => u.office === oA) : [];
    if (!trCurUnits.length) {
      uSel.style.display = 'none';
      uSel.innerHTML = '<option value="">全縣市彙總</option>';
      uSel.value = '';
    } else {
      uSel.style.display = 'inline-block';
      const allLbl = (oA === 'leg_area' || oA === 'council') ? '全縣市（全部選區彙總）' : '全縣市彙總';
      uSel.innerHTML = `<option value="">${allLbl}</option>`;
      trCurUnits.forEach(u => {
        uSel.appendChild(new Option(`${u.label}（${u.n_years}屆）`, u.id));
      });
      uSel.value = trCurUnits.some(u => u.id === prevVal) ? prevVal : '';
    }
    refreshTrCmpOptions();
  }

  function refreshTrCmpOptions() {
    const cmpMode = document.getElementById('trCmpMode');
    const cmpTgt = document.getElementById('trCmpTarget');
    const rA = document.getElementById('trRegionA');
    const oA = document.getElementById('trOfficeA');
    const uA = document.getElementById('trUnitA');

    // Only line chart renders comparison dashed lines; disable compare controls in bar/area mode
    const allowCmp = (trChartType === 'line');
    cmpMode.disabled = !allowCmp;
    cmpMode.title = allowCmp ? '在折線圖疊加另一條對比曲線' : '僅折線圖支援疊加對比（切回折線即可啟用）';
    if (!allowCmp) {
      cmpTgt.style.display = 'none';
      return;
    }

    const unitOpt = cmpMode.querySelector('option[value="unit"]');
    if (unitOpt) unitOpt.disabled = trCurUnits.length < 2;
    if (cmpMode.value === 'unit' && trCurUnits.length < 2) cmpMode.value = 'none';

    const mode = cmpMode.value;
    cmpTgt.innerHTML = '';
    if (mode === 'none') { cmpTgt.style.display = 'none'; return; }
    cmpTgt.style.display = 'inline-block';
    if (mode === 'unit') {
      trCurUnits.filter(u => u.id !== uA.value).forEach(u => cmpTgt.appendChild(new Option(u.label, u.id)));
    } else if (mode === 'office') {
      const regData = TRENDS[rA.value] || {};
      TREND_OFFICES.filter(o => o !== oA.value && Array.isArray(regData[o]) && regData[o].length).forEach(oid => {
        cmpTgt.appendChild(new Option(OFFICE_MAP[oid].name, oid));
      });
    } else {
      INDEX.regions.filter(r => TRENDS[r.id]?.[oA.value]?.length && r.id !== rA.value).forEach(r => cmpTgt.appendChild(new Option(r.name, r.id)));
    }
  }

  async function initTrendView(silent = false) {
    await ensureTrends();
    const rA = document.getElementById('trRegionA');
    const oA = document.getElementById('trOfficeA');
    const uA = document.getElementById('trUnitA');
    const cmpMode = document.getElementById('trCmpMode');
    const cmpTgt = document.getElementById('trCmpTarget');

    INDEX.regions.filter(r => TRENDS[r.id]).forEach(r => rA.appendChild(new Option(r.name, r.id)));
    TREND_OFFICES.forEach(oid => { if (OFFICE_MAP[oid]) oA.appendChild(new Option(OFFICE_MAP[oid].name, oid)); });
    rA.value = 'national'; oA.value = 'president';

    document.querySelectorAll('#trChartType button').forEach(b => {
      b.classList.toggle('on', b.dataset.t === trChartType);
      b.onclick = () => {
        if (b.disabled) return;
        trChartType = b.dataset.t;
        lsSet('tw_wiki_tr', trChartType);
        document.querySelectorAll('#trChartType button').forEach(x => x.classList.toggle('on', x === b));
        refreshTrCmpOptions();
        renderTrend();
      };
    });

    rA.onchange = async () => { await refreshTrUnits(''); renderTrend(); recordNav(buildTrendState(), 'push'); };
    oA.onchange = async () => { await refreshTrUnits(''); renderTrend(); recordNav(buildTrendState(), 'push'); };
    uA.onchange = () => { if (cmpMode.value === 'unit') refreshTrCmpOptions(); renderTrend(); recordNav(buildTrendState(), 'push'); };
    cmpMode.onchange = () => { refreshTrCmpOptions(); renderTrend(); };
    cmpTgt.onchange = renderTrend;
    document.getElementById('trTurnout').onchange = renderTrend;
    if (!silent) {
      await refreshTrUnits('');
      renderTrend();
    }
  }

  function formatSeatDist(sd) {
    if (!sd) return '';
    return ['KMT', 'DPP', 'TPP', 'PFP', 'NP', 'NPP', 'IND', 'OTH']
      .filter(k => sd[k])
      .map(k => `<span style="color:${BUCKET_META[k].color};font-weight:600">${BUCKET_META[k].name.slice(0,1)}${sd[k]}</span>`)
      .join(' ');
  }

  function renderTrend() {
    if (!TRENDS) return;
    const gA = document.getElementById('trRegionA').value;
    const oA = document.getElementById('trOfficeA').value;
    const uIdA = document.getElementById('trUnitA').value;
    const cmpMode = document.getElementById('trCmpMode').value;
    const cmpVal = document.getElementById('trCmpTarget').value;
    const showTurnout = document.getElementById('trTurnout').checked;

    const unitObjA = uIdA ? trCurUnits.find(u => u.id === uIdA) : null;
    const effTrType = (trChartType === 'area' && (unitObjA ? unitObjA.series : ((TRENDS[gA] && TRENDS[gA][oA]) || [])).length < 2) ? 'bar' : trChartType;
    const effCmpMode = (effTrType === 'line') ? cmpMode : 'none';
    const unitObjB = (effCmpMode === 'unit' && cmpVal) ? trCurUnits.find(u => u.id === cmpVal) : null;

    const serA = unitObjA ? unitObjA.series : ((TRENDS[gA] && TRENDS[gA][oA]) || []);
    const areaBtn = document.querySelector('#trChartType button[data-t="area"]');
    if (areaBtn) {
      areaBtn.disabled = serA.length < 2;
      areaBtn.title = serA.length < 2 ? '需至少 2 屆資料才可繪製堆疊版圖' : '';
    }
    document.querySelectorAll('#trChartType button').forEach(x => x.classList.toggle('on', x.dataset.t === effTrType));

    const serB = effCmpMode === 'unit'
      ? (unitObjB ? unitObjB.series : [])
      : (effCmpMode === 'office'
          ? ((TRENDS[gA] && TRENDS[gA][cmpVal]) || [])
          : (effCmpMode === 'region' ? ((TRENDS[cmpVal] && TRENDS[cmpVal][oA]) || []) : []));

    const regA = REGION_MAP[gA];
    const lblA = unitObjA
      ? `${regA?.name || gA} ${unitObjA.label} · ${OFFICE_MAP[oA]?.short || oA}`
      : `${regA?.name || gA} · ${OFFICE_MAP[oA]?.short || oA}`;
    const lblB = effCmpMode === 'unit'
      ? `${regA?.name || gA} ${unitObjB?.label || ''}`
      : (effCmpMode === 'office' ? `${regA?.name} · ${OFFICE_MAP[cmpVal]?.short || cmpVal}`
          : (effCmpMode === 'region' ? `${REGION_MAP[cmpVal]?.name || cmpVal} · ${OFFICE_MAP[oA]?.short}` : ''));

    document.getElementById('trTitle').innerHTML = effCmpMode === 'none'
      ? `${esc(lblA)} 歷屆走勢`
      : `${esc(lblA)} <small>vs（虛線）${esc(lblB)}</small>`;

    const notes = [];
    if (regA && regA.reform_note) notes.push(`📌 ${esc(regA.reform_note)}`);
    if (unitObjA && serA.some(d => d.redistrict)) {
      notes.push('⚠ 此選區歷年曾發生轄區鄉鎮變動（年份軸與右表已標出）');
    }
    if (!unitObjA && oA === 'town' && serA.some(d => d.break_before)) {
      notes.push('⚠ 升格直轄市後一般區改官派區長，僅剩原民區（有效票驟減 >85%），斷點已自動區隔。');
    } else if (!unitObjA && gA === 'national' && (oA === 'mayor' || oA === 'council') && serA.some(d => d.break_before)) {
      notes.push('⚠ 2014 九合一前，直轄市與非直轄縣市分年選舉，斷點已自動區隔。');
    }
    if (unitObjA && unitObjA.by_elections && unitObjA.by_elections.length) {
      const byLinks = unitObjA.by_elections.map(b =>
        `<span class="cand-link tr-by-link" data-sid="${esc(b.sid)}" data-cid="${esc(b.cid)}">${b.year} 補選：${esc(b.winner)}(${b.w_pct}%)</span>`
      ).join(' · ');
      notes.push(`🗳 歷史補選：${byLinks}`);
    }
    const noteBox = document.getElementById('trReformNote');
    noteBox.innerHTML = notes.length ? `<div class="reform-banner">${notes.join(' ｜ ')}</div>` : '';
    noteBox.querySelectorAll('.tr-by-link').forEach(sp => sp.onclick = () => jumpToContest(sp.dataset.sid, sp.dataset.cid));

    const activeBuckets = ['KMT', 'DPP', 'TPP', 'PFP', 'NP', 'IND', 'OTH'].filter(bk => serA.some(d => (d.parties[bk] || 0) >= 2));
    document.getElementById('trLegend').innerHTML =
      activeBuckets.map(bk => `<span class="pl-item"><span class="dot" style="background:${BUCKET_META[bk].color}"></span>${BUCKET_META[bk].name}</span>`).join('') +
      (showTurnout ? `<span class="pl-item"><span class="dot" style="background:#dbb674"></span>投票率</span>` : '');

    const { svg, W, H } = sizeSvg('trChartBox', 'trChartSvg', 420, 240);
    if (!serA.length) {
      svg.appendChild(el('text', { x: W / 2, y: H / 2, 'text-anchor': 'middle', fill: '#888', 'font-size': 13 }, '此地區／選區暫無歷屆資料'));
      document.getElementById('trTbody').innerHTML = '';
      return;
    }

    const L = 48, R = W - 22, T = 22, B = H - 36;
    const allYears = [...new Set([...serA.map(d => d.year), ...serB.map(d => d.year)])].sort((a, b) => a - b);
    const minY = allYears[0], maxY = allYears[allYears.length - 1], spanY = Math.max(1, maxY - minY);
    const xOf = yr => allYears.length === 1 ? (L + R) / 2 : L + ((yr - minY) / spanY) * (R - L);
    const yOf = pct => B - (Math.min(100, pct) / 100) * (B - T);

    function splitSegments(ser) {
      const segs = []; let cur = [];
      ser.forEach(d => { if (d.break_before && cur.length) { segs.push(cur); cur = []; } cur.push(d); });
      if (cur.length) segs.push(cur);
      return segs;
    }

    const segsA = splitSegments(serA);
    if (effTrType === 'bar') {
      const nSlots = serA.length, slotW = (R - L) / Math.max(1, nSlots);
      const slotX = i => L + (i + 0.5) * slotW;
      [0, 20, 40, 60, 80, 100].forEach(g => {
        const y = yOf(g);
        svg.appendChild(el('line', { x1: L, y1: y, x2: R, y2: y, stroke: 'rgba(255,255,255,0.07)' }));
        svg.appendChild(el('text', { x: L - 7, y: y + 4, 'text-anchor': 'end', 'font-size': 10.5, fill: '#888' }, g + '%'));
      });
      serA.forEach((d, i) => {
        const cx = slotX(i);
        if (d.break_before || d.redistrict) {
          const bx = L + i * slotW;
          svg.appendChild(el('line', { x1: bx, y1: T, x2: bx, y2: B, stroke: d.redistrict ? '#fd7e14' : '#dbb674', 'stroke-dasharray': '5 4', 'stroke-width': 1.4, opacity: 0.85 }));
          svg.appendChild(el('text', { x: bx + 4, y: T + 12, 'font-size': 10, fill: d.redistrict ? '#ffc078' : '#dbb674', 'font-weight': 600 }, d.redistrict ? '轄區變動' : '口徑切換'));
        }
        svg.appendChild(el('text', { x: cx, y: B + 17, 'text-anchor': 'middle', 'font-size': 11, fill: '#ccc', 'font-weight': 600 }, d.year));
        const present = activeBuckets.filter(bk => (d.parties[bk] || 0) >= 1.5);
        const m = Math.max(1, present.length), gap = 3;
        const bw = Math.min(26, Math.max(6, (slotW * 0.74 - gap * (m - 1)) / m));
        const x0 = cx - (m * bw + (m - 1) * gap) / 2;
        present.forEach((bk, bi) => {
          const v = d.parties[bk] || 0, y = yOf(v), x = x0 + bi * (bw + gap);
          const rect = el('rect', { x, y, width: bw, height: Math.max(2, B - y), rx: 2.5, fill: BUCKET_META[bk].color, opacity: 0.9 });
          bindTip(rect, () => `<b>${d.year} ${esc(lblA)}</b>${d.note ? '<br>' + esc(d.note) : ''}${d.scope_note ? ' · ' + esc(d.scope_note) : ''}<br>${BUCKET_META[bk].name}：<b>${v.toFixed(2)}%</b>${d.winner ? '<br>最高票：' + esc(d.winner) + (d.w_pct ? ' (' + d.w_pct + '%)' : '') : ''}<br>有效票 ${fmt(d.valid)}｜投票率 ${d.turnout ?? '—'}%`);
          if (d.sid && d.cid) rect.onclick = () => jumpToContest(d.sid, d.cid);
          svg.appendChild(rect);
          if (bw >= 15 && v >= 8) svg.appendChild(el('text', { x: x + bw / 2, y: y - 4, 'text-anchor': 'middle', 'font-size': 9.5, fill: '#ddd', 'pointer-events': 'none' }, Math.round(v)));
        });
      });
      if (showTurnout) {
        const segIdx = []; let cur = [];
        serA.forEach((d, i) => {
          if (d.break_before && cur.length) { segIdx.push(cur); cur = []; }
          if (d.turnout != null) cur.push([slotX(i), yOf(d.turnout), d]);
        });
        if (cur.length) segIdx.push(cur);
        segIdx.forEach(pts => {
          if (pts.length > 1) svg.appendChild(el('polyline', { points: pts.map(p => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' '), fill: 'none', stroke: '#dbb674', 'stroke-width': 1.9, 'stroke-dasharray': '4 3' }));
          pts.forEach(([x, y, d]) => {
            const dot = el('circle', { cx: x, cy: y, r: 3.4, fill: '#dbb674', stroke: '#0c0e13', 'stroke-width': 1 });
            bindTip(dot, () => `<b>${d.year} 投票率：${d.turnout}%</b>（有效票 ${fmt(d.valid)}）`);
            svg.appendChild(dot);
          });
        });
      }
    } else {
      [0, 20, 40, 60, 80, 100].forEach(g => {
        const y = yOf(g);
        svg.appendChild(el('line', { x1: L, y1: y, x2: R, y2: y, stroke: 'rgba(255,255,255,0.07)' }));
        svg.appendChild(el('text', { x: L - 7, y: y + 4, 'text-anchor': 'end', 'font-size': 10.5, fill: '#888' }, g + '%'));
      });
      allYears.forEach(yr => {
        const x = xOf(yr);
        svg.appendChild(el('line', { x1: x, y1: T, x2: x, y2: B, stroke: 'rgba(255,255,255,0.03)' }));
        svg.appendChild(el('text', { x, y: B + 17, 'text-anchor': 'middle', 'font-size': 11, fill: '#bbb' }, yr));
      });
      if (regA && regA.reform_year && regA.reform_year >= minY && regA.reform_year <= maxY) {
        const rx = xOf(regA.reform_year);
        svg.appendChild(el('line', { x1: rx, y1: T, x2: rx, y2: B, stroke: '#dbb674', 'stroke-dasharray': '5 4', 'stroke-width': 1.4, opacity: 0.8 }));
        svg.appendChild(el('text', { x: rx + 4, y: T + 12, 'font-size': 10.5, fill: '#dbb674', 'font-weight': 600 }, `${regA.reform_year} 改制`));
      }
      serA.filter(d => d.redistrict).forEach(d => {
        const rx = xOf(d.year);
        svg.appendChild(el('line', { x1: rx, y1: T, x2: rx, y2: B, stroke: '#fd7e14', 'stroke-dasharray': '4 3', 'stroke-width': 1.4, opacity: 0.85 }));
        svg.appendChild(el('text', { x: rx + 4, y: T + 24, 'font-size': 10, fill: '#ffc078', 'font-weight': 600 }, `${d.year} 轄區變動`));
      });
      if (effTrType === 'area') {
        const stackOrder = ['KMT', 'DPP', 'TPP', 'PFP', 'NP', 'NPP', 'TSU', 'IND', 'OTH'];
        segsA.forEach(seg => {
          if (seg.length < 2) return;
          const cumPrev = seg.map(() => 0);
          stackOrder.forEach(bk => {
            if (!seg.some(d => (d.parties[bk] || 0) > 0)) return;
            const topPts = [], botPts = [];
            seg.forEach((d, i) => {
              const v = d.parties[bk] || 0, x = xOf(d.year);
              botPts.push([x, yOf(cumPrev[i])]); cumPrev[i] += v; topPts.push([x, yOf(cumPrev[i])]);
            });
            svg.appendChild(el('polygon', { points: [...topPts, ...botPts.reverse()].map(p => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' '), fill: BUCKET_META[bk].color, opacity: 0.72, stroke: '#0c0e13', 'stroke-width': 0.8 }));
          });
        });
      } else {
        activeBuckets.forEach(bk => {
          segsA.forEach(seg => {
            const pts = seg.filter(d => (d.parties[bk] || 0) > 0).map(d => [xOf(d.year), yOf(d.parties[bk] || 0)]);
            if (pts.length > 1) svg.appendChild(el('polyline', { points: pts.map(p => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' '), fill: 'none', stroke: BUCKET_META[bk].color, 'stroke-width': (bk === 'KMT' || bk === 'DPP') ? 2.8 : 2 }));
          });
          serA.forEach(d => {
            const v = d.parties[bk] || 0; if (v <= 0) return;
            const dot = el('circle', { cx: xOf(d.year), cy: yOf(v), r: 4.5, fill: BUCKET_META[bk].color, stroke: '#0c0e13', 'stroke-width': 1.5 });
            bindTip(dot, () => `<b>${d.year} ${esc(lblA)}</b>${d.note ? '<br>' + esc(d.note) : ''}${d.scope_note ? ' · ' + esc(d.scope_note) : ''}<br>${BUCKET_META[bk].name}：<b>${v.toFixed(2)}%</b>${d.winner ? '<br>最高票：' + esc(d.winner) + (d.w_pct ? ' (' + d.w_pct + '%)' : '') : ''}<br>有效票 ${fmt(d.valid)}｜投票率 ${d.turnout ?? '—'}%`);
            if (d.sid && d.cid) dot.onclick = () => jumpToContest(d.sid, d.cid);
            svg.appendChild(dot);
          });
        });
        if (serB.length) {
          const segsB = splitSegments(serB);
          ['KMT', 'DPP'].forEach(bk => {
            segsB.forEach(seg => {
              const pts = seg.filter(d => (d.parties[bk] || 0) > 0).map(d => [xOf(d.year), yOf(d.parties[bk] || 0)]);
              if (pts.length > 1) svg.appendChild(el('polyline', { points: pts.map(p => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' '), fill: 'none', stroke: BUCKET_META[bk].color, 'stroke-width': 2, 'stroke-dasharray': '6 4', opacity: 0.78 }));
            });
            serB.forEach(d => {
              const v = d.parties[bk] || 0; if (v <= 0) return;
              const dot = el('circle', { cx: xOf(d.year), cy: yOf(v), r: 3.6, fill: '#0c0e13', stroke: BUCKET_META[bk].color, 'stroke-width': 2 });
              bindTip(dot, () => `<b>[對比] ${d.year} ${esc(lblB)}</b><br>${BUCKET_META[bk].name}：<b>${v.toFixed(2)}%</b>`);
              svg.appendChild(dot);
            });
          });
        }
      }
      if (showTurnout) {
        segsA.forEach(seg => {
          const tPts = seg.filter(d => d.turnout != null).map(d => [xOf(d.year), yOf(d.turnout), d]);
          if (tPts.length > 1) svg.appendChild(el('polyline', { points: tPts.map(p => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' '), fill: 'none', stroke: '#dbb674', 'stroke-width': 1.8, 'stroke-dasharray': '3 3', opacity: 0.88 }));
          tPts.forEach(([x, y, d]) => {
            const dot = el('circle', { cx: x, cy: y, r: 3.2, fill: '#dbb674' });
            bindTip(dot, () => `<b>${d.year} 投票率：${d.turnout}%</b>（有效票 ${fmt(d.valid)}）`);
            svg.appendChild(dot);
          });
        });
      }
    }

    const tb = document.getElementById('trTbody');
    tb.innerHTML = serA.slice().reverse().map(d => {
      const p = d.parties, third = (p.TPP || 0) + (p.PFP || 0) + (p.NP || 0);
      const vStr = d.valid >= 10000 ? (d.valid / 10000).toFixed(1) + '萬' : fmt(d.valid);
      let detailHtml = '', detailTitle = '';
      if (unitObjA) {
        if (d.seats > 1) {
          const sdHtml = formatSeatDist(d.seat_dist);
          detailHtml = `${sdHtml}${d.thresh_pct != null ? ` <small style="color:var(--dim)">檻${d.thresh_pct}%</small>` : ''} · 冠:${esc(d.winner)}`;
          detailTitle = `當選 ${d.seats} 席｜門檻 ${d.thresh_pct ?? '—'}%｜最高票：${d.winner}（${d.w_pct}%）${d.note ? '｜' + d.note : ''}`;
        } else {
          const mTxt = d.margin_pct != null ? ` <small style="color:var(--gold)">+${d.margin_pct}pp</small>` : '';
          detailHtml = `<span class="dot" style="background:${pcol(d.w_party)}"></span><b>${esc(d.winner)}</b>(${d.w_pct}%)${mTxt}`;
          detailTitle = `勝出：${d.winner}（${d.w_party} ${d.w_pct}%）${d.runner ? ' vs ' + d.runner : ''}${d.margin_pct != null ? '｜領先 +' + d.margin_pct + 'pp' : ''}${d.note ? '｜' + d.note : ''}`;
        }
        if (d.redistrict) detailHtml += `<span class="badge b-warn" title="${esc(d.note || '')}">轄區變動</span>`;
      } else {
        const noteText = d.winner || (d.scope_note ? `${d.scope_note} (${vStr})` : `${(d.raw_areas || []).join('·')} (${vStr})`);
        detailHtml = esc(noteText);
        detailTitle = noteText;
      }
      return `
        <tr class="clickable" data-y="${d.year}" data-sid="${esc(d.sid || '')}" data-cid="${esc(d.cid || '')}">
          <td class="mono"><b>${d.year}</b></td>
          <td class="mono" style="color:var(--gold)">${d.turnout != null ? d.turnout.toFixed(1) + '%' : '—'}</td>
          <td class="mono" style="color:var(--kmt)">${p.KMT ? p.KMT.toFixed(1) : '—'}</td>
          <td class="mono" style="color:var(--dpp)">${p.DPP ? p.DPP.toFixed(1) : '—'}</td>
          <td class="mono" style="color:var(--tpp)">${third ? third.toFixed(1) : '—'}</td>
          <td class="mono" style="color:var(--muted)">${p.IND ? p.IND.toFixed(1) : '—'}</td>
          <td class="l" style="color:var(--muted)" title="${esc(detailTitle)}">${detailHtml}</td>
        </tr>`;
    }).join('');
    tb.querySelectorAll('tr').forEach(tr => {
      tr.onclick = () => {
        if (tr.dataset.sid && tr.dataset.cid) {
          jumpToContest(tr.dataset.sid, tr.dataset.cid);
          return;
        }
        const yr = Number(tr.dataset.y);
        const hit = INDEX.contests.find(c => c[2] === oA && c[3] === yr && (gA === 'national' || c[4] === gA));
        if (hit) jumpToContest(hit[0], hit[1]);
      };
    });
  }

  // =========================================================================
  // VIEW 4: 全庫排行（含行政區篩選）
  // =========================================================================
  let rkKind = 'closest';

  function syncRkFilters() {
    const isPpl = (rkKind === 'veterans' || rkKind === 'switchers');
    const oSel = document.getElementById('rkOffice');
    const ySel = document.getElementById('rkYearMin');
    oSel.style.display = isPpl ? 'none' : 'inline-block';
    ySel.style.display = isPpl ? 'none' : 'inline-block';
    if (!isPpl) {
      const invalidByKind = {
        highest_share: new Set(['leg_party', 'council', 'historic']),
        closest: new Set(['leg_party']),
      }[rkKind] || new Set();
      Array.from(oSel.options).forEach(opt => {
        opt.disabled = invalidByKind.has(opt.value);
      });
      if (invalidByKind.has(oSel.value)) oSel.value = '';
    }
  }

  async function initRankingView(silent = false) {
    document.getElementById('rkTableWrap').innerHTML = '<div class="loading">載入全庫排行…</div>';
    await ensureRankings();
    const gSel = document.getElementById('rkRegion');
    INDEX.regions.forEach(r => gSel.appendChild(new Option(r.name, r.id)));
    const oSel = document.getElementById('rkOffice');
    INDEX.offices.forEach(o => oSel.appendChild(new Option(o.name, o.id)));
    document.querySelectorAll('#rkKindSeg button').forEach(b => {
      b.onclick = () => {
        rkKind = b.dataset.k;
        document.querySelectorAll('#rkKindSeg button').forEach(x => x.classList.toggle('on', x === b));
        syncRkFilters();
        renderRankings();
        recordNav(buildRankingState(), 'push');
      };
    });
    gSel.onchange = renderRankings;
    oSel.onchange = renderRankings;
    document.getElementById('rkYearMin').onchange = renderRankings;
    syncRkFilters();
    if (!silent) renderRankings();
  }

  function renderRankings() {
    if (!RANKINGS) return;
    syncRkFilters();
    const fGeo = document.getElementById('rkRegion').value;
    const fOff = document.getElementById('rkOffice').value;
    const yMin = Number(document.getElementById('rkYearMin').value || 0);
    const wrap = document.getElementById('rkTableWrap');
    const geoLabel = fGeo ? `【${REGION_MAP[fGeo]?.name || fGeo}】` : '';
    const emptyMsg = '<div class="loading" style="color:var(--dim)">此篩選條件下無符合紀錄，請調整行政區、職級或年份</div>';

    const TITLES = {
      closest: `${geoLabel}最驚險當選榜（當選門檻 vs 落選頭，有效票 ≥ 1,000）`,
      highest_share: `${geoLabel}最高得票率當選榜（單一席次、非同額）`,
      turnout_hi: `${geoLabel}最高投票率選區（選舉人數 ≥ 5,000）`,
      turnout_lo: `${geoLabel}最低投票率選區（選舉人數 ≥ 5,000）`,
      veterans: `${geoLabel}32 年參選常勝軍（排除重名，參選 ≥ 4 屆）`,
      switchers: `${geoLabel}跨政黨參選紀錄（≥ 3 黨且曾當選）`
    };
    document.getElementById('rkTitle').textContent = TITLES[rkKind];

    if (rkKind === 'closest') {
      const rows = RANKINGS.closest.filter(r => (!fGeo || r.geo === fGeo) && (!fOff || r.office === fOff) && r.year >= yMin);
      if (!rows.length) { wrap.innerHTML = emptyMsg; return; }
      wrap.innerHTML = `<table><colgroup><col style="width:5%"><col style="width:7%"><col style="width:8%"><col style="width:24%"><col style="width:20%"><col style="width:20%"><col style="width:8%"><col style="width:8%"></colgroup><thead><tr>
        <th class="c">#</th><th class="c">年</th><th class="l">職級</th><th class="l">選區</th>
        <th class="l">險勝當選</th><th class="l">惜敗落選頭</th><th>票數差</th><th>率差</th>
      </tr></thead><tbody>${rows.map((r, i) => `
        <tr class="clickable" data-sid="${esc(r.sid)}" data-cid="${esc(r.cid)}">
          <td class="c mono" style="color:var(--dim)">${i + 1}</td>
          <td class="c mono"><b>${r.year}</b></td>
          <td class="l"><span class="badge b-off">${esc(OFFICE_MAP[r.office]?.short || r.office)}</span></td>
          <td class="l" title="${esc(r.area)}">${esc(r.area)}</td>
          <td class="l" title="${esc(r.winner)}（${esc(r.w_party)} ${fmt(r.w_v)}票）"><span class="dot" style="background:${pcol(r.w_party)}"></span><b>${esc(r.winner)}</b> (${fmt(r.w_v)})</td>
          <td class="l" title="${esc(r.loser)}（${esc(r.l_party)} ${fmt(r.l_v)}票）"><span class="dot" style="background:${pcol(r.l_party)}"></span>${esc(r.loser)} (${fmt(r.l_v)})</td>
          <td class="mono" style="color:var(--gold);font-weight:700">+${fmt(r.margin_v)}</td>
          <td class="mono">+${r.margin_pct}pp</td>
        </tr>`).join('')}</tbody></table>`;
      wrap.querySelectorAll('tbody tr').forEach(tr => tr.onclick = () => jumpToContest(tr.dataset.sid, tr.dataset.cid));
    } else if (rkKind === 'highest_share') {
      const rows = RANKINGS.highest_share.filter(r => (!fGeo || r.geo === fGeo) && (!fOff || r.office === fOff) && r.year >= yMin);
      if (!rows.length) { wrap.innerHTML = emptyMsg; return; }
      wrap.innerHTML = `<table><colgroup><col style="width:5%"><col style="width:7%"><col style="width:8%"><col style="width:24%"><col style="width:15%"><col style="width:14%"><col style="width:11%"><col style="width:9%"><col style="width:7%"></colgroup><thead><tr>
        <th class="c">#</th><th class="c">年</th><th class="l">職級</th><th class="l">選區</th>
        <th class="l">當選人</th><th class="l">政黨</th><th>得票數</th><th>得票率</th><th class="c">參選人</th>
      </tr></thead><tbody>${rows.map((r, i) => `
        <tr class="clickable" data-sid="${esc(r.sid)}" data-cid="${esc(r.cid)}">
          <td class="c mono" style="color:var(--dim)">${i + 1}</td>
          <td class="c mono"><b>${r.year}</b></td>
          <td class="l"><span class="badge b-off">${esc(OFFICE_MAP[r.office]?.short || r.office)}</span></td>
          <td class="l" title="${esc(r.area)}">${esc(r.area)}</td>
          <td class="l" title="${esc(r.name)}"><b>${esc(r.name)}</b></td>
          <td class="l" title="${esc(r.party)}"><span class="dot" style="background:${pcol(r.party)}"></span>${esc(r.party)}</td>
          <td class="mono">${fmt(r.votes)}</td>
          <td class="mono" style="color:var(--jade);font-weight:700">${r.pct.toFixed(2)}%</td>
          <td class="mono">${r.n_cands}</td>
        </tr>`).join('')}</tbody></table>`;
      wrap.querySelectorAll('tbody tr').forEach(tr => tr.onclick = () => jumpToContest(tr.dataset.sid, tr.dataset.cid));
    } else if (rkKind === 'turnout_hi' || rkKind === 'turnout_lo') {
      const rows = RANKINGS[rkKind].filter(r => (!fGeo || r.geo === fGeo) && (!fOff || r.office === fOff) && r.year >= yMin);
      if (!rows.length) { wrap.innerHTML = emptyMsg; return; }
      wrap.innerHTML = `<table><colgroup><col style="width:6%"><col style="width:8%"><col style="width:10%"><col style="width:36%"><col style="width:14%"><col style="width:13%"><col style="width:13%"></colgroup><thead><tr>
        <th class="c">#</th><th class="c">年</th><th class="l">職級</th><th class="l">選區</th>
        <th>投票率</th><th>選舉人數</th><th>有效票</th>
      </tr></thead><tbody>${rows.map((r, i) => `
        <tr class="clickable" data-sid="${esc(r.sid)}" data-cid="${esc(r.cid)}">
          <td class="c mono" style="color:var(--dim)">${i + 1}</td>
          <td class="c mono"><b>${r.year}</b></td>
          <td class="l"><span class="badge b-off">${esc(OFFICE_MAP[r.office]?.short || r.office)}</span></td>
          <td class="l" title="${esc(r.area)}">${esc(r.area)}</td>
          <td class="mono" style="color:var(--gold);font-weight:700">${r.turnout.toFixed(2)}%</td>
          <td class="mono">${fmt(r.electors)}</td>
          <td class="mono">${fmt(r.valid)}</td>
        </tr>`).join('')}</tbody></table>`;
      wrap.querySelectorAll('tbody tr').forEach(tr => tr.onclick = () => jumpToContest(tr.dataset.sid, tr.dataset.cid));
    } else {
      const rows = RANKINGS[rkKind].filter(r => !fGeo || r.geos.includes(fGeo));
      if (!rows.length) { wrap.innerHTML = emptyMsg; return; }
      wrap.innerHTML = `<table><colgroup><col style="width:5%"><col style="width:13%"><col style="width:7%"><col style="width:7%"><col style="width:8%"><col style="width:34%"><col style="width:26%"></colgroup><thead><tr>
        <th class="c">#</th><th class="l">人物姓名</th><th class="c">參選</th><th class="c">當選</th><th class="c">勝率</th><th class="l">曾代表政黨</th><th class="l">參選縣市</th>
      </tr></thead><tbody>${rows.map((r, i) => `
        <tr class="clickable" data-ppl="${esc(r.n)}">
          <td class="c mono" style="color:var(--dim)">${i + 1}</td>
          <td class="l" title="${esc(r.n)}"><b>${esc(r.n)}</b></td>
          <td class="c mono">${r.cnt}</td>
          <td class="c mono" style="color:var(--jade);font-weight:700">${r.won}</td>
          <td class="c mono">${Math.round(r.won / r.cnt * 100)}%</td>
          <td class="l" title="${esc(r.parties.join('、'))}">${r.parties.map(pt => `<span class="badge b-off"><span class="dot" style="background:${pcol(pt)}"></span>${esc(pt)}</span>`).join('')}</td>
          <td class="l" style="color:var(--muted)" title="${esc(r.geos.map(g => REGION_MAP[g]?.name || g).join('、'))}">${r.geos.map(g => REGION_MAP[g]?.name || g).join('、')}</td>
        </tr>`).join('')}</tbody></table>`;
      wrap.querySelectorAll('tbody tr').forEach(tr => tr.onclick = () => jumpToPerson(tr.dataset.ppl));
    }
  }

  function parseHashToState(rawHash) {
    const hash = String(rawHash || '').replace(/^#/, '');
    if (!hash) return null;
    const parts = hash.split('/').map(p => { try { return decodeURIComponent(p); } catch { return p; } });
    if (parts[0] === 'scorecard' && parts[1] && parts[2]) {
      return { view: 'scorecard', sid: parts[1], cid: parts[2], mapGeo: parts[3] || '' };
    }
    if (parts[0] === 'person') return { view: 'person', name: parts[1] || '' };
    if (parts[0] === 'trend') return { view: 'trend', geo: parts[1] || 'national', office: parts[2] || 'president', unitId: parts[3] || '' };
    if (parts[0] === 'ranking') return { view: 'ranking', kind: parts[1] || 'closest' };
    return null;
  }

  // ===== Bootstrap =====
  async function boot() {
    INDEX = await fetchJson('index.json');
    INDEX.offices.forEach(o => OFFICE_MAP[o.id] = o);
    INDEX.regions.forEach(r => REGION_MAP[r.id] = r);
    const m = INDEX.meta;
    document.getElementById('metaSub').textContent =
      `${m.year_min}–${m.year_max} · ${fmt(m.total_contests)} 場 · ${fmt(m.total_people)} 人`;

    setTimeout(() => { ensurePeople().catch(() => {}); }, 250);

    const hash = location.hash.replace(/^#/, '');
    const parts = hash.split('/').map(p => { try { return decodeURIComponent(p); } catch { return p; } });
    if (parts[0] === 'scorecard' && parts[1] && parts[2]) {
      await jumpToContest(parts[1], parts[2], 'replace', parts[3]);
    } else if (parts[0] === 'person' && parts[1]) {
      await jumpToPerson(parts[1], 'replace');
    } else if (parts[0] === 'trend' && parts[1]) {
      await jumpToTrend(parts[1], parts[2] || 'mayor', parts[3] || '', 'replace');
    } else if (parts[0] === 'ranking') {
      if (parts[1]) rkKind = parts[1];
      await switchView('ranking', false);
      document.querySelectorAll('#rkKindSeg button').forEach(x => x.classList.toggle('on', x.dataset.k === rkKind));
      renderRankings();
      recordNav(buildRankingState(), 'replace');
    } else if (['scorecard', 'person', 'trend'].includes(parts[0])) {
      await switchView(parts[0], false);
      if (parts[0] === 'scorecard') recordNav(buildScorecardState(), 'replace');
      if (parts[0] === 'person') recordNav(buildPersonState(), 'replace');
      if (parts[0] === 'trend') recordNav(buildTrendState(), 'replace');
    } else {
      await switchView('scorecard', false);
      recordNav(buildScorecardState(), 'replace');
    }
  }

  boot().catch(err => {
    document.getElementById('scBody').innerHTML = `<div class="loading" style="color:var(--crimson)">初始化失敗：${esc(err.message)}</div>`;
  });
})();
