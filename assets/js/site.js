/* Knihkupka: open-now line, header state, in-page viewer for Facebook posts and shop photos. */
{
  document.documentElement.classList.add("js");
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const DAY = 864e5;

  /* ---------- open now (shop time is Europe/Prague, whatever the visitor's zone) ---------- */
  const IN_DAY = ["v neděli", "v pondělí", "v úterý", "ve středu", "ve čtvrtek", "v pátek", "v sobotu"];
  const toMin = (t) => { const [h, m] = t.split(":").map(Number); return h * 60 + m; };

  const pragueNow = () => {
    const parts = new Intl.DateTimeFormat("en-GB", {
      timeZone: "Europe/Prague", year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit", hourCycle: "h23",
    }).formatToParts(new Date());
    const g = (t) => Number(parts.find((p) => p.type === t).value);
    return { date: Date.UTC(g("year"), g("month") - 1, g("day")), min: g("hour") * 60 + g("minute") };
  };

  const easter = (y) => { // anonymous Gregorian algorithm
    const a = y % 19, b = Math.floor(y / 100), c = y % 100, d = Math.floor(b / 4), e = b % 4;
    const f = Math.floor((b + 8) / 25), g = Math.floor((b - f + 1) / 3), h = (19 * a + b - d - g + 15) % 30;
    const i = Math.floor(c / 4), k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7, m = Math.floor((a + 11 * h + 22 * l) / 451);
    const n = h + l - 7 * m + 114;
    return Date.UTC(y, Math.floor(n / 31) - 1, (n % 31) + 1);
  };
  const FIXED = [101, 501, 508, 705, 706, 928, 1028, 1117, 1224, 1225, 1226]; // Czech public holidays
  const isHoliday = (t) => {
    const d = new Date(t), e = easter(d.getUTCFullYear());
    return FIXED.includes((d.getUTCMonth() + 1) * 100 + d.getUTCDate()) || t === e - 2 * DAY || t === e + DAY;
  };
  const isoDay = (t) => ((new Date(t).getUTCDay() + 6) % 7) + 1;

  const status = $("#status");
  const json = (v) => { try { return JSON.parse(v || "[]"); } catch { return []; } };
  const hours = json(status?.dataset.hours);
  const parseDate = (d) => { const [y, m, n] = d.split("-").map(Number); return Date.UTC(y, m - 1, n); };
  // A special-hours entry (date, or from + to, optionally only some weekdays) covers day t.
  const covers = (from, to, days, t) =>
    t >= parseDate(from) && t <= parseDate(to || from) && (!days || days.includes(isoDay(t)));
  const special = json(status?.dataset.special);
  const specialFor = (t) => special.find((h) => covers(h.from || h.date, h.to, h.days, t));
  const slot = (t) => {
    const sp = specialFor(t);
    if (sp) return sp.closed ? null : sp;
    return isHoliday(t) ? null : hours.find((h) => !h.closed && h.days.includes(isoDay(t)));
  };

  const updateStatus = () => {
    const now = pragueNow();
    const rowDays = (tr) => (tr.dataset.days ? tr.dataset.days.split(",").map(Number) : null);
    const specialRows = $$(".hours tr[data-from]");
    const specialToday = specialRows.some((tr) => covers(tr.dataset.from, tr.dataset.to, rowDays(tr), now.date));
    $$(".hours tr").forEach((tr) => {
      const today = tr.dataset.from
        ? covers(tr.dataset.from, tr.dataset.to, rowDays(tr), now.date)
        : !specialToday && !!tr.dataset.days && rowDays(tr).includes(isoDay(now.date));
      tr.classList.toggle("is-today", today);
      const th = $("th", tr);
      if (today && !$(".today", th)) th.insertAdjacentHTML("beforeend", ' <span class="today">dnes</span>');
      if (!today) $(".today", th)?.remove();
    });
    if (!status || !hours.length) return;
    const s = slot(now.date);
    let open = false, text = "";
    if (isHoliday(now.date) && !specialFor(now.date)) {
      text = "Dnes je státní svátek, otevírací dobu hlásíme na Facebooku.";
    } else if (s && now.min >= toMin(s.open) && now.min < toMin(s.close)) {
      open = true;
      text = `Teď máme otevřeno, do ${s.close}.`;
    } else if (s && now.min < toMin(s.open)) {
      text = `Dnes otevíráme v ${s.open}.`;
    } else {
      for (let k = 1; k <= 14; k++) {
        const t = now.date + k * DAY, n = slot(t);
        if (n) {
          const when = k === 1 ? "zítra" : k < 7 ? IN_DAY[new Date(t).getUTCDay()] : `${new Date(t).getUTCDate()}. ${new Date(t).getUTCMonth() + 1}.`;
          text = `Teď je zavřeno, otevíráme ${when} v ${n.open}.`;
          break;
        }
      }
    }
    status.classList.toggle("is-open", open);
    $(".status__text", status).textContent = text;
    status.hidden = !text;
  };
  updateStatus();
  setInterval(updateStatus, 60e3);

  /* ---------- header: hairline when scrolled, small logo once the cover is gone, current section ---------- */
  const bar = $(".bar");
  const cover = $(".hero__pic");
  if (bar && "IntersectionObserver" in window) {
    const onScroll = () => bar.classList.toggle("is-stuck", scrollY > 8);
    addEventListener("scroll", onScroll, { passive: true });
    onScroll();
    if (cover) {
      const coverObserver = new IntersectionObserver(([e]) => bar.classList.toggle("show-logo", !e.isIntersecting), { rootMargin: "-80px 0px 0px 0px" });
      coverObserver.observe(cover);
    } else {
      bar.classList.add("show-logo");
    }
    const heroContact = $(".hero__chat");
    if (heroContact) {
      const contactObserver = new IntersectionObserver(([e]) => bar.classList.toggle("show-contacts", !e.isIntersecting), { rootMargin: "-72px 0px 0px 0px" });
      contactObserver.observe(heroContact);
    } else {
      bar.classList.add("show-contacts");
    }
    const links = $$(".bar__nav a");
    const sectionObserver = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (!e.isIntersecting) return;
        links.forEach((a) => (a.hash === "#" + e.target.id ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current")));
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    ["novinky", "o-nas", "navsteva"].forEach((id) => { const el = document.getElementById(id); if (el) sectionObserver.observe(el); });
  }

  /* ---------- phone menu ---------- */
  const menuBtn = $(".bar__menu");
  if (bar && menuBtn) {
    const setMenu = (open) => { bar.classList.toggle("is-open", open); menuBtn.setAttribute("aria-expanded", String(open)); };
    menuBtn.addEventListener("click", () => setMenu(!bar.classList.contains("is-open")));
    $$(".bar__nav a").forEach((a) => a.addEventListener("click", () => setMenu(false)));
    document.addEventListener("click", (e) => { if (bar.classList.contains("is-open") && !e.target.closest(".bar")) setMenu(false); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && bar.classList.contains("is-open")) { setMenu(false); menuBtn.focus(); } });
    matchMedia("(min-width: 641px)").addEventListener("change", () => setMenu(false));
  }

  /* ---------- map from Mapy.cz: only after a click, or with Cookiebot marketing consent ---------- */
  const mapBox = $("[data-map]");
  const loadMap = () => {
    if (!mapBox || $("iframe", mapBox)) return;
    const f = document.createElement("iframe");
    f.title = mapBox.dataset.mapTitle;
    f.src = mapBox.dataset.map;
    f.referrerPolicy = "strict-origin-when-cross-origin";
    $(".map-gate", mapBox)?.remove();
    mapBox.append(f);
  };
  document.addEventListener("click", (e) => { if (e.target.closest("[data-map-load]")) loadMap(); });

  /* ---------- Cookiebot: settings link only when the banner works; map with marketing consent ---------- */
  const cookiebotReady = () => {
    $("[data-cookie-li]")?.removeAttribute("hidden");
    if (window.Cookiebot?.consent?.marketing) loadMap();
  };
  ["CookiebotOnDialogInit", "CookiebotOnLoad", "CookiebotOnConsentReady", "CookiebotOnAccept"].forEach((ev) => addEventListener(ev, cookiebotReady));
  document.addEventListener("click", (e) => {
    if (e.target.closest("[data-cookie-settings]")) window.Cookiebot?.renew?.();
  });

  /* ---------- viewer: one photo at a time, the frame takes the photo's own proportions ---------- */
  const dlg = $("#viewer");
  if (dlg && typeof dlg.showModal === "function") {
    const stage = $(".viewer__stage", dlg);
    const img = $(".viewer__img", dlg);
    const play = $(".viewer__play", dlg);
    const count = $(".viewer__count", dlg);
    const prev = $(".viewer__nav--prev", dlg);
    const next = $(".viewer__nav--next", dlg);
    const date = $(".viewer__date", dlg);
    const text = $(".viewer__text", dlg);
    const extra = $(".viewer__extra", dlg);
    const fbLink = $(".viewer__fb", dlg);
    const wide = matchMedia("(min-width: 860px)");
    const SIDE = 360, MIN_POST_H = 400;
    let photos = [], idx = 0, mode = "photos", token = 0;

    const plural = (n, one, few, many) => (n === 1 ? one : n >= 2 && n <= 4 ? few : many);

    // Size the stage to the photo: as large as the window allows, never upscaled past the file.
    const fit = () => {
      const p = photos[idx];
      if (!p) return;
      const r = p.w / p.h;
      const full = innerWidth <= 640;                    // phone: the viewer is full screen
      const beside = wide.matches && mode === "post";     // text panel next to the photo
      const maxW = (full ? innerWidth : innerWidth - 32) - (beside ? SIDE : 0);
      let maxH = full ? innerHeight : innerHeight - 32;
      if (mode === "post" && !beside) maxH *= 0.6;        // text panel below the photo
      let w, h;
      if (full || (mode === "post" && !beside)) {
        w = maxW; h = Math.min(w / r, maxH);
      } else {
        w = Math.min(maxW, maxH * r, p.w); h = w / r;
        if (beside) h = Math.max(h, Math.min(MIN_POST_H, maxH));
      }
      stage.style.setProperty("--w", `${Math.round(w)}px`);
      stage.style.setProperty("--h", `${Math.round(h)}px`);
    };

    const show = (i, first = false) => {
      if (!photos.length) return;
      idx = (i + photos.length) % photos.length;
      const p = photos[idx];
      const mine = ++token;
      count.textContent = photos.length > 1 ? `${idx + 1} / ${photos.length}` : "";
      prev.hidden = next.hidden = photos.length < 2;
      const swap = () => {
        if (mine !== token) return;
        img.src = p.src; img.width = p.w; img.height = p.h;
        img.alt = p.alt || `Fotka ${idx + 1} z ${photos.length}`;
        fit();
        img.classList.remove("is-loading");
      };
      if (first) { stage.classList.add("no-anim"); fit(); requestAnimationFrame(() => stage.classList.remove("no-anim")); }
      img.classList.add("is-loading");
      const pre = new Image();
      pre.src = p.src;
      (pre.decode ? pre.decode() : Promise.resolve()).then(swap, swap);
      [idx + 1, idx - 1].forEach((j) => { const q = photos[(j + photos.length) % photos.length]; if (q) new Image().src = q.src; });
    };

    const open = (opts) => {
      photos = opts.photos || [];
      mode = opts.mode;
      dlg.classList.toggle("is-text", mode === "text");
      dlg.classList.toggle("is-photos", mode === "photos");
      play.hidden = !opts.video;
      if (opts.video) play.href = opts.url;
      date.textContent = opts.dateText || "";
      if (opts.iso) date.setAttribute("datetime", opts.iso); else date.removeAttribute("datetime");
      text.innerHTML = opts.html || ""; // pre-escaped at build time by scripts/fetch_facebook.py
      extra.textContent = opts.more || "";
      fbLink.hidden = !opts.url;
      if (opts.url) fbLink.href = opts.url;
      img.removeAttribute("src");
      document.documentElement.style.overflow = "hidden";
      dlg.showModal();
      show(opts.start || 0, true);
    };

    const openPost = (art) => {
      let list = [];
      try { list = JSON.parse(art.dataset.photos || "[]"); } catch { list = []; }
      const kind = art.dataset.kind;
      const all = Number(art.dataset.total) || list.length;
      let more = "";
      if (kind === "album" && all > list.length) {
        const n = art.dataset.more === "true" ? `${all}+` : all;
        more = `Celé album má ${n} ${plural(all, "fotku", "fotky", "fotek")}, najdete ho na Facebooku.`;
      }
      if (kind === "video") more = "Video si pusťte na Facebooku.";
      open({
        photos: list, mode: list.length ? "post" : "text", iso: art.dataset.iso, dateText: art.dataset.date,
        html: $(".post__full", art)?.innerHTML.trim(), more, url: art.dataset.url, video: kind === "video",
      });
    };

    document.addEventListener("click", (e) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.button > 0) return; // let modified clicks open Facebook
      const opener = e.target.closest(".post [data-open]");
      if (opener) { e.preventDefault(); openPost(opener.closest(".post")); return; }
      const tile = e.target.closest("[data-gallery] [data-at]");
      if (tile) {
        let list = [];
        try { list = JSON.parse(tile.closest("[data-gallery]").dataset.photos); } catch { return; }
        open({ photos: list, start: Number(tile.dataset.at) || 0, mode: "photos" });
      }
    });

    prev.addEventListener("click", () => show(idx - 1));
    next.addEventListener("click", () => show(idx + 1));
    $(".viewer__close", dlg).addEventListener("click", () => dlg.close());
    dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });
    dlg.addEventListener("keydown", (e) => {
      if (e.key === "ArrowLeft") { e.preventDefault(); show(idx - 1); }
      if (e.key === "ArrowRight") { e.preventDefault(); show(idx + 1); }
    });
    let x0 = null;
    stage.addEventListener("pointerdown", (e) => { if (e.pointerType !== "mouse") x0 = e.clientX; });
    stage.addEventListener("pointerup", (e) => {
      if (x0 === null) return;
      const dx = e.clientX - x0; x0 = null;
      if (Math.abs(dx) > 40 && photos.length > 1) show(idx + (dx < 0 ? 1 : -1));
    });
    stage.addEventListener("pointercancel", () => { x0 = null; });
    dlg.addEventListener("close", () => { document.documentElement.style.overflow = ""; });
    addEventListener("resize", () => { if (dlg.open) fit(); });
  }
}
