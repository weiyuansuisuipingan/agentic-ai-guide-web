(function () {
  const html = document.documentElement;
  const hljsLink = document.getElementById("hljs-theme");

  function applyTheme(theme) {
    html.setAttribute("data-theme", theme);
    try {
      localStorage.setItem("agentic_guide_theme", theme);
    } catch (e) {}
    if (hljsLink) {
      hljsLink.href =
        theme === "dark"
          ? "https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github-dark.min.css"
          : "https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github.min.css";
    }
  }

  // Sync hljs stylesheet on initial load
  applyTheme(html.getAttribute("data-theme") || "light");

  const themeBtn = document.getElementById("theme-toggle");
  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
      applyTheme(next);
    });
  }

  // Sidebar accordions
  document.querySelectorAll(".nav-toggle-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const mod = btn.closest(".nav-module");
      if (mod) mod.classList.toggle("is-open");
    });
  });

  // Mobile sidebar drawer
  const mobileBtn = document.getElementById("mobile-menu-btn");
  const sidebar = document.querySelector(".doc-sidebar");
  if (mobileBtn && sidebar) {
    mobileBtn.addEventListener("click", () => {
      sidebar.classList.toggle("is-mobile-open");
    });
    document.addEventListener("click", (e) => {
      if (
        sidebar.classList.contains("is-mobile-open") &&
        !sidebar.contains(e.target) &&
        !mobileBtn.contains(e.target)
      ) {
        sidebar.classList.remove("is-mobile-open");
      }
    });
  }

  // Code copy buttons
  document.querySelectorAll(".code-copy-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const block = btn.closest(".code-block");
      const code = block ? block.querySelector("pre code") : null;
      if (!code) return;
      try {
        await navigator.clipboard.writeText(code.textContent);
        const orig = btn.textContent;
        btn.textContent = "已复制 ✓";
        setTimeout(() => (btn.textContent = orig), 1600);
      } catch (e) {
        btn.textContent = "复制失败";
      }
    });
  });

  // Highlight.js
  if (window.hljs) {
    document.querySelectorAll(".doc-article pre code").forEach((el) => {
      window.hljs.highlightElement(el);
    });
  }

  // KaTeX auto-render (runs once DOM + KaTeX scripts are ready)
  function runKatex() {
    if (window.renderMathInElement && document.querySelector(".doc-article")) {
      window.renderMathInElement(document.querySelector(".doc-article"), {
        delimiters: [
          { left: "$$", right: "$$", display: true },
          { left: "\\[", right: "\\]", display: true },
          { left: "$", right: "$", display: false },
          { left: "\\(", right: "\\)", display: false }
        ],
        macros: {
          "\\argmax": "\\operatorname*{arg\\,max}",
          "\\argmin": "\\operatorname*{arg\\,min}",
          "\\softmax": "\\operatorname{softmax}",
          "\\KL": "\\operatorname{KL}",
          "\\Tr": "\\operatorname{Tr}",
          "\\diag": "\\operatorname{diag}",
          "\\rank": "\\operatorname{rank}",
          "\\bm": "\\boldsymbol{#1}"
        },
        throwOnError: false,
        strict: false
      });
    }
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", runKatex);
  } else {
    runKatex();
  }

  // Reading progress + Back to top + Right TOC active scroll spy
  const progressBar = document.getElementById("reading-progress");
  const backTop = document.getElementById("back-to-top");
  const tocItems = Array.from(document.querySelectorAll("#toc-list .toc-item"));
  const headings = tocItems
    .map((a) => document.getElementById(a.getAttribute("data-target")))
    .filter(Boolean);

  function onScroll() {
    const scrollTop = window.scrollY || document.documentElement.scrollTop;
    const docHeight =
      document.documentElement.scrollHeight - window.innerHeight;
    if (progressBar && docHeight > 0) {
      progressBar.style.width = Math.min(100, (scrollTop / docHeight) * 100) + "%";
    }
    if (backTop) {
      backTop.classList.toggle("is-visible", scrollTop > 400);
    }
    if (headings.length) {
      let currentId = headings[0].id;
      for (const h of headings) {
        if (h.getBoundingClientRect().top <= 110) {
          currentId = h.id;
        }
      }
      tocItems.forEach((a) => {
        a.classList.toggle("is-active", a.getAttribute("data-target") === currentId);
      });
    }
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  if (backTop) {
    backTop.addEventListener("click", () => {
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  }

  // Image Lightbox
  const lightbox = document.getElementById("lightbox-overlay");
  const lightboxImg = document.getElementById("lightbox-img");
  if (lightbox && lightboxImg) {
    document.querySelectorAll(".doc-figure img").forEach((img) => {
      img.addEventListener("click", () => {
        lightboxImg.src = img.src;
        lightboxImg.alt = img.alt || "";
        lightbox.classList.add("is-open");
      });
    });
    lightbox.addEventListener("click", () => {
      lightbox.classList.remove("is-open");
    });
  }

  // Local feedback buttons (saved per page in localStorage)
  const pageKey = "feedback:" + location.pathname;
  const likeBtn = document.getElementById("btn-like");
  const dislikeBtn = document.getElementById("btn-dislike");
  function syncFeedback(val) {
    if (likeBtn) likeBtn.classList.toggle("is-picked", val === "like");
    if (dislikeBtn) dislikeBtn.classList.toggle("is-picked", val === "dislike");
  }
  try {
    syncFeedback(localStorage.getItem(pageKey));
  } catch (e) {}
  if (likeBtn) {
    likeBtn.addEventListener("click", () => {
      try { localStorage.setItem(pageKey, "like"); } catch (e) {}
      syncFeedback("like");
    });
  }
  if (dislikeBtn) {
    dislikeBtn.addEventListener("click", () => {
      try { localStorage.setItem(pageKey, "dislike"); } catch (e) {}
      syncFeedback("dislike");
    });
  }

  // Chapter 28 Quiz Self-Test Mode
  const quizToggle = document.getElementById("quiz-mode-toggle");
  const articleEl = document.querySelector(".doc-article");
  if (quizToggle && articleEl) {
    quizToggle.addEventListener("click", () => {
      const hidden = articleEl.classList.toggle("quiz-hidden-answers");
      quizToggle.textContent = hidden ? "显示全部解答" : "开启自测模式（隐藏解答）";
    });
    document.querySelectorAll(".quiz-reveal-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const box = btn.closest(".callout-question");
        if (box) {
          const revealed = box.classList.toggle("is-revealed");
          btn.textContent = revealed ? "收起解答" : "查看解答";
        }
      });
    });
  }

  // Search Modal (uses window.SEARCH_INDEX loaded via search-index.js)
  const searchModal = document.getElementById("search-modal");
  const searchInput = document.getElementById("search-input");
  const searchResults = document.getElementById("search-results");
  const rootPrefix = document.body.getAttribute("data-root") || "./";

  function openSearch() {
    if (!searchModal) return;
    searchModal.classList.add("is-open");
    if (searchInput) {
      searchInput.focus();
      renderSearch(searchInput.value);
    }
  }
  function closeSearch() {
    if (searchModal) searchModal.classList.remove("is-open");
  }
  function escapeHtml(s) {
    return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }
  function renderSearch(q) {
    if (!searchResults) return;
    const idx = window.SEARCH_INDEX || [];
    const term = (q || "").trim().toLowerCase();
    if (!term) {
      searchResults.innerHTML = idx.slice(0, 10).map((item) => `
        <a class="search-item" href="${rootPrefix}${item.url}">
          <div class="search-item-title">${escapeHtml(item.title)}</div>
          <div class="search-item-meta">${escapeHtml(item.group)}</div>
        </a>
      `).join("");
      return;
    }
    const hits = [];
    for (const item of idx) {
      const titleHit = item.title.toLowerCase().includes(term);
      const bodyIdx = item.text.toLowerCase().indexOf(term);
      const secHit = (item.headings || []).find((h) => h.toLowerCase().includes(term));
      if (titleHit || secHit || bodyIdx >= 0) {
        let snippet = "";
        if (bodyIdx >= 0) {
          const start = Math.max(0, bodyIdx - 36);
          const end = Math.min(item.text.length, bodyIdx + 90);
          snippet = (start > 0 ? "..." : "") + item.text.slice(start, end) + (end < item.text.length ? "..." : "");
        } else if (secHit) {
          snippet = "小节：" + secHit;
        }
        hits.push({ item, score: (titleHit ? 3 : 0) + (secHit ? 2 : 0) + (bodyIdx >= 0 ? 1 : 0), snippet });
      }
    }
    hits.sort((a, b) => b.score - a.score);
    if (!hits.length) {
      searchResults.innerHTML = `<div class="search-empty">未找到与 “${escapeHtml(q)}” 相关的内容</div>`;
      return;
    }
    searchResults.innerHTML = hits.slice(0, 20).map(({ item, snippet }) => `
      <a class="search-item" href="${rootPrefix}${item.url}">
        <div class="search-item-title">${escapeHtml(item.title)}</div>
        <div class="search-item-meta">${escapeHtml(item.group)}</div>
        ${snippet ? `<div class="search-item-snippet">${escapeHtml(snippet)}</div>` : ""}
      </a>
    `).join("");
  }

  document.querySelectorAll("[data-open-search]").forEach((el) => {
    el.addEventListener("click", openSearch);
  });
  if (searchModal) {
    searchModal.addEventListener("click", (e) => {
      if (e.target === searchModal) closeSearch();
    });
  }
  if (searchInput) {
    searchInput.addEventListener("input", (e) => renderSearch(e.target.value));
  }
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      openSearch();
    } else if (e.key === "Escape") {
      closeSearch();
      if (lightbox) lightbox.classList.remove("is-open");
    }
  });
})();
