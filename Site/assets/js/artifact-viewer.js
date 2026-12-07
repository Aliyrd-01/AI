/* ==========================================================================
   Inline artifact viewer for the Agents page.
   - Content comes from assets/js/artifacts-data.js (generated snapshots),
     so previews work both from file:// and from a static host without fetch().
   - Markdown is rendered by the bundled marked.min.js, CSV becomes a table,
     JSON is pretty-printed, SQL / diff are shown as code.
   - If a snapshot is missing, the chip keeps its normal link behaviour.
   ========================================================================== */
(function () {
  'use strict';

  var FILES = window.ARTIFACTS || {};
  var CASES = {
    case1: 'Флоу 1 · Research-ассистент',
    case2: 'Флоу 2 · Агент по репозиторию',
    case3: 'Флоу 3 · Документы → данные'
  };
  var KIND = {
    md: 'Markdown',
    json: 'JSON',
    csv: 'CSV',
    sql: 'SQL',
    patch: 'Diff',
    txt: 'Текст'
  };

  var overlay = null;
  var modal = null;
  var bodyEl = null;
  var titleEl = null;
  var eyebrowEl = null;
  var kindEl = null;
  var dlLink = null;
  var newLink = null;
  var lastFocus = null;

  function esc(s) {
    return String(s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function extOf(key) {
    var m = /\.([a-z0-9]+)$/i.exec(key);
    return m ? m[1].toLowerCase() : 'txt';
  }

  function parseCsv(text) {
    var rows = [], row = [], cur = '', quoted = false, i, ch;
    for (i = 0; i < text.length; i++) {
      ch = text.charAt(i);
      if (quoted) {
        if (ch === '"') {
          if (text.charAt(i + 1) === '"') { cur += '"'; i++; }
          else { quoted = false; }
        } else { cur += ch; }
      } else if (ch === '"') {
        quoted = true;
      } else if (ch === ',') {
        row.push(cur); cur = '';
      } else if (ch === '\n') {
        row.push(cur); cur = ''; rows.push(row); row = [];
      } else if (ch !== '\r') {
        cur += ch;
      }
    }
    if (cur.length || row.length) { row.push(cur); rows.push(row); }
    return rows.filter(function (r) { return r.length > 1 || (r[0] || '').trim() !== ''; });
  }

  function renderCsv(text) {
    var rows = parseCsv(text);
    if (!rows.length) return '<pre class="ai-pre">' + esc(text) + '</pre>';
    var head = rows[0], body = rows.slice(1), numeric = [];
    var i, j, html;
    for (j = 0; j < head.length; j++) {
      numeric[j] = body.length > 0;
      for (i = 0; i < body.length; i++) {
        var v = (body[i][j] || '').trim();
        if (v !== '' && !/^-?\d+(\.\d+)?$/.test(v)) { numeric[j] = false; break; }
      }
    }
    html = '<div class="arv-tablewrap"><table class="ai-table arv-table"><thead><tr>';
    for (j = 0; j < head.length; j++) html += '<th>' + esc(head[j]) + '</th>';
    html += '</tr></thead><tbody>';
    for (i = 0; i < body.length; i++) {
      html += '<tr>';
      for (j = 0; j < head.length; j++) {
        var cell = body[i][j] === undefined ? '' : body[i][j];
        var num = numeric[j] && cell.trim() !== '';
        html += '<td' + (num ? ' class="num"' : '') + '>' +
          (cell.trim() === '' ? '<span class="arv-empty">—</span>' : esc(cell)) + '</td>';
      }
      html += '</tr>';
    }
    return html + '</tbody></table></div>';
  }

  function renderJson(text) {
    try {
      return '<pre class="ai-pre arv-code">' + esc(JSON.stringify(JSON.parse(text), null, 2)) + '</pre>';
    } catch (e) {
      return '<pre class="ai-pre arv-code">' + esc(text) + '</pre>';
    }
  }

  function renderMarkdown(text) {
    if (window.marked && typeof window.marked.parse === 'function') {
      return '<div class="arv-md">' + window.marked.parse(text, { gfm: true, breaks: false }) + '</div>';
    }
    return '<pre class="ai-pre arv-code">' + esc(text) + '</pre>';
  }

  function render(key) {
    var text = FILES[key];
    var kind = extOf(key);
    if (kind === 'md') return renderMarkdown(text);
    if (kind === 'json') return renderJson(text);
    if (kind === 'csv') return renderCsv(text);
    return '<pre class="ai-pre arv-code">' + esc(text) + '</pre>';
  }

  function buildModal() {
    overlay = document.createElement('div');
    overlay.className = 'arv-overlay';
    overlay.setAttribute('aria-hidden', 'true');
    overlay.innerHTML =
      '<div class="arv-modal" role="dialog" aria-modal="true" aria-labelledby="arvTitle">' +
        '<div class="arv-head">' +
          '<div class="arv-head__main">' +
            '<div class="arv-eyebrow" data-ref="eyebrow"></div>' +
            '<div class="arv-title" id="arvTitle" data-ref="title"></div>' +
          '</div>' +
          '<div class="arv-actions">' +
            '<a class="arv-btn" data-ref="new" target="_blank" rel="noopener">В новой вкладке</a>' +
            '<a class="arv-btn arv-btn--primary" data-ref="dl" download>Скачать</a>' +
            '<button class="arv-btn arv-btn--icon" type="button" data-ref="close" aria-label="Закрыть">&#10005;</button>' +
          '</div>' +
        '</div>' +
        '<div class="arv-body" data-ref="body" tabindex="0"></div>' +
      '</div>';
    document.body.appendChild(overlay);

    var refs = {};
    Array.prototype.forEach.call(overlay.querySelectorAll('[data-ref]'), function (el) {
      refs[el.getAttribute('data-ref')] = el;
    });
    modal = overlay.querySelector('.arv-modal');
    bodyEl = refs.body;
    titleEl = refs.title;
    eyebrowEl = refs.eyebrow;
    kindEl = null;
    dlLink = refs.dl;
    newLink = refs.new;

    refs.close.addEventListener('click', close);
    overlay.addEventListener('click', function (e) {
      if (e.target === overlay) close();
    });
    document.addEventListener('keydown', function (e) {
      if (!overlay.classList.contains('is-open')) return;
      if (e.key === 'Escape') { e.preventDefault(); close(); }
      if (e.key === 'Tab') trapFocus(e);
    });
  }

  function trapFocus(e) {
    var items = modal.querySelectorAll('a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])');
    if (!items.length) return;
    var first = items[0], last = items[items.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  }

  function open(key, href, title) {
    if (typeof FILES[key] !== 'string') return false;
    if (!overlay) buildModal();

    var kind = extOf(key);
    var caseKey = key.split('/')[0];
    eyebrowEl.textContent = (CASES[caseKey] || 'Артефакт прогона') + ' · ' + (KIND[kind] || KIND.txt);
    titleEl.textContent = title || key;
    dlLink.href = href;
    dlLink.setAttribute('download', key.split('/').pop());
    newLink.href = href;
    bodyEl.innerHTML = render(key);
    bodyEl.scrollTop = 0;

    lastFocus = document.activeElement;
    overlay.classList.add('is-open');
    overlay.setAttribute('aria-hidden', 'false');
    document.body.classList.add('arv-lock');
    bodyEl.focus();
    return true;
  }

  function close() {
    if (!overlay) return;
    overlay.classList.remove('is-open');
    overlay.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('arv-lock');
    bodyEl.innerHTML = '';
    if (lastFocus && typeof lastFocus.focus === 'function') lastFocus.focus();
  }

  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[data-artifact]') : null;
    if (!a) return;
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
    var key = a.getAttribute('data-artifact');
    if (typeof FILES[key] !== 'string') return;
    var fallbackTitle = key.split('/').pop();
    if (open(key, a.getAttribute('href'), a.getAttribute('data-title') || fallbackTitle)) {
      e.preventDefault();
    }
  });
})();
