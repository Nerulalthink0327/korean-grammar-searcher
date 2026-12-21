/* 韩语语法检索器 v1.2.0 — 原生前端 · Youdao-inspired clean dictionary UI
   四个独立页面：语法首页、搜索结果页、页码检索页、国语文法目录页。
   1) 韩语두벌식屏幕键盘（桌面可缩放）  2) 三书对照检索  3) 按原书印刷页码翻页
   4) 国语文法章节树／句式索引  5) 原书查看器 */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const el = {
    modeNav: $("modeNav"), grammarTab: $("grammarTab"), pageTab: $("pageTab"), guoyuTab: $("guoyuTab"),
    homeView: $("homeView"),
    searchForm: $("searchForm"), searchInput: $("searchInput"), inputClear: $("inputClear"), searchBtn: $("searchBtn"),
    searchHistory: $("searchHistory"), historyChips: $("historyChips"), historyClear: $("historyClear"),
    keyboardToggle: $("keyboardToggle"), keyboardToggleLabel: $("keyboardToggleLabel"), keyboardDock: $("keyboardDock"), keyboardPanel: $("keyboardPanel"), keyboardBody: $("keyboardBody"), keyboard: $("keyboard"), shiftState: $("shiftState"),
    kbZoomOut: $("kbZoomOut"), kbZoomIn: $("kbZoomIn"), kbZoomLabel: $("kbZoomLabel"),
    backHomeBtn: $("backHomeBtn"), resultsSearchForm: $("resultsSearchForm"), resultsSearchInput: $("resultsSearchInput"), resultsInputClear: $("resultsInputClear"),
    resultsView: $("resultsView"),
    resultTitle: $("resultTitle"), resultMeta: $("resultMeta"), resultNotice: $("resultNotice"), bookFilter: $("bookFilter"),
    entryColumns: $("entryColumns"), systemWrap: $("systemWrap"), emptyWrap: $("emptyWrap"),
    pageLookupView: $("pageLookupView"), pageBooks: $("pageBooks"), pageLookupForm: $("pageLookupForm"), pageSelected: $("pageSelected"), pageSelectedTitle: $("pageSelectedTitle"),
    pageInput: $("pageInput"), pageMessage: $("pageMessage"), numPad: $("numPad"), pageJump: $("pageJump"),
    pageZoomOut: $("pageZoomOut"), pageZoomIn: $("pageZoomIn"), pageZoomLabel: $("pageZoomLabel"),
    guoyuView: $("guoyuView"), guoyuTreeTab: $("guoyuTreeTab"), guoyuExprTab: $("guoyuExprTab"), guoyuTreePanel: $("guoyuTreePanel"), guoyuExprPanel: $("guoyuExprPanel"),
    guoyuFilter: $("guoyuFilter"), guoyuFilterClear: $("guoyuFilterClear"), guoyuFilterMeta: $("guoyuFilterMeta"), guoyuMessage: $("guoyuMessage"),
    guoyuExpandAll: $("guoyuExpandAll"), guoyuCollapseAll: $("guoyuCollapseAll"), guoyuTree: $("guoyuTree"), guoyuBackmatter: $("guoyuBackmatter"),
    exprMeta: $("exprMeta"), guoyuExprList: $("guoyuExprList"), guoyuExprEmpty: $("guoyuExprEmpty"),
    viewer: $("viewer"), viewerBook: $("viewerBook"), viewerTitle: $("viewerTitle"), viewerRaw: $("viewerRaw"),
    viewerClose: $("viewerClose"), viewerFit: $("viewerFit"), zoomOut: $("zoomOut"), zoomIn: $("zoomIn"), zoomLabel: $("zoomLabel"),
    viewerStage: $("viewerStage"), viewerLoading: $("viewerLoading"), viewerScroll: $("viewerScroll"),
    viewerSizer: $("viewerSizer"), pageWrap: $("pageWrap"), viewerImg: $("viewerImg"), viewerOverlay: $("viewerOverlay"),
    viewerPrev: $("viewerPrev"), viewerNext: $("viewerNext"), viewerCounter: $("viewerCounter"), viewerSub: $("viewerSub"),
    tocModal: $("tocModal"), tocClose: $("tocClose"), tocList: $("tocList"),
  };
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  // Packaged desktop window: keep every interaction in-app; no external browser tab.
  const IS_DESKTOP_APP = new URLSearchParams(location.search).get("app") === "desktop";
  if (IS_DESKTOP_APP) { el.viewerRaw.hidden = true; document.body.classList.add("desktop-input"); }

  const META = {
    latest: { emblem: "新", title: "最新韩国语语法2", short: "最新语法2", kind: "教师用语法参考书", mode: "按语法条目编排", accent: "#2f7df6", tint: "#eaf3ff" },
    baifeng: { emblem: "白", title: "白峰子韩国语语法词典", short: "白峰子词典", kind: "语法词典", mode: "按词尾、惯用型立目", accent: "#1791e0", tint: "#e8f6ff" },
    guoyu: { emblem: "国", title: "国语文法", short: "国语文法", kind: "学术语法专著 · 韩文原著", mode: "按语法体系分章论述", accent: "#2563c9", tint: "#eaf3ff" },
  };
  const BOOK_PAGES = { latest: 930, baifeng: 621, guoyu: 1517 };
  // 原书印刷页码 → PDF 页：PDF = 印刷页 + offset。例：国语文法 p.1031 → PDF 1035。
  const PRINT_OFFSET = { latest: 24, baifeng: 15, guoyu: 4 };
  const PRINT_MAX = { latest: 906, baifeng: 606, guoyu: 1513 };
  const KB_ZOOM_LEVELS = [0.8, 1, 1.2];
  const state = { mode: "grammar", query: "", filter: "all", seq: 0, abort: null, toc: null, highlight: [], history: [], kbZoomIndex: 2, pageBook: "", guoyu: { catalog: null, loading: null, pane: "tree", sort: "category", query: "", open: new Set([1]), openBeforeSearch: null, error: false }, viewer: { open: false, seq: 0 } };

  function make(tag, className, text) {
    const n = document.createElement(tag);
    if (className) n.className = className;
    if (text !== undefined && text !== null) n.textContent = text;
    return n;
  }
  function svgIcon(paths, view = "0 0 24 24") {
    return '<svg viewBox="' + view + '" aria-hidden="true">' + paths + "</svg>";
  }
  const ICON_INFO = svgIcon('<circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 7.6v.3"></path>');
  const ICON_BOOK = svgIcon('<path d="M4 5.5c2.5-.8 5.1-.8 7.8.5v13c-2.7-1.3-5.3-1.3-7.8-.5v-13ZM20 5.5c-2.5-.8-5.1-.8-7.8.5v13c2.7-1.3 5.3-1.3 7.8-.5v-13Z"></path>');
  const ICON_TOC = svgIcon('<path d="M5 6h14M5 12h14M5 18h9"></path>');

  /* ======================================================================
     1. 한글 두벌식 — click-to-compose Hangul
     ====================================================================== */
  const CHO = ["ㄱ", "ㄲ", "ㄴ", "ㄷ", "ㄸ", "ㄹ", "ㅁ", "ㅂ", "ㅃ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅉ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"];
  const JUNG = ["ㅏ", "ㅐ", "ㅑ", "ㅒ", "ㅓ", "ㅔ", "ㅕ", "ㅖ", "ㅗ", "ㅘ", "ㅙ", "ㅚ", "ㅛ", "ㅜ", "ㅝ", "ㅞ", "ㅟ", "ㅠ", "ㅡ", "ㅢ", "ㅣ"];
  const JONG = ["", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ", "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ", "ㅄ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"];
  const CHO_INDEX = new Map(CHO.map((j, i) => [j, i]));
  const JUNG_INDEX = new Map(JUNG.map((j, i) => [j, i]));
  const JONG_INDEX = new Map(JONG.map((j, i) => [j, i]));
  const JUNG_COMBINE = { "ㅗㅏ": "ㅘ", "ㅗㅐ": "ㅙ", "ㅗㅣ": "ㅚ", "ㅜㅓ": "ㅝ", "ㅜㅔ": "ㅞ", "ㅜㅣ": "ㅟ", "ㅡㅣ": "ㅢ" };
  const JUNG_SPLIT = { "ㅘ": ["ㅗ", "ㅏ"], "ㅙ": ["ㅗ", "ㅐ"], "ㅚ": ["ㅗ", "ㅣ"], "ㅝ": ["ㅜ", "ㅓ"], "ㅞ": ["ㅜ", "ㅔ"], "ㅟ": ["ㅜ", "ㅣ"], "ㅢ": ["ㅡ", "ㅣ"] };
  const JONG_COMBINE = { "ㄱㅅ": "ㄳ", "ㄴㅈ": "ㄵ", "ㄴㅎ": "ㄶ", "ㄹㄱ": "ㄺ", "ㄹㅁ": "ㄻ", "ㄹㅂ": "ㄼ", "ㄹㅅ": "ㄽ", "ㄹㅌ": "ㄾ", "ㄹㅍ": "ㄿ", "ㄹㅎ": "ㅀ", "ㅂㅅ": "ㅄ" };
  const JONG_SPLIT = { "ㄳ": ["ㄱ", "ㅅ"], "ㄵ": ["ㄴ", "ㅈ"], "ㄶ": ["ㄴ", "ㅎ"], "ㄺ": ["ㄹ", "ㄱ"], "ㄻ": ["ㄹ", "ㅁ"], "ㄼ": ["ㄹ", "ㅂ"], "ㄽ": ["ㄹ", "ㅅ"], "ㄾ": ["ㄹ", "ㅌ"], "ㄿ": ["ㄹ", "ㅍ"], "ㅀ": ["ㄹ", "ㅎ"], "ㅄ": ["ㅂ", "ㅅ"] };
  const HANGUL_BASE = 0xac00, HANGUL_LAST = 0xd7a3;
  function syllable(cho, jung, jong) { return String.fromCharCode(HANGUL_BASE + (cho * 21 + jung) * 28 + jong); }
  function decompose(ch) { const code = ch.charCodeAt(0) - HANGUL_BASE; return { cho: Math.floor(code / 588), jung: Math.floor((code % 588) / 28), jong: code % 28 }; }
  function isSyllable(ch) { const c = ch.charCodeAt(0); return c >= HANGUL_BASE && c <= HANGUL_LAST; }
  function isVowel(jamo) { return JUNG_INDEX.has(jamo); }

  function inputJamo(text, jamo) {
    const last = text ? text[text.length - 1] : "";
    if (isVowel(jamo)) {
      if (!last) return text + jamo;
      if (isSyllable(last)) {
        const d = decompose(last);
        if (d.jong === 0) {
          const cur = JUNG[d.jung];
          const comb = JUNG_COMBINE[cur + jamo];
          if (comb) return text.slice(0, -1) + syllable(d.cho, JUNG_INDEX.get(comb), 0);
          return text + jamo;
        }
        const finalJamo = JONG[d.jong];
        const parts = JONG_SPLIT[finalJamo] || [finalJamo];
        const moving = parts[parts.length - 1];
        const remain = parts.length > 1 ? JONG_INDEX.get(parts[0]) : 0;
        if (!CHO_INDEX.has(moving)) return text + jamo;
        return text.slice(0, -1) + syllable(d.cho, d.jung, remain) + syllable(CHO_INDEX.get(moving), JUNG_INDEX.get(jamo), 0);
      }
      if (JUNG_INDEX.has(last)) {
        const comb = JUNG_COMBINE[last + jamo];
        if (comb) return text.slice(0, -1) + comb;
      }
      if (CHO_INDEX.has(last)) return text.slice(0, -1) + syllable(CHO_INDEX.get(last), JUNG_INDEX.get(jamo), 0);
      return text + jamo;
    }
    if (!last) return text + jamo;
    if (isSyllable(last)) {
      const d = decompose(last);
      if (d.jong === 0) {
        const idx = JONG_INDEX.get(jamo);
        if (idx) return text.slice(0, -1) + syllable(d.cho, d.jung, idx);
        return text + jamo;
      }
      const comb = JONG_COMBINE[JONG[d.jong] + jamo];
      if (comb) return text.slice(0, -1) + syllable(d.cho, d.jung, JONG_INDEX.get(comb));
      return text + jamo;
    }
    return text + jamo;
  }
  function deleteJamo(text) {
    if (!text) return "";
    const last = text[text.length - 1];
    const head = text.slice(0, -1);
    if (isSyllable(last)) {
      const d = decompose(last);
      if (d.jong !== 0) {
        const parts = JONG_SPLIT[JONG[d.jong]];
        if (parts) return head + syllable(d.cho, d.jung, JONG_INDEX.get(parts[0]));
        return head + syllable(d.cho, d.jung, 0);
      }
      const parts = JUNG_SPLIT[JUNG[d.jung]];
      if (parts) return head + syllable(d.cho, JUNG_INDEX.get(parts[0]), 0);
      return head + CHO[d.cho];
    }
    if (JUNG_SPLIT[last]) return head + JUNG_SPLIT[last][0];
    return head;
  }

  /* ======================================================================
     2. On-screen keyboard
     ====================================================================== */
  const KEY_ROWS = [
    [["ㅂ", "ㅃ"], ["ㅈ", "ㅉ"], ["ㄷ", "ㄸ"], ["ㄱ", "ㄲ"], ["ㅅ", "ㅆ"], ["ㅛ"], ["ㅕ"], ["ㅑ"], ["ㅐ", "ㅒ"], ["ㅔ", "ㅖ"]],
    [["ㅁ"], ["ㄴ"], ["ㅇ"], ["ㄹ"], ["ㅎ"], ["ㅗ"], ["ㅓ"], ["ㅏ"], ["ㅣ"]],
    ["shift", ["ㅋ"], ["ㅌ"], ["ㅊ"], ["ㅍ"], ["ㅠ"], ["ㅜ"], ["ㅡ"], "back"],
    ["space", "clear", "go"],
  ];
  const ICON_SHIFT = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.5 4.5 12H9v5h6v-5h4.5L12 3.5Z"></path><path d="M8 20h8"></path></svg>';
  const ICON_BACK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5h11v14H9l-5-7 5-7Z"></path><path d="m12 9 5 6M17 9l-5 6"></path></svg>';
  let shiftOn = false, shiftKeyNode = null;

  function updateShiftUI() {
    if (shiftKeyNode) shiftKeyNode.setAttribute("aria-pressed", String(shiftOn));
    el.shiftState.textContent = shiftOn ? "Shift 已开启 · 下一次字母生效" : "Shift 已关闭";
    el.shiftState.classList.toggle("active", shiftOn);
  }
  function setInputValue(text) {
    el.searchInput.value = text;
    el.inputClear.hidden = !text.length;
    el.searchInput.dispatchEvent(new Event("input", { bubbles: true }));
  }
  function refocusInputAfterPointer(event, force) {
    // 触屏点虚拟键盘时不要弹出手机系统键盘；鼠标/硬件键盘用户则把光标放回输入框。
    if ((event.detail > 0 || force) && window.matchMedia("(pointer: fine)").matches) {
      el.searchInput.focus({ preventScroll: true });
      const end = el.searchInput.value.length;
      try { el.searchInput.setSelectionRange(end, end); } catch (_) { /* type=search may not support it */ }
    }
  }
  function buildKeyboard() {
    const frag = document.createDocumentFragment();
    for (const row of KEY_ROWS) {
      const rowNode = make("div", "kb-row");
      for (const def of row) {
        const key = make("button", "key");
        key.type = "button";
        if (Array.isArray(def)) {
          const base = def[0], shifted = def[1] || "";
          key.textContent = base;
          key.dataset.base = base;
          if (shifted) {
            key.dataset.shift = shifted;
            key.appendChild(make("span", "shift", shifted));
            key.setAttribute("aria-label", "键 " + base + "，按 Shift 可输入 " + shifted);
            key.title = base + "（Shift → " + shifted + "）";
          } else {
            key.setAttribute("aria-label", "键 " + base);
            key.title = base;
          }
          key.addEventListener("click", (event) => {
            const useShift = shiftOn && key.dataset.shift;
            setInputValue(inputJamo(el.searchInput.value, useShift ? key.dataset.shift : key.dataset.base));
            if (shiftOn) { shiftOn = false; updateShiftUI(); }
            refocusInputAfterPointer(event);
          });
        } else if (def === "shift") {
          key.classList.add("util", "wide-shift");
          shiftKeyNode = key;
          key.innerHTML = ICON_SHIFT + "<span>Shift</span>";
          key.setAttribute("aria-label", "Shift：切换紧音和 ㅒ ㅖ");
          key.setAttribute("aria-pressed", "false");
          key.title = "切换紧音 ㅃㅉㄸㄲㅆ 与 ㅒㅖ（用一次后自动关闭）";
          key.addEventListener("click", () => { shiftOn = !shiftOn; updateShiftUI(); });
        } else if (def === "back") {
          key.classList.add("util", "wide-back");
          key.innerHTML = ICON_BACK + "<span>退格</span>";
          key.setAttribute("aria-label", "退格删除");
          key.title = "退格（按韩文拼写逐步拆开）";
          key.addEventListener("click", (event) => { setInputValue(deleteJamo(el.searchInput.value)); refocusInputAfterPointer(event); });
        } else if (def === "space") {
          key.classList.add("util", "space");
          key.textContent = "空格";
          key.setAttribute("aria-label", "输入空格");
          key.addEventListener("click", (event) => { setInputValue(el.searchInput.value + " "); refocusInputAfterPointer(event); });
        } else if (def === "clear") {
          key.classList.add("util", "action");
          key.textContent = "清空";
          key.setAttribute("aria-label", "清空搜索框");
          key.addEventListener("click", (event) => { setInputValue(""); refocusInputAfterPointer(event); });
        } else if (def === "go") {
          key.classList.add("util", "go");
          key.textContent = "检索";
          key.setAttribute("aria-label", "开始检索");
          key.addEventListener("click", (event) => {
            refocusInputAfterPointer(event, true);
            if (el.searchForm.requestSubmit) el.searchForm.requestSubmit(); else runSearch(el.searchInput.value.trim(), { push: true });
          });
        }
        rowNode.appendChild(key);
      }
      frag.appendChild(rowNode);
    }
    el.keyboard.replaceChildren(frag);
    updateShiftUI();
  }
  function setKeyboardOpen(open) {
    el.keyboardToggle.setAttribute("aria-expanded", String(open));
    el.keyboardPanel.classList.toggle("collapsed", !open);
    el.keyboardBody.hidden = !open;
    el.keyboardToggleLabel.textContent = open ? "收起键盘" : "韩语键盘";
  }

  /* ======================================================================
     3. Highlighting & small DOM helpers
     ====================================================================== */
  function escapeRegExp(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }
  function expandHighlight(token) {
    let variants = [""], i = 0;
    while (i < token.length) {
      if (token[i] === "(") {
        const j = token.indexOf(")", i);
        if (j > i + 1) {
          const optional = token.slice(i + 1, j);
          variants = variants.map((v) => v + optional).concat(variants);
          i = j + 1;
          continue;
        }
      }
      const ch = token[i++];
      variants = variants.map((v) => v + ch);
    }
    return variants;
  }
  function buildHighlightTerms(data) {
    const set = new Set();
    const add = (t) => {
      t = (t || "").trim();
      if (t && t.length <= 40) { set.add(t); set.add(t.toLowerCase()); }
    };
    for (const tok of data.tokens || []) {
      add(tok);
      for (const variant of expandHighlight(tok)) {
        add(variant);
        add(variant.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, ""));
        if (variant.startsWith("表示")) add(variant.slice(2));
        else if (variant.length >= 2 && variant.startsWith("表")) add(variant.slice(1));
      }
    }
    return [...set].filter(Boolean).sort((a, b) => b.length - a.length);
  }
  function appendHighlighted(parent, text, terms) {
    if (!terms || !terms.length) { parent.appendChild(document.createTextNode(text || "")); return; }
    let re;
    try { re = new RegExp(terms.map(escapeRegExp).join("|"), "giu"); } catch (_) { re = null; }
    if (!re) { parent.appendChild(document.createTextNode(text || "")); return; }
    let last = 0, m;
    while ((m = re.exec(text || "")) !== null) {
      if (!m[0].length) { re.lastIndex++; continue; }
      if (m.index > last) parent.appendChild(document.createTextNode(text.slice(last, m.index)));
      parent.appendChild(make("mark", "", m[0]));
      last = m.index + m[0].length;
    }
    if (last < (text || "").length) parent.appendChild(document.createTextNode(text.slice(last)));
  }
  function fmt(n) { return Number(n || 0).toLocaleString("zh-CN"); }

  /* ======================================================================
     4. Search flow
     ====================================================================== */
  const HISTORY_KEY = "koreanGrammarSearch.recentQueries.v1";
  const HISTORY_LIMIT = 6;
  function cleanQuery(text) { return String(text || "").trim().replace(/\s+/g, " ").slice(0, 200); }
  function loadHistory() {
    try {
      const parsed = JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
      if (!Array.isArray(parsed)) return [];
      const seen = new Set(), out = [];
      for (const item of parsed) {
        const q = typeof item === "string" ? cleanQuery(item) : "";
        const key = q.toLocaleLowerCase();
        if (q && !seen.has(key)) { seen.add(key); out.push(q); }
        if (out.length === HISTORY_LIMIT) break;
      }
      return out;
    } catch (_) { return []; }
  }
  function saveHistory() {
    try { localStorage.setItem(HISTORY_KEY, JSON.stringify(state.history)); } catch (_) { /* private mode: keep this tab's history in memory */ }
  }
  function renderHistory() {
    const items = state.history.slice(0, HISTORY_LIMIT);
    el.historyChips.replaceChildren();
    el.searchHistory.hidden = !items.length;
    for (const q of items) {
      const chip = make("button", "history-chip", q);
      chip.type = "button"; chip.setAttribute("role", "listitem"); chip.title = "再次搜索：" + q;
      chip.dataset.query = q;
      el.historyChips.appendChild(chip);
    }
  }
  function rememberQuery(rawQuery) {
    const q = cleanQuery(rawQuery);
    if (!q) return;
    const key = q.toLocaleLowerCase();
    state.history = [q].concat(state.history.filter((item) => item.toLocaleLowerCase() !== key)).slice(0, HISTORY_LIMIT);
    saveHistory();
    renderHistory();
  }
  function clearHistory() {
    state.history = [];
    try { localStorage.removeItem(HISTORY_KEY); } catch (_) { /* ignore unavailable storage */ }
    renderHistory();
    el.searchInput.focus({ preventScroll: true });
  }
  function setKeyboardScale(index) {
    state.kbZoomIndex = Math.max(0, Math.min(KB_ZOOM_LEVELS.length - 1, index));
    const scale = KB_ZOOM_LEVELS[state.kbZoomIndex];
    el.homeView.style.setProperty("--kb-scale", String(scale));
    el.pageLookupView.style.setProperty("--kb-scale", String(scale));
    el.kbZoomLabel.textContent = Math.round(scale * 100) + "%";
    el.pageZoomLabel.textContent = Math.round(scale * 100) + "%";
    el.kbZoomOut.disabled = state.kbZoomIndex === 0;
    el.pageZoomOut.disabled = state.kbZoomIndex === 0;
    el.kbZoomIn.disabled = state.kbZoomIndex === KB_ZOOM_LEVELS.length - 1;
    el.pageZoomIn.disabled = state.kbZoomIndex === KB_ZOOM_LEVELS.length - 1;
    // Deliberately session-only: every app launch or page refresh starts at 100%.
  }
  function loadKeyboardScale() {
    if (IS_DESKTOP_APP) setKeyboardScale(1);
    else { el.kbZoomLabel.textContent = "100%"; el.pageZoomLabel.textContent = "100%"; }
  }

  /* ---------- 页码检索：印刷页校验 → PDF 页 → 原书查看器 ---------- */
  function setModeUI(mode) {
    state.mode = mode;
    const pages = mode === "pages";
    const guoyu = mode === "guoyu";
    const grammar = !pages && !guoyu;
    el.grammarTab.classList.toggle("active", grammar); el.pageTab.classList.toggle("active", pages); el.guoyuTab.classList.toggle("active", guoyu);
    el.grammarTab.setAttribute("aria-selected", String(grammar)); el.pageTab.setAttribute("aria-selected", String(pages)); el.guoyuTab.setAttribute("aria-selected", String(guoyu));
  }
  function pageMessage(kind, text) {
    el.pageMessage.className = "page-message " + kind;
    el.pageMessage.textContent = text;
    el.pageMessage.hidden = !text;
  }
  function selectPageBook(book, quiet) {
    const ok = Boolean(META[book] && PRINT_MAX[book]);
    state.pageBook = ok ? book : "";
    for (const b of el.pageBooks.querySelectorAll(".page-book")) b.setAttribute("aria-checked", String(b.dataset.book === state.pageBook));
    el.pageSelected.classList.toggle("empty", !ok);
    el.pageSelectedTitle.textContent = ok ? `${META[book].title} · 原书 1–${PRINT_MAX[book]} 页` : "尚未选择";
    if (!quiet) pageMessage("", "");
  }
  function showPageLookup(push, opts) {
    opts = opts || {};
    if (state.abort) state.abort.abort();
    state.seq++;
    state.query = ""; state.filter = "all";
    el.homeView.hidden = true; el.resultsView.hidden = true; el.pageLookupView.hidden = false; el.guoyuView.hidden = true;
    document.body.dataset.page = "pages";
    document.title = "页码检索 - 韩语语法检索器";
    setModeUI("pages");
    // Every entry into this screen is described completely by its URL/options.
    // In particular, browser Back to plain ?view=pages must not leave a stale
    // book or page number from the previous entry behind.
    selectPageBook(opts.book || "", true);
    el.pageInput.value = opts.printed !== undefined && opts.printed !== null ? String(opts.printed) : "";
    if (opts.message !== undefined) pageMessage(opts.message.kind || "", opts.message.text || ""); else pageMessage("", "");
    if (push) {
      const u = new URL(location.href);
      u.searchParams.delete("q"); u.searchParams.delete("book"); u.searchParams.delete("page"); u.searchParams.delete("tab"); u.searchParams.delete("sort"); u.searchParams.delete("gq"); u.searchParams.delete("open"); u.searchParams.delete("item");
      u.searchParams.set("view", "pages");
      history.pushState({ page: "pages" }, "", u.pathname + u.search + u.hash);
    }
    window.scrollTo(0, 0);
  }
  function pageUrl(book, printed) {
    const u = new URL(location.href);
    u.searchParams.delete("q"); u.searchParams.delete("page"); u.searchParams.delete("tab"); u.searchParams.delete("sort"); u.searchParams.delete("gq"); u.searchParams.delete("open"); u.searchParams.delete("item");
    u.searchParams.set("view", "pages"); u.searchParams.set("book", book);
    if (printed !== null && printed !== undefined) u.searchParams.set("page", String(printed));
    return u.pathname + u.search;
  }
  async function submitPageLookup(opts) {
    opts = opts || {};
    const book = state.pageBook, raw = el.pageInput.value.trim();
    if (!book) { pageMessage("error", "请先选择要检索的书籍"); return false; }
    if (!raw) { pageMessage("error", "请输入原书页码"); return false; }
    if (!/^\d+$/.test(raw)) { pageMessage("error", "页码只能是阿拉伯数字，例如 1031。"); return false; }
    const printed = Number(raw);
    if (!Number.isSafeInteger(printed) || printed < 1 || printed > PRINT_MAX[book]) {
      pageMessage("error", `《${META[book].title}》中没有原书第 ${raw} 页，可检索范围为 1–${PRINT_MAX[book]} 页。`);
      return false;
    }
    const pdfPage = printed + PRINT_OFFSET[book];
    if (opts.push !== false) history.pushState({ page: "pages", book, printed }, "", pageUrl(book, printed));
    pageMessage("", "");
    await openBookPage(book, pdfPage, `${META[book].short} · 原书第 ${printed} 页`, book);
    return true;
  }
  function updateFilterUI() {
    for (const b of el.bookFilter.querySelectorAll(".filter-btn")) b.classList.toggle("active", b.dataset.book === state.filter);
  }
  function homeUrl() {
    // Keep ?app=desktop (and any other host parameters) when leaving the results page.
    const u = new URL(location.href);
    u.searchParams.delete("q");
    u.searchParams.delete("book");
    u.searchParams.delete("view");
    u.searchParams.delete("page");
    u.searchParams.delete("tab"); u.searchParams.delete("sort"); u.searchParams.delete("gq"); u.searchParams.delete("open"); u.searchParams.delete("item");
    return u.pathname + u.search + u.hash;
  }
  function showHome(push) {
    state.seq++;
    if (state.abort) state.abort.abort();
    state.query = ""; state.filter = "all";
    el.resultsView.hidden = true; el.pageLookupView.hidden = true; el.guoyuView.hidden = true; el.homeView.hidden = false;
    document.body.dataset.page = "home";
    document.title = "韩语语法检索器";
    setModeUI("grammar");
    el.searchInput.value = ""; el.inputClear.hidden = true;
    el.resultsSearchInput.value = ""; el.resultsInputClear.hidden = true;
    setKeyboardOpen(true);
    renderHistory();
    el.resultTitle.textContent = ""; el.resultMeta.textContent = ""; el.resultNotice.hidden = true;
    el.entryColumns.replaceChildren(); el.systemWrap.replaceChildren(); el.emptyWrap.replaceChildren();
    if (push) history.pushState({ page: "home" }, "", homeUrl());
    window.scrollTo(0, 0);
  }
  function loadingCard(text) {
    const box = make("div", "loading-box"); box.appendChild(make("span", "spinner")); box.appendChild(make("span", "", text)); return box;
  }
  async function runSearch(rawQuery, opts) {
    opts = opts || {};
    const q = (rawQuery || "").trim();
    if (!q) { showHome(!!opts.push); return; }
    if (opts.record) rememberQuery(q);
    if (opts.filter) state.filter = opts.filter;
    else if (opts.resetFilter) state.filter = "all";
    if (!["all", "latest", "baifeng", "guoyu"].includes(state.filter)) state.filter = "all";
    state.query = q;
    if (el.searchInput.value !== q) el.searchInput.value = q;
    el.inputClear.hidden = !q.length;
    if (el.resultsSearchInput.value !== q) el.resultsSearchInput.value = q;
    el.resultsInputClear.hidden = !q.length;
    if (state.abort) state.abort.abort();
    const ctrl = new AbortController(); state.abort = ctrl;
    const seq = ++state.seq;
    const url = "/api/search?q=" + encodeURIComponent(q) + "&book=" + state.filter + "&limit=6";
    if (opts.push) {
      const u = new URL(location.href); u.searchParams.set("q", q);
      u.searchParams.delete("view"); u.searchParams.delete("page"); u.searchParams.delete("tab"); u.searchParams.delete("sort"); u.searchParams.delete("gq"); u.searchParams.delete("open"); u.searchParams.delete("item");
      if (state.filter === "all") u.searchParams.delete("book"); else u.searchParams.set("book", state.filter);
      history.pushState({ page: "results", q, book: state.filter }, "", u.pathname + u.search);
    }
    // Switch screens: the home page is completely hidden while results are shown.
    el.homeView.hidden = true; el.pageLookupView.hidden = true; el.guoyuView.hidden = true; el.resultsView.hidden = false;
    document.body.dataset.page = "results";
    document.title = q + " - 韩语语法检索器";
    setModeUI("grammar");
    setKeyboardOpen(false);
    window.scrollTo(0, 0);
    el.resultTitle.replaceChildren(document.createTextNode("「"), make("span", "q", q), document.createTextNode("」的检索结果"));
    el.resultMeta.textContent = "正在翻开三本书…";
    el.resultNotice.hidden = true; el.entryColumns.replaceChildren(loadingCard("正在定位语法条目、比对原文页…"));
    el.systemWrap.replaceChildren(); el.emptyWrap.replaceChildren();
    updateFilterUI();
    try {
      const res = await fetch(url, { signal: ctrl.signal });
      if (!res.ok) throw new Error("HTTP " + res.status);
      const data = await res.json();
      if (seq !== state.seq) return;
      renderResults(data);
    } catch (e) {
      if (e.name === "AbortError" || seq !== state.seq) return;
      console.error("search render failed:", e);
      el.resultMeta.textContent = "检索未完成";
      el.entryColumns.replaceChildren();
      el.emptyWrap.replaceChildren(errorBox("检索暂时没有完成", "请确认本地服务仍在运行，然后再试一次。"));
    }
  }
  function errorBox(title, msg) {
    const d = make("div", "empty-state"); d.appendChild(make("p", "big", title)); d.appendChild(make("p", "", msg)); return d;
  }
  function renderResults(data) {
    state.highlight = buildHighlightTerms(data);
    state.query = data.query;
    document.title = data.query + " - 韩语语法检索器";
    el.resultTitle.replaceChildren(document.createTextNode("「"), make("span", "q", data.query), document.createTextNode("」的检索结果"));
    const sg = data.system_group;
    const entries = data.groups || [];
    const entryTotal = entries.reduce((a, g) => a + g.total, 0);
    const total = entryTotal + (sg ? sg.total : 0);
    const meta = make("span");
    meta.appendChild(make("b", "", String(total))); meta.appendChild(document.createTextNode(" 处命中 · " + data.took_ms + " ms"));
    el.resultMeta.replaceChildren(meta);

    // Notices
    const notices = [];
    if (data.fuzzy) notices.push("两本条目书里没有找到完全一致的写法，下面给出的是拼写相近的条目；请对照原书确认。");
    if (sg && sg.matched_via && sg.total > 0) notices.push("《国语文法》是韩文原著，原文没有直接出现这个中文词。已按书中的韩文术语「" + sg.matched_via + "」定位原文页。");
    if (data.aliases && data.aliases.length) notices.push("《白峰子》中「" + data.aliases[0].title + "」是参见条目，原书指向第 " + data.aliases[0].printed + " 页（PDF " + data.aliases[0].page_no + "）。");
    if (notices.length) {
      el.resultNotice.replaceChildren();
      el.resultNotice.innerHTML = ICON_INFO; // static icon only
      el.resultNotice.appendChild(make("span", "", notices.join("　")));
      el.resultNotice.hidden = false;
    } else el.resultNotice.hidden = true;

    // Entry-based books
    const visible = entries.filter((g) => !data.system_group || state.filter !== "guoyu");
    el.entryColumns.replaceChildren();
    el.entryColumns.classList.toggle("single", visible.length === 1);
    for (const g of visible) el.entryColumns.appendChild(renderPane(g));
    // If a filter asks for guoyu only there are no entry panes.
    el.systemWrap.replaceChildren();
    if (sg) el.systemWrap.appendChild(renderSystem(sg));
    el.emptyWrap.replaceChildren();
    if (total === 0) {
      el.emptyWrap.appendChild(errorBox("三本书里都没有直接命中", "试试只留词干或词尾（如去掉助词），把接续写成不带括号的短形式，或换一个更常见的中文说法。也可以点上方键盘重新输入。"));
    } else if (data.fuzzy && total > 0) {
      // already explained in the amber notice
    }
  }
  function renderPane(group) {
    const m = META[group.id] || META[group.book_id] || META[group.bookId];
    const m2 = m || { emblem: "书", title: group.title || group.short_title || "", short: group.short_title || group.title || "", accent: "#196a50" };
    const pane = make("section", "book-pane " + group.id);
    const head = make("header", "pane-head");
    const ttl = make("div", "pane-title");
    ttl.appendChild(make("span", "pane-emblem", m2.emblem));
    const wt = make("div"); wt.appendChild(make("strong", "", m2.title)); ttl.appendChild(wt);
    head.appendChild(ttl);
    head.appendChild(make("span", "pane-count", group.total + " 条"));
    pane.appendChild(head);
    const list = make("div", "pane-list");
    if (!group.results.length) {
      const empty = make("div", "pane-empty"); empty.appendChild(make("strong", "", "这本书没有直接命中「" + state.query + "」")); empty.appendChild(make("span", "", "它按语法形式立目；可以换成更短的词尾，或看另一本怎么讲。")); list.appendChild(empty);
    } else {
      for (const r of group.results) list.appendChild(renderEntryCard(r, group));
      if (group.total > group.results.length) list.appendChild(make("div", "pane-more", "只显示前 " + group.results.length + " 条，共 " + group.total + " 条。试试加上收音或更完整的语法形式缩小范围。"));
    }
    pane.appendChild(list);
    return pane;
  }
  function renderEntryCard(r, group) {
    const card = make("article", "entry-card");
    const btn = make("button", "entry-hit"); btn.type = "button"; btn.dataset.entry = String(r.id);
    btn.setAttribute("aria-label", "打开《" + r.book_title + "》" + r.title + " 原书第 " + r.page_no + " 页");
    const top = make("span", "entry-top");
    const title = make("span", "entry-title"); appendHighlighted(title, r.title, state.highlight); top.appendChild(title);
    if (r.type_label) top.appendChild(make("span", "badge type", r.type_label));
    top.appendChild(make("span", "badge pdf", "PDF " + r.page_no));
    btn.appendChild(top);
    if (r.summary) { const s = make("span", "entry-summary"); appendHighlighted(s, r.summary, state.highlight); btn.appendChild(s); }
    if (r.hit_snippet) { const sn = make("span", "entry-snippet"); appendHighlighted(sn, r.hit_snippet, state.highlight); btn.appendChild(sn); }
    const foot = make("span", "entry-foot");
    const pos = make("span", "entry-pos"); pos.innerHTML = ICON_BOOK; // static
    pos.appendChild(document.createTextNode((r.printed ? "原书印刷页 " + r.printed : "前置页 · 封面 / 目录 / 出版信息") + (r.page_end > r.page_no ? " · 跨至 PDF " + r.page_end : "")));
    foot.appendChild(pos);
    const open = make("span", "entry-open-label", "打开原书 "); open.appendChild(make("span", "arr", "→")); foot.appendChild(open);
    btn.appendChild(foot);
    btn.addEventListener("click", () => openEntry(r.id));
    card.appendChild(btn);
    return card;
  }
  function renderSystem(sg) {
    const block = make("section", "system-block"); block.id = "systemBlock";
    const head = make("header", "system-head");
    const id = make("div", "system-id"); id.appendChild(make("span", "sys-emblem", "国"));
    const wt = make("div"); wt.appendChild(make("h3", "", "国语文法")); id.appendChild(wt); head.appendChild(id);
    const actions = make("div", "sys-actions");
    const tocBtn = make("button", "ghost-btn"); tocBtn.type = "button"; tocBtn.innerHTML = ICON_TOC; tocBtn.appendChild(document.createTextNode("打开国语文法目录 · 24 章")); tocBtn.addEventListener("click", () => showGuoyu(true)); actions.appendChild(tocBtn);
    head.appendChild(actions); block.appendChild(head);
    const body = make("div", "sys-body");
    if (!sg.results.length) {
      const empty = make("div", "sys-empty"); empty.appendChild(make("strong", "", "《国语文法》原文里暂未定位到「" + state.query + "」"));
      empty.appendChild(make("span", "", "可以换一个更概括的术语，或从目录进入相关章节。"));
      const btn = make("button", "ghost-btn"); btn.type = "button"; btn.textContent = "浏览国语文法目录 →"; btn.addEventListener("click", () => showGuoyu(true)); empty.appendChild(btn); body.appendChild(empty);
    } else {
      const list = make("div", "sys-list");
      sg.results.forEach((r, i) => {
        const card = make("article", "sys-card"); const btn = make("button", "sys-hit"); btn.type = "button"; btn.dataset.sys = String(i);
        const th = make("span", "sys-thumb"); const img = make("img", ""); img.loading = "lazy"; img.alt = "国语文法 原文第 " + r.page_no + " 页缩略图"; img.src = r.image_url; th.appendChild(img); btn.appendChild(th);
        const info = make("span", "sys-info");
        const row = make("span", "sys-meta-row");
        if (r.chapter) row.appendChild(make("span", "sys-chapter", "第 " + r.chapter.chapter_no + " 章 · " + r.chapter.chapter_zh));
        else row.appendChild(make("span", "sys-chapter plain", r.printed ? "导言 / 前置论述" : "前置页 · 封面 / 版权 / 序"));
        row.appendChild(make("span", "badge page", "PDF " + r.page_no));
        info.appendChild(row);
        info.appendChild(make("span", "sys-page-title", r.chapter ? r.chapter.chapter_zh : "原文摘录"));
        const sysTerms = sg.matched_via ? sg.matched_terms.map((t) => t.toLowerCase()) : state.highlight;
        (r.snippets || []).slice(0, 2).forEach((sn, idx) => { const s = make("span", "sys-snippet"); appendHighlighted(s, sn, sysTerms); info.appendChild(s); });
        const fr = make("span", "sys-foot-row");
        fr.appendChild(make("span", "sys-pos", "PDF 第 " + r.page_no + " 页" + (r.printed ? " · 原书印刷页 " + r.printed : "")));
        const open = make("span", "sys-open", "翻开这一页 "); open.appendChild(make("span", "arr", "→")); fr.appendChild(open);
        info.appendChild(fr); btn.appendChild(info);
        btn.addEventListener("click", () => openGuoyuResult(r));
        card.appendChild(btn); list.appendChild(card);
      });
      body.appendChild(list);
    }
    if (sg.chapter_suggestions && sg.chapter_suggestions.length) {
      const strip = make("div", "chapter-strip"); strip.appendChild(make("div", "chapter-strip-title", "相关章节 · 点击从章首开始读"));
      const chips = make("div", "chapter-chips");
      for (const ch of sg.chapter_suggestions) {
        const b = make("button", "chapter-chip"); b.type = "button"; b.appendChild(make("span", "", "第 " + ch.chapter_no + " 章 · " + ch.chapter_zh)); b.appendChild(make("small", "", "p." + ch.page + " / PDF " + ch.pdf_page));
        b.addEventListener("click", () => openBookPage("guoyu", ch.pdf_page, ch.chapter_zh + " · 章首", "guoyu"));
        chips.appendChild(b);
      }
      strip.appendChild(chips); body.appendChild(strip);
    }
    block.appendChild(body); return block;
  }

  /* ======================================================================
     5b. 国语文法目录页：原书章节树＋首批显式句式索引
     ====================================================================== */
  function gyFold(s) { return String(s || "").normalize("NFC").toLocaleLowerCase(); }
  function gyMatch(text, q) {
    const needle = gyFold(q).trim();
    if (!needle) return true;
    const hay = gyFold(text);
    if (hay.includes(needle)) return true;
    const compactNeedle = needle.replace(/\s+/g, "");
    return compactNeedle.length > 0 && hay.replace(/\s+/g, "").includes(compactNeedle);
  }
  function appendCatalogHighlighted(parent, text, query) {
    const needle = gyFold(query).trim();
    const hay = gyFold(text);
    const at = needle ? hay.indexOf(needle) : -1;
    if (at < 0) { parent.appendChild(document.createTextNode(text || "")); return; }
    parent.appendChild(document.createTextNode(text.slice(0, at)));
    const mark = make("mark", "", text.slice(at, at + needle.length));
    parent.appendChild(mark);
    parent.appendChild(document.createTextNode(text.slice(at + needle.length)));
  }
  function koreanAlphaKey(s) {
    const m = String(s || "").match(/[가-힣][가-힣\s]*/);
    return (m ? m[0] : String(s || "")).replace(/\s+/g, "");
  }
  function guoyuAlpha(a, b) {
    return koreanAlphaKey(a.ko).localeCompare(koreanAlphaKey(b.ko), "ko") || a.ko.localeCompare(b.ko, "ko") || a.id.localeCompare(b.id);
  }
  const GUOYU_SORT_LABEL = { category: "功能分类", alpha: "가나다 字母", page: "原书页码" };
  function ensureCatalog() {
    const g = state.guoyu;
    if (g.catalog) return Promise.resolve(g.catalog);
    if (g.loading) return g.loading;
    g.error = false;
    g.loading = fetch("/api/guoyu/catalog").then(async (res) => {
      if (!res.ok) throw new Error("catalog HTTP " + res.status);
      const data = await res.json();
      if (!data || !Array.isArray(data.chapters) || !Array.isArray(data.expressions) || !Array.isArray(data.groups)) throw new Error("catalog schema");
      g.catalog = data; g.error = false; return data;
    }).catch((err) => { g.error = true; g.loading = null; throw err; });
    return g.loading;
  }
  function guoyuUrl(itemId) {
    const g = state.guoyu;
    const u = new URL(location.href);
    ["q", "book", "page", "item", "tab", "sort", "gq", "open"].forEach((k) => u.searchParams.delete(k));
    u.searchParams.set("view", "guoyu");
    u.searchParams.set("tab", g.pane);
    u.searchParams.set("sort", g.sort);
    if (g.query.trim()) u.searchParams.set("gq", g.query.trim()); else u.searchParams.delete("gq");
    const open = [...g.open].filter((n) => Number.isInteger(n) && n >= 1 && n <= (g.catalog ? g.catalog.chapters.length : 24)).sort((a, b) => a - b);
    u.searchParams.set("open", open.length ? open.join(",") : "none");
    if (itemId) u.searchParams.set("item", itemId); else u.searchParams.delete("item");
    return u.pathname + u.search + u.hash;
  }
  function writeGuoyuUrl(itemId, push) {
    const url = guoyuUrl(itemId);
    if (push) history.pushState({ page: "guoyu", item: itemId || null }, "", url);
    else history.replaceState({ page: "guoyu", item: itemId || null }, "", url);
  }
  function guoyuOptionsFromParams(p) {
    const catalog = state.guoyu.catalog;
    const maxCh = catalog ? catalog.chapters.length : 24;
    const pane = p.get("tab") === "expr" ? "expr" : "tree";
    const sort = ["category", "alpha", "page"].includes(p.get("sort")) ? p.get("sort") : "category";
    const query = (p.get("gq") || "").slice(0, 80);
    const openRaw = p.get("open");
    let open = [1];
    if (openRaw === "none") open = [];
    else if (openRaw !== null) open = [...new Set(openRaw.split(",").map((x) => Number(x)).filter((n) => Number.isInteger(n) && n >= 1 && n <= maxCh))];
    return { pane, sort, query, open };
  }
  function syncGuoyuControls() {
    const g = state.guoyu;
    const tree = g.pane === "tree";
    el.guoyuTreeTab.classList.toggle("active", tree); el.guoyuExprTab.classList.toggle("active", !tree);
    el.guoyuTreeTab.setAttribute("aria-selected", String(tree)); el.guoyuExprTab.setAttribute("aria-selected", String(!tree));
    if (g.catalog) {
      el.guoyuTreePanel.hidden = !tree; el.guoyuExprPanel.hidden = tree;
    }
    if (el.guoyuFilter.value !== g.query) el.guoyuFilter.value = g.query;
    el.guoyuFilterClear.hidden = !g.query.length;
    for (const b of el.guoyuExprPanel.querySelectorAll(".expr-sort-btn")) {
      const on = b.dataset.sort === g.sort;
      b.classList.toggle("active", on); b.setAttribute("aria-pressed", String(on));
    }
  }
  function renderGuoyuError() {
    el.guoyuMessage.hidden = false; el.guoyuMessage.className = "guoyu-message error";
    el.guoyuMessage.replaceChildren(make("span", "", "国语文法目录暂时没有加载出来。"), (() => {
      const b = make("button", "ghost-btn", "重新加载"); b.type = "button";
      b.addEventListener("click", () => { state.guoyu.loading = null; state.guoyu.error = false; showGuoyu(false); });
      return b;
    })());
    el.guoyuTreePanel.hidden = true; el.guoyuExprPanel.hidden = true;
    el.guoyuFilterMeta.textContent = "";
  }
  function renderGuoyuTree() {
    const g = state.guoyu, cat = g.catalog, q = g.query.trim();
    const frag = document.createDocumentFragment();
    let matchedNodes = 0, matchedChapters = 0;
    for (const ch of cat.chapters) {
      const chapterMatches = gyMatch(ch.chapter_ko, q) || gyMatch(ch.chapter_zh, q);
      const nodes = !q || chapterMatches ? ch.nodes : ch.nodes.filter((n) => gyMatch(n.ko, q));
      if (q && !chapterMatches && !nodes.length) continue;
      matchedChapters++; matchedNodes += nodes.length;
      const isOpen = g.open.has(ch.chapter_no);
      const card = make("article", "gy-chapter" + (isOpen ? " open" : "")); card.dataset.chapter = String(ch.chapter_no);
      const head = make("div", "gy-chapter-head");
      const toggle = make("button", "gy-chapter-toggle"); toggle.type = "button"; toggle.setAttribute("aria-expanded", String(isOpen)); toggle.setAttribute("aria-controls", "gy-nodes-" + ch.chapter_no);
      toggle.appendChild(make("span", "gy-chapter-no", String(ch.chapter_no).padStart(2, "0")));
      const copy = make("span", "gy-chapter-copy");
      const ko = make("strong"); appendCatalogHighlighted(ko, ch.chapter_ko, q); copy.appendChild(ko);
      const zh = make("small"); appendCatalogHighlighted(zh, ch.chapter_zh, q); copy.appendChild(zh);
      toggle.appendChild(copy);
      toggle.appendChild(make("span", "gy-chapter-count", nodes.length + " 节"));
      const chev = make("span"); chev.innerHTML = '<svg class="gy-chapter-chevron" viewBox="0 0 20 20" aria-hidden="true"><path d="m5 8 5 5 5-5"></path></svg>'; toggle.appendChild(chev.firstChild);
      toggle.addEventListener("click", () => {
        if (g.open.has(ch.chapter_no)) g.open.delete(ch.chapter_no); else g.open.add(ch.chapter_no);
        renderGuoyu(); writeGuoyuUrl();
      });
      head.appendChild(toggle);
      const open = make("button", "gy-chapter-open"); open.type = "button"; open.title = `直接打开第 ${ch.chapter_no} 章原书首页`; open.setAttribute("aria-label", `打开第 ${ch.chapter_no} 章原书第 ${ch.page} 页`);
      open.innerHTML = `<b>原书 p.${ch.page}</b><span class="arr">→</span>`;
      open.addEventListener("click", () => openGuoyuCatalogItem("chapter-" + ch.chapter_no, true));
      head.appendChild(open); card.appendChild(head);
      if (isOpen) {
        const list = make("div", "gy-nodes"); list.id = "gy-nodes-" + ch.chapter_no;
        for (const n of nodes) {
          const b = make("button", "gy-node"); b.type = "button"; b.dataset.nodeId = n.id;
          const label = make("span", "gy-node-ko"); appendCatalogHighlighted(label, n.ko, q); b.appendChild(label);
          const pg = make("span", "gy-node-page"); pg.appendChild(document.createTextNode("p." + n.printed)); pg.appendChild(make("span", "arr", "→")); b.appendChild(pg);
          b.title = `打开原书并高亮「${n.ko}」 · 印刷页 ${n.printed} / PDF ${n.pdf}`;
          b.addEventListener("click", () => openGuoyuCatalogItem(n.id, true));
          list.appendChild(b);
        }
        if (!nodes.length) list.appendChild(make("div", "gy-drawer-empty", "这一章没有匹配的目录节点。"));
        card.appendChild(list);
      }
      frag.appendChild(card);
    }
    if (!matchedChapters) {
      const empty = make("div", "gy-drawer-empty"); empty.appendChild(make("strong", "", "章节树里没有匹配项")); empty.appendChild(make("span", "", "换一个更短的关键词，或切换到「句式索引」查找显式语法形式。"));
      frag.appendChild(empty);
    }
    el.guoyuTree.replaceChildren(frag);
    const extras = !q ? cat.extras : cat.extras.filter((x) => gyMatch(x.ko, q) || gyMatch(x.zh, q));
    el.guoyuBackmatter.hidden = !extras.length;
    if (extras.length) {
      const title = make("div", "guoyu-backmatter-title", "附录与原书索引");
      const grid = make("div", "guoyu-extra-grid");
      const icons = { appendix: "附", reference: "参", index: "索" };
      for (const x of extras) {
        const b = make("button", "gy-extra"); b.type = "button"; b.dataset.extraId = x.id; b.dataset.kind = x.kind;
        b.appendChild(make("span", "gy-extra-icon", icons[x.kind] || "附"));
        const cp = make("span", "gy-extra-copy");
        const ko = make("strong"); appendCatalogHighlighted(ko, x.ko, q); cp.appendChild(ko);
        const zh = make("small"); appendCatalogHighlighted(zh, x.zh + (x.kind === "appendix" ? "" : " · 仅保留原书入口"), q); cp.appendChild(zh); b.appendChild(cp);
        const pg = make("span", "gy-extra-page", "p." + x.printed + " →"); b.appendChild(pg);
        b.title = `打开原书入口：${x.zh || x.ko} · 印刷页 ${x.printed} / PDF ${x.pdf}`;
        b.addEventListener("click", () => openGuoyuCatalogItem(x.id, true));
        grid.appendChild(b);
      }
      el.guoyuBackmatter.replaceChildren(title, grid);
    } else el.guoyuBackmatter.replaceChildren();
    el.guoyuFilterMeta.textContent = q ? `筛选到 ${matchedChapters} 章 · ${matchedNodes} 个目录节点` : `共 ${cat.chapters.length} 章 · ${cat.counts.headings} 个目录节点`;
  }
  function exprCard(x, q) {
    const b = make("button", "expr-card"); b.type = "button"; b.dataset.exprId = x.id; b.dataset.group = x.group;
    b.title = `${x.ko} — ${x.zh} · 第 ${x.chapter_no} 章 · 原书 p.${x.printed} / PDF ${x.pdf}\n原书小节：${x.heading}`;
    const top = make("span", "expr-card-top");
    const form = make("span", "expr-form"); appendCatalogHighlighted(form, x.ko, q); top.appendChild(form);
    const tag = make("span", "expr-tag"); appendCatalogHighlighted(tag, x.group, q); top.appendChild(tag); b.appendChild(top);
    const zh = make("span", "expr-zh"); appendCatalogHighlighted(zh, x.zh, q); b.appendChild(zh);
    const origin = make("span", "expr-origin"); appendCatalogHighlighted(origin, "原书小节：" + x.heading, q); b.appendChild(origin);
    const foot = make("span", "expr-card-foot");
    foot.appendChild(make("span", "expr-chapter", `第 ${x.chapter_no} 章 · ${x.chapter_zh}`));
    const pg = make("span", "expr-page", `印刷 p.${x.printed} · PDF ${x.pdf} `); pg.appendChild(make("span", "arr", "→")); foot.appendChild(pg);
    b.appendChild(foot);
    b.addEventListener("click", () => openGuoyuCatalogItem(x.id, true));
    return b;
  }
  function renderGuoyuExpr() {
    const g = state.guoyu, cat = g.catalog, q = g.query.trim();
    const all = cat.expressions;
    const list = q ? all.filter((x) => gyMatch(x.ko, q) || gyMatch(x.zh, q) || gyMatch(x.group, q) || gyMatch(x.heading, q) || gyMatch(x.chapter_zh, q)) : all.slice();
    const groups = new Map();
    if (g.sort === "alpha") {
      list.sort(guoyuAlpha);
      groups.set("가나다 字母顺序", list);
    } else if (g.sort === "page") {
      list.sort((a, b) => a.printed - b.printed || a.pdf - b.pdf || guoyuAlpha(a, b));
      groups.set("原书页码顺序", list);
    } else {
      for (const gr of cat.groups) {
        const items = list.filter((x) => x.group === gr.name).sort(guoyuAlpha);
        if (items.length) groups.set(gr.name + "\u0000" + gr.count, items);
      }
    }
    const frag = document.createDocumentFragment();
    for (const [label, items] of groups) {
      const block = make("section", "expr-group-block"); block.dataset.group = label.split("\u0000")[0];
      const title = make("h3", "expr-group-title");
      title.appendChild(document.createTextNode(label.split("\u0000")[0]));
      if (g.sort === "category") title.appendChild(make("small", "", (q ? items.length + " / " : "") + label.split("\u0000")[1] + " 条"));
      else title.appendChild(make("small", "", items.length + " 条"));
      block.appendChild(title);
      const grid = make("div", "expr-grid");
      for (const x of items) grid.appendChild(exprCard(x, q));
      block.appendChild(grid); frag.appendChild(block);
    }
    el.guoyuExprList.replaceChildren(frag);
    el.guoyuExprEmpty.hidden = list.length > 0;
    el.exprMeta.textContent = q ? `筛选到 ${list.length} / ${all.length} 条 · 当前按「${GUOYU_SORT_LABEL[g.sort]}」排序` : `${all.length} 条首批精选 · 中文释义便于定位，点击直达原书 · 当前按「${GUOYU_SORT_LABEL[g.sort]}」排序`;
    el.guoyuFilterMeta.textContent = q ? `筛选到 ${list.length} / ${all.length} 条句式` : `共 ${all.length} 条句式 · 当前${GUOYU_SORT_LABEL[g.sort]}`;
  }
  function renderGuoyu() {
    const g = state.guoyu, cat = g.catalog;
    syncGuoyuControls();
    if (!cat) return;
    el.guoyuMessage.hidden = true; el.guoyuMessage.replaceChildren();
    if (g.pane === "tree") renderGuoyuTree(); else renderGuoyuExpr();
  }
  async function showGuoyu(push, opts) {
    opts = opts || {};
    if (state.abort) state.abort.abort();
    state.seq++;
    state.query = ""; state.filter = "all";
    el.homeView.hidden = true; el.resultsView.hidden = true; el.pageLookupView.hidden = true; el.guoyuView.hidden = false;
    document.body.dataset.page = "guoyu";
    document.title = "国语文法 · 目录与句式 - 韩语语法检索器";
    setModeUI("guoyu");
    const g = state.guoyu;
    if (opts.pane) g.pane = opts.pane === "expr" ? "expr" : "tree";
    if (opts.sort) g.sort = ["category", "alpha", "page"].includes(opts.sort) ? opts.sort : "category";
    if (typeof opts.query === "string") { g.query = opts.query.slice(0, 80); g.openBeforeSearch = null; }
    if (Array.isArray(opts.open)) g.open = new Set(opts.open);
    syncGuoyuControls();
    if (!g.catalog) {
      el.guoyuMessage.hidden = false; el.guoyuMessage.className = "guoyu-message";
      el.guoyuMessage.replaceChildren(make("span", "spinner"), make("span", "", "正在打开国语文法目录…"));
      el.guoyuTreePanel.hidden = true; el.guoyuExprPanel.hidden = true; el.guoyuFilterMeta.textContent = "";
      try { await ensureCatalog(); } catch (_) { if (state.mode === "guoyu") renderGuoyuError(); return; }
      if (state.mode !== "guoyu") return;
    }
    renderGuoyu();
    if (push) { writeGuoyuUrl(null, true); window.scrollTo(0, 0); }
    if (opts.item) await openGuoyuCatalogItem(opts.item, false);
  }
  function resolveGuoyuItem(id) {
    const cat = state.guoyu.catalog; if (!cat || !id) return null;
    if (id.startsWith("chapter-")) {
      const no = Number(id.slice(8)), ch = cat.chapters.find((c) => c.chapter_no === no);
      if (ch) return { kind: "chapter", pdf: ch.pdf_page, title: `${ch.chapter_no}. ${ch.chapter_ko} · ${ch.chapter_zh}`, box: null, focusY: 10 };
    }
    if (id.startsWith("extra-")) {
      const x = cat.extras.find((e) => e.id === id);
      if (x) return { kind: "extra", pdf: x.pdf, title: x.zh || x.ko, box: x.box || null, focusY: 10 };
    }
    if (id.startsWith("ku-")) {
      const x = cat.expressions.find((e) => e.id === id);
      if (x) return { kind: "expression", pdf: x.pdf, title: x.ko + " · " + x.zh, box: { ...x.box, cls: "header" }, focusY: x.focus_y };
    }
    for (const ch of cat.chapters) {
      const n = ch.nodes.find((node) => node.id === id);
      if (n) return { kind: "node", pdf: n.pdf, title: n.ko, box: { ...n.box, cls: "header" }, focusY: Math.max(4, n.box.y1 - 4) };
    }
    return null;
  }
  async function openGuoyuCatalogItem(id, push) {
    const item = resolveGuoyuItem(id); if (!item) return false;
    if (push) writeGuoyuUrl(id, true);
    await openBookPage("guoyu", item.pdf, item.title, "guoyu", { boxes: item.box ? [item.box] : [], focusY: item.focusY });
    return true;
  }
  function guoyuFilterChanged(value) {
    const g = state.guoyu, had = g.query.trim().length > 0, has = value.trim().length > 0;
    g.query = value.slice(0, 80);
    if (!had && has) {
      g.openBeforeSearch = new Set(g.open);
      g.open = new Set(g.catalog ? g.catalog.chapters.map((c) => c.chapter_no) : []);
      window.scrollTo({ top: 0, behavior: reduceMotion.matches ? "auto" : "smooth" });
    } else if (had && !has && g.openBeforeSearch) {
      g.open = new Set(g.openBeforeSearch); g.openBeforeSearch = null;
    }
    renderGuoyu(); writeGuoyuUrl();
  }
  function switchGuoyuPane(pane) {
    const g = state.guoyu, next = pane === "expr" ? "expr" : "tree";
    if (g.pane === next) return;
    g.pane = next; renderGuoyu(); writeGuoyuUrl();
  }

  /* ======================================================================
     6. 旧版国语文法目录弹窗（保留给旧深度链接/兼容；新入口统一到第三页）
     ====================================================================== */
  async function openToc() {
    el.tocModal.hidden = false; document.body.classList.add("modal-open");
    if (state.toc) { renderToc(); return; }
    el.tocList.replaceChildren(loadingCard("正在打开目录…"));
    try {
      const res = await fetch("/api/toc/guoyu"); if (!res.ok) throw new Error("toc");
      state.toc = await res.json(); renderToc();
    } catch (_) { el.tocList.replaceChildren(errorBox("目录没有加载出来", "请稍后再试。")); }
  }
  function renderToc() {
    const frag = document.createDocumentFragment();
    for (const ch of state.toc.chapters) frag.appendChild(tocItem(String(ch.chapter_no).padStart(2, "0"), ch.chapter_ko, ch.chapter_zh, ch.page, ch.pdf_page));
    const backWrap = make("div", "toc-back");
    for (const b of state.toc.back) backWrap.appendChild(tocItem("附", b.ko, b.zh, b.page, b.pdf_page));
    frag.appendChild(backWrap); el.tocList.replaceChildren(frag);
  }
  function tocItem(no, ko, zh, page, pdf) {
    const b = make("button", "toc-item"); b.type = "button";
    b.appendChild(make("span", "toc-no", no));
    const words = make("span", "toc-words"); words.appendChild(make("span", "toc-ko", ko)); if (zh && zh !== ko) words.appendChild(make("span", "toc-zh", zh)); b.appendChild(words);
    const pg = make("span", "toc-page"); pg.appendChild(document.createTextNode("印刷 " + page + " · ")); pg.appendChild(make("b", "", "PDF " + pdf)); b.appendChild(pg);
    b.addEventListener("click", () => { closeToc(); openBookPage("guoyu", pdf, zh || ko, "guoyu"); });
    return b;
  }
  function closeToc() { el.tocModal.hidden = true; syncBodyLock(); }

  /* ======================================================================
     7. 原书查看器
     ====================================================================== */
  function syncBodyLock() { document.body.classList.toggle("modal-open", !el.viewer.hidden || !el.tocModal.hidden); }
  function setViewerShell(title, book) {
    const m = META[book];
    el.viewerTitle.textContent = title;
    el.viewerBook.textContent = m ? m.short : "原书";
    el.viewerBook.style.backgroundColor = m ? m.accent : "#196a50";
  }
  function showViewer() {
    el.viewer.hidden = false; document.body.classList.add("modal-open");
    el.viewerLoading.hidden = false; el.viewerLoading.lastElementChild.textContent = "正在翻到原书这一页…";
    el.viewerImg.style.visibility = "hidden"; el.viewerOverlay.replaceChildren();
  }
  async function openEntry(id) {
    const v = state.viewer; v.open = true; v.seq = (v.seq || 0) + 1; const seq = v.seq;
    showViewer(); setViewerShell("正在读取条目…", "latest"); el.viewerCounter.textContent = "PDF —"; el.viewerSub.textContent = "";
    try {
      const res = await fetch("/api/entry/" + id); if (!res.ok) throw new Error("entry"); const d = await res.json();
      if (!v.open || seq !== v.seq) return;
      Object.assign(v, { mode: "entry", book: d.book_id, title: d.title, entryPage: d.page_no, boxes: [{ ...d.box, cls: "header" }], focusY: Math.max(8, (d.box.y1 + d.box.y2) / 2), originPage: d.page_no });
      setViewerShell(d.title, d.book_id);
      await gotoViewerPage(d.page_no, { seqCheck: seq });
    } catch (_) {
      if (seq !== v.seq) return;
      el.viewerLoading.lastElementChild.textContent = "这一页没有加载出来，请关闭后再试。";
    }
  }
  function openGuoyuResult(r) {
    openBookPage("guoyu", r.page_no, r.chapter ? r.chapter.chapter_no + ". " + r.chapter.chapter_zh : "国语文法 · 原书阅读", "guoyu", { boxes: r.boxes || [], focusY: r.focus_y || 30 });
  }
  async function openBookPage(book, pageNo, title, bookForColor, opts) {
    opts = opts || {};
    const v = state.viewer; v.open = true; v.seq = (v.seq || 0) + 1; const seq = v.seq;
    showViewer(); setViewerShell(title, bookForColor || book); el.viewerCounter.textContent = "PDF —"; el.viewerSub.textContent = "";
    Object.assign(v, { mode: "page", book, title, entryPage: null, originPage: pageNo, boxes: opts.boxes || [], focusY: opts.focusY || 30 });
    await gotoViewerPage(pageNo, { seqCheck: seq });
  }
  async function gotoViewerPage(pageNo, opts) {
    opts = opts || {};
    const v = state.viewer; if (!v.open) return;
    const total = BOOK_PAGES[v.book] || 0;
    if (pageNo < 1 || (total && pageNo > total)) return;
    const seq = ++v.pageSeq || (v.pageSeq = 1);
    el.viewerLoading.hidden = false; el.viewerLoading.lastElementChild.textContent = "正在翻到原书这一页…"; el.viewerImg.style.visibility = "hidden";
    try {
      const res = await fetch("/api/page/" + v.book + "/" + pageNo + "?t=" + Date.now()); if (!res.ok) throw new Error("page " + res.status); const d = await res.json();
      if (!v.open || seq !== v.pageSeq) return;
      v.page = pageNo; v.width = d.width; v.height = d.height; v.pageData = d;
      v.currentBoxes = pageNo === v.originPage ? (v.boxes || []) : [];
      v.currentFocus = pageNo === v.originPage ? v.focusY : 30;
      el.viewerImg.src = d.image_url; el.viewerRaw.href = d.image_url;
      await new Promise((resolve) => {
        if (el.viewerImg.complete && el.viewerImg.naturalWidth) { resolve(); return; }
        const done = () => { el.viewerImg.removeEventListener("load", done); el.viewerImg.removeEventListener("error", done); resolve(); };
        el.viewerImg.addEventListener("load", done); el.viewerImg.addEventListener("error", done);
      });
      if (!v.open || seq !== v.pageSeq) return;
      // 坐标以服务端保存的页面尺寸为准，图片可能带 EXIF 方向，以实际 natural 尺寸兜底。
      v.renderW = el.viewerImg.naturalWidth || d.width; v.renderH = el.viewerImg.naturalHeight || d.height;
      // pct 坐标属于存储的 width/height；若图片实际尺寸不同，仍然直接用 pct。
      el.viewerImg.style.visibility = "visible"; el.viewerLoading.hidden = true;
      renderOverlay();
      updateViewerChrome();
      fitViewer(v.currentFocus);
    } catch (_) {
      if (seq !== (v.pageSeq || 0)) return;
      el.viewerLoading.hidden = false; el.viewerLoading.lastElementChild.textContent = "这一页没有加载出来。请检查服务后再试。";
    }
  }
  function renderOverlay() {
    const frag = document.createDocumentFragment(); const v = state.viewer;
    for (const b of v.currentBoxes || []) {
      const x1 = Number(b.x1), y1 = Number(b.y1), x2 = Number(b.x2), y2 = Number(b.y2);
      if (![x1, y1, x2, y2].every(Number.isFinite) || x2 <= x1 || y2 <= y1) continue;
      const box = make("div", "hit-box " + (b.cls || "line"));
      box.style.left = x1 + "%"; box.style.top = y1 + "%"; box.style.width = (x2 - x1) + "%"; box.style.height = (y2 - y1) + "%";
      frag.appendChild(box);
    }
    el.viewerOverlay.replaceChildren(frag);
  }
  function updateViewerChrome() {
    const v = state.viewer; if (!v.page) return;
    el.viewerCounter.textContent = "PDF " + v.page + (BOOK_PAGES[v.book] ? " / " + BOOK_PAGES[v.book] : "");
    el.viewerSub.textContent = v.pageData.printed ? "原书印刷页 " + v.pageData.printed : "封面 / 版权 / 目录等前置页";
    el.viewerPrev.disabled = !v.pageData.prev; el.viewerNext.disabled = !v.pageData.next;
  }
  function applyZoom(z) {
    const v = state.viewer; if (!v.width) return;
    z = Math.max(0.08, Math.min(4.5, z)); v.zoom = z;
    el.pageWrap.style.width = v.width + "px"; el.pageWrap.style.height = v.height + "px";
    el.pageWrap.style.transform = "scale(" + z + ")";
    const sw = v.width * z, sh = v.height * z, sc = el.viewerScroll;
    el.viewerSizer.style.width = sw + "px"; el.viewerSizer.style.height = sh + "px";
    const topGap = Math.max(0, (sc.clientHeight - sh) / 2);
    el.viewerSizer.style.marginTop = topGap + "px";
    el.zoomLabel.textContent = Math.round(z / v.fit * 100) + "%";
    sc.classList.toggle("can-pan", sw > sc.clientWidth + 2 || sh > sc.clientHeight + 2);
  }
  function fitViewer(focusY) {
    const v = state.viewer, sc = el.viewerScroll; if (!v.width || !sc.clientWidth) return;
    v.fit = Math.min((sc.clientWidth - 30) / v.width, (sc.clientHeight - 22) / v.height);
    v.fit = Math.max(0.05, v.fit);
    applyZoom(v.fit);
    const top = Math.max(0, v.height * v.zoom * ((focusY === undefined ? 26 : focusY) / 100) - sc.clientHeight * 0.30);
    const max = Math.max(0, v.height * v.zoom + Math.max(0, (sc.clientHeight - v.height * v.zoom) / 2) - sc.clientHeight);
    sc.scrollTop = Math.min(top, max);
    sc.scrollLeft = Math.max(0, (sc.scrollWidth - sc.clientWidth) / 2);
  }
  function zoomTo(target) {
    const v = state.viewer, sc = el.viewerScroll; if (!v.zoom || !v.fit) return;
    const old = v.zoom;
    const cx = (sc.scrollLeft + sc.clientWidth / 2) / (v.width * old), cy = (sc.scrollTop + sc.clientHeight / 2) / (v.height * old);
    applyZoom(Math.max(v.fit * 0.9, Math.min(v.fit * 6, target)));
    const left = cx * v.width * v.zoom - sc.clientWidth / 2, top = cy * v.height * v.zoom - sc.clientHeight / 2;
    requestAnimationFrame(() => { sc.scrollLeft = Math.max(0, left); sc.scrollTop = Math.max(0, top); });
  }
  function closeViewer(fromHistory) {
    const v = state.viewer; v.open = false; v.seq++; v.pageSeq++; el.viewer.hidden = true; el.viewerImg.removeAttribute("src"); syncBodyLock();
    // Closing a page-lookup result with × leaves a clean lookup URL (no stale ?page).
    if (fromHistory !== true && state.mode === "pages" && new URLSearchParams(location.search).get("page")) {
      const u = new URL(location.href); u.searchParams.delete("page");
      history.replaceState({ page: "pages" }, "", u.pathname + u.search + u.hash);
    }
    // Closing a catalog entry returns to the very same catalog DOM state.
    if (fromHistory !== true && state.mode === "guoyu" && new URLSearchParams(location.search).get("item")) writeGuoyuUrl(null, false);
  }
  // drag-to-pan (mouse / pen); touch keeps native inertial scroll
  let drag = null;
  el.viewerScroll.addEventListener("pointerdown", (e) => {
    const sc = el.viewerScroll; if (e.pointerType === "touch" || e.button !== 0) return;
    if (sc.scrollWidth <= sc.clientWidth + 2 && sc.scrollHeight <= sc.clientHeight + 2) return;
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY, left: sc.scrollLeft, top: sc.scrollTop };
    sc.classList.add("dragging"); try { sc.setPointerCapture(e.pointerId); } catch (_) { /* noop */ }
  });
  el.viewerScroll.addEventListener("pointermove", (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    el.viewerScroll.scrollLeft = drag.left - (e.clientX - drag.x); el.viewerScroll.scrollTop = drag.top - (e.clientY - drag.y);
  });
  function endDrag(e) { if (!drag || (e && e.pointerId !== drag.id)) return; drag = null; el.viewerScroll.classList.remove("dragging"); }
  el.viewerScroll.addEventListener("pointerup", endDrag); el.viewerScroll.addEventListener("pointercancel", endDrag);

  /* ======================================================================
     8. Events & boot
     ====================================================================== */
  el.searchForm.addEventListener("submit", (e) => { e.preventDefault(); runSearch(el.searchInput.value.trim(), { push: true, resetFilter: true, record: true }); });
  el.resultsSearchForm.addEventListener("submit", (e) => { e.preventDefault(); runSearch(el.resultsSearchInput.value.trim(), { push: true, resetFilter: true, record: true }); });
  el.resultsSearchInput.addEventListener("input", () => { el.resultsInputClear.hidden = !el.resultsSearchInput.value.length; });
  el.resultsInputClear.addEventListener("click", () => { el.resultsSearchInput.value = ""; el.resultsInputClear.hidden = true; el.resultsSearchInput.focus({ preventScroll: true }); });
  el.backHomeBtn.addEventListener("click", () => showHome(true));
  el.grammarTab.addEventListener("click", () => { if (state.mode === "grammar") return; showHome(true); });
  el.pageTab.addEventListener("click", () => { if (state.mode === "pages") return; showPageLookup(true); });
  el.guoyuTab.addEventListener("click", () => { if (state.mode === "guoyu") return; showGuoyu(true); });
  el.guoyuTreeTab.addEventListener("click", () => switchGuoyuPane("tree"));
  el.guoyuExprTab.addEventListener("click", () => switchGuoyuPane("expr"));
  el.guoyuFilter.addEventListener("input", () => guoyuFilterChanged(el.guoyuFilter.value));
  el.guoyuFilterClear.addEventListener("click", () => { guoyuFilterChanged(""); el.guoyuFilter.focus({ preventScroll: true }); });
  el.guoyuExprPanel.addEventListener("click", (e) => {
    const b = e.target.closest(".expr-sort-btn"); if (!b || !state.guoyu.catalog) return;
    state.guoyu.sort = b.dataset.sort; renderGuoyu(); writeGuoyuUrl();
  });
  el.guoyuExpandAll.addEventListener("click", () => { if (!state.guoyu.catalog) return; state.guoyu.open = new Set(state.guoyu.catalog.chapters.map((c) => c.chapter_no)); renderGuoyu(); writeGuoyuUrl(); });
  el.guoyuCollapseAll.addEventListener("click", () => { if (!state.guoyu.catalog) return; state.guoyu.open = new Set(); renderGuoyu(); writeGuoyuUrl(); });
  el.kbZoomOut.addEventListener("click", () => setKeyboardScale(state.kbZoomIndex - 1));
  el.kbZoomIn.addEventListener("click", () => setKeyboardScale(state.kbZoomIndex + 1));
  el.pageZoomOut.addEventListener("click", () => setKeyboardScale(state.kbZoomIndex - 1));
  el.pageZoomIn.addEventListener("click", () => setKeyboardScale(state.kbZoomIndex + 1));
  el.pageBooks.addEventListener("click", (e) => {
    const b = e.target.closest(".page-book"); if (!b) return;
    selectPageBook(b.dataset.book);
  });
  el.numPad.addEventListener("click", (e) => {
    const key = e.target.closest(".num-key"); if (!key) return;
    const digit = key.dataset.digit, action = key.dataset.pageAction;
    if (digit !== undefined) { if (el.pageInput.value.length < 7) el.pageInput.value += digit; }
    else if (action === "back") el.pageInput.value = el.pageInput.value.slice(0, -1);
    else if (action === "clear") el.pageInput.value = "";
    pageMessage("", "");
  });
  el.pageLookupForm.addEventListener("submit", (e) => { e.preventDefault(); submitPageLookup({ push: true }); });
  el.pageInput.addEventListener("input", () => pageMessage("", ""));
  el.historyChips.addEventListener("click", (e) => {
    const chip = e.target.closest(".history-chip"); if (!chip) return;
    setInputValue(chip.dataset.query);
    runSearch(chip.dataset.query, { push: true, resetFilter: true, record: true });
  });
  el.historyClear.addEventListener("click", clearHistory);
  window.addEventListener("storage", (e) => {
    if (e.key !== HISTORY_KEY && e.key !== null) return;
    state.history = loadHistory(); renderHistory();
  });
  el.searchInput.addEventListener("input", () => { el.inputClear.hidden = !el.searchInput.value.length; });
  el.inputClear.addEventListener("click", () => { setInputValue(""); el.searchInput.focus({ preventScroll: true }); });
  el.keyboardToggle.addEventListener("click", () => setKeyboardOpen(el.keyboardToggle.getAttribute("aria-expanded") !== "true"));
  el.bookFilter.addEventListener("click", (e) => {
    const b = e.target.closest(".filter-btn"); if (!b || !state.query) return;
    runSearch(state.query, { push: true, filter: b.dataset.book });
  });
  el.viewerClose.addEventListener("click", closeViewer);
  el.viewer.querySelector("[data-close-viewer]").addEventListener("click", closeViewer);
  el.tocClose.addEventListener("click", closeToc);
  el.tocModal.querySelector("[data-close-toc]").addEventListener("click", closeToc);
  el.viewerFit.addEventListener("click", () => fitViewer(state.viewer.currentFocus));
  el.zoomIn.addEventListener("click", () => zoomTo(state.viewer.zoom * 1.25));
  el.zoomOut.addEventListener("click", () => zoomTo(state.viewer.zoom / 1.25));
  el.viewerPrev.addEventListener("click", () => { const d = state.viewer.pageData; if (d && d.prev) gotoViewerPage(d.prev); });
  el.viewerNext.addEventListener("click", () => { const d = state.viewer.pageData; if (d && d.next) gotoViewerPage(d.next); });
  document.addEventListener("keydown", (e) => {
    if (!el.tocModal.hidden) { if (e.key === "Escape") { e.preventDefault(); closeToc(); } return; }
    if (el.viewer.hidden) return;
    if (e.key === "Escape") { e.preventDefault(); closeViewer(); }
    else if (e.key === "ArrowLeft") { const d = state.viewer.pageData; if (d && d.prev) gotoViewerPage(d.prev); }
    else if (e.key === "ArrowRight") { const d = state.viewer.pageData; if (d && d.next) gotoViewerPage(d.next); }
  });
  let resizeTimer = null;
  window.addEventListener("resize", () => {
    if (el.viewer.hidden || !state.viewer.open) return;
    clearTimeout(resizeTimer); resizeTimer = setTimeout(() => fitViewer(state.viewer.currentFocus), 140);
  });
  window.addEventListener("popstate", () => bootFromLocation(false));
  async function bootFromLocation(pushStateUnused) {
    const p = new URLSearchParams(location.search), q = (p.get("q") || "").trim(), b = p.get("book") || "all";
    if (!el.tocModal.hidden) closeToc();
    if (!el.viewer.hidden) closeViewer(true);
    if (p.get("view") === "guoyu") {
      // Coming back from a catalog entry closes only the viewer: keep the
      // rendered tree, expanded chapters, filter and scroll position intact.
      if (state.mode === "guoyu" && !el.guoyuView.hidden) {
        const item = (p.get("item") || "").trim();
        if (item) await openGuoyuCatalogItem(item, false);
        return;
      }
      await showGuoyu(false, { ...guoyuOptionsFromParams(p), item: (p.get("item") || "").trim() || undefined });
      return;
    }
    if (p.get("view") === "pages") {
      const pageRaw = (p.get("page") || "").trim();
      showPageLookup(false, { book: META[b] ? b : undefined, printed: /^\d+$/.test(pageRaw) ? pageRaw : undefined });
      if (META[b] && /^\d+$/.test(pageRaw)) submitPageLookup({ push: false });
      return;
    }
    if (q) runSearch(q, { filter: ["latest", "baifeng", "guoyu"].includes(b) ? b : "all" });
    else showHome(false);
  }
  buildKeyboard();
  loadKeyboardScale();
  state.history = loadHistory();
  renderHistory();
  bootFromLocation();
})();
