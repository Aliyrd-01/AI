/* ==========================================================================
   Language Switcher & Navigation Script
   ========================================================================== */

(function() {
  'use strict';

  const STORAGE_KEY = 'site_language';
  const DEFAULT_LANG = 'ru';
  const SUPPORTED = ['en', 'ru', 'ua'];

  function getLang() {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      return SUPPORTED.includes(saved) ? saved : DEFAULT_LANG;
    } catch (e) {
      return DEFAULT_LANG;
    }
  }

  function setLang(lang) {
    if (!SUPPORTED.includes(lang)) return;

    try {
      localStorage.setItem(STORAGE_KEY, lang);
    } catch (e) {}

    const langHtmlMap = { en: 'en', ru: 'ru', ua: 'uk' };
    document.documentElement.lang = langHtmlMap[lang] || 'ru';

    // Toggle data-lang visibility
    document.querySelectorAll('[data-lang]').forEach(el => {
      if (el.getAttribute('data-lang') === lang) {
        el.classList.add('lang-visible');
      } else {
        el.classList.remove('lang-visible');
      }
    });

    // Update active button state
    document.querySelectorAll('.lang-btn').forEach(btn => {
      if (btn.getAttribute('data-lang-btn') === lang) {
        btn.classList.add('active');
      } else {
        btn.classList.remove('active');
      }
    });
  }

  function init() {
    // Set initial language
    const current = getLang();
    setLang(current);

    // Bind click events on all language buttons
    document.querySelectorAll('.lang-btn').forEach(btn => {
      btn.addEventListener('click', function(e) {
        e.preventDefault();
        const selected = this.getAttribute('data-lang-btn');
        setLang(selected);
      });
    });

    // Mobile burger menu toggle
    const burger = document.querySelector('.site-nav__burger');
    const menu = document.querySelector('.site-nav__menu');
    if (burger && menu) {
      burger.addEventListener('click', function() {
        menu.classList.toggle('open');
      });
      menu.querySelectorAll('.site-nav__link').forEach(link => {
        link.addEventListener('click', () => {
          menu.classList.remove('open');
        });
      });
    }

    // Active link highlighting
    const currentPage = window.location.pathname.split('/').pop() || 'index.html';
    document.querySelectorAll('.site-nav__link').forEach(link => {
      const href = link.getAttribute('href');
      if (href === currentPage) {
        link.classList.add('active');
      } else {
        link.classList.remove('active');
      }
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  window.setSiteLang = setLang;
})();
