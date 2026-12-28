(() => {
  'use strict';

  // 1. Reading progress bar
  const progressBar = document.getElementById('progressBar');
  let ticking = false;
  const updateProgress = () => {
    const scrollTop = window.scrollY || document.documentElement.scrollTop;
    const docHeight = document.documentElement.scrollHeight - window.innerHeight;
    const pct = docHeight > 0 ? Math.min(100, Math.max(0, (scrollTop / docHeight) * 100)) : 0;
    if (progressBar) progressBar.style.width = `${pct}%`;
    ticking = false;
  };
  window.addEventListener('scroll', () => {
    if (!ticking) {
      window.requestAnimationFrame(updateProgress);
      ticking = true;
    }
  }, { passive: true });
  updateProgress();

  // 2. Active chapter pill highlight
  const navLinks = Array.from(document.querySelectorAll('.nav-links a[href^="#"]'));
  const sections = navLinks
    .map(a => document.querySelector(a.getAttribute('href')))
    .filter(Boolean);

  if ('IntersectionObserver' in window && sections.length) {
    const secObserver = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          const id = `#${entry.target.id}`;
          navLinks.forEach(link => {
            const isMatch = link.getAttribute('href') === id;
            link.classList.toggle('active', isMatch);
            if (isMatch) {
              link.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
            }
          });
        }
      });
    }, { rootMargin: '-25% 0px -65% 0px', threshold: 0 });
    sections.forEach(sec => secObserver.observe(sec));
  }

  // 3. Progressive reveal animations
  if ('IntersectionObserver' in window) {
    document.documentElement.classList.add('js-reveal');
    const revObserver = new IntersectionObserver((entries, obs) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add('visible');
          obs.unobserve(entry.target);
        }
      });
    }, { rootMargin: '120px 0px 120px 0px', threshold: 0 });

    document.querySelectorAll('.reveal').forEach(el => revObserver.observe(el));
  }

  // 4. Fullscreen lightbox with touch swipe + keyboard navigation
  const lightbox = document.getElementById('lightbox');
  const lbImg = document.getElementById('lbImg');
  const lbTitle = document.getElementById('lbTitle');
  const lbCaption = document.getElementById('lbCaption');
  const lbCounter = document.getElementById('lbCounter');
  const lbClose = document.getElementById('lbClose');
  const lbPrev = document.getElementById('lbPrev');
  const lbNext = document.getElementById('lbNext');

  const figures = Array.from(document.querySelectorAll('figure[data-lightbox]'));
  let currentIdx = -1;

  const renderLightbox = (idx) => {
    if (!figures.length) return;
    currentIdx = (idx + figures.length) % figures.length;
    const fig = figures[currentIdx];
    const img = fig.querySelector('img');
    const title = fig.querySelector('.cap-title')?.textContent?.trim() || img?.alt || '';
    const meta = fig.querySelector('.cap-meta')?.textContent?.trim() || '';
    const desc = fig.querySelector('.cap-desc')?.textContent?.trim() || '';
    const code = fig.dataset.code || '';

    lbImg.src = img.getAttribute('src');
    lbImg.alt = title;
    lbTitle.textContent = title;
    lbCaption.textContent = [meta, desc].filter(Boolean).join(' — ');
    lbCounter.textContent = `${String(currentIdx + 1).padStart(2, '0')} / ${figures.length}${code ? ` · ${code}` : ''}`;

    // Preload only the immediately following image when Lightbox is active
    if (figures.length > 1) {
      const nextSrc = figures[(currentIdx + 1) % figures.length].querySelector('img')?.getAttribute('src');
      if (nextSrc) {
        const pre = new Image();
        pre.decoding = 'async';
        pre.src = nextSrc;
      }
    }
  };

  const openLightbox = (idx) => {
    renderLightbox(idx);
    lightbox.classList.add('open');
    lightbox.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';
  };

  const closeLightbox = () => {
    lightbox.classList.remove('open');
    lightbox.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';
  };

  figures.forEach((fig, idx) => {
    fig.setAttribute('tabindex', '0');
    fig.setAttribute('role', 'button');
    fig.addEventListener('click', () => openLightbox(idx));
    fig.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        openLightbox(idx);
      }
    });
  });

  lbClose?.addEventListener('click', closeLightbox);
  lbPrev?.addEventListener('click', () => renderLightbox(currentIdx - 1));
  lbNext?.addEventListener('click', () => renderLightbox(currentIdx + 1));

  lightbox?.addEventListener('click', (e) => {
    if (e.target === lightbox || e.target.classList.contains('lb-stage')) {
      closeLightbox();
    }
  });

  document.addEventListener('keydown', (e) => {
    if (!lightbox?.classList.contains('open')) return;
    if (e.key === 'Escape') closeLightbox();
    if (e.key === 'ArrowLeft') renderLightbox(currentIdx - 1);
    if (e.key === 'ArrowRight') renderLightbox(currentIdx + 1);
  });

  let touchStartX = 0;
  let touchStartY = 0;
  lightbox?.addEventListener('touchstart', (e) => {
    if (e.touches.length === 1) {
      touchStartX = e.touches[0].clientX;
      touchStartY = e.touches[0].clientY;
    }
  }, { passive: true });

  lightbox?.addEventListener('touchend', (e) => {
    if (e.changedTouches.length === 1) {
      const dx = e.changedTouches[0].clientX - touchStartX;
      const dy = e.changedTouches[0].clientY - touchStartY;
      if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy) * 1.4) {
        renderLightbox(dx > 0 ? currentIdx - 1 : currentIdx + 1);
      }
    }
  }, { passive: true });

  // 5. Progressive image loading, skeleton feedback, auto-retry & gentle background prefetch
  const allImgs = Array.from(document.querySelectorAll('main img, header img'))
    .filter((img) => img.getAttribute('src'));

  const markFrameLoaded = (img) => {
    const frame = img.closest('.photo-frame, .preview-tile, .collage-tile');
    if (frame) frame.classList.remove('img-loading');
  };

  const bindImageLifecycle = (img) => {
    const frame = img.closest('.photo-frame, .preview-tile, .collage-tile');
    if (frame && (!img.complete || img.naturalWidth === 0)) {
      frame.classList.add('img-loading');
    }
    img.addEventListener('load', () => markFrameLoaded(img));
    img.addEventListener('error', () => {
      if (!img.dataset.retried) {
        img.dataset.retried = '1';
        const rawSrc = img.getAttribute('src') || '';
        if (rawSrc) {
          setTimeout(() => {
            img.src = rawSrc + (rawSrc.includes('?') ? '&' : '?') + 'r=1';
          }, 700);
          return;
        }
      }
      markFrameLoaded(img);
    });
    if (img.complete && img.naturalWidth > 0) markFrameLoaded(img);
  };

  allImgs.forEach(bindImageLifecycle);

  const promoteImg = (img) => {
    if (!img || img.dataset.promoted) return;
    img.dataset.promoted = '1';
    img.loading = 'eager';
    img.removeAttribute('loading');
  };

  // Immediate priority: above-the-fold hero, preview strip & opening lenses
  document.querySelectorAll('.hero img, .preview-strip img, .lens-grid img').forEach(promoteImg);

  // Lookahead observer: start loading ~2 screens before entering viewport
  const lazyImgs = allImgs.filter((img) => !img.dataset.promoted);
  if ('IntersectionObserver' in window && lazyImgs.length) {
    const lookaheadObs = new IntersectionObserver((entries, obs) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          promoteImg(entry.target);
          obs.unobserve(entry.target);
        }
      });
    }, { rootMargin: '1600px 0px 1600px 0px', threshold: 0 });
    lazyImgs.forEach((img) => lookaheadObs.observe(img));
  } else {
    lazyImgs.forEach(promoteImg);
  }

  // Chapter anchor jump: immediately prioritize all images inside the target section
  document.querySelectorAll('a[href^="#"]').forEach((link) => {
    link.addEventListener('click', () => {
      const targetId = link.getAttribute('href');
      if (!targetId || targetId.length < 2) return;
      const sec = document.querySelector(targetId);
      if (sec) sec.querySelectorAll('img').forEach(promoteImg);
    });
  });

  // Gentle background prefetch queue (4 concurrent slots) after hero settles
  const saveData = Boolean(navigator.connection && navigator.connection.saveData);
  if (!saveData && lazyImgs.length) {
    let prefetchStarted = false;
    const startBackgroundPrefetch = () => {
      if (prefetchStarted) return;
      prefetchStarted = true;

      // Prioritize main exhibit photos first, decorative card backgrounds second
      const primary = lazyImgs.filter((img) => !img.classList.contains('card-bg-img'));
      const secondary = lazyImgs.filter((img) => img.classList.contains('card-bg-img'));
      const queue = primary.concat(secondary);
      let cursor = 0;
      const CONCURRENCY = 4;

      const pump = () => {
        while (cursor < queue.length) {
          const img = queue[cursor++];
          if (img.complete && img.naturalWidth > 0) continue;
          let settled = false;
          const next = () => {
            if (settled) return;
            settled = true;
            pump();
          };
          img.addEventListener('load', next, { once: true });
          img.addEventListener('error', next, { once: true });
          setTimeout(next, 5000);
          promoteImg(img);
          return;
        }
      };

      for (let i = 0; i < CONCURRENCY; i++) pump();
    };

    const heroImg = document.querySelector('.hero-bg img');
    if (heroImg && !heroImg.complete) {
      heroImg.addEventListener('load', () => setTimeout(startBackgroundPrefetch, 200), { once: true });
      setTimeout(startBackgroundPrefetch, 900);
    } else {
      setTimeout(startBackgroundPrefetch, 200);
    }
  }
})();
