/* =========================================================
   DR – Theta · frontend (studieprojekt)
   Vanilla JS. Al data hentes fra REST API'et på samme server:
     GET    /api/articles/{id}            artikel
     GET    /api/articles/{id}/comments   debatten          (Read)
     POST   /api/articles/{id}/comments   skriv kommentar   (Create)
     PUT    /api/comments/{id}            rediger           (Update)
     DELETE /api/comments/{id}            slet              (Delete)
     POST   /api/comments/{id}/likes      synes godt om
     DELETE /api/comments/{id}/likes      fjern synes godt om
     POST   /api/sessions                 log ind (simuleret MitID)
     DELETE /api/sessions/current         log ud
     GET    /api/debates                  seneste debatter
   Login-token gemmes i localStorage, så det overlever et sideskift.
   ========================================================= */
(() => {
  'use strict';

  const API_BASE = '/api';
  const SESSION_KEY = 'drTheta.session';
  const OFFLINE_MESSAGE = 'Kan ikke kontakte serveren. Start den med »python run.py« og åbn http://localhost:8000.';
  const HEART_PATH = 'M12 20.5s-7.5-4.6-9.4-9C1.2 8.2 3.2 4.8 6.6 4.8c2.1 0 3.6 1.2 5.4 3.2 1.8-2 3.3-3.2 5.4-3.2 3.4 0 5.4 3.4 4 6.7-1.9 4.4-9.4 9-9.4 9z';
  const CHECK_SVG = '<svg viewBox="0 0 24 24" width="11" height="11" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const BUBBLE_SVG = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M4 5h16v11H9l-5 4z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>';

  /* =========================================================
     Session (token + bruger) i localStorage
     ========================================================= */
  function getSession() {
    try { return JSON.parse(localStorage.getItem(SESSION_KEY)); } catch (e) { return null; }
  }
  function setSession(session) {
    try { localStorage.setItem(SESSION_KEY, JSON.stringify(session)); } catch (e) { /* privat tilstand */ }
  }
  function clearSession() {
    try { localStorage.removeItem(SESSION_KEY); } catch (e) { /* ignorer */ }
  }
  function getUser() {
    const session = getSession();
    return session ? session.user : null;
  }

  /* =========================================================
     REST-klient: HTTP-metode + URI + JSON-body → JSON-svar
     ========================================================= */
  class ApiError extends Error {
    constructor(status, message) {
      super(message);
      this.status = status;
    }
  }

  function errorMessage(data, status) {
    if (data && typeof data.detail === 'string') return data.detail;
    if (status === 422) return 'Ugyldige data.';
    return 'Der skete en fejl (' + status + ').';
  }

  async function api(method, path, body) {
    const headers = { Accept: 'application/json' };
    if (body !== undefined) headers['Content-Type'] = 'application/json';
    const session = getSession();
    if (session) headers.Authorization = 'Bearer ' + session.token;

    let res;
    try {
      res = await fetch(API_BASE + path, {
        method,
        headers,
        body: body !== undefined ? JSON.stringify(body) : undefined,
      });
    } catch (e) {
      throw new ApiError(0, OFFLINE_MESSAGE);
    }

    if (res.status === 204) return null;
    const data = await res.json().catch(() => null);
    if (!res.ok) {
      if (res.status === 401 && session) { // token er udløbet eller ugyldigt
        clearSession();
        renderAuth();
      }
      throw new ApiError(res.status, errorMessage(data, res.status));
    }
    return data;
  }

  /* =========================================================
     Hjælpere
     ========================================================= */
  function hashString(str) {
    let h = 0;
    for (let i = 0; i < str.length; i++) h = (h * 31 + str.charCodeAt(i)) >>> 0;
    return h;
  }
  function avatarClass(name) { return 'avatar--' + ((hashString(name) % 5) + 1); }
  function initials(name) {
    const p = name.trim().split(/\s+/);
    return ((p[0] || '').charAt(0) + (p.length > 1 ? p[p.length - 1].charAt(0) : '')).toUpperCase();
  }
  function isVisible(el) { return !!(el && el.getClientRects().length); }

  function formatTime(iso) {
    const date = new Date(iso);
    const minutes = Math.floor((Date.now() - date.getTime()) / 60000);
    if (minutes < 1) return 'Lige nu';
    if (minutes < 60) return 'for ' + minutes + ' min. siden';
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return 'for ' + hours + (hours === 1 ? ' time' : ' timer') + ' siden';
    return formatDate(iso);
  }
  function formatDate(iso) {
    const d = new Date(iso);
    return d.toLocaleDateString('da-DK', { day: 'numeric', month: 'short', year: 'numeric' }) +
      ' kl. ' + d.toLocaleTimeString('da-DK', { hour: '2-digit', minute: '2-digit' });
  }

  function setStatus(el, message, isError) {
    if (!el) return;
    el.textContent = message || '';
    el.hidden = !message;
    el.classList.toggle('status-message--error', !!isError);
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
    if (isTheta) loadDebates();
  }

  window.addEventListener('hashchange', route);

  /* ---------- Seneste debatter (GET /api/debates) ---------- */
  const debateList = document.querySelector('.js-debates');

  function buildDebateItem(d) {
    const li = document.createElement('li');
    li.className = 'debate-item';
    li.innerHTML =
      '<a>' +
        '<span>' +
          '<span class="kicker kicker--inline"></span>' +
          '<span class="debate-item__title"></span>' +
          '<span class="debate-item__meta"></span>' +
        '</span>' +
        '<span class="debate-item__count">' + BUBBLE_SVG + '<span></span></span>' +
      '</a>';
    li.querySelector('a').href = 'artikel.html?id=' + encodeURIComponent(d.article_id) + '#debat';
    li.querySelector('.kicker').textContent = d.kicker;
    li.querySelector('.debate-item__title').textContent = d.title;
    li.querySelector('.debate-item__meta').textContent = d.last_comment_at
      ? 'Seneste kommentar ' + formatTime(d.last_comment_at).toLowerCase()
      : 'Ingen kommentarer endnu – bliv den første';
    const count = li.querySelector('.debate-item__count span');
    count.textContent = String(d.comment_count);
    count.insertAdjacentHTML('afterend', '<span class="visually-hidden"> kommentarer</span>');
    return li;
  }

  async function loadDebates() {
    if (!debateList) return;
    try {
      const debates = await api('GET', '/debates');
      debateList.replaceChildren(...debates.map(buildDebateItem));
    } catch (err) {
      const li = document.createElement('li');
      li.className = 'status-message status-message--error';
      li.textContent = err.message;
      debateList.replaceChildren(li);
    }
  }

  /* =========================================================
     Simuleret login (modal) → POST /api/sessions
     ========================================================= */
  const modal = document.getElementById('login-modal');
  const loginForm = modal && modal.querySelector('.js-login-form');
  const usernameInput = modal && modal.querySelector('#login-username');
  const loginError = modal && modal.querySelector('#login-error');
  const loginSubmit = loginForm && loginForm.querySelector('[type="submit"]');
  let lastFocus = null;
  let afterLogin = null;

  function openModal(trigger, onSuccess) {
    if (!modal) return;
    lastFocus = trigger || document.activeElement;
    afterLogin = onSuccess || null;
    loginForm.reset();
    loginError.hidden = true;
    usernameInput.removeAttribute('aria-invalid');
    loginSubmit.disabled = false;
    loginSubmit.textContent = 'Fortsæt';
    modal.hidden = false;
    document.body.classList.add('modal-open');
    setMenu(false);
    window.setTimeout(() => usernameInput.focus(), 30);
  }

  function closeModal() {
    if (!modal || modal.hidden) return;
    modal.hidden = true;
    document.body.classList.remove('modal-open');
    if (isVisible(lastFocus)) lastFocus.focus();
  }

  function showLoginError(message) {
    loginError.textContent = message;
    loginError.hidden = false;
    usernameInput.setAttribute('aria-invalid', 'true');
    usernameInput.focus();
  }

  if (modal) {
    modal.addEventListener('click', (e) => {
      if (e.target.closest('[data-close-modal]')) closeModal();
    });

    // Esc lukker, Tab holdes inde i vinduet
    modal.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') { closeModal(); return; }
      if (e.key !== 'Tab') return;
      const focusables = Array.from(modal.querySelectorAll('button, input, a[href]'))
        .filter((el) => !el.disabled && isVisible(el));
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    });

    usernameInput.addEventListener('input', () => {
      loginError.hidden = true;
      usernameInput.removeAttribute('aria-invalid');
    });

    loginForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const username = usernameInput.value.trim();
      if (!username) { showLoginError('Skriv dit brugernavn.'); return; }

      loginSubmit.disabled = true;
      loginSubmit.textContent = 'Godkender …';
      try {
        const session = await api('POST', '/sessions', { username });
        setSession(session);
        const callback = afterLogin;
        renderAuth();
        closeModal();
        if (commentList) await loadComments(); // hent "er det min?"/"har jeg liket?" for den nye bruger
        if (callback) callback(session.user);
      } catch (err) {
        loginSubmit.disabled = false;
        loginSubmit.textContent = 'Fortsæt';
        showLoginError(err.message);
      }
    });
  }

  async function logout() {
    try { await api('DELETE', '/sessions/current'); } catch (e) { /* log ud lokalt uanset */ }
    clearSession();
    renderAuth();
    if (commentList) loadComments();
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
      const a = await api('GET', '/articles/' + articleId);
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
      // Ved netværksfejl beholdes den statiske artikel; debatten viser fejlbeskeden.
    }
  }

  /* =========================================================
     Kommentarspor – CRUD mod API'et
     ========================================================= */
  const commentForm = document.querySelector('.js-comment-form');
  const commentInput = commentForm && commentForm.querySelector('textarea');
  const commentSubmit = commentForm && commentForm.querySelector('[type="submit"]');
  const commentCounter = commentForm && commentForm.querySelector('.js-counter');
  const commentList = document.querySelector('.js-comments');
  const debateStatus = document.querySelector('.js-debate-status');
  let commentError = null;

  if (commentForm) {
    commentError = document.createElement('p');
    commentError.className = 'form-error';
    commentError.setAttribute('role', 'alert');
    commentError.hidden = true;
    commentForm.appendChild(commentError);
  }

  function updateSubmitState() {
    if (!commentInput) return;
    commentSubmit.disabled = commentInput.disabled || commentInput.value.trim().length === 0;
    commentCounter.textContent = commentInput.value.length + '/' + commentInput.maxLength;
  }

  function updateCommentCount() {
    if (!commentList) return;
    const n = commentList.children.length;
    document.querySelectorAll('.js-comment-count').forEach((el) => {
      el.textContent = n + (n === 1 ? ' kommentar' : ' kommentarer');
    });
    if (n === 0) setStatus(debateStatus, 'Der er ingen kommentarer endnu. Bliv den første!');
    else setStatus(debateStatus, '');
  }

  function focusCommentInput() {
    if (!commentInput || commentInput.disabled) return;
    commentInput.scrollIntoView({ behavior: 'smooth', block: 'center' });
    commentInput.focus({ preventScroll: true });
    const end = commentInput.value.length;
    commentInput.setSelectionRange(end, end);
  }

  // Bygger én kommentar ud fra API'ets JSON. Brugertekst sættes altid med textContent.
  function buildComment(c) {
    const li = document.createElement('li');
    li.className = 'comment' + (c.is_mine ? ' comment--own' : '');
    li.dataset.id = c.id;
    li.innerHTML =
      '<span class="avatar" aria-hidden="true"></span>' +
      '<div class="comment__body">' +
        '<div class="comment__meta">' +
          '<span class="comment__name"></span>' +
          (c.author.verified
            ? '<span class="verified-dot" title="Verificeret med MitID">' + CHECK_SVG + '<span class="visually-hidden">Verificeret med MitID</span></span>'
            : '') +
          (c.is_mine ? '<span class="comment__you">Dig</span>' : '') +
          '<time class="comment__time"></time>' +
          (c.updated_at ? '<span class="comment__edited">(redigeret)</span>' : '') +
        '</div>' +
        '<p class="comment__text"></p>' +
        '<div class="comment__actions">' +
          '<button type="button" class="comment__action js-like" aria-pressed="false"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="' + HEART_PATH + '" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg><span class="js-like-count"></span><span class="visually-hidden"> synes godt om</span></button>' +
          '<button type="button" class="comment__action js-reply">Svar</button>' +
          (c.is_mine
            ? '<button type="button" class="comment__action js-edit">Rediger</button>' +
              '<button type="button" class="comment__action comment__action--danger js-delete">Slet</button>'
            : '') +
        '</div>' +
      '</div>';

    const avatar = li.querySelector('.avatar');
    avatar.classList.add(avatarClass(c.author.full_name));
    avatar.textContent = c.author.initials;
    li.querySelector('.comment__name').textContent = c.author.full_name;
    li.querySelector('.comment__text').textContent = c.text;
    const time = li.querySelector('.comment__time');
    time.dateTime = c.created_at;
    time.textContent = formatTime(c.created_at);
    updateLikeButton(li, c);
    return li;
  }

  function updateLikeButton(li, c) {
    const btn = li.querySelector('.js-like');
    btn.setAttribute('aria-pressed', String(c.liked_by_me));
    btn.querySelector('.js-like-count').textContent = String(c.like_count);
    btn.disabled = c.is_mine; // R4: man kan ikke like sin egen kommentar
    btn.title = c.is_mine ? 'Du kan ikke synes godt om din egen kommentar' : '';
  }

  function findComment(id) {
    return commentList.querySelector('.comment[data-id="' + CSS.escape(String(id)) + '"]');
  }

  async function loadComments() {
    if (!commentList) return;
    if (!commentList.children.length) setStatus(debateStatus, 'Henter debatten …');
    try {
      const comments = await api('GET', '/articles/' + articleId + '/comments');
      commentList.replaceChildren(...comments.map(buildComment));
      updateCommentCount();
    } catch (err) {
      setStatus(debateStatus, err.message, true);
    }
  }

  // --- Create ---
  async function postComment() {
    const text = commentInput.value.trim();
    if (!text) return;
    commentSubmit.disabled = true;
    commentError.hidden = true;
    try {
      const created = await api('POST', '/articles/' + articleId + '/comments', { text });
      const el = buildComment(created);
      el.classList.add('comment--new');
      commentList.insertBefore(el, commentList.firstChild);
      commentInput.value = '';
      updateCommentCount();
    } catch (err) {
      commentError.textContent = err.message;
      commentError.hidden = false;
      if (err.status === 401) openModal(commentSubmit, focusCommentInput);
    } finally {
      updateSubmitState();
    }
  }

  // --- Update ---
  function startEdit(li) {
    if (li.querySelector('.comment__edit')) return;
    const textEl = li.querySelector('.comment__text');
    const form = document.createElement('form');
    form.className = 'comment__edit';
    form.innerHTML =
      '<label class="visually-hidden">Rediger kommentar</label>' +
      '<textarea maxlength="1000" rows="3"></textarea>' +
      '<p class="form-error" role="alert" hidden></p>' +
      '<div class="comment__edit-actions">' +
        '<button type="submit" class="btn btn--primary btn--sm">Gem</button>' +
        '<button type="button" class="btn btn--ghost btn--sm js-cancel-edit">Annuller</button>' +
      '</div>';
    const textarea = form.querySelector('textarea');
    textarea.value = textEl.textContent;
    textEl.hidden = true;
    li.querySelector('.comment__actions').hidden = true;
    textEl.after(form);
    textarea.focus();

    const stopEdit = () => {
      form.remove();
      textEl.hidden = false;
      li.querySelector('.comment__actions').hidden = false;
    };
    form.querySelector('.js-cancel-edit').addEventListener('click', stopEdit);
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const error = form.querySelector('.form-error');
      try {
        const updated = await api('PUT', '/comments/' + li.dataset.id, { text: textarea.value });
        li.replaceWith(buildComment(updated));
      } catch (err) {
        error.textContent = err.message;
        error.hidden = false;
      }
    });
  }

  // --- Delete ---
  async function deleteComment(li) {
    if (!window.confirm('Vil du slette din kommentar?')) return;
    try {
      await api('DELETE', '/comments/' + li.dataset.id);
      li.remove();
      updateCommentCount();
    } catch (err) {
      window.alert(err.message);
    }
  }

  // --- Likes ---
  async function setLike(id, liked) {
    const li = findComment(id);
    if (!li) return;
    try {
      const updated = await api(liked ? 'POST' : 'DELETE', '/comments/' + id + '/likes');
      updateLikeButton(li, updated);
    } catch (err) {
      window.alert(err.message);
    }
  }

  function replyTo(name) {
    const prefix = '@' + name + ' ';
    if (commentInput.value.indexOf(prefix) !== 0) commentInput.value = prefix + commentInput.value;
    updateSubmitState();
    focusCommentInput();
  }

  if (commentForm && commentList) {
    commentInput.addEventListener('input', () => {
      commentError.hidden = true;
      updateSubmitState();
    });
    commentInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        if (!commentSubmit.disabled) commentForm.requestSubmit();
      }
    });
    commentForm.addEventListener('submit', (e) => {
      e.preventDefault();
      if (!getUser()) { openModal(commentSubmit, focusCommentInput); return; }
      postComment();
    });

    // Likes og "Svar" kræver login – ellers åbnes login-vinduet først
    commentList.addEventListener('click', (e) => {
      const btn = e.target.closest('button');
      if (!btn || !commentList.contains(btn)) return;
      const li = btn.closest('.comment');
      const id = li.dataset.id;

      if (btn.classList.contains('js-edit')) { startEdit(li); return; }
      if (btn.classList.contains('js-delete')) { deleteComment(li); return; }

      let action = null;
      if (btn.classList.contains('js-like')) {
        const wantLiked = btn.getAttribute('aria-pressed') !== 'true';
        action = () => {
          const fresh = findComment(id); // listen er hentet igen efter login
          const freshBtn = fresh && fresh.querySelector('.js-like');
          if (freshBtn && !freshBtn.disabled && (freshBtn.getAttribute('aria-pressed') === 'true') !== wantLiked) {
            setLike(id, wantLiked);
          }
        };
      } else if (btn.classList.contains('js-reply')) {
        const name = li.querySelector('.comment__name').textContent;
        action = () => replyTo(name);
      }
      if (!action) return;

      if (getUser()) action();
      else openModal(btn, action);
    });

    // Hold "for X min. siden" opdateret
    window.setInterval(() => {
      commentList.querySelectorAll('time[datetime]').forEach((t) => {
        t.textContent = formatTime(t.getAttribute('datetime'));
      });
    }, 30000);
  }

  /* =========================================================
     Vis logget ind / ikke logget ind
     ========================================================= */
  function renderAuth() {
    const user = getUser();

    // Header-knappen: LOG IND ↔ initialer + LOG UD
    document.querySelectorAll('[data-auth-btn]').forEach((btn) => {
      btn.textContent = '';
      btn.classList.toggle('is-logged-in', !!user);
      if (user) {
        const badge = document.createElement('span');
        badge.className = 'btn-login__avatar';
        badge.setAttribute('aria-hidden', 'true');
        badge.textContent = user.initials;
        btn.append(badge, 'LOG UD');
        btn.setAttribute('aria-label', 'Log ud (logget ind som ' + user.full_name + ')');
        btn.title = 'Logget ind som ' + user.full_name;
      } else {
        btn.textContent = 'LOG IND';
        btn.removeAttribute('aria-label');
        btn.removeAttribute('title');
      }
    });

    document.querySelectorAll('[data-when="logged-in"]').forEach((el) => { el.hidden = !user; });
    document.querySelectorAll('[data-when="logged-out"]').forEach((el) => { el.hidden = !!user; });
    document.querySelectorAll('[data-user-name]').forEach((el) => { el.textContent = user ? user.full_name : ''; });
    document.querySelectorAll('[data-user-avatar]').forEach((el) => {
      el.className = 'avatar' + (user ? ' ' + avatarClass(user.full_name) : '');
      el.textContent = user ? user.initials : '';
    });

    // Skrivefeltet låses op / låses
    if (commentInput) {
      commentInput.disabled = !user;
      commentForm.classList.toggle('is-locked', !user);
      commentInput.placeholder = user
        ? 'Skriv din kommentar som ' + user.full_name + ' …'
        : 'Skrivefeltet er låst – log ind med MitID for at debattere';
      updateSubmitState();
    }
  }

  /* ---------- Knapper der logger ind/ud ---------- */
  document.querySelectorAll('[data-auth-btn]').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (getUser()) logout();
      else openModal(btn);
    });
  });
  document.querySelectorAll('.js-login-open').forEach((btn) => {
    btn.addEventListener('click', () => openModal(btn, focusCommentInput));
  });
  document.querySelectorAll('.js-logout').forEach((btn) => btn.addEventListener('click', logout));

  // Esc lukker burgermenuen
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && siteMenu && !siteMenu.hidden && (!modal || modal.hidden)) {
      setMenu(false);
      burger.focus();
    }
  });

  // Synk login mellem faner
  window.addEventListener('storage', (e) => {
    if (e.key !== SESSION_KEY) return;
    renderAuth();
    if (commentList) loadComments();
  });

  /* ---------- Start ---------- */
  route();
  renderAuth();
  if (getSession()) api('GET', '/users/me').catch(() => { /* 401 rydder sessionen i api() */ });
  if (articleEl) loadArticle();
  if (commentList) loadComments();
})();
