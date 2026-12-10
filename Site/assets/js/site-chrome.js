/* ==========================================================================
   Shared site chrome — top navigation + AI section subnav
   --------------------------------------------------------------------------
   Single source of truth for the site header.

   Every page keeps a static copy of the header markup as a no-JS fallback,
   but this script re-renders it from the config below. Any header change
   (label, link, role, language switch, new AI section) is made ONCE here
   and appears on every page.

   Connect a page with:  <script defer src="assets/js/site-chrome.js"></script>
   ========================================================================== */
(function () {
  "use strict";

  /* ---------- Config ---------- */

  var ORDER = ["index", "portfolio", "resume", "docs", "ai"];

  var LANG = {
    ru: {
      code: "ru",
      name: "Александр Сиротенко",
      role: "Lead QA & AI Автоматизация",
      burger: "Открыть меню",
      menu: {
        index: "Главная",
        portfolio: "Портфолио",
        resume: "Резюме",
        docs: "Документация",
        ai: "AI"
      },
      aiLabel: "Разделы AI",
      ai: [
        ["ai", "Обзор"],
        ["ai-rag", "🔎 RAG"],
        ["ai-n8n", "🔗 N8N"],
        ["ai-agents", "🤖 Agents"],
        ["ai-mcp", "🔌 MCP"],
        ["ai-benchmarks", "📊 Benchmarks"],
        ["ai-unified", "🧭 Unified Agent"],
        ["ai-projects", "🧩 Проекты"],
        [null, null],
        ["ai-integrations", "🔌 Интеграции"],
        ["ai-security", "🔐 Безопасность"],
        ["ai-testing", "🧪 Тестирование"]
      ]
    },
    en: {
      code: "en",
      name: "Alexander Syrotenko",
      role: "Lead QA & AI Automation",
      burger: "Toggle menu",
      menu: {
        index: "Home",
        portfolio: "Portfolio",
        resume: "Resume",
        docs: "Documentation",
        ai: "AI"
      },
      aiLabel: "AI sections",
      ai: [
        ["ai", "Overview"],
        ["ai-rag", "🔎 RAG"],
        ["ai-n8n", "🔗 N8N"],
        ["ai-agents", "🤖 Agents"],
        ["ai-mcp", "🔌 MCP"],
        ["ai-benchmarks", "📊 Benchmarks"],
        ["ai-unified", "🧭 Unified Agent"],
        ["ai-projects", "🧩 Projects"],
        [null, null],
        ["ai-integrations", "🔌 Integrations"],
        ["ai-security", "🔐 Security"],
        ["ai-testing", "🧪 Testing"]
      ]
    },
    uk: {
      code: "uk",
      name: "Олександр Сиротенко",
      role: "Lead QA & AI Автоматизація",
      burger: "Відкрити меню",
      menu: {
        index: "Головна",
        portfolio: "Портфоліо",
        resume: "Резюме",
        docs: "Документація",
        ai: "AI"
      },
      aiLabel: "Розділи AI",
      ai: [
        ["ai", "Огляд"],
        ["ai-rag", "🔎 RAG"],
        ["ai-n8n", "🔗 N8N"],
        ["ai-agents", "🤖 Agents"],
        ["ai-mcp", "🔌 MCP"],
        ["ai-benchmarks", "📊 Benchmarks"],
        ["ai-unified", "🧭 Unified Agent"],
        ["ai-projects", "🧩 Проєкти"],
        [null, null],
        ["ai-integrations", "🔌 Інтеграції"],
        ["ai-security", "🔐 Безпека"],
        ["ai-testing", "🧪 Тестування"]
      ]
    }
  };

  var SWITCHES = [
    ["en", "EN"],
    ["ru", "RU"],
    ["uk", "UA"]
  ];

  /* ---------- Helpers ---------- */

  function esc(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function currentLang() {
    var tag = (document.documentElement.lang || "").toLowerCase();
    if (tag.indexOf("en") === 0) return "en";
    if (tag.indexOf("uk") === 0 || tag.indexOf("ua") === 0) return "uk";
    return "ru";
  }

  /* Page name without language suffix: "ai-rag-ua.html" -> "ai-rag" */
  function currentBase() {
    var path = "";
    try {
      path = decodeURIComponent(window.location.pathname || "");
    } catch (e) {
      path = window.location.pathname || "";
    }
    var file = path.substring(path.lastIndexOf("/") + 1);
    if (!file || file.charAt(0) === "#") return "index";
    var base = file.replace(/\.html?$/i, "").replace(/-(en|ua)$/i, "");
    return base || "index";
  }

  /* Language code -> file suffix (Ukrainian pages use "-ua", not "-uk") */
  var SUFFIX = { ru: "", en: "-en", uk: "-ua" };

  function hrefFor(base, code) {
    return base + (SUFFIX[code] || "") + ".html";
  }

  function sectionOf(base) {
    if (base === "ai" || base.indexOf("ai-") === 0) return "ai";
    return base;
  }

  /* ---------- Render: top nav ---------- */

  function renderNav(lang) {
    var nav = document.querySelector("nav.site-nav");
    if (!nav) return;

    var cfg = LANG[lang];
    var base = currentBase();
    var section = sectionOf(base);

    var links = ORDER.map(function (id) {
      var active = id === section ? " active" : "";
      return '<li><a href="' + esc(hrefFor(id, lang)) + '" class="site-nav__link' +
        active + '">' + esc(cfg.menu[id]) + "</a></li>";
    }).join("");

    var switches = SWITCHES.map(function (pair) {
      var code = pair[0];
      var active = code === lang ? " active" : "";
      return '<a href="' + esc(hrefFor(base, code)) + '" class="lang-btn' + active +
        '">' + pair[1] + "</a>";
    }).join("");

    nav.innerHTML =
      '<div class="site-nav__container">' +
        '<a href="' + esc(hrefFor("index", lang)) + '" class="site-nav__brand">' +
          '<div class="site-nav__badge">AS</div>' +
          "<div>" +
            '<div class="site-nav__name">' + esc(cfg.name) + "</div>" +
            '<div class="site-nav__role">' + esc(cfg.role) + "</div>" +
          "</div>" +
        "</a>" +
        '<ul class="site-nav__menu">' + links + "</ul>" +
        '<div class="site-nav__controls">' +
          '<div class="lang-switch">' + switches + "</div>" +
          '<button class="site-nav__burger" aria-label="' + esc(cfg.burger) +
            '" aria-expanded="false"><i class="fas fa-bars"></i></button>' +
        "</div>" +
      "</div>";
  }

  /* ---------- Render: AI subnav ---------- */

  function renderSubnav(lang) {
    var subnav = document.querySelector("nav.ai-subnav");
    if (!subnav) return;

    var cfg = LANG[lang];
    var base = currentBase();

    var html = cfg.ai.map(function (item) {
      if (!item[0]) return '<span class="ai-subnav__sep" aria-hidden="true"></span>';
      var active = item[0] === base ? " is-active" : "";
      return '<a href="' + esc(hrefFor(item[0], lang)) + '" class="ai-subnav__link' +
        active + '">' + item[1] + "</a>";
    }).join("");

    subnav.setAttribute("aria-label", cfg.aiLabel);
    subnav.innerHTML = html;
  }

  /* ---------- Burger (works after re-render, via delegation) ---------- */

  function initBurger() {
    document.addEventListener("click", function (event) {
      var target = event.target;
      if (!target || !target.closest) return;

      var nav = document.querySelector("nav.site-nav");
      if (!nav) return;

      var menu = nav.querySelector(".site-nav__menu");
      if (!menu) return;

      var burger = target.closest(".site-nav__burger");
      if (burger && nav.contains(burger)) {
        var open = menu.classList.toggle("open");
        burger.setAttribute("aria-expanded", open ? "true" : "false");
        return;
      }

      if (!nav.contains(target)) {
        menu.classList.remove("open");
        var button = nav.querySelector(".site-nav__burger");
        if (button) button.setAttribute("aria-expanded", "false");
      }
    });
  }

  /* ---------- Init ---------- */

  function init() {
    var lang = currentLang();
    renderNav(lang);
    renderSubnav(lang);
    initBurger();
  }

  /* Render after DOMContentLoaded so page scripts that bind their own burger
     handler inside DOMContentLoaded get the old (static) button, and our
     re-render replaces it. Otherwise the click would be toggled twice. */
  if (document.readyState === "complete") {
    init();
  } else {
    document.addEventListener("DOMContentLoaded", init);
  }
})();
