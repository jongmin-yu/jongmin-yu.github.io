(() => {
  "use strict";

  const UI = {
    ko: {
      about: "소개", themes: "주 연구주제", pubs: "연구 실적", education: "학력", career: "경력", contact: "연락처",
      journals: "학술논문", conferences: "학술대회 발표", projects: "정책보고서 및 연구용역",
      employment: "주요 경력", activities: "대외활동", awards: "수상경력",
      citations: "총 피인용", hIndex: "h-index", i10: "i10-index",
      sort: "정렬", sortYear: "최신순", sortCites: "피인용순",
      updated: "마지막 갱신", source: "출처", empty: "아직 표시할 연구 실적이 없습니다.",
      more: (n) => `나머지 ${n}건 더 보기`, less: "접기", cited: "피인용",
      cvTitle: "CV 내려받기", cvNote: "홈페이지의 경력·연구 실적이 바뀌면 CV도 자동으로 다시 만들어집니다.",
      cvKo: "국문 CV (PDF)", cvEn: "English CV (PDF)",
      footer: (y) => `© ${y} · GitHub Pages로 운영`,
      count: (n) => `총 ${n}편`
    },
    en: {
      about: "About", themes: "Research Interests", pubs: "Publications", education: "Education", career: "Career", contact: "Contact",
      journals: "Published Academic Papers", conferences: "Conference Presentations", projects: "Policy Reports & Funded Projects",
      employment: "Employment", activities: "Activities", awards: "Awards",
      citations: "Citations", hIndex: "h-index", i10: "i10-index",
      sort: "Sort", sortYear: "Newest", sortCites: "Most cited",
      updated: "Last updated", source: "Source", empty: "No publications to show yet.",
      more: (n) => `Show ${n} more`, less: "Show less", cited: "cited",
      cvTitle: "Download CV", cvNote: "The CV is rebuilt automatically whenever the career or publication data on this site change.",
      cvKo: "국문 CV (PDF)", cvEn: "English CV (PDF)",
      footer: (y) => `© ${y} · Hosted on GitHub Pages`,
      count: (n) => `${n} papers`
    }
  };

  const PAGE_SIZE = 15;
  const state = { lang: "ko", profile: null, pubs: null, sort: "year", expanded: false };

  // ---- helpers --------------------------------------------------------
  const $ = (id) => document.getElementById(id);
  const t = (key, ...a) => {
    const v = UI[state.lang][key];
    return typeof v === "function" ? v(...a) : v;
  };
  const pick = (v) => {
    if (v == null) return "";
    if (typeof v === "string") return v;
    return v[state.lang] || v.ko || v.en || "";
  };
  const byLang = (v) => (v && (v[state.lang] || v.ko)) || [];
  const safeUrl = (u) => (typeof u === "string" && /^(https?:|mailto:|tel:)/i.test(u) ? u : null);

  function el(tag, props, ...kids) {
    const n = document.createElement(tag);
    if (props) for (const [k, v] of Object.entries(props)) {
      if (k === "class") n.className = v;
      else if (k === "text") n.textContent = v;
      else n.setAttribute(k, v);
    }
    for (const k of kids) if (k != null) n.append(k);
    return n;
  }
  const clear = (n) => { while (n.firstChild) n.removeChild(n.firstChild); };

  // "*text*" marks italics (APA journal names and volumes)
  function rich(s) {
    const frag = document.createDocumentFragment();
    String(s || "").split("*").forEach((part, i) => {
      if (!part) return;
      frag.append(i % 2 ? el("i", { text: part }) : document.createTextNode(part));
    });
    return frag;
  }

  function renderItems(container, items) {
    clear(container);
    items.forEach((it) => {
      const block = el("div", { class: "item" }, el("div", { class: "item-text" }, rich(it.text)));
      if (it.sub && it.sub.length) {
        block.append(el("ul", { class: "bullets" }, ...it.sub.map((s) => el("li", null, rich(s)))));
      }
      container.append(block);
    });
  }

  function getStoredLang() {
    try { return localStorage.getItem("lang"); } catch (e) { return null; }
  }
  function storeLang(l) {
    try { localStorage.setItem("lang", l); } catch (e) { /* ignore */ }
  }

  // ---- render ---------------------------------------------------------
  function renderStatic() {
    document.documentElement.lang = state.lang;
    document.querySelectorAll("[data-i18n]").forEach((n) => { n.textContent = t(n.dataset.i18n); });
    document.querySelectorAll(".lang button").forEach((b) =>
      b.setAttribute("aria-pressed", String(b.dataset.lang === state.lang)));
    $("footer").textContent = t("footer", new Date().getFullYear());
  }

  function renderProfile() {
    const p = state.profile;
    if (!p) return;
    const name = pick(p.name);
    $("name").textContent = name;
    $("title").textContent = pick(p.title);
    $("affiliation").textContent = pick(p.affiliation);
    $("bio").textContent = pick(p.bio);
    document.title = name || "Jongmin Yu";

    const links = $("links"); clear(links);
    (p.links || []).forEach((l) => {
      const href = safeUrl(l.url);
      if (href) links.append(el("li", null, el("a", { href, target: "_blank", rel: "noopener", text: pick(l.label) })));
    });

    const themes = $("theme-list"); clear(themes);
    byLang(p.themes).forEach((x) => themes.append(el("li", null, rich(x))));
    $("themes").hidden = byLang(p.themes).length === 0;

    renderItems($("edu-list"), byLang(p.education));
    renderItems($("emp-list"), byLang(p.employment));
    renderItems($("act-list"), byLang(p.activities));
    renderItems($("proj-list"), byLang(p.projects));
    $("proj-block").hidden = byLang(p.projects).length === 0;
    const awards = $("award-list"); clear(awards);
    byLang(p.awards).forEach((a) => awards.append(el("li", null, rich(a.text))));

    const c = $("contact-body"); clear(c);
    const mail = safeUrl(p.email ? `mailto:${p.email}` : null);
    if (mail) c.append(el("a", { href: mail, text: p.email }));
    if (pick(p.phone)) c.append(el("br"), pick(p.phone));
    if (pick(p.address)) c.append(el("br"), pick(p.address));
  }

  function pubNode(it) {
    const text = (state.lang === "en" && it.apa_en) ? it.apa_en : (it.apa || it.title || "");
    const body = el("div", { class: "apa" }, rich(text));
    const href = safeUrl(it.url);
    if (href) body.append(" ", el("a", { class: "scholar", href, target: "_blank", rel: "noopener", text: "[Scholar]" }));
    return el("li", null, body,
      el("span", { class: "cites", text: it.citations ? `${t("cited")} ${it.citations}` : "" }));
  }

  function renderPubs() {
    const data = state.pubs;
    const metrics = $("metrics"); clear(metrics);
    const list = $("pub-list"); clear(list);
    const confList = $("conf-list"); clear(confList);
    const more = $("more");

    const all = (data && Array.isArray(data.items)) ? data.items.slice() : [];
    const items = all.filter((x) => x.kind !== "conference");
    const confs = all.filter((x) => x.kind === "conference");

    if (data && data.metrics) {
      [["citations", data.metrics.citations], ["hIndex", data.metrics.h_index], ["i10", data.metrics.i10_index]]
        .forEach(([k, v]) => {
          if (v == null) return;
          metrics.append(el("div", { class: "metric" }, el("b", { text: String(v) }), el("span", { text: t(k) })));
        });
    }

    const metaBits = [];
    if (items.length) metaBits.push(t("count", items.length));
    if (data && data.updated) metaBits.push(`${t("updated")}: ${data.updated}`);
    if (data && data.source) metaBits.push(`${t("source")}: ${data.source}`);
    $("pub-meta").textContent = metaBits.join(" · ");

    const when = (x) => (x.year || 0) * 100 + (x.month || 0);
    // Array.prototype.sort is stable, so the CV order is kept within a year
    items.sort((a, b) => state.sort === "cites"
      ? (b.citations || 0) - (a.citations || 0) || when(b) - when(a)
      : when(b) - when(a));

    if (!items.length) {
      list.append(el("li", { class: "empty", text: t("empty") }));
      more.hidden = true;
    } else {
      (state.expanded ? items : items.slice(0, PAGE_SIZE)).forEach((it) => list.append(pubNode(it)));
      const rest = items.length - PAGE_SIZE;
      more.hidden = rest <= 0;
      if (rest > 0) more.textContent = state.expanded ? t("less") : t("more", rest);
    }

    confs.sort((a, b) => when(b) - when(a)).forEach((it) => confList.append(pubNode(it)));
    $("conf-block").hidden = confs.length === 0;
  }

  function renderAll() { renderStatic(); renderProfile(); renderPubs(); }

  // ---- data -----------------------------------------------------------
  async function load(path) {
    try {
      const r = await fetch(path, { cache: "no-cache" });
      if (!r.ok) throw new Error(r.status);
      return await r.json();
    } catch (e) {
      console.warn("Failed to load", path, e);
      return null;
    }
  }

  async function init() {
    const stored = getStoredLang();
    state.lang = stored === "en" || stored === "ko"
      ? stored
      : ((navigator.language || "ko").toLowerCase().startsWith("ko") ? "ko" : "en");

    document.querySelectorAll(".lang button").forEach((b) =>
      b.addEventListener("click", () => { state.lang = b.dataset.lang; storeLang(state.lang); renderAll(); }));
    $("sort").addEventListener("change", (e) => { state.sort = e.target.value; renderPubs(); });
    $("more").addEventListener("click", () => { state.expanded = !state.expanded; renderPubs(); });

    renderStatic();
    [state.profile, state.pubs] = await Promise.all([load("data/profile.json"), load("data/publications.json")]);
    renderAll();
  }

  init();
})();
