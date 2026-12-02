/* ==========================================================================
   Alexander Syrotenko — Main JS
   Mobile Menu • Tabs • Active Links
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {

  /* ---------- Mobile Menu ---------- */
  const burger = document.querySelector('.burger');
  const nav = document.querySelector('.nav');

  if (burger && nav) {
    burger.addEventListener('click', () => {
      nav.classList.toggle('nav--open');
      burger.classList.toggle('burger--active');
    });

    // Close on link click
    nav.querySelectorAll('.nav__link').forEach(link => {
      link.addEventListener('click', () => {
        nav.classList.remove('nav--open');
        burger.classList.remove('burger--active');
      });
    });
  }

  /* ---------- Tabs (AI page) ---------- */
  const tabButtons = document.querySelectorAll('.tab-btn, .tab');
  const tabPanels = document.querySelectorAll('.tab-panel, .tab-content');

  tabButtons.forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      const targetId = btn.dataset.tab;

      tabButtons.forEach(b => {
        b.classList.remove('tab-btn--active', 'tab--active');
      });
      btn.classList.add(btn.classList.contains('tab-btn') ? 'tab-btn--active' : 'tab--active');

      tabPanels.forEach(panel => {
        panel.classList.remove('tab-panel--active', 'tab-content--active');
        if (panel.id === targetId) {
          panel.classList.add(panel.classList.contains('tab-panel') ? 'tab-panel--active' : 'tab-content--active');
        }
      });
    });
  });

  /* ---------- Active nav highlight ---------- */
  const currentPage = window.location.pathname.split('/').pop() || 'index.html';
  document.querySelectorAll('.nav__link').forEach(link => {
    const href = link.getAttribute('href');
    if (href === currentPage) {
      link.classList.add('nav__link--active');
    } else {
      link.classList.remove('nav__link--active');
    }
  });

});
