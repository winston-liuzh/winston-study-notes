(() => {
  'use strict';

  const CATEGORY_META = {
    all: { label: '全部', icon: '' },
    study: { label: '学习笔记', icon: '' },
    invest: { label: '投资笔记', icon: '' },
    election: { label: '选举研究', icon: '' },
    travel: { label: '旅游笔记', icon: '' },
    cooking: { label: '烹饪笔记', icon: '' },
    projects: { label: '互动工具', icon: '' }
  };

  const SVG_THEMES = {
    map: '<svg class="entry-svg" viewBox="0 0 140 140" fill="none" stroke="#dbb674" stroke-width="1.6" aria-hidden="true"><circle cx="70" cy="70" r="54"/><ellipse cx="70" cy="70" rx="26" ry="54"/><path d="M16 70 H124 M24 44 H116 M24 96 H116"/><path d="M40 58 L66 42 L98 62 L84 94 L50 86 Z" stroke="#58a6c9" stroke-width="2"/></svg>',
    invest: '<svg class="entry-svg" viewBox="0 0 140 140" fill="none" stroke="#dbb674" stroke-width="1.6" aria-hidden="true"><path d="M22 108 H118 M22 30 V108"/><path d="M28 92 L52 74 L74 82 L98 48 L114 38" stroke="#52ad8d" stroke-width="2.2"/><circle cx="52" cy="74" r="3.5" fill="#dbb674"/><circle cx="74" cy="82" r="3.5" fill="#dbb674"/><circle cx="98" cy="48" r="3.5" fill="#52ad8d"/><path d="M26 60 H114" stroke-dasharray="4 4" opacity="0.65"/></svg>',
    election: '<svg class="entry-svg" viewBox="0 0 140 140" fill="none" stroke="#dbb674" stroke-width="1.6" aria-hidden="true"><path d="M20 108 H120 M20 26 V108" opacity="0.75"/><rect x="30" y="56" width="16" height="52" rx="3" stroke="#4c8bf5" stroke-width="2"/><rect x="56" y="42" width="16" height="66" rx="3" stroke="#40c057" stroke-width="2"/><rect x="82" y="72" width="16" height="36" rx="3" stroke="#20c997" stroke-width="2"/><path d="M26 48 L54 38 L86 58 L114 34" stroke="#dbb674" stroke-width="1.8" stroke-dasharray="4 3"/></svg>',
    travel: '<svg class="entry-svg" viewBox="0 0 140 140" fill="none" stroke="#52ad8d" stroke-width="1.6" aria-hidden="true"><path d="M16 106 L52 46 L76 80 L94 56 L124 106 Z"/><circle cx="98" cy="34" r="12" stroke="#dbb674"/></svg>',
    cooking: '<svg class="entry-svg" viewBox="0 0 140 140" fill="none" stroke="#d9914c" stroke-width="1.6" aria-hidden="true"><path d="M28 76 H112 C112 102 92 114 70 114 C48 114 28 102 28 76 Z"/><path d="M46 58 Q50 42 46 30 M70 54 Q74 38 70 26 M94 58 Q98 42 94 30"/></svg>'
  };

  const host = window.location.hostname;
  const isLocalHost = ['localhost', '127.0.0.1', ''].includes(host)
    || /^(192\.168\.|10\.|172\.(1[6-9]|2\d|3[0-1])\.)/.test(host)
    || host.endsWith('.local');
  const tabsEl = document.getElementById('catTabs');
  const gridEl = document.getElementById('cardsGrid');
  const searchEl = document.getElementById('searchInput');
  const modeBadge = document.getElementById('modeBadge');

  let allEntries = [];
  let activeCat = 'all';
  let query = '';

  const loadJsonSafe = async (url) => {
    try {
      const res = await fetch(url, { cache: 'no-cache' });
      if (!res.ok) return null;
      return await res.json();
    } catch {
      return null;
    }
  };

  const escapeHtml = (str = '') => String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');

  const getVisibleEntries = () => {
    return allEntries.filter(item => {
      // public: always shown on hub
      // unlisted: hidden from public hub, accessible by direct URL (shown locally)
      // private: stored in .gitignore'd private/ + catalog.private.json, ONLY shown locally
      if (item.visibility === 'public') return true;
      return isLocalHost;
    });
  };

  const renderTabs = (entries) => {
    const counts = { all: entries.length };
    Object.keys(CATEGORY_META).forEach(k => {
      if (k !== 'all') counts[k] = entries.filter(e => e.category === k).length;
    });

    const visibleCats = Object.entries(CATEGORY_META).filter(([key]) => {
      if (key === 'all') return true;
      return isLocalHost || (counts[key] ?? 0) > 0;
    });

    if (!visibleCats.some(([key]) => key === activeCat)) {
      activeCat = 'all';
    }

    tabsEl.innerHTML = visibleCats.map(([key, meta]) => {
      const isActive = key === activeCat ? ' active' : '';
      return `<button type="button" class="cat-tab${isActive}" data-cat="${key}">${meta.label}<span class="count">${counts[key] ?? 0}</span></button>`;
    }).join('');

    tabsEl.querySelectorAll('.cat-tab').forEach(btn => {
      btn.addEventListener('click', () => {
        activeCat = btn.dataset.cat;
        render();
      });
    });
  };

  const renderCards = (entries) => {
    const q = query.trim().toLowerCase();
    const filtered = entries.filter(item => {
      if (activeCat !== 'all' && item.category !== activeCat) return false;
      if (!q) return true;
      const hay = [item.title, item.summary, ...(item.tags || [])].join(' ').toLowerCase();
      return hay.includes(q);
    });

    if (!filtered.length) {
      gridEl.innerHTML = '<div class="empty-state">该分类下暂无匹配笔记。可在 <code>data/catalog.json</code> 中平级新增条目。</div>';
      return;
    }

    gridEl.innerHTML = filtered.map(item => {
      const catLabel = CATEGORY_META[item.category]?.label || item.category;
      const vis = item.visibility || 'public';
      const visLabel = vis === 'private' ? 'private · 仅本地' : (vis === 'unlisted' ? 'unlisted · 链接可见' : 'public');
      const planned = Boolean(item.planned);
      const themeClass = item.theme ? ` theme-${escapeHtml(item.theme)}` : '';
      const bgImg = item.cover ? `<img class="entry-bg" src="${escapeHtml(item.cover)}" alt="" loading="lazy" decoding="async">` : '';
      const svgBg = !item.cover && item.theme && SVG_THEMES[item.theme] ? SVG_THEMES[item.theme] : '';
      const tagsHtml = (item.tags || []).map(t => `<span class="tag">${escapeHtml(t)}</span>`).join('');
      const tagName = planned ? 'div' : 'a';
      const hrefAttr = planned ? '' : ` href="${escapeHtml(item.path)}"`;

      return `
        <${tagName} class="entry-card${themeClass}${planned ? ' is-planned' : ''}"${hrefAttr}>
          ${bgImg}
          ${svgBg}
          <div class="entry-top">
            <span class="cat-pill">${escapeHtml(catLabel)}</span>
            <span class="vis-pill vis-${escapeHtml(vis)}">${escapeHtml(visLabel)}</span>
          </div>
          <h2>${escapeHtml(item.title)}</h2>
          <p>${escapeHtml(item.summary)}</p>
          <div class="entry-tags">${tagsHtml}</div>
        </${tagName}>
      `;
    }).join('');
  };

  const render = () => {
    const visible = getVisibleEntries();
    renderTabs(visible);
    renderCards(visible);
  };

  searchEl?.addEventListener('input', (e) => {
    query = e.target.value;
    render();
  });

  const init = async () => {
    const pub = await loadJsonSafe('./data/catalog.json');
    const pubItems = Array.isArray(pub?.items) ? pub.items : [];
    let privItems = [];

    if (isLocalHost) {
      const priv = await loadJsonSafe('./data/catalog.private.json');
      if (Array.isArray(priv?.items)) {
        privItems = priv.items.map(x => ({ ...x, visibility: x.visibility || 'private' }));
      }
      if (modeBadge) {
        modeBadge.textContent = privItems.length
          ? `本地模式 · 已合并 ${privItems.length} 篇私密笔记`
          : '本地模式 · 支持加载 private 笔记';
        modeBadge.classList.add('local');
      }
    } else if (modeBadge) {
      modeBadge.textContent = '公开模式 · 仅展示 public 笔记';
    }

    allEntries = [...pubItems, ...privItems];
    render();
  };

  init();
})();
