(() => {
  "use strict";

  const UI = {
    ko: {
      about: "소개", interests: "연구 관심 분야", pubs: "연구 실적", cv: "이력", contact: "연락처",
      citations: "총 피인용", hIndex: "h-index", i10: "i10-index",
      sort: "정렬", sortYear: "최신순", sortCites: "피인용순",
      updated: "마지막 갱신", source: "출처", empty: "아직 표시할 연구 실적이 없습니다. 자동 갱신이 실행되면 이곳에 나타납니다.",
      more: (n) => `나머지 ${n}건 더 보기`, less: "접기", cited: "피인용",
      positions: "경력", education: "학력", reports: "저역서 및 보고서", grants: "연구과제", awards: "수상", other: "기타",
      kindconference: "학술대회", kindreport: "보고서",
      footer: (y) => `© ${y} · GitHub Pages로 운영`,
      count: (n) => `총 ${n}건`
    },
    en: {
      about: "About", interests: "Research Interests", pubs: "Publications", cv: "CV", contact: "Contact",
      citations: "Citations", hIndex: "h-index", i10: "i10-index",
      sort: "Sort", sortYear: "Newest", sortCites: "Most cited",
      updated: "Last updated", source: "Source", empty: "No publications to show yet. They will appear after the first automatic update.",
      more: (n) => `Show ${n} more`, less: "Show less", cited: "cited",
      positions: "Career", education: "Education", reports: "Books & Reports", grants: "Research Projects", awards: "Awards", other: "Other",
      kindconference: "Conference", kindreport: "Report",
      footer: (y) => `© ${y} · Hosted on GitHub Pages`,
      count: (n) => `${n} items`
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
  const safeUrl = (u) => (typeof u === "string" && /^(https?:|mailto:)/i.test(u) ? u : null);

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
    document.title = name ? `${name}` : "Academic Homepage";

    const links = $("links"); clear(links);
    (p.links || []).forEach((l) => {
      const href = safeUrl(l.url);
      if (href) links.append(el("li", null, el("a", { href, target: "_blank", rel: "noopener", text: pick(l.label) })));
    });

    const chips = $("interest-list"); clear(chips);
    const list = (p.interests && (p.interests[state.lang] || p.interests.ko)) || [];
    list.forEach((x) => chips.append(el("li", { text: x })));
    $("interests").hidden = list.length === 0;

    // CV
    const body = $("cv-body"); clear(body);
    const groups = [["education", p.education], ["positions", p.positions], ["reports", p.reports],
                    ["grants", p.grants], ["awards", p.awards], ["other", p.other]];
    groups.forEach(([key, items]) => {
      if (!items || !items.length) return;
      const g = el("div", { class: "cv-group" }, el("h3", { text: t(key) }));
      items.forEach((it) => g.append(el("div", { class: "cv-item" },
        el("span", { class: "when", text: it.when || "" }),
        el("span", { text: pick(it.text) }))));
      body.append(g);
    });

    // Contact
    const c = $("contact-body"); clear(c);
    const mail = safeUrl(p.email ? `mailto:${p.email}` : null);
    if (mail) c.append(el("a", { href: mail, text: p.email }));
    if (pick(p.address)) c.append(el("br"), pick(p.address));
  }

  function renderPubs() {
    const data = state.pubs;
    const metrics = $("metrics"); clear(metrics);
    const list = $("pub-list"); clear(list);
    const more = $("more");

    const items = (data && Array.isArray(data.items)) ? data.items.slice() : [];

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

    if (!items.length) {
      list.append(el("li", { class: "empty", text: t("empty") }));
      more.hidden = true;
      return;
    }

    const when = (x) => (x.year || 0) * 100 + (x.month || 0);
    items.sort((a, b) => state.sort === "cites"
      ? (b.citations || 0) - (a.citations || 0) || when(b) - when(a)
      : when(b) - when(a) || (b.citations || 0) - (a.citations || 0));

    const shown = state.expanded ? items : items.slice(0, PAGE_SIZE);
    shown.forEach((it) => {
      const href = safeUrl(it.url);
      const title = (state.lang === "en" && it.title_en) ? it.title_en : (it.title || "");
      const titleNode = href
        ? el("a", { href, target: "_blank", rel: "noopener", text: title })
        : document.createTextNode(title);
      const kind = (it.kind === "conference" || it.kind === "report") ? t("kind" + it.kind) : "";
      const meta = [it.authors, it.venue, kind].filter(Boolean).join(" — ");
      list.append(el("li", null,
        el("span", { class: "year", text: it.year ? String(it.year) : "" }),
        el("div", { class: "body" },
          el("div", { class: "ptitle" }, titleNode),
          el("div", { class: "pmeta", text: meta })),
        el("span", { class: "cites", text: it.citations ? `${t("cited")} ${it.citations}` : "" })));
    });

    const rest = items.length - PAGE_SIZE;
    if (rest > 0) {
      more.hidden = false;
      more.textContent = state.expanded ? t("less") : t("more", rest);
    } else {
      more.hidden = true;
    }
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
