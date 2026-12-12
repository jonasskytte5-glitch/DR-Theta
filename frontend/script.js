/* =========================================================
   DR – Theta · frontend (studieprojekt)
   Vanilla JS. Debatten foregår på Theta – siden linker dertil.
   Artiklerne hentes fra REST API'et på samme server:
     GET /api/articles         alle artikler (DR - THETA-siden)
     GET /api/articles/{id}    én artikel     (artikel.html)
   ========================================================= */
(() => {
  'use strict';

  const API_BASE = '/api';

  /* ---------- REST-klient ---------- */
  async function apiGet(path) {
    const res = await fetch(API_BASE + path, { headers: { Accept: 'application/json' } });
    if (!res.ok) {
      const err = new Error('Der skete en fejl (' + res.status + ').');
      err.status = res.status;
      throw err;
    }
    return res.json();
  }

  function initials(name) {
    const p = name.trim().split(/\s+/);
    return ((p[0] || '').charAt(0) + (p.length > 1 ? p[p.length - 1].charAt(0) : '')).toUpperCase();
  }

  function formatDate(iso) {
    const d = new Date(iso);
    return d.toLocaleDateString('da-DK', { day: 'numeric', month: 'short', year: 'numeric' }) +
      ' kl. ' + d.toLocaleTimeString('da-DK', { hour: '2-digit', minute: '2-digit' });
  }

  /* =========================================================
     Burgermenu
     ========================================================= */
  const burger = document.querySelector('.js-burger');
  const siteMenu = document.getElementById('site-menu');

  function setMenu(open) {
    if (!burger || !siteMenu) return;
    burger.setAttribute('aria-expanded', String(open));
    burger.setAttribute('aria-label', open ? 'Luk menu' : 'Åbn menu');
    siteMenu.hidden = !open;
  }

  if (burger && siteMenu) {
    burger.addEventListener('click', () => setMenu(siteMenu.hidden));
    siteMenu.addEventListener('click', (e) => { if (e.target.closest('a')) setMenu(false); });
    document.addEventListener('click', (e) => {
      if (!siteMenu.hidden && !e.target.closest('.site-header')) setMenu(false);
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !siteMenu.hidden) {
        setMenu(false);
        burger.focus();
      }
    });
  }

  /* =========================================================
     Seneste nyt – pilene roterer nyhederne
     ========================================================= */
  const track = document.querySelector('.js-ticker-track');

  function slideTicker(direction) {
    const items = track.children;
    if (items.length < 2) return;
    if (direction > 0) track.appendChild(items[0]);
    else track.insertBefore(items[items.length - 1], items[0]);
    track.scrollLeft = 0;
    track.classList.remove('is-sliding-next', 'is-sliding-prev');
    void track.offsetWidth; // genstart animationen
    track.classList.add(direction > 0 ? 'is-sliding-next' : 'is-sliding-prev');
  }

  if (track) {
    document.querySelector('.js-ticker-next').addEventListener('click', () => slideTicker(1));
    document.querySelector('.js-ticker-prev').addEventListener('click', () => slideTicker(-1));
  }

  /* =========================================================
     Forside ↔ DR - THETA (hash-routing på index.html)
     ========================================================= */
  const frontView = document.getElementById('forside');
  const thetaView = document.getElementById('theta');

  function route() {
    if (!frontView || !thetaView) return;
    const hash = location.hash;
    const isTheta = hash === '#theta';
    if (!isTheta && hash !== '' && hash !== '#forside') return; // fx skip-link

    frontView.hidden = isTheta;
    thetaView.hidden = !isTheta;
    document.title = isTheta ? 'DR - THETA · Debat med rigtige navne (prototype)' : 'DR – Nyheder (prototype)';

    document.querySelectorAll('[data-nav]').forEach((link) => {
      const active = link.getAttribute('data-nav') === (isTheta ? 'theta' : 'nyheder');
      link.classList.toggle('is-active', active);
      if (active) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });
    window.scrollTo(0, 0);
    if (isTheta) loadArticleList();
  }

  window.addEventListener('hashchange', route);

  /* ---------- Artikler med debat på Theta (GET /api/articles) ---------- */
  const articleList = document.querySelector('.js-debates');

  function buildArticleItem(a) {
    const li = document.createElement('li');
    li.className = 'debate-item';
    li.innerHTML =
      '<a>' +
        '<span>' +
          '<span class="kicker kicker--inline"></span>' +
          '<span class="debate-item__title"></span>' +
          '<span class="debate-item__meta">Læs artiklen og debattér på Theta</span>' +
        '</span>' +
        '<span class="debate-item__count" aria-hidden="true">→</span>' +
      '</a>';
    li.querySelector('a').href = 'artikel.html?id=' + encodeURIComponent(a.id);
    li.querySelector('.kicker').textContent = a.kicker;
    li.querySelector('.debate-item__title').textContent = a.title;
    return li;
  }

  async function loadArticleList() {
    if (!articleList) return;
    try {
      const articles = await apiGet('/articles');
      articleList.replaceChildren(...articles.map(buildArticleItem));
    } catch (err) {
      const li = document.createElement('li');
      li.className = 'status-message status-message--error';
      li.textContent = 'Kunne ikke hente artiklerne. Prøv igen senere.';
      articleList.replaceChildren(li);
    }
  }

  /* =========================================================
     Artikel (GET /api/articles/{id})
     ========================================================= */
  const articleEl = document.querySelector('.article');
  const articleId = Number(new URLSearchParams(location.search).get('id')) || 1;

  function setText(selector, value) {
    const el = document.querySelector(selector);
    if (el) el.textContent = value;
  }

  async function loadArticle() {
    try {
      const a = await apiGet('/articles/' + articleId);
      setText('.js-article-kicker', a.kicker);
      setText('.js-article-title', a.title);
      setText('.js-article-lead', a.lead);
      setText('.js-article-author', a.author_name);
      setText('.js-article-role', a.author_role);
      setText('.js-article-initials', initials(a.author_name));
      setText('.js-article-date', formatDate(a.published_at));
      const img = document.querySelector('.js-article-image');
      if (img) img.src = a.image_url;

      const body = document.querySelector('.js-article-body');
      body.replaceChildren(...a.body.map((paragraph) => {
        const isHeading = paragraph.startsWith('## ');
        const el = document.createElement(isHeading ? 'h2' : 'p');
        el.textContent = isHeading ? paragraph.slice(3) : paragraph;
        return el;
      }));
      document.title = a.title + ' – DR (prototype)';
    } catch (err) {
      if (err.status === 404) {
        setText('.js-article-title', 'Artiklen findes ikke');
        setText('.js-article-lead', 'Prøv at gå tilbage til forsiden.');
      }
      // Ved netværksfejl beholdes den statiske artikel i HTML'en.
    }
  }

  /* ---------- Start ---------- */
  route();
  if (articleEl) loadArticle();
})();
