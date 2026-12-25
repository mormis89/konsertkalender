{
  const S = K.S,
    e = K.esc,
    $ = (id) => document.getElementById(id);
  /* Gårdagens spelningar ska bort vid midnatt, inte först när dagens uppdatering körs efter lunch */
  C = C.filter((x) => K.daysTo(x.i) >= 0);
  let shown = 80,
    cur = [];
  const I = (p, x) =>
    '<svg width="18" height="18" class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    p +
    "</svg>";
  const STAR =
    '<svg width="18" height="18" class="st" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 17.75l-6.172 3.245l1.179 -6.873l-5 -4.867l6.9 -1l3.086 -6.253l3.086 6.253l6.9 1l-5 4.867l1.179 6.873l-6.158 -3.245" /></svg>';
  /* Lyser upp/släcker stjärnan vid spelningen i listan direkt när favorit ändras */
  function favStars(a, on) {
    document.querySelectorAll(".fst").forEach((el) => {
      if (el.dataset.fa === a) el.classList.toggle("on", !!on);
    });
  }
  const IC = {
    chev: I('<path d="M6 9l6 6l6 -6" />'),
    pin: I(
      '<path d="M9 11a3 3 0 1 0 6 0a3 3 0 0 0 -6 0" /> <path d="M17.657 16.657l-4.243 4.243a2 2 0 0 1 -2.827 0l-4.244 -4.243a8 8 0 1 1 11.314 0" />',
    ),
    cal: I(
      '<path d="M4 7a2 2 0 0 1 2 -2h12a2 2 0 0 1 2 2v12a2 2 0 0 1 -2 2h-12a2 2 0 0 1 -2 -2v-12" /> <path d="M16 3v4" /> <path d="M8 3v4" /> <path d="M4 11h16" />',
    ),
    tk: I(
      '<path d="M15 5l0 2" /> <path d="M15 11l0 2" /> <path d="M15 17l0 2" /> <path d="M5 5h14a2 2 0 0 1 2 2v3a2 2 0 0 0 0 4v3a2 2 0 0 1 -2 2h-14a2 2 0 0 1 -2 -2v-3a2 2 0 0 0 0 -4v-3a2 2 0 0 1 2 -2" />',
    ),
    globe: I(
      '<path d="M3 12a9 9 0 1 0 18 0a9 9 0 0 0 -18 0" /> <path d="M3.6 9h16.8" /> <path d="M3.6 15h16.8" /> <path d="M11.5 3a17 17 0 0 0 0 18" /> <path d="M12.5 3a17 17 0 0 1 0 18" />',
    ),
    hp: I(
      '<path d="M4 15a2 2 0 0 1 2 -2h1a2 2 0 0 1 2 2v3a2 2 0 0 1 -2 2h-1a2 2 0 0 1 -2 -2l0 -3" /> <path d="M15 15a2 2 0 0 1 2 -2h1a2 2 0 0 1 2 2v3a2 2 0 0 1 -2 2h-1a2 2 0 0 1 -2 -2l0 -3" /> <path d="M4 15v-3a8 8 0 0 1 16 0v3" />',
    ),
    note: I(
      '<path d="M3 17a3 3 0 1 0 6 0a3 3 0 0 0 -6 0" /> <path d="M13 17a3 3 0 1 0 6 0a3 3 0 0 0 -6 0" /> <path d="M9 17v-13h10v13" /> <path d="M9 8h10" />',
    ),
    tag: I(
      '<path d="M6.5 7.5a1 1 0 1 0 2 0a1 1 0 1 0 -2 0" /> <path d="M3 6v5.172a2 2 0 0 0 .586 1.414l7.71 7.71a2.41 2.41 0 0 0 3.408 0l5.592 -5.592a2.41 2.41 0 0 0 0 -3.408l-7.71 -7.71a2 2 0 0 0 -1.414 -.586h-5.172a3 3 0 0 0 -3 3" />',
    ),
    users: I(
      '<path d="M5 7a4 4 0 1 0 8 0a4 4 0 1 0 -8 0" /> <path d="M3 21v-2a4 4 0 0 1 4 -4h4a4 4 0 0 1 4 4v2" /> <path d="M16 3.13a4 4 0 0 1 0 7.75" /> <path d="M21 21v-2a4 4 0 0 0 -3 -3.85" />',
    ),
    info: I(
      '<path d="M3 12a9 9 0 1 0 18 0a9 9 0 0 0 -18 0" /> <path d="M12 9h.01" /> <path d="M11 12h1v4h1" />',
    ),
    share: I(
      '<path d="M3 12a3 3 0 1 0 6 0a3 3 0 1 0 -6 0" /> <path d="M15 6a3 3 0 1 0 6 0a3 3 0 1 0 -6 0" /> <path d="M15 18a3 3 0 1 0 6 0a3 3 0 1 0 -6 0" /> <path d="M8.7 10.7l6.6 -3.4" /> <path d="M8.7 13.3l6.6 3.4" />',
    ),
  };
  function iso(d) {
    return (
      d.getFullYear() +
      "-" +
      String(d.getMonth() + 1).padStart(2, "0") +
      "-" +
      String(d.getDate()).padStart(2, "0")
    );
  }

  /* Nära mig: koordinater för orter som saknas i CO (festivalorter och vanliga städer) */
  const GEO = {
    Järfälla: [59.42, 17.83],
    Varberg: [57.11, 12.25],
    Halmstad: [56.67, 12.86],
    Borlänge: [60.48, 15.43],
    Kristianstad: [56.03, 14.16],
    Oslo: [59.91, 10.75],
    Borås: [57.72, 12.94],
    "från Stockholm": [59.33, 18.07],
    Sölvesborg: [56.12, 14.7],
    Knislinge: [56.19, 14.09],
    Rejmyre: [58.83, 15.93],
    orsa: [61.12, 14.62],
    Orsa: [61.12, 14.62],
    Helsingfors: [60.17, 24.94],
    Næstved: [55.23, 11.76],
    Odense: [55.4, 10.39],
    "Nürburgring (Eifel) och Nürnberg": [50.33, 6.94],
    Leicestershire: [52.83, -1.38],
    Gdańsk: [54.35, 18.65],
    "Clisson (nära Nantes)": [47.09, -1.28],
    Dessel: [51.24, 5.12],
    Leipzig: [51.34, 12.37],
    Harz: [51.72, 11.23],
    Vizovice: [49.22, 17.85],
    "nära Hamburg": [54.02, 9.38],
    Jaroměř: [50.36, 15.92],
    Derbyshire: [52.73, -1.68],
    Thüringen: [51.25, 10.66],
    Kortrijk: [50.83, 3.26],
    Sulingen: [52.68, 8.8],
    Bayern: [49.07, 10.32],
    Carhaix: [48.28, -3.57],
    Helsingborg: [56.05, 12.69],
    Västerås: [59.61, 16.55],
    Kalmar: [56.66, 16.36],
    Falun: [60.61, 15.63],
    Nyköping: [58.75, 17.01],
    Örnsköldsvik: [63.29, 18.72],
    Skellefteå: [64.75, 20.95],
    Piteå: [65.32, 21.48],
    Kiruna: [67.86, 20.23],
    Ystad: [55.43, 13.82],
    Trelleborg: [55.38, 13.16],
    Landskrona: [55.87, 12.83],
    Ängelholm: [56.24, 12.86],
    Kungsbacka: [57.49, 12.08],
    Alingsås: [57.93, 12.53],
    Vänersborg: [58.38, 12.32],
    Lidköping: [58.5, 13.16],
    Nässjö: [57.65, 14.69],
    Värnamo: [57.18, 14.04],
    Ljungby: [56.83, 13.94],
    Karlshamn: [56.17, 14.86],
    Ronneby: [56.21, 15.28],
    Västervik: [57.76, 16.64],
    Oskarshamn: [57.26, 16.45],
    Katrineholm: [58.99, 16.21],
    Enköping: [59.64, 17.08],
    Norrtälje: [59.76, 18.7],
    Hudiksvall: [61.73, 17.1],
    Söderhamn: [61.3, 17.06],
    Ludvika: [60.15, 15.19],
    Arvika: [59.66, 12.59],
    Kristinehamn: [59.31, 14.11],
    Esbjerg: [55.47, 8.45],
    Vejle: [55.71, 9.53],
    Horsens: [55.86, 9.85],
    Randers: [56.46, 10.04],
    Kolding: [55.49, 9.47],
    Roskilde: [55.64, 12.08],
    Helsingør: [56.03, 12.61],
    Herning: [56.14, 8.97],
    Silkeborg: [56.17, 9.55],
    Hillerød: [55.93, 12.3],
    Fredericia: [55.57, 9.75],
    Viborg: [56.45, 9.4],
  };
  const POS = Object.assign({}, GEO, typeof CO != "undefined" ? CO : {});
  const ORIG = Object.keys(POS)
    .filter(
      (c) =>
        POS[c][0] >= 55 &&
        POS[c][1] >= 8 &&
        POS[c][1] <= 25 &&
        /^[A-ZÅÄÖÆØ][^()]*$/.test(c) &&
        !/ och /.test(c),
    )
    .sort((a, b) => a.localeCompare(b, "sv"));
  let NR = { o: null, r: 0, sort: true };
  try {
    Object.assign(NR, JSON.parse(localStorage.getItem("nara") || "{}"));
  } catch (er) {}
  function saveNR() {
    try {
      localStorage.setItem("nara", JSON.stringify(NR));
    } catch (er) {}
  }
  function hav(a, b) {
    const t = Math.PI / 180,
      s1 = Math.sin(((b[0] - a[0]) * t) / 2),
      s2 = Math.sin(((b[1] - a[1]) * t) / 2);
    return 2 * 6371 * Math.asin(Math.sqrt(s1 * s1 + Math.cos(a[0] * t) * Math.cos(b[0] * t) * s2 * s2));
  }
  function where(x) {
    return POS[K.city(x)] || POS[String(K.city(x)).trim()] || null;
  }
  function dist(x) {
    const p = NR.o && where(x);
    return p ? hav(NR.o.p, p) : null;
  }
  function kmTxt(k) {
    if (k < 5) return "<5 km";
    return (k < 100 ? Math.round(k / 5) * 5 : Math.round(k / 10) * 10).toLocaleString("sv-SE") + " km";
  }
  function L() {
    return tours(L0());
  }
  function tours(a) {
    if (S.mode == "f") return a;
    const by = {},
      o = [];
    a.forEach((x) => {
      x._t = null;
    });
    a.forEach((x) => {
      const h = by[x.a];
      if (h) {
        if (!h._t) h._t = [h];
        h._t.push(x);
      } else {
        by[x.a] = x;
        o.push(x);
      }
    });
    o.forEach((h) => {
      if (h._t) h._t.sort((p, q) => (p.i < q.i ? -1 : p.i > q.i ? 1 : 0));
    });
    return o;
  }
  function idx(x) {
    let k = cur.indexOf(x);
    if (k < 0) k = cur.findIndex((h) => h._t && h._t.indexOf(x) > -1);
    return k;
  }
  function L0() {
    let a = K.list();
    if (!NR.o) return a;
    a.forEach((x) => {
      x._km = dist(x);
    });
    if (NR.r) a = a.filter((x) => x._km != null && x._km <= NR.r);
    if (NR.sort)
      a = a
        .slice()
        .sort(
          (p, q) =>
            (p._km == null ? 1e9 : p._km) - (q._km == null ? 1e9 : q._km) ||
            (p.i < q.i ? -1 : p.i > q.i ? 1 : 0),
        );
    return a;
  }
  const KB = [
    [50, "Inom 50 km"],
    [100, "50–100 km"],
    [200, "100–200 km"],
    [400, "200–400 km"],
    [1000, "400–1 000 km"],
    [1e8, "Längre bort"],
  ];
  function groupKm(A) {
    const g = [];
    let cur = null;
    A.forEach((x) => {
      const lab = x._km == null ? "Okänt avstånd" : KB.find((b) => x._km <= b[0])[1];
      if (!cur || cur.label != lab) {
        cur = { label: lab, L: [] };
        g.push(cur);
      }
      cur.L.push(x);
    });
    return g;
  }
  function nearLabel() {
    return NR.r
      ? "Inom " + NR.r + " km från " + NR.o.n
      : NR.sort
        ? "Närmast " + NR.o.n
        : "Avstånd från " + NR.o.n;
  }
  function locate() {
    const h = $("pnh");
    if (h) {
      h.className = "hint";
      h.textContent = "Hämtar din position…";
    }
    if (!navigator.geolocation) {
      if (h) {
        h.className = "hint err";
        h.textContent = "Din webbläsare kan inte dela position. Välj en stad i stället.";
      }
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (p) => {
        NR.o = { n: "dig", me: 1, p: [+p.coords.latitude.toFixed(2), +p.coords.longitude.toFixed(2)] };
        saveNR();
        go();
        panel();
      },
      () => {
        const h2 = $("pnh");
        if (h2) {
          h2.className = "hint err";
          h2.textContent = "Kunde inte hämta din position. Tillåt plats i webbläsaren eller välj en stad.";
        }
        const sel = $("pno");
        if (sel) sel.value = NR.o && !NR.o.me ? NR.o.n : "";
      },
      { timeout: 12000, maximumAge: 6e5 },
    );
  }
  /* Dela och direktlänk */
  function slug(x) {
    return (K.name(x) + "-" + x.i)
      .toLowerCase()
      .normalize("NFD")
      .replace(/[̀-ͯ]/g, "")
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "");
  }
  let tt;
  function toast(m) {
    const t = $("toast");
    t.textContent = m;
    t.classList.add("on");
    clearTimeout(tt);
    tt = setTimeout(() => t.classList.remove("on"), 2600);
  }
  function copy(txt) {
    const ok = () => toast("Länken är kopierad. Klistra in den i ett meddelande."),
      old = () => {
        const a = document.createElement("textarea");
        a.value = txt;
        a.setAttribute("readonly", "");
        a.style.cssText = "position:fixed;opacity:0";
        document.body.appendChild(a);
        a.select();
        let r = false;
        try {
          r = document.execCommand("copy");
        } catch (er) {}
        a.remove();
        r ? ok() : toast("Kunde inte kopiera. Länk: " + txt.split("\n").pop());
      };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(txt).then(ok, old);
    else old();
  }
  function shareInfo(x) {
    const p = x.i.split("-"),
      nar = x.n ? x.d : +p[2] + " " + K.MOL[+p[1] - 1] + " " + p[0];
    /* Länken går till spelningens delningssida (s/<slug>, förhandsbild i chatten), som öppnar spelningen på Riffkalendern */
    const dir = location.href
        .split("#")[0]
        .split("?")[0]
        .replace(/[^/]*$/, "");
    return {
      url: dir + "s/" + slug(x),
      txt: [K.name(x), x.n ? x.pl : x.v + ", " + x.c, nar].join(" · "),
    };
  }
  const SI = (bg, p, c) =>
    '<span class="dsi" style="background:' +
    bg +
    (c ? ";color:" + c : "") +
    '"><svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">' +
    p +
    "</svg></span>";
  let SX = null,
    SY = 0;
  const IG =
    '<path d="M12 2.2c3.2 0 3.6 0 4.8.1 3.3.1 4.8 1.7 4.9 4.9.1 1.3.1 1.6.1 4.8s0 3.6-.1 4.8c-.1 3.2-1.7 4.8-4.9 4.9-1.3.1-1.6.1-4.8.1s-3.6 0-4.8-.1c-3.3-.1-4.8-1.7-4.9-4.9C2.2 15.6 2.2 15.2 2.2 12s0-3.6.1-4.8C2.4 3.9 4 2.4 7.2 2.3 8.4 2.2 8.8 2.2 12 2.2zM12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10zm0 8.2a3.2 3.2 0 1 1 0-6.4 3.2 3.2 0 0 1 0 6.4zm5.2-9.4a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4z"/>';
  const MSG =
    '<path d="M12 2.5C6.6 2.5 2.5 6.4 2.5 11.4c0 2.7 1.2 5 3.2 6.6V21.5l3-1.7c1 .3 2.1.4 3.3.4 5.4 0 9.5-3.9 9.5-8.8S17.4 2.5 12 2.5zm1 11.8-2.4-2.6-4.7 2.6 5.2-5.5 2.5 2.6 4.6-2.6z"/>';
  const MSGBG = "linear-gradient(135deg,#0a7cff,#a033ff 60%,#ff5c87)",
    IGBG = "linear-gradient(45deg,#feda75,#fa7e1e 30%,#d62976 60%,#4f5bd5)";
  function nativeShare(x) {
    const s = shareInfo(x);
    return navigator.share({ title: K.name(x), text: s.txt + "\n" + s.url });
  }
  function shareX(x, bt) {
    const s = shareInfo(x),
      full = s.txt + "\n" + s.url,
      en = encodeURIComponent,
      mob = matchMedia("(pointer:coarse)").matches;
    /* På mobil används telefonens egen delningsruta (där finns Messenger, Instagram m.fl.) */
    if (mob && navigator.share) {
      SX = null;
      nativeShare(x).catch(() => {});
      return;
    }
    SX = x;
    shareBox(x, s, full, en, mob, bt);
  }
  function preview(x, under) {
    const im = K.pic(x);
    $("dpv").innerHTML =
      '<div class="th' +
      (im ? "" : " ph0") +
      '" data-i="' +
      e(K.ini(K.name(x))) +
      '" style="--h:' +
      K.hue(K.name(x)) +
      '">' +
      (im ? K.thi(im, 0, K.name(x)) : e(K.ini(K.name(x)))) +
      "</div><div><b>" +
      e(K.name(x)) +
      "</b><span>" +
      e(under) +
      "</span></div>";
  }
  function shareBox(x, s, full, en, mob, bt) {
    preview(x, s.txt.split(" · ").slice(1).join(" · "));
    const B = [];
    B.push([
      '<a class="dsb" href="https://wa.me/?text=' + en(full) + '" target="_blank" rel="noopener">',
      SI(
        "#25d366",
        '<path d="M12 2.5a9.4 9.4 0 0 0-8.1 14.2L2.5 21.5l4.9-1.3A9.4 9.4 0 1 0 12 2.5zm5.3 13.1c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.3-.7-2.8-1.1-4.5-3.9-4.7-4.1-.1-.2-1.1-1.5-1.1-2.9s.7-2.1 1-2.4c.3-.3.6-.3.8-.3h.6c.2 0 .4 0 .6.5l.9 2.1c.1.2.1.4 0 .5l-.4.6-.4.5c-.1.1-.3.3-.1.6.1.2.6 1.1 1.4 1.8 1 .9 1.8 1.1 2.1 1.3.2.1.4.1.6-.1l.8-1c.2-.2.4-.2.6-.1l2 1c.2.1.4.2.4.3.1.1.1.6-.1 1.2z"/>',
      ),
      "WhatsApp",
    ]);
    B.push(
      mob
        ? ['<a class="dsb" href="fb-messenger://share/?link=' + en(s.url) + '">', SI(MSGBG, MSG), "Messenger"]
        : ['<button class="dsb" id="dms" type="button">', SI(MSGBG, MSG), "Messenger"],
    );
    B.push(['<button class="dsb" id="dig" type="button">', SI(IGBG, IG), "Instagram"]);
    if (mob)
      B.push([
        '<a class="dsb" href="sms:?&body=' + en(full) + '">',
        SI(
          "#34c759",
          '<path d="M12 3C6.8 3 2.5 6.5 2.5 10.9c0 2.4 1.3 4.6 3.4 6.1-.2 1.5-.9 2.9-2 3.9 2.2 0 4-.8 5.3-1.9 1 .3 1.9.4 2.8.4 5.2 0 9.5-3.5 9.5-7.9S17.2 3 12 3z"/>',
        ),
        "Sms",
      ]);
    B.push([
      '<button class="dsb" id="dcp" type="button">',
      SI(
        "var(--ink)",
        '<path d="M10.6 13.4a1 1 0 0 1 0-1.4l3.5-3.5a1 1 0 1 1 1.4 1.4L12 13.4a1 1 0 0 1-1.4 0z"/><path d="M8.5 11.3 6.4 13.4a3 3 0 0 0 4.2 4.2l2.1-2.1 1.4 1.4-2.1 2.1a5 5 0 0 1-7-7l2.1-2.1zm7-.6 2.1-2.1a3 3 0 0 0-4.2-4.2l-2.1 2.1L9.9 5l2.1-2.1a5 5 0 0 1 7 7l-2.1 2.1z"/>',
        "var(--bg)",
      ),
      "Kopiera länk",
    ]);
    if (navigator.share)
      B.push([
        '<button class="dsb" id="dmr" type="button">',
        SI(
          "var(--soft)",
          '<circle cx="5" cy="12" r="2"/><circle cx="12" cy="12" r="2"/><circle cx="19" cy="12" r="2"/>',
          "var(--ink)",
        ),
        "Mer",
      ]);
    popup(
      "Dela",
      B,
      mob
        ? ""
        : "Instagram och Messenger på dator har ingen delningslänk. Länken kopieras och appen öppnas, så klistrar du in den i ett meddelande.",
      bt,
    );
  }
  /* Liten ruta vid knappen, gemensam för Dela och Lägg i kalender */
  function popup(rubrik, B, not, bt) {
    const mob = matchMedia("(pointer:coarse)").matches;
    $("dpn").querySelector("h2").textContent = rubrik;
    $("dpn").setAttribute("aria-label", rubrik);
    $("dgr").innerHTML = B.map(
      (b) => b[0] + b[1] + "<span>" + b[2] + "</span>" + (b[0][1] == "a" ? "</a>" : "</button>"),
    ).join("");
    $("dnote").textContent = not;
    $("dnote").hidden = !not;
    SY = scrollY;
    const pn = $("dpn");
    $("dsh").hidden = false;
    pn.style.visibility = "hidden";
    const r =
        bt && bt.getBoundingClientRect
          ? bt.getBoundingClientRect()
          : {
              left: innerWidth / 2,
              right: innerWidth / 2,
              top: innerHeight / 3,
              bottom: innerHeight / 3,
              width: 0,
            },
      w = pn.offsetWidth,
      h = pn.offsetHeight;
    let L = Math.min(Math.max(8, r.left + r.width / 2 - w / 2), innerWidth - w - 8),
      up = r.bottom + h + 10 > innerHeight && r.top - h - 10 > 8,
      T = up ? r.top - h - 8 : Math.min(r.bottom + 8, innerHeight - h - 8);
    pn.style.left = L + "px";
    pn.style.top = Math.max(8, T) + "px";
    pn.style.setProperty("--ox", r.left + r.width / 2 - L + "px");
    pn.style.setProperty("--oy", up ? "100%" : "0");
    pn.style.visibility = "";
    const f = pn.querySelector(".dsb");
    if (f && !mob) f.focus({ preventScroll: true });
  }
  /* Lägg i kalender: heldagshändelse, eftersom källorna sällan anger klockslag */
  let KAL = null;
  function calInfo(x) {
    const dag = (d) => iso(d).replace(/-/g, ""),
      start = K.dt(x.i);
    let slut = start;
    /* Festivaler: "28–29 maj 2027" eller "30 juni–3 juli 2027" */
    const m = x.n && String(x.d).match(/[–-]\s*(\d+)\s+(\p{L}+)\.?\s+(\d{4})/u);
    if (m) {
      const mn = K.MO.indexOf(m[2].slice(0, 3).toLowerCase());
      const d = new Date(+m[3], mn, +m[1]);
      if (mn > -1 && d >= start) slut = d;
    }
    const efter = new Date(slut.getFullYear(), slut.getMonth(), slut.getDate() + 1),
      url = K.safe(x.n ? tkBtn(x).u : x.u),
      text = [];
    if (!x.n && x.s) text.push("Med " + (Array.isArray(x.s) ? x.s.join(", ") : x.s));
    if (url != "#") text.push((x.n ? "Biljetter och info: " : "Biljetter: ") + url);
    return {
      titel: K.name(x),
      plats: [x.n ? x.pl : x.v + ", " + x.c, x.co].filter(Boolean).join(", "),
      text: text.join("\n"),
      url: url,
      start: dag(start),
      slut: dag(efter),
      isoStart: iso(start),
      isoSlut: iso(efter),
    };
  }
  function icsFile(x) {
    const c = calInfo(x),
      t = (s) => String(s).replace(/\\/g, "\\\\").replace(/([,;])/g, "\\$1").replace(/\r?\n/g, "\\n"),
      rader = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Riffkalendern//SV",
        "BEGIN:VEVENT",
        "UID:" + slug(x) + "@riffkalendern",
        "DTSTAMP:" + new Date().toISOString().replace(/[-:]|\.\d+/g, ""),
        "DTSTART;VALUE=DATE:" + c.start,
        "DTEND;VALUE=DATE:" + c.slut,
        "SUMMARY:" + t(c.titel),
        "LOCATION:" + t(c.plats),
        "DESCRIPTION:" + t(c.text),
      ];
    if (c.url != "#") rader.push("URL:" + c.url);
    rader.push("END:VEVENT", "END:VCALENDAR");
    /* Raderna bryts enligt iCalendar-formatet */
    return rader.map((r) => r.match(/.{1,60}/gu).join("\r\n ")).join("\r\n") + "\r\n";
  }
  function calX(slugg, bt) {
    const x = C.find((y) => slug(y) == slugg) || F.find((y) => slug(y) == slugg);
    if (!x) return;
    const c = calInfo(x),
      en = encodeURIComponent;
    SX = null;
    KAL = x;
    preview(x, (x.n ? x.d : +x.i.slice(8) + " " + K.MOL[+x.i.slice(5, 7) - 1] + " " + x.i.slice(0, 4)) + " · " + c.plats);
    const link = (u) => '<a class="dsb" href="' + e(u) + '" target="_blank" rel="noopener">';
    popup(
      "Lägg i kalender",
      [
        [
          link(
            "https://calendar.google.com/calendar/render?action=TEMPLATE&text=" +
              en(c.titel) +
              "&dates=" +
              c.start +
              "/" +
              c.slut +
              "&location=" +
              en(c.plats) +
              "&details=" +
              en(c.text),
          ),
          SI("#4285f4", IC_KAL),
          "Google",
        ],
        [
          link(
            "https://outlook.live.com/calendar/0/deeplink/compose?path=/calendar/action/compose&rru=addevent&allday=true&subject=" +
              en(c.titel) +
              "&startdt=" +
              c.isoStart +
              "&enddt=" +
              c.isoSlut +
              "&location=" +
              en(c.plats) +
              "&body=" +
              en(c.text),
          ),
          SI("#0f6cbd", IC_KAL),
          "Outlook",
        ],
        ['<button class="dsb" id="dics" type="button">', SI("#5a606c", IC_KAL), "Apple (.ics)"],
      ],
      "Läggs in som heldag. Apple (.ics) laddar ner en fil som du öppnar i Kalender.",
      bt,
    );
  }
  const IC_KAL =
    '<path d="M7 2a1 1 0 0 1 1 1v1h8V3a1 1 0 1 1 2 0v1h1a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h1V3a1 1 0 0 1 1-1zM5 10v9h14v-9z"/>';
  function shutShare() {
    $("dsh").hidden = true;
  }
  $("dx").onclick = shutShare;
  $("dsh").onclick = (ev) => {
    if (!ev.target.closest(".dpn")) {
      shutShare();
      return;
    }
    const b = ev.target.closest(".dsb");
    if (!b) return;
    if (!SX) {
      if (b.id == "dics" && KAL) {
        const a = document.createElement("a");
        a.href = URL.createObjectURL(new Blob([icsFile(KAL)], { type: "text/calendar;charset=utf-8" }));
        a.download = slug(KAL) + ".ics";
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 4000);
      }
      setTimeout(shutShare, 300);
      return;
    }
    const s = shareInfo(SX),
      full = s.txt + "\n" + s.url;
    if (b.id == "dcp") {
      copy(full);
      shutShare();
    } else if (b.id == "dmr") {
      nativeShare(SX).catch(() => {});
      shutShare();
    } else if (b.id == "dms" || b.id == "dig") {
      const ig = b.id == "dig",
        url = ig ? "https://www.instagram.com/direct/inbox/" : "https://www.messenger.com/";
      if (navigator.share && ig) {
        nativeShare(SX).catch(() => {});
        shutShare();
        return;
      }
      copy(full);
      toast("Länken är kopierad. Klistra in den i " + (ig ? "Instagram" : "Messenger") + ".");
      window.open(url, "_blank", "noopener");
      shutShare();
    } else setTimeout(shutShare, 300);
  };
  addEventListener("resize", shutShare);
  addEventListener(
    "scroll",
    () => {
      if (!$("dsh").hidden && Math.abs(scrollY - SY) > 60) shutShare();
    },
    { passive: true, capture: true },
  );
  {
    const tp = $("tp");
    tp.hidden = false;
    /* Mobil: pilen visas bara när man bläddrar uppåt, så att den inte ligger över listan */
    let sy0 = 0;
    addEventListener(
      "scroll",
      () => {
        const y = scrollY,
          mob = matchMedia("(max-width:699px)").matches;
        if (!mob || y <= 800) tp.classList.toggle("on", y > 800);
        else if (Math.abs(y - sy0) > 6) tp.classList.toggle("on", y < sy0);
        else return;
        sy0 = y;
      },
      { passive: true },
    );
    $("out").addEventListener(
      "scroll",
      () => {
        if (DESK()) tp.classList.toggle("on", $("out").scrollTop > 800);
      },
      { passive: true },
    );
    tp.onclick = () => {
      const o = {
        top: 0,
        behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth",
      };
      scrollTo(o);
      $("out").scrollTo(o);
    };
  }
  addEventListener("keydown", (ev) => {
    if (ev.key == "Escape") {
      shutShare();
      shut();
    }
  });
  const hashSlug = (h) => {
    try {
      return decodeURIComponent(String(h).slice(1));
    } catch (er) {
      return "";
    }
  };
  function openLink(h) {
    if (!h) return;
    let x = F.find((y) => slug(y) == h),
      m = "f";
    if (!x) {
      x = C.find((y) => slug(y) == h);
      m = "c";
    }
    if (!x) {
      toast("Spelningen finns inte längre i kalendern.");
      return;
    }
    visaDatum(h);
    /* Syns spelningen redan i listan behålls filtret */
    if (S.mode == m && idx(x) > -1) {
      showRow(idx(x));
      return;
    }
    S.mode = m;
    S.fav = false;
    S.q = "";
    $("q").value = "";
    S.co = S.from = S.to = "";
    S.ci = [];
    S.ge = [];
    S.ny = S.free = false;
    go();
    let k = idx(x);
    if (k < 0 && NR.r) {
      NR.r = 0;
      go();
      k = idx(x);
    }
    if (k < 0) return;
    showRow(k);
  }
  function showRow(k) {
    if (mapOn) setView(false);
    if (k >= shown) {
      shown = k + 20;
      draw();
    }
    let b = document.querySelector('[data-o="' + k + '"]');
    if (!b) return;
    const mg = b.closest(".mg");
    if (mg && mg.classList.contains("c")) {
      COL.delete(mg.previousElementSibling.dataset.mk);
      draw();
      b = document.querySelector('[data-o="' + k + '"]');
    }
    if (b.getAttribute("aria-expanded") != "true") b.click();
    b.classList.remove("hl");
    void b.offsetWidth;
    b.classList.add("hl");
    setTimeout(() => b.scrollIntoView({ block: "start" }), 50);
  }
  const nw = K.newWeek();
  {
    const lm = new Date(document.lastModified);
    if (lm.getFullYear() >= 2026 && lm <= Date.now() + 864e5)
      $("upd").innerHTML =
        "Uppdaterad " +
        lm.getDate() +
        " " +
        K.MOL[lm.getMonth()] +
        " " +
        lm.getFullYear() +
        '<span class="dk">Nya spelningar och festivalband märks Ny i fem dagar</span>';
  }
  $("intro").innerHTML =
    C.length +
    " konserter och " +
    F.length +
    " festivaler. " +
    (nw.c ? '<button id="nyb">' + nw.c + " nya spelningar</button> senaste veckan." : "");
  if ($("nyb"))
    $("nyb").onclick = () => {
      S.mode = "c";
      S.fav = false;
      S.ny = true;
      go();
    };
  const PRE = [
    ["Närmaste 30 dagarna", 0, 30],
    ["Våren 2027", "2027-03-01", "2027-05-31"],
    ["Sommaren 2027", "2027-06-01", "2027-08-31"],
    ["Hösten 2027", "2027-09-01", "2027-11-30"],
    ["2028", "2028-01-01", "2028-12-31"],
  ];
  function nAct() {
    return [S.co, S.ci.length, S.ge.length, S.from || S.to, S.ny, S.free, S.fav, NR.o].filter(Boolean).length;
  }
  /* Hela månader skrivs som "mars–juni 2027", andra perioder med datum */
  function datumTxt() {
    const a = S.from.slice(0, 7),
      b = S.to.slice(0, 7);
    if (!a || !b || a > b || S.from != a + "-01" || S.to != MD(b)) return (S.from || "…") + " – " + (S.to || "…");
    const m = (k) => K.MOL[+k.slice(5) - 1],
      ya = a.slice(0, 4),
      yb = b.slice(0, 4);
    return a == b ? m(a) + " " + ya : ya == yb ? m(a) + "–" + m(b) + " " + ya : m(a) + " " + ya + " – " + m(b) + " " + yb;
  }
  function filtLabel() {
    const a = [];
    if (S.co)
      a.push([
        S.co,
        () => {
          S.co = "";
          S.ci = [];
        },
      ]);
    S.ci.forEach((c) =>
      a.push([
        c,
        () => {
          S.ci = S.ci.filter((y) => y != c);
        },
      ]),
    );
    S.ge.forEach((g) =>
      a.push([
        g,
        () => {
          S.ge = S.ge.filter((y) => y != g);
        },
      ]),
    );
    if (S.from || S.to)
      a.push([
        datumTxt(),
        () => {
          S.from = S.to = "";
        },
      ]);
    if (S.fav)
      a.push([
        "Favoriter",
        () => {
          S.fav = false;
        },
      ]);
    if (S.ny)
      a.push([
        "Nyligen tillagda",
        () => {
          S.ny = false;
        },
      ]);
    if (S.free)
      a.push([
        "Dölj slutsålda",
        () => {
          S.free = false;
        },
      ]);
    if (NR.o)
      a.push([
        nearLabel(),
        () => {
          NR.o = null;
          saveNR();
        },
      ]);
    return a;
  }
  function actives() {
    const a = filtLabel();
    $("act").innerHTML = a
      .map(
        (x, k) =>
          '<button class="pill" data-k="' +
          k +
          '">' +
          e(x[0]) +
          ' <span aria-hidden="true">×</span><span hidden> ta bort</span></button>',
      )
      .join("");
    $("act").onclick = (ev) => {
      const b = ev.target.closest("button");
      if (!b) return;
      filtLabel()[+b.dataset.k][1]();
      go();
    };
    const n = nAct();
    $("fn").hidden = !n;
    $("fn").textContent = n;
    $("fb").className = "fb" + (n ? " on" : "");
    $("nb").className = "fb nb" + (NR.o ? " on" : "") + ($("nb").classList.contains("busy") ? " busy" : "");
  }
  const poTxt = () =>
    "Visa " +
    L().reduce((n, x) => n + (x._t ? x._t.length : 1), 0) +
    (S.mode == "f" ? " festivaler" : " konserter");
  const CHK = { pci: "ci", pge: "ge" };
  const chips = (id) =>
    S[CHK[id]]
      .map(
        (v) =>
          '<button type="button" class="pill" data-rm="' +
          id +
          '" data-v="' +
          e(v) +
          '">' +
          e(v) +
          ' <span aria-hidden="true">×</span><span hidden> ta bort</span></button>',
      )
      .join("");
  const sugHtml = (id, v) => {
    const sel = S[CHK[id]];
    return SGL(cbItems(id, v), v, id == "pge")
      .map((c) => {
        const on = sel.indexOf(c) > -1;
        return (
          '<button type="button" class="sg1" role="checkbox" aria-checked="' +
          on +
          '" data-cb="' +
          id +
          '" data-v="' +
          e(c) +
          '"><span class="ck' +
          (on ? " on" : "") +
          '" aria-hidden="true">' +
          (on ? "✓" : "") +
          "</span>" +
          e(c) +
          "</button>"
        );
      })
      .join("");
  };
  /* Mobil: datumfälten fälls ut med "Egna datum" (på dator syns de alltid) */
  let DTV = false;
  /* Nära mig i filtret: stad, GPS, avstånd och ordning (samma på mobil och dator) */
  const narHtml = () =>
    '<div class="ns"><h4 id="nsec">Nära mig</h4><div class="cbw gw"><input id="pno" class="cbi" type="search" autocomplete="off" placeholder="' +
    (NR.o && NR.o.me ? "Din position" : "Din stad") +
    '" value="' +
    e(NR.o && !NR.o.me ? NR.o.n : "") +
    '" aria-label="Din stad"><button type="button" class="gps' +
    (NR.o && NR.o.me ? " on" : "") +
    '" id="pgps" title="Använd GPS" aria-label="Använd GPS"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 12a3 3 0 1 0 6 0a3 3 0 1 0 -6 0" /><path d="M12 2v3" /><path d="M12 19v3" /><path d="M2 12h3" /><path d="M19 12h3" /><path d="M6 12a6 6 0 1 0 12 0a6 6 0 1 0 -12 0" /></svg></button><div id="pnos" class="sug"></div></div><p class="hint err" id="pnh"></p>' +
    (NR.o
      ? '<div class="ops" style="margin-top:.6rem">' +
        [
          [0, "Alla avstånd"],
          [50, "Inom 50 km"],
          [100, "Inom 100 km"],
          [200, "Inom 200 km"],
          [400, "Inom 400 km"],
        ]
          .map(
            (r) =>
              '<button class="op' +
              (NR.r == r[0] ? " on" : "") +
              '" data-r="' +
              r[0] +
              '">' +
              r[1] +
              "</button>",
          )
          .join("") +
        '</div><div class="ops" style="margin-top:.5rem"><button class="op' +
        (NR.sort ? " on" : "") +
        '" data-ns="1">Närmast först</button><button class="op' +
        (NR.sort ? "" : " on") +
        '" data-ns="0">Datumordning</button></div>'
      : "");
  /* Dator: brett filter till höger om listan. De vanligaste städerna och genrerna samt alla månader
     går att klicka på direkt; sökrutorna finns kvar för resten. Antalet räknas med övriga filterval. */
  const MD = (k) => k + "-" + String(new Date(+k.slice(0, 4), +k.slice(5), 0).getDate()).padStart(2, "0");
  function utan(o) {
    const sp = {};
    Object.keys(o).forEach((k) => {
      sp[k] = S[k];
      S[k] = o[k];
    });
    const a = L0();
    Object.assign(S, sp);
    return a;
  }
  function antal(A, fn) {
    const o = {};
    A.forEach((x) => [].concat(fn(x)).forEach((v) => (o[v] = (o[v] || 0) + 1)));
    return o;
  }
  function vanliga(id) {
    const f = id == "pci",
      sel = S[CHK[id]],
      n = f ? 14 : 16,
      fn = f ? K.city : K.genresOf,
      tot = antal(
        (S.mode == "f" ? F : C).filter((x) => !f || !S.co || x.co == S.co),
        fn,
      ),
      nu = antal(utan(f ? { ci: [] } : { ge: [] }), fn),
      alla = Object.keys(tot)
        .filter((v) => v != "Okänd genre" && v != "Annat")
        .sort((a, b) => tot[b] - tot[a] || a.localeCompare(b, "sv"));
    /* Valda som inte hör till de vanligaste läggs sist, så att de alltid syns och kan väljas bort */
    return alla
      .slice(0, n)
      .concat(sel.filter((v) => alla.indexOf(v) < 0 || alla.indexOf(v) >= n))
      .map(
        (v) =>
          '<button type="button" class="bv' +
          (sel.indexOf(v) > -1 ? " on" : nu[v] ? "" : " noll") +
          '" aria-pressed="' +
          (sel.indexOf(v) > -1) +
          '" data-val="' +
          id +
          '" data-v="' +
          e(v) +
          '"><span>' +
          e(v) +
          "</span><small>" +
          (nu[v] || 0) +
          "</small></button>",
      )
      .join("");
  }
  function manader() {
    const alla = K.groupMonth((S.mode == "f" ? F : C).slice().sort((a, b) => (a.i < b.i ? -1 : a.i > b.i ? 1 : 0))),
      nu = antal(utan({ from: "", to: "" }), (x) => x.i.slice(0, 7)),
      mx = Math.max(1, ...Object.values(nu));
    let y = "";
    return alla
      .map((g) => {
        const n = nu[g.k] || 0,
          on = !!(S.from || S.to) && (!S.from || MD(g.k) >= S.from) && (!S.to || g.k + "-01" <= S.to),
          ny = g.y != y;
        y = g.y;
        return (
          '<button type="button" class="' +
          (on ? "on" : "") +
          '" aria-pressed="' +
          on +
          '" aria-label="' +
          e(g.label) +
          ", " +
          n +
          (S.mode == "f" ? " festivaler" : " konserter") +
          '" data-man="' +
          g.k +
          '"><em>' +
          n +
          '</em><i style="height:' +
          (n ? Math.max(4, Math.round((n / mx) * 56)) : 2) +
          'px"></i><span>' +
          e(K.MO[+g.k.slice(5) - 1]) +
          "</span><small>" +
          (ny ? g.y : "") +
          "</small></button>"
        );
      })
      .join("");
  }
  /* Första klicket väljer månaden, nästa klick sträcker ut perioden dit. Klick på en ensam vald månad tar bort valet. */
  function valjManad(k) {
    const a = S.from.slice(0, 7),
      b = S.to.slice(0, 7);
    if (a && a == b && S.from == a + "-01" && S.to == MD(a)) {
      if (k == a) S.from = S.to = "";
      else if (k > a) S.to = MD(k);
      else S.from = k + "-01";
    } else {
      S.from = k + "-01";
      S.to = MD(k);
    }
  }
  function brettFilter() {
    const op = (id, on, t) =>
      '<button type="button" class="bt' + (on ? " on" : "") + '" aria-pressed="' + !!on + '" id="' + id + '">' + t + "</button>";
    return (
      '<section><h3>Var</h3><div class="bl">' +
      K.countries()
        .map(
          (c) =>
            '<button type="button" class="bt' +
            (S.co == c ? " on" : "") +
            '" aria-pressed="' +
            (S.co == c) +
            '" data-co="' +
            e(c) +
            '">' +
            e(c) +
            "</button>",
        )
        .join("") +
      '</div><div class="bg" id="pciv">' +
      vanliga("pci") +
      '</div><div class="cbw"><input id="pci" class="cbi" type="search" autocomplete="off" placeholder="Annan stad" aria-label="Annan stad"><div id="pcis" class="sug"></div></div></section>' +
      '<section><h3>Vad</h3><div class="bg" id="pgev">' +
      vanliga("pge") +
      '</div><div class="cbw"><input id="pge" class="cbi" type="search" autocomplete="off" placeholder="Annan genre" aria-label="Annan genre"><div id="pges" class="sug"></div></div></section>' +
      '<section class="bn"><h3>När</h3><div class="bm">' +
      manader() +
      '</div><div class="bl"><button type="button" class="bt" data-pre="0">' +
      PRE[0][0] +
      '</button><button type="button" class="bt' +
      (DTV ? " on" : "") +
      '" id="pdv" aria-expanded="' +
      DTV +
      '">Egna datum</button></div>' +
      (DTV
        ? '<div class="dts pa"><div><label for="pdf">Från</label><input type="date" id="pdf" value="' +
          S.from +
          '"></div><div><label for="pdt">Till</label><input type="date" id="pdt" value="' +
          S.to +
          '"></div></div>'
        : "") +
      "</section><section>" +
      narHtml() +
      '</div></section><section><h4>Visa bara</h4><div class="bl">' +
      op("pfv", S.fav, "Favoriter") +
      op("pny", S.ny, "Nyligen tillagda") +
      op("pfr", S.free, "Dölj slutsålda") +
      "</div></section>"
    );
  }
  function panel() {
    $("po").textContent = poTxt();
    $("pb").classList.toggle("brett", DESK());
    if (DESK()) {
      $("pb").innerHTML = brettFilter();
      return;
    }
    $("pb").innerHTML =
      '<h4>Land</h4><div class="ops">' +
      K.countries()
        .map(
          (c) =>
            '<button class="op' + (S.co == c ? " on" : "") + '" data-co="' + e(c) + '">' + e(c) + "</button>",
        )
        .join("") +
      "</div>" +
      '<h4>Stad</h4><div class="cbw"><input id="pci" class="cbi" type="search" autocomplete="off" placeholder="Sök stad" aria-label="Stad"><div id="pcis" class="sug"></div></div><div class="chs" id="pcic">' +
      chips("pci") +
      "</div>" +
      '<h4>Genre</h4><div class="cbw"><input id="pge" class="cbi" type="search" autocomplete="off" placeholder="Sök genre eller undergenre" aria-label="Genre"><div id="pges" class="sug"></div></div><div class="chs" id="pgec">' +
      chips("pge") +
      "</div>" +
      '<h4>Datum</h4><div class="ops">' +
      PRE.map((p, k) => '<button class="op" data-pre="' + k + '">' + p[0] + "</button>").join("") +
      '<button type="button" class="op dtv" id="pdv" aria-expanded="' + !!DTV + '">Egna datum</button></div><div class="dts' + (DTV || S.from || S.to ? " pa" : "") + '"><div><label for="pdf">Från</label><input type="date" id="pdf" value="' +
      S.from +
      '"></div><div><label for="pdt">Till</label><input type="date" id="pdt" value="' +
      S.to +
      '"></div></div>' +
      narHtml() +
      '</div><h4>Övrigt</h4><div class="ops"><button class="op' +
      (S.fav ? " on" : "") +
      '" id="pfv">Favoriter</button><button class="op' +
      (S.ny ? " on" : "") +
      '" id="pny">Nyligen tillagda</button><button class="op' +
      (S.free ? " on" : "") +
      '" id="pfr">Dölj slutsålda</button></div>';
  }
  function openFilter() {
    panel();
    const sh = $("sh"),
      pn = sh.firstElementChild;
    sh.hidden = false;
    pn.removeAttribute("style");
    sh.classList.toggle("pop", DESK());
    platsFilter();
  }
  /* Dator: rutan ligger till höger om listan, så att listan syns medan man väljer */
  function platsFilter() {
    if (!DESK() || $("sh").hidden) return;
    const t = $("srchb").getBoundingClientRect().bottom + 10,
      h = $("out").getBoundingClientRect().right + 8,
      w = Math.min(840, Math.max(660, innerWidth - h - 16)),
      L = Math.min(h, innerWidth - w - 16);
    $("sh").firstElementChild.style.cssText =
      "left:" + L + "px;top:" + t + "px;width:" + w + "px;max-height:calc(100dvh - " + (t + 12) + "px)";
  }
  addEventListener("resize", () => {
    if ($("sh").hidden) return;
    if ($("sh").classList.contains("pop") != DESK()) openFilter();
    else platsFilter();
  });
  /* Rutan täcker inte sidan på dator: listan går att rulla, och ett klick utanför stänger */
  document.addEventListener("pointerdown", (ev) => {
    if (!$("sh").hidden && $("sh").classList.contains("pop") && !ev.target.closest("#sh,#fb,#act")) shut();
  });
  function openNear(msg) {
    openFilter();
    const n = $("nsec");
    if (n) n.scrollIntoView({ block: "start" });
    const h = $("pnh");
    if (h && msg) {
      h.className = "hint err";
      h.textContent = msg;
    }
  }
  function nbBusy(on) {
    $("nb").classList.toggle("busy", on);
    $("nbt").textContent = on ? "Söker…" : "Nära mig";
  }
  $("nb").onclick = () => {
    if (NR.o) {
      NR.o = null;
      NR.r = 0;
      saveNR();
      go();
      toast("Nära mig är avstängt.");
      return;
    }
    if (!navigator.geolocation) {
      openNear("Din webbläsare kan inte dela position. Välj en stad i stället.");
      return;
    }
    nbBusy(true);
    navigator.geolocation.getCurrentPosition(
      (p) => {
        nbBusy(false);
        NR.o = { n: "dig", me: 1, p: [+p.coords.latitude.toFixed(2), +p.coords.longitude.toFixed(2)] };
        NR.sort = true;
        saveNR();
        go();
        top();
        toast("Visar spelningar närmast dig.");
      },
      (er) => {
        nbBusy(false);
        openNear(
          er && er.code == 1
            ? "Du delade inte din position. Välj en stad här i stället."
            : "Kunde inte hämta din position. Välj en stad här i stället.",
        );
      },
      { timeout: 12000, maximumAge: 6e5 },
    );
  };
  function shut() {
    $("sh").hidden = true;
  }
  $("fb").onclick = () => (DESK() && !$("sh").hidden ? shut() : openFilter());
  $("px").onclick = shut;
  $("po").onclick = shut;
  $("sh").onclick = (ev) => {
    if (ev.target == $("sh")) shut();
  };
  $("pr").onclick = () => {
    S.co = S.from = S.to = "";
    S.ci = [];
    S.ge = [];
    S.ny = S.free = S.fav = false;
    NR.o = null;
    NR.r = 0;
    saveNR();
    go();
    panel();
  };
  $("pb").onclick = (ev) => {
    if (!ev.target.closest(".cbw")) clrSug("");
    if (ev.target.id == "pge") {
      showGe();
      return;
    }
    const b = ev.target.closest("button");
    if (!b) return;
    if (b.dataset.rm) {
      cbToggle(b.dataset.rm, b.dataset.v);
      return;
    }
    if (b.dataset.val) {
      cbToggle(b.dataset.val, b.dataset.v);
      return;
    }
    if (b.dataset.cb) {
      b.dataset.cb == "pno" ? cbApply("pno", b.dataset.v) : cbToggle(b.dataset.cb, b.dataset.v);
      return;
    }
    if (b.id == "pgps") {
      locate();
      return;
    }
    if (b.id == "pdv") {
      DTV = !DTV;
      panel();
      $("pdv").focus();
      return;
    }
    if (b.dataset.co != null) {
      S.co = S.co == b.dataset.co ? "" : b.dataset.co;
      S.ci = [];
    } else if (b.dataset.man) valjManad(b.dataset.man);
    else if (b.dataset.pre != null) {
      const p = PRE[+b.dataset.pre];
      if (p[1] === 0) {
        const t = new Date();
        S.from = iso(t);
        t.setDate(t.getDate() + p[2]);
        S.to = iso(t);
      } else {
        S.from = p[1];
        S.to = p[2];
      }
    } else if (b.id == "pfv") S.fav = !S.fav;
    else if (b.id == "pny") S.ny = !S.ny;
    else if (b.id == "pfr") S.free = !S.free;
    else if (b.dataset.r != null) {
      NR.r = +b.dataset.r;
      saveNR();
    } else if (b.dataset.ns != null) {
      NR.sort = b.dataset.ns == "1";
      saveNR();
    } else return;
    go();
    panel();
    behall(b);
  };
  /* Panelen ritas om vid varje val: sätt tillbaka tangentbordsfokus på samma knapp */
  function behall(b) {
    const d = b.dataset,
      k = ["co", "man", "pre", "r", "ns"].find((n) => d[n] != null),
      n = b.id ? $(b.id) : k && [...$("pb").querySelectorAll("[data-" + k + "]")].find((q) => q.dataset[k] == d[k]);
    if (n) n.focus({ preventScroll: true });
  }
  /* Sökrutor med förslag (skriv för att söka): stad i filtret och utgångsstad för Nära mig */
  const SGL = (items, v, all) => {
    v = v.trim().toLowerCase();
    if (!v) return all ? items : [];
    const f = K.fold(v),
      st = (c) => K.fold(c).startsWith(f);
    return items
      .filter((c) => all ? K.genreMatches(c, v) : K.fold(c).includes(f))
      .sort((a, b) => st(b) - st(a))
      .slice(0, 8);
  };
  const cbItems = (id, v) => (id == "pci" ? K.cities() : id == "pge" ? K.genres(!!(v || "").trim()) : ORIG);
  function cbToggle(id, v) {
    const k = CHK[id],
      i = S[k].indexOf(v);
    if (i > -1) S[k].splice(i, 1);
    else S[k].push(v);
    go();
    if (DESK()) {
      const q = $(id).value,
        f = document.activeElement,
        fv = f && f.dataset.val == id ? f.dataset.v : null,
        y = $("pb").scrollTop;
      panel();
      $("pb").scrollTop = y;
      const nf = fv != null && [...$(id + "v").children].find((x) => x.dataset.v == fv);
      if (nf) nf.focus({ preventScroll: true });
      else if (f && f.id == id) {
        $(id).focus({ preventScroll: true });
        if (id == "pge") {
          $(id).value = q;
          $("pges").innerHTML = sugHtml("pge", q);
        }
      }
      return;
    }
    $("po").textContent = poTxt();
    $(id + "c").innerHTML = chips(id);
    const t = $(id);
    if (id == "pci") {
      t.value = "";
      $("pcis").innerHTML = "";
    } else $("pges").innerHTML = sugHtml("pge", t.value);
  }
  function cbApply(id, v) {
    {
      if (!NR.o) NR.sort = true;
      NR.o = { n: v, p: POS[v] };
      saveNR();
    }
    go();
    panel();
  }
  function cbClear(id) {
    {
      NR.o = null;
      NR.r = 0;
      saveNR();
    }
    go();
    panel();
  }
  const showGe = () => {
    $("pges").innerHTML = sugHtml("pge", $("pge").value);
  };
  $("pb").onfocusin = (ev) => {
    const t = ev.target;
    ["pci", "pge", "pno"].forEach((i) => {
      if (i != t.id && $(i + "s")) $(i + "s").innerHTML = "";
    });
    if (t.id == "pge") showGe();
    if (t.id == "pci" || t.id == "pno" || t.id == "pge")
      setTimeout(() => t.scrollIntoView({ block: "start", behavior: "smooth" }), 50);
  };
  const clrSug = (k) =>
    ["pci", "pge", "pno"].forEach((i) => {
      if (i != k && $(i + "s")) $(i + "s").innerHTML = "";
    });
  $("pb").onmousedown = (ev) => {
    if (ev.target.closest(".sg1")) ev.preventDefault();
  };
  $("pb").onfocusout = (ev) => {
    const t = ev.target;
    if (t.id == "pci" || t.id == "pge") $(t.id + "s").innerHTML = "";
  };
  $("pb").oninput = (ev) => {
    const t = ev.target;
    if (t.id != "pci" && t.id != "pno" && t.id != "pge") return;
    clrSug(t.id);
    $(t.id + "s").innerHTML =
      t.id == "pno"
        ? SGL(cbItems(t.id), t.value)
            .map(
              (c) =>
                '<button type="button" class="sg1" data-cb="pno" data-v="' + e(c) + '">' + e(c) + "</button>",
            )
            .join("")
        : sugHtml(t.id, t.value);
  };
  $("pb").onkeydown = (ev) => {
    const t = ev.target;
    if (ev.key != "Enter" || (t.id != "pci" && t.id != "pno" && t.id != "pge")) return;
    ev.preventDefault();
    const m = SGL(cbItems(t.id, t.value), t.value, t.id == "pge");
    if (m.length) {
      t.id == "pno" ? cbApply("pno", m[0]) : cbToggle(t.id, m[0]);
    } else if (!t.value.trim() && t.id == "pno") cbClear("pno");
  };
  $("pb").onchange = (ev) => {
    const t = ev.target;
    if (t.id == "pno") {
      const v = t.value.trim(),
        hit = cbItems("pno").find((c) => c.toLowerCase() == v.toLowerCase());
      if (hit && !(NR.o && NR.o.n == hit)) cbApply("pno", hit);
      else if (!v && NR.o && !NR.o.me) cbClear("pno");
      return;
    }
    if (t.id == "pci" || t.id == "pge") return;
    if (ev.target.id == "pdf") S.from = ev.target.value;
    else if (ev.target.id == "pdt") S.to = ev.target.value;
    go();
    panel();
  };
  function clean(nt) {
    return String(nt || "")
      .replace(/NY i kalendern(, delvis lista)?\./g, "")
      .replace(/Hämtad automatiskt från spelning\.se\./, "")
      .replace(/Line-up ej släppt\./, "")
      .trim();
  }
  /* Wikidatabeskrivningen döljs när den bara upprepar genre och land ("Tyskt power metal-band") */
  const NATW =
    "american|british|english|swedish|danish|norwegian|finnish|german|dutch|french|italian|spanish|polish|icelandic|estonian|australian|canadian|japanese|irish|scottish|welsh|belgian|austrian|swiss|greek|czech|hungarian|brazilian|russian|ukrainian|portuguese|svensk|dansk|norsk|finsk|finländsk|tysk|nederländsk|holländsk|fransk|italiensk|spansk|polsk|isländsk|brittisk|engelsk|amerikansk|australisk|kanadensk|kanadensisk|japansk|irländsk|skotsk|belgisk|österrikisk|schweizisk|grekisk|tjeckisk|ungersk|brasiliansk|rysk|ukrainsk|portugisisk|estnisk|walesisk|musik|us|uk|musikgrupp|musikgrupper|rockgrupp|metalgrupp|punkgrupp|grupp|band|duo|trio|musical|music|group|and|och|from|of|the|en|ett|som|musiker|artist|singer|songwriter|sångare|låtskrivare";
  function redund(d, gn, lb) {
    if (!d) return false;
    const stems = (gn + " " + (lb || ""))
        .toLowerCase()
        .split(/[^a-zåäöé]+/)
        .filter((t) => t.length > 2)
        .map((t) => t.slice(0, 4)),
      stop = new RegExp("^(" + NATW + ")(t|a|e|s|n)?$");
    return d
      .toLowerCase()
      .split(/[^a-zåäöéü]+/)
      .filter(Boolean)
      .every((t0) => {
        const t = t0.replace(/(band|bandet|grupp|gruppen)$/, "") || "band";
        return (
          stop.test(t) ||
          stems.some((q) => t.startsWith(q)) ||
          t == "metal" ||
          t == "rock" ||
          t == "punk" ||
          t == "core" ||
          t == "hardcore" ||
          t == "hårdrock" ||
          t == "pop" ||
          t == "folk" ||
          t == "hard" ||
          t == "heavy" ||
          t == "progressive" ||
          t == "progressiv" ||
          t == "traditional" ||
          t == "melodic" ||
          t == "death" ||
          t == "black" ||
          t == "thrash" ||
          t == "power" ||
          t == "alternative" ||
          t == "indie" ||
          t == "garage" ||
          t == "pop"
        );
      });
  }
  function wpRow(n, f, gn, lb, ls) {
    const w = (typeof WP != "undefined" && pick(WP, n)) || {},
      m = [];
    if (w.y) m.push((f ? "Sedan " : "Bildat ") + w.y);
    if (w.o) m.push(e(w.o));
    if (w.w && /^https:\/\/(sv|en)\.wikipedia\.org\//.test(w.w))
      m.push('<a href="' + K.safe(w.w) + '" target="_blank" rel="noopener">Wikipedia</a>');
    return (
      (w.d && !redund(w.d, gn, lb) ? '<p class="wd">' + e(stor(w.d)) + "</p>" : "") +
      (m.length ? '<p class="mu">' + m.join(" · ") + "</p>" : "") +
      /* Lyssnarna kommer från Spotify och får en egen rad */
      (ls ? '<p class="mu">' + ls + "</p>" : "")
    );
  }
  /* Längre text om bandet/festivalen: ingressen från Wikipedia, hämtas först när raden öppnas */
  function omRad(n, fest) {
    const w = (typeof WP != "undefined" && pick(WP, n)) || {},
      m = /^https:\/\/(sv|en)\.wikipedia\.org\/wiki\/([^?#]+)/.exec(w.w || ""),
      lang = m ? m[1] : "sv",
      title = m ? m[2] : fest ? encodeURIComponent(n.replace(/ /g, "_")) : "";
    if (!title) return "";
    return (
      '<p class="om" hidden data-om="' +
      e(title) +
      '" data-lang="' +
      lang +
      '"' +
      (fest ? ' data-must="festival"' : "") +
      "></p>"
    );
  }
  /* Lika lång text för alla: hela meningar upp till ca 300 tecken */
  /* Kort ingress (t.ex. en mening): ta början av hela artikeln, utan rubriker */
  function wikiMer(lang, title) {
    let n = title;
    try {
      n = decodeURIComponent(title).replace(/_/g, " ");
    } catch (er) {}
    return fetch(
      "https://" + lang + ".wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&exchars=1200&redirects=1&format=json&origin=*&titles=" +
        encodeURIComponent(n),
    )
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((j) => {
        const p = Object.values((j.query && j.query.pages) || {})[0] || {};
        return String(p.extract || "")
          .split("\n")
          .filter((l) => l.trim() && !/^=+.*=+$/.test(l.trim()))
          .join(" ")
          .replace(/\s+/g, " ")
          .trim();
      })
      .catch(() => "");
  }
  function kortText(t) {
    const M = t.split(/(?<=[.!?])\s+(?=[A-ZÅÄÖ0-9])/);
    let ut = M[0];
    for (let i = 1; i < M.length && (ut + " " + M[i]).length <= 300; i++) ut += " " + M[i];
    return ut.length > 360 ? ut.slice(0, 340).replace(/\s+\S*$/, "") + " …" : ut;
  }
  function omFill(box) {
    box.querySelectorAll(".om[data-om]").forEach((el) => {
      /* platsen hålls medan texten hämtas, så att resten av panelen inte hoppar */
      el.classList.add("vant");
      el.hidden = false;
      wikiIntro(el.dataset.lang, el.dataset.om, el.dataset.must)
        .then((t) => (t && t.length < 200 ? wikiMer(el.dataset.lang, el.dataset.om).then((m) => (m.length > t.length ? m : t)) : t))
        .then((t) => {
        el.classList.remove("vant");
        if (!t) {
          el.hidden = true;
          return;
        }
        el.textContent = (el.dataset.lang === "en" ? "(På engelska) " : "") + kortText(t);
        el.hidden = false;
      });
    });
  }
  function topRad(x) {
    const top = x.b
      .filter((b) => lsn(b))
      .sort((p, q) => lsn(q) - lsn(p))
      .slice(0, 5);
    return top.length > 2 ? "<p>" + top.map(e).join(" · ") + "</p>" : "";
  }
  function pick(D, a) {
    const b = a.replace(/\s+\(.*\)\s*$/, "");
    return D[a] != null ? D[a] : D[b] != null ? D[b] : D[b.split(/ & | – |: | \+ /)[0].trim()];
  }
  function fdesc(x) {
    const t = x.ds || clean(x.nt);
    return t ? '<p class="desc">' + e(t) + "</p>" : "";
  }
  /* Datorn har tre raka kolumner i bandlistan (ägaren 2026-12-25). Ett långt namn läggs sist i sin rad och kolumnen blir så bred
     som namnet, även förbi sektionens linje, så länge panelen har plats. Mobilens två kolumner sätts i CSS. Mäts när listan syns */
  function passaBand() {
    document.querySelectorAll(".rd .sg").forEach((g) => {
      if (!g.querySelector("a.fa") || !g.offsetWidth) return;
      const rd = g.closest(".rd");
      g.style.gridTemplateColumns = "";
      rd.classList.remove("uppe");
      const p = g.closest("#dt");
      if (!DESK() || !p || radaBand(g, p)) return;
      /* Ryms inte namnen bredvid rubriken läggs rubriken ovanför, så att listan får hela bredden */
      rd.classList.add("uppe");
      radaBand(g, p);
    });
  }
  /* Sätter kolumnerna och svarar om alla namn fick plats på en rad */
  function radaBand(g, p) {
    const plats = p.getBoundingClientRect().right - parseFloat(getComputedStyle(p).paddingRight) - g.getBoundingClientRect().left,
      gap = parseFloat(getComputedStyle(g).columnGap) || 0,
      n = plats >= 450 ? 3 : plats >= 300 ? 2 : 1,
      bas = Math.floor((g.clientWidth - gap * (n - 1)) / n);
    g.classList.add("mat");
    const A = [...g.querySelectorAll("a.fa")],
      w = new Map(A.map((a) => [a, Math.ceil(a.getBoundingClientRect().width)]));
    g.classList.remove("mat");
    const slut = g.querySelector(".sm");
    for (let i = 0; i + n <= A.length; i += n) {
      const rad = A.slice(i, i + n);
      /* Nya band ska ligga kvar före övriga */
      if (new Set(rad.map((a) => !!a.querySelector(".ny"))).size > 1) continue;
      A.splice(i, n, ...rad.sort((a, b) => Math.max(w.get(a), bas) - Math.max(w.get(b), bas)));
    }
    A.forEach((a) => g.insertBefore(a, slut));
    const behov = [];
    for (let c = 0; c < n; c++) behov[c] = Math.max(0, ...A.filter((a, i) => i % n == c).map((a) => w.get(a)));
    const kol = behov.map((b) => Math.max(bas, b));
    let over = kol.reduce((s, k) => s + k, gap * (n - 1)) - plats;
    /* Först tas luften i de andra kolumnerna; räcker inte det bryts namnet i sin ruta */
    for (; over > 0; over--) {
      const luft = kol.map((k, c) => k - behov[c]),
        mest = Math.max(...luft);
      kol[mest > 0 ? luft.indexOf(mest) : kol.indexOf(Math.max(...kol))]--;
    }
    const ryms = n == 3 && kol.every((k, c) => k >= behov[c]);
    g.style.gridTemplateColumns = kol.map((k) => k + "px").join(" ");
    return ryms;
  }
  /* Listan visar ett kortare namn än datan för långa namn ("John Garcia (Kyuss, …)"); hela namnet finns vid hover */
  function kortNamn(q) {
    if (q.length <= 24) return q;
    return q.replace(/\s*\([^)]*\)\s*$/, "").replace(/\s+(featuring|feat\.?|ft\.)\s.*$/i, "") || q;
  }
  /* Bokade band i raka kolumner, nya i line-upen först med märket Ny. Anropa passaBand() när listan syns */
  function bands(x, k, all) {
    const nya = x.b.filter((q) => K.newBand(x, q)),
      marks = nya.length < x.b.length,
      B = nya.length ? nya.concat(x.b.filter((q) => nya.indexOf(q) < 0)) : x.b,
      bas = Math.max(DESK() ? 36 : 20, marks ? nya.length : 0),
      /* Göm inte bara några få bakom knappen */
      kort = B.length > bas + 4,
      L = all || !kort ? B : B.slice(0, bas);
    return (
      L.map((q) => {
        const ny = marks && nya.indexOf(q) > -1;
        return (
          '<a href="' +
          K.sp(q) +
          '" target="_blank" rel="noopener" class="fa' +
          (K.fav(q) ? " f" : "") +
          '" title="Öppna ' +
          e(q) +
          ' på Spotify"><span>' +
          e(kortNamn(q)) +
          "</span>" +
          (ny ? '<b class="ny" translate="yes">Ny</b>' : "") +
          "</a>"
        );
      }).join("") +
      (kort
        ? '<button class="sm" data-all="' +
          k +
          '" data-open="' +
          (all ? 1 : 0) +
          '">' +
          (all ? "Visa färre" : "+" + (B.length - bas) + " till") +
          "</button>"
        : "")
    );
  }
  function lisShort(x) {
    const t = LS[x.a];
    if (t) {
      const m = String(t).match(/(\d[\d ,]*)\s*(miljoner)?/);
      if (m) return m[1].trim() + (m[2] ? " milj." : "") + " lyssnare";
    }
    const n = typeof DF != "undefined" && (DF[x.a] || DF[x.a.replace(/\s+\(.*\)\s*$/, "")]);
    return n
      ? (n >= 1e6 ? String(Math.round(n / 1e5) / 10).replace(".", ",") + " milj." : K.nf(n)) +
          " fans på Deezer"
      : "";
  }
  function supLinks(s) {
    return String(s)
      .split(/\s*(?:,|\s&\s|\s\+\s|\soch\s)\s*/)
      .filter(Boolean)
      .map(
        (b) =>
          '<a href="' +
          K.sp(b) +
          '" target="_blank" rel="noopener" class="spa" title="Öppna ' +
          e(b) +
          ' på Spotify">' +
          SPOT +
          e(b) +
          "</a>",
      )
      .join(", ");
  }
  const INC = {};
  C.forEach((y) => {
    const n = y.a.toLowerCase();
    if (!INC[n]) INC[n] = y;
  });
  function similar(x) {
    const R = (typeof RA != "undefined" && (RA[x.a] || RA[x.a.replace(/\s+\(.*\)\s*$/, "")])) || [];
    if (!R.length) return "";
    return (
      '<div class="lnk" translate="no">' +
      R.map((b) => {
        const c = INC[b.toLowerCase()];
        return c
          ? '<a href="#' +
              slug(c) +
              '" class="f" title="Har kommande spelning, visa den">' +
              IC.cal +
              "<span>" +
              e(b) +
              ' <span class="on">har kommande spelning</span></span></a>'
          : '<a href="' +
              K.sp(b) +
              '" target="_blank" rel="noopener" class="spa" title="Öppna ' +
              e(b) +
              ' på Spotify">' +
              SPOT +
              e(b) +
              "</a>";
      }).join("") +
      "</div>"
    );
  }
  /* Kommande festivaler där bandet är bokat, som rader i turnélistan (märkta Festival) */
  function bandFests(a) {
    const n = a.replace(/\s+\(.*\)\s*$/, "").toLowerCase();
    return F.filter((f) => K.daysTo(f.i) >= 0 && f.b.some((b) => b.toLowerCase() === n));
  }
  function festTd(f) {
    const d = K.dt(f.i);
    return (
      '<div class="td fe"><span class="tdd"><b>' +
      +f.i.slice(8) +
      "</b><i>" +
      K.MO[d.getMonth()] +
      '</i></span><span class="tdt"><b>' +
      e(f.n) +
      ' <span class="fe-b">Festival</span></b><small>' +
      e([f.d, f.pl, f.co].filter(Boolean).join(" · ")) +
      '</small></span><a class="tdb" href="#' +
      slug(f) +
      '">Visa festivalen</a><span></span></div>'
    );
  }
  /* Fler än 7 datum: de första 7 visas, resten bakom "Visa fler datum".
     Ett datum som öppnats via länk eller karta (VALD) syns alltid. */
  const MAXD = 7;
  let VALD = "";
  function visaDatum(s) {
    VALD = s;
    document.querySelectorAll(".td.dold [data-kal]").forEach((b) => {
      if (b.dataset.kal === s) b.closest(".td").classList.remove("dold");
    });
  }
  function merDatum(b) {
    const alla = b.previousElementSibling.classList.toggle("alla");
    b.setAttribute("aria-expanded", String(alla));
    b.textContent = alla ? "Visa färre datum" : "Visa fler datum";
    if (!alla) b.scrollIntoView({ block: "nearest" });
  }
  function tourList(T, a) {
    const FS = a ? bandFests(a) : [];
    if (!T && !FS.length) return "";
    const rows = (T || [])
      .map((y) => [y.i, tourTd(y), slug(y)])
      .concat(FS.map((f) => [f.i, festTd(f)]))
      .sort((p, q) => (p[0] < q[0] ? -1 : p[0] > q[0] ? 1 : 0));
    return rad(
      !T ? "Spelar även" : FS.length ? "Turné och " + (FS.length > 1 ? "festivaler" : "festival") : "Turnén",
      '<div class="tl">' +
        rows
          .map((r, n) => (n >= MAXD && r[2] !== VALD ? r[1].replace('class="td', 'class="td dold') : r[1]))
          .join("") +
        "</div>" +
        (rows.length > MAXD ? '<button type="button" class="mer" data-mer aria-expanded="false">Visa fler datum</button>' : ""),
    );
  }
  function tourTd(y) {
        const d = K.dt(y.i),
          st = K.status(y),
          pr = K.price(y),
          so = K.soldOut(y),
          km = NR.o && dist(y) != null ? kmTxt(dist(y)) : "";
        return (
          '<div class="td' +
          (so ? " so" : "") +
          '"><span class="tdd"><b>' +
          +y.i.slice(8) +
          "</b><i>" +
          K.MO[d.getMonth()] +
          '</i></span><span class="tdt"><b>' +
          e(y.c) +
          (K.isNew(y) ? ' <span class="ny">Ny</span>' : "") +
          "</b><small>" +
          e(y.v) + ' · <span class="vdl">' + e(K.WDL[d.getDay()]) + '</span><span class="vdk">' + e(K.WD[d.getDay()]) + "</span>" +
          (km ? " · " + e(km) : "") +
          (pr ? '<span class="tpr"> · ' + e(fast(pr)) + "</span>" : "") +
          (so || !st ? "" : " · " + e(st)) +
          '</small></span><a class="tdb" href="' +
          K.safe(y.u) +
          '" target="_blank" rel="noopener" aria-label="' +
          (so ? "Slutsålt" : "Biljetter") + ", " + e(y.c) + " " + +y.i.slice(8) + " " + K.MOL[d.getMonth()] +
          '">' +
          (so ? "Slutsålt" : "Biljetter") +
          '</a><button type="button" class="tdk" data-kal="' +
          slug(y) +
          '" title="Lägg i kalender" aria-label="Lägg i kalender, ' + e(y.c) + " " + +y.i.slice(8) + " " + K.MOL[d.getMonth()] + '">' +
          IC.cal +
          "</button></div>"
        );
  }
  /* Spellistor: färdig lista från Spotify (SP, hittas av uppdateringsskriptet). Ingen inloggning hos Spotify. */
  const SPOT =
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 0C5.4 0 0 5.4 0 12s5.4 12 12 12 12-5.4 12-12S18.66 0 12 0zm5.52 17.34c-.24.36-.66.48-1.02.24-2.82-1.74-6.36-2.1-10.56-1.14-.42.12-.78-.18-.9-.54-.12-.42.18-.78.54-.9 4.56-1.02 8.52-.6 11.64 1.32.42.18.48.66.3 1.02zm1.44-3.3c-.3.42-.84.6-1.26.3-3.24-1.98-8.16-2.58-11.94-1.38-.48.12-1.02-.12-1.14-.6-.12-.48.12-1.02.6-1.14C9.6 9.9 15 10.56 18.72 12.84c.36.18.54.78.24 1.2zm.12-3.36C15.24 8.4 8.82 8.16 5.16 9.3c-.6.18-1.2-.18-1.38-.72-.18-.6.18-1.2.72-1.38 4.26-1.26 11.28-1.02 15.72 1.62.54.3.72 1.02.42 1.56-.3.42-1.02.6-1.56.3z"/></svg>';
  const SPL0 = typeof SP != "undefined" ? SP : {};
  function fkey(x) {
    return x.n + "|" + x.i;
  }
  function myLists() {
    try {
      return JSON.parse(localStorage.getItem("spl") || "{}");
    } catch (er) {
      return {};
    }
  }
  function splBtn(x, k) {
    const p = SPL0[x.n];
    if (p && /^[0-9A-Za-z]{22}$/.test(p.id))
      return (
        '<a class="spl" href="https://open.spotify.com/playlist/' +
        p.id +
        '" target="_blank" rel="noopener" title="' +
        e(p.namn + (p.av ? " av " + p.av : "") + (p.latar ? ", " + p.latar + " låtar" : "")) +
        '">' +
        SPOT +
        "Spellista</a>"
      );
    const m = myLists()[fkey(x)];
    if (m && /^[0-9A-Za-z]{22}$/.test(m))
      return (
        '<a class="spl" href="https://open.spotify.com/playlist/' +
        m +
        '" target="_blank" rel="noopener">' +
        SPOT +
        "Din spellista</a>"
      );
    return "";
  }
  const NOAV = "Ingen info om biljettillgänglighet";
  /* Direktlänk till biljettköp för festivaler: handskriven TK (verktyg/biljettlankar.json), annars länken i datan om den ser ut som en biljettsida */
  function fbuy(x) {
    if (!x || !x.n) return "";
    const t = typeof TK != "undefined" && TK[x.n],
      u = K.safe(x.u);
    if (t) return K.safe(t);
    return u != "#" &&
      /ticket|billet|biljett|bilet|tickster|eventim|spelning\.se\/konsert/i.test(u) &&
      !/ticketmaster\.[a-z.]+\/musik\//.test(u)
      ? u
      : "";
  }
  /* Samma biljettblock för alla festivaler: pris, biljettyper, tillgänglighet och en huvudknapp */
  function tkParse(x, pr) {
    const o = { price: "", types: "", tm: false };
    if (!x || !x.n) return o;
    const keep = [];
    String(pr || "")
      .split(/(?<=\.)\s+/)
      .filter(Boolean)
      .forEach((q) => {
        const m = q.match(/^Biljettyper:\s*(.*?)\.?$/i);
        if (m) o.types = m[1];
        else if (/ticketmaster/i.test(q) && /^(pris(er)?\b|köp(s)?\b)/i.test(q)) o.tm = true;
        else keep.push(q);
      });
    o.price = keep.join(" ");
    return o;
  }
  function tkBtn(x) {
    const fb = fbuy(x);
    if (fb) return { u: fb, t: K.biljetter(K.price(x), K.status(x)).stangt ? "Till biljettsidan" : "Köp biljett" };
    const q = tkParse(x, K.price(x));
    if (q.tm) {
      const tld = { Danmark: "dk", Norge: "no", Sverige: "se", Finland: "fi", Tyskland: "de" }[x.co] || "com";
      return {
        u: "https://www.ticketmaster." + tld + "/search?q=" + encodeURIComponent(x.n),
        t: "Biljetter hos Ticketmaster",
      };
    }
    return { u: K.safe(W[x.n] || x.u), t: "Till festivalen" };
  }
  function tkRow(st, pr, x) {
    const q = x && x.n ? tkParse(x, pr) : { price: pr, types: "" };
    /* Festivaler med namngivna biljettyper: en kort rad per typ. Ett ensamt pris ("från 450 SEK") visas stort som förut. */
    const o = x && x.n ? K.biljetter(q.price, st) : null;
    if (o && o.rader.length && (o.rader[1] || o.rader[0].n)) {
      const ingen = !o.st && !o.rader.some((r) => /slutsål|lottning|släpps|finns/i.test(r.s));
      return (
        '<div class="prs lst">' +
        K.biljettrader(o) +
        (o.st || ingen ? '<small class="av' + (ingen ? " no" : "") + '">' + e(o.st || NOAV) + "</small>" : "") +
        "</div>"
      );
    }
    return (
      '<div class="prs"><b class="tkp' + (q.price ? (q.price.length > 24 ? " l" : "") : " no") + '">' +
      e(fast(q.price) || "Pris saknas") +
      "</b>" +
      (q.types ? '<small class="av">Biljettyper: ' + e(q.types) + "</small>" : "") +
      '<small class="av' + (st ? "" : " no") + '">' + e(st || NOAV) + "</small></div>"
    );
  }
  /* Detaljpanelens delar: fakta (genre, när, var, förband) och rader med rubrik. Tomma rader visas inte. */
  /* belopp bryts inte mitt i: "3 998 kr" */
  const fast = (t) => String(t || "").replace(/(\d) (?=\d{3}\b|kr\b|SEK|NOK|DKK|EUR|PLN|€|£)/g, "$1\u00a0");
  const stor = (t) => t.charAt(0).toUpperCase() + t.slice(1);
  function fakta(genre, nar, var_, med) {
    return (
      '<div class="fk">' +
      (genre ? '<div class="fkg">' + genre + "</div>" : "") +
      '<div class="fkn">' + nar + '</div><div class="fkv">' + var_ + "</div>" +
      (med ? '<div class="fkm">' + med + "</div>" : "") +
      "</div>"
    );
  }
  function rad(rubrik, inne) {
    return inne ? '<div class="rd"><h3 class="rdt">' + rubrik + '</h3><div class="rdi">' + inne + "</div></div>" : "";
  }
  function row(x, k) {
    const f = !!x.n,
      img = K.pic(x),
      nm = K.name(x),
      d = K.dt(x.i),
      day = K.dayTxt(x),
      st = K.status(x),
      pr = K.price(x),
      so = K.soldOut(x),
      rg = f && String(x.d).match(/^\s*(\d+)\s*[–-]\s*(\d+)/),
      wdr = rg
        ? K.WD[d.getDay()] + "–" + K.WD[new Date(d.getFullYear(), d.getMonth(), +rg[2]).getDay()]
        : K.WD[d.getDay()];
    const ls0 = f ? "" : lisShort(x),
      lsS = ls0 ? '<span class="lis">' + e(ls0) + "</span>" : "";
    const T = x._t,
      tb = T ? '<span class="tur">Turné · ' + T.length + " datum</span>" : "";
    const line = T
      ? tb + lsS
      : so
        ? '<span class="st">' + e(st) + "</span>" + lsS
        : f
          ? '<span class="st g">' +
            (x.b.length ? x.b.length + " band" : "Line-up ej släppt") +
            (st ? " · " + e(st) : "") +
            "</span>"
          : st || pr
            ? '<span class="st g">' + e(st || pr) + "</span>" + lsS
            : lsS;
    let info = "",
      pris = "";
    if (f) {
      pris = tkRow(st, pr, x);
      info =
        fakta("", e(x.d), e(x.pl + ", " + x.co), x.b.length ? x.b.length + " bokade band" : "Line-up ej släppt än") +
        "@KNAPPAR@" +
        rad("Om festivalen", fdesc(x) + omRad(x.n, true) + wpRow(x.n, true)) +
        rad("Största namnen", topRad(x)) +
        (x.b.length ? rad("Bokade band", '<div class="sg" translate="no" id="sg' + k + '">' + bands(x, k, false) + "</div>") : "");
    } else {
      const t = pick(TT, x.a) || [],
        ls = K.listeners(x),
        slut = T && K.dt(T[T.length - 1].i),
        dag = (q) => q.getDate() + " " + K.MOL[q.getMonth()];
      pris = T ? "" : tkRow(st, pr);
      info =
        fakta(
          [pick(GN, x.a), K.land(x)].filter(Boolean).map(e).join(" · "),
          T
            ? (d.getFullYear() != slut.getFullYear()
                ? dag(d) + " " + d.getFullYear() + " – "
                : d.getMonth() != slut.getMonth()
                  ? dag(d) + " – "
                  : d.getDate() != slut.getDate()
                    ? d.getDate() + "–"
                    : "") + dag(slut) + " " + slut.getFullYear()
            : stor(K.WDL[d.getDay()]) + " " + dag(d) + " " + d.getFullYear(),
          T
            ? "Turné med " + T.length + " datum i " + [...new Set(T.map((y) => y.co))].map(e).join(", ").replace(/, ([^,]*)$/, " och $1")
            : '<span translate="no">' + e(x.v + ", " + x.c + ", " + x.co) + "</span>",
          x.s && !T ? 'Med <span translate="no">' + supLinks(x.s) + "</span>" : "",
        ) +
        "@KNAPPAR@" +
        tourList(T, x.a) +
        rad(
          "Om bandet",
          omRad(x.a) +
            wpRow(
              x.a,
              false,
              pick(GN, x.a),
              K.land(x),
              ls ? e(ls.replace(/^Cirka /, "")) + (K.fans(x) && !LS[x.a] ? " (reservsiffra, Spotifys egen siffra saknas)" : "") : "",
            ),
        ) +
        rad(
          "Mest spelade låtar",
          t.length
            ? '<div class="lnk" translate="no">' +
                t
                  .slice(0, 3)
                  .map(
                    (n) =>
                      '<a href="' +
                      K.song(x.a, n) +
                      '" target="_blank" rel="noopener" class="spa" title="Spela ' +
                      e(n) +
                      ' på Spotify">' +
                      SPOT +
                      e(n) +
                      "</a>",
                  )
                  .join("") +
                "</div>"
            : "",
        ) +
        rad("Liknande artister", similar(x));
    }
    const knappar =
      '<div class="btns' + (T ? " t" : "") + '">' +
      (T
        ? ""
        : '<a class="go" href="' +
          K.safe(f ? tkBtn(x).u : x.u) +
          '" target="_blank" rel="noopener">' +
          IC.tk +
          (f ? tkBtn(x).t : "Biljetter") +
          "</a>") +
      pris +
      '<div class="akt">' +
      (f ? "" : '<a class="spl" href="' + K.sp(x.a) + '" target="_blank" rel="noopener">' + SPOT + "Spotify</a>") +
      (f && W[x.n] && K.safe(W[x.n]) != K.safe(tkBtn(x).u)
        ? '<a href="' +
          K.safe(W[x.n]) +
          '" target="_blank" rel="noopener">' +
          IC.globe +
          "Besök festivalsidan</a>"
        : "") +
      (f ? splBtn(x, k) : "") +
      '<button data-s="' +
      k +
      '">' +
      IC.share +
      "Dela</button>" +
      (T ? "" : '<button data-kal="' + slug(x) + '">' + IC.cal + '<span><span class="kll">Lägg i </span>kalender</span></button>') +
      (f
        ? ""
        : '<button class="fv' +
          (K.fav(x.a) ? " on" : "") +
          '" aria-pressed="' +
          !!K.fav(x.a) +
          '" data-a="' +
          e(x.a) +
          '">' +
          STAR +
          " Favorit" +
          "</button>") +
      "</div></div>";
    return (
      '<div class="r" role="button" tabindex="0" data-o="' +
      k +
      '" aria-expanded="false"><div class="d' +
      (day.length > 3 ? " w" : "") +
      '"><span class="dm">' +
      e(K.MO[d.getMonth()]) +
      "</span><b>" +
      e(day) +
      "</b><i>" +
      wdr +
      '</i></div><div class="th' +
      (img ? "" : " ph0") +
      '" data-i="' +
      e(K.ini(nm)) +
      '" style="--h:' +
      K.hue(nm) +
      '">' +
      (img ? K.thi(img, 1, nm) : e(K.ini(nm))) +
      '</div><div><div class="nm"><span>' +
      e(nm) +
      "</span>" +
      (K.isNew(x) ? '<span class="ny">Ny</span>' : "") +
      (f ? "" : '<span class="fst' + (K.fav(x.a) ? " on" : "") + '" data-fa="' + e(x.a) + '" title="Favorit">' + STAR + "</span>") +
      '</div><div class="pl">' +
      IC.pin +
      (T ? '<span class="tn">' + T.length + " datum ·</span>" : "") +
      '<span style="overflow:hidden;text-overflow:ellipsis">' +
      e(T ? [...new Set(T.map(K.city))].join(", ") : K.place(x)) +
      "</span>" +
      (NR.o && x._km != null ? '<span class="km">· ' + kmTxt(x._km) + "</span>" : "") +
      "</div>" +
      (line ? '<div class="rl' + (!T && st ? " vik" : "") + '">' + line + "</div>" : "") +
      '</div><span class="ch">›</span></div>' +
      '<div class="x" id="x' +
      k +
      '" hidden>' +
      info.replace("@KNAPPAR@", () => knappar) +
      "</div>"
    );
  }
  const COL = new Set();
  const EMPTY =
    '<div class="dem">' +
    IC.cal +
    "<b>Välj en spelning</b><span>Klicka på en spelning i listan för att se detaljer, band och biljetter.</span></div>";
  /* Filtervalen i adressen, så att en vy kan bokmärkas och delas. Nära mig sparas bara i webbläsaren, så att positionen aldrig följer med en delad länk. */
  const URLK = ["visa", "fav", "q", "land", "stad", "genre", "fran", "till", "ny", "ejslut"];
  function urlRead() {
    const p = new URLSearchParams(location.search);
    const dat = (v) => (/^\d{4}-\d\d-\d\d$/.test(v || "") ? v : "");
    S.mode = p.get("visa") == "festivaler" ? "f" : "c";
    S.fav = p.get("fav") == "1";
    S.q = p.get("q") || "";
    $("q").value = S.q;
    S.co = p.get("land") || "";
    S.ci = p.getAll("stad");
    S.ge = p.getAll("genre");
    S.from = dat(p.get("fran"));
    S.to = dat(p.get("till"));
    S.ny = p.get("ny") == "1";
    S.free = p.get("ejslut") == "1";
  }
  const filterNyckel = () => JSON.stringify([S.mode, S.fav, S.q.trim(), S.co, S.ci, S.ge, S.from, S.to, S.ny, S.free]);
  function urlWrite() {
    if (ATER || BACKAR) return;
    const p = new URLSearchParams(location.search);
    URLK.forEach((k) => p.delete(k));
    if (S.mode == "f") p.set("visa", "festivaler");
    if (S.fav) p.set("fav", "1");
    if (S.q.trim()) p.set("q", S.q.trim());
    if (S.co) p.set("land", S.co);
    S.ci.forEach((v) => p.append("stad", v));
    S.ge.forEach((v) => p.append("genre", v));
    if (S.from) p.set("fran", S.from);
    if (S.to) p.set("till", S.to);
    if (S.ny) p.set("ny", "1");
    if (S.free) p.set("ejslut", "1");
    const s = p.toString(),
      h = oppen(),
      u = location.pathname + (s ? "?" + s : "") + (h ? "#" + h : "");
    const st = history.state && history.state.rk ? history.state : null,
      nu = location.pathname + location.search + location.hash,
      filtrerat = (q) => /[?&](q|land|stad|genre|fran|till|ny|ejslut)=/.test(q);
    /* Första filtret eller början på en sökning blir ett steg, inte varje tecken eller val därefter */
    const ny = st && (NYTT ? u != nu || st.m != mapOn : !ISTEG && !filtrerat(location.search) && filtrerat("?" + s));
    if (st && !ny && !ISTEG && u != nu && u === st.fr) {
      BACKAR = true;
      history.back();
      setTimeout(() => (BACKAR = false), 1000);
      return;
    }
    const l = lage();
    if (ny) l.fr = nu;
    try {
      history[ny ? "pushState" : "replaceState"](l, "", u);
      if (ny) NYTT = false;
    } catch (er) {}
  }
  function draw() {
    rita();
    urlWrite();
  }
  function rita() {
    cur = L();
    const tot = cur.reduce((n, x) => n + (x._t ? x._t.length : 1), 0);
    $("cnt").textContent =
      $("act").children.length || $("q").value.trim()
        ? tot +
          (S.mode == "f" ? " festivaler" : " konserter") +
          (S.fav ? " av dina favoriter" : "") +
          (S.approx && tot ? " med liknande stavning" : "")
        : "";
    drawMap();
    if (!cur.length) {
      $("dt").innerHTML = "";
      SELX = null;
      $("out").innerHTML =
        '<div class="empty">' +
        (S.fav
          ? "Du har inga favoriter med spelningar ännu. Tryck på Favorit i en konsert."
          : "Inga träffar. Prova att ta bort ett filter.") +
        "</div>";
      return;
    }
    let h = "",
      k = 0;
    (NR.o && NR.sort ? groupKm(cur.slice(0, shown)) : K.groupMonth(cur.slice(0, shown))).forEach((g) => {
      const gk = g.k || g.label,
        c = COL.has(gk),
        /* hela månadens antal, även det som ligger bakom "Visa fler" */
        antal = g.k ? cur.filter((x) => x.i.slice(0, 7) == g.k).length : g.L.length;
      h +=
        '<h3 class="mh" role="button" tabindex="0" data-mk="' +
        e(gk) +
        '" aria-expanded="' +
        !c +
        '"><span class="mt">' +
        (g.k ? stor(K.MOL[+g.k.slice(5) - 1]) + " <i>" + g.y + "</i>" : e(g.label)) +
        '</span><span class="mr">' +
        antal +
        " " +
        (S.mode == "f"
          ? antal == 1
            ? "festival"
            : "festivaler"
          : antal == 1
            ? "spelning"
            : "spelningar") +
        IC.chev +
        '</span></h3><div class="mg' +
        (c ? " c" : "") +
        '">';
      g.L.forEach((x) => {
        h += row(x, k++);
      });
      h += "</div>";
    });
    if (cur.length > shown)
      h += '<button class="more" id="more">Visa fler (' + (cur.length - shown) + ")</button>";
    $("out").innerHTML = h;
    if ($("more"))
      $("more").onclick = () => {
        shown += 100;
        draw();
      };
    if (DESK()) {
      const k = SELX ? idx(SELX) : -1;
      if (k > -1) choose(k);
      else {
        SELX = null;
        $("dt").innerHTML = dtEmpty();
      }
    } else $("dt").innerHTML = "";
  }

  /* Karta (Leaflet laddas först när kartan öppnas) */
  let mapOn = false,
    MAP = null,
    ML = null,
    TL = null,
    lastFit = "",
    LL = null;
  const dark = () => true;
  function tiles() {
    if (!MAP) return;
    $("map").classList.toggle("mdk", dark());
    if (TL) return;
    TL = LL.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18,
      attribution:
        '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>',
    }).addTo(MAP);
  }
  function loadLeaflet(cb) {
    if (LL) return cb();
    const c = document.createElement("link");
    c.rel = "stylesheet";
    c.href = "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css";
    document.head.appendChild(c);
    const s = document.createElement("script");
    s.src = "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js";
    s.onload = () => {
      LL = window.L;
      cb();
    };
    s.onerror = () => {
      toast("Kartan kunde inte laddas. Kolla nätet och försök igen.");
      setView(false);
    };
    document.head.appendChild(s);
  }
  let SAVEV = null;
  function setView(m) {
    if (!m && mapOn && MAP) SAVEV = { c: MAP.getCenter(), z: MAP.getZoom() };
    mapOn = m;
    document.body.classList.toggle("mapon", m);
    $("map").classList.toggle("on", m);
    $("vl").classList.toggle("on", !m);
    $("vm").classList.toggle("on", m);
    $("vl").setAttribute("aria-pressed", !m);
    $("vm").setAttribute("aria-pressed", m);
    if (m) {
      if (!DESK()) {
        const y =
          $("map").getBoundingClientRect().top + scrollY - $("srchb").offsetHeight - $("cntw").offsetHeight - 6;
        scrollTo({ top: y, behavior: "smooth" });
      }
      loadLeaflet(() => {
        drawMap();
        if (SAVEV && MAP)
          setTimeout(() => {
            MAP.invalidateSize();
            if (SAVEV) MAP.setView(SAVEV.c, SAVEV.z, { animate: false });
          }, 90);
      });
    }
  }
  $("vl").onclick = () => steg(() => setView(false));
  $("vm").onclick = () => steg(() => setView(true));
  function spots(x) {
    if (x.n && FC[x.n]) return FC[x.n].map((p) => [p[0], p[1], p[2] || K.city(x)]);
    const vp = x.v && typeof VP != "undefined" ? VP[x.v + "|" + x.c] : null;
    if (vp) return [[vp[0], vp[1], x.v + ", " + K.city(x)]];
    const p = where(x);
    return p ? [[p[0], p[1], K.city(x)]] : [];
  }
  let GR = [];
  function popHtml(g, f) {
    const n = g.L.length,
      km = NR.o ? kmTxt(hav(NR.o.p, g.p)) + " bort" : "";
    const sz = MAP.getSize(),
      W = Math.min(sz.x - 36, 460),
      H = Math.max(180, Math.round(sz.y * 0.72) - 70);
    return (
      '<div class="kp" style="width:' +
      W +
      'px"><div class="kp-h"><b>' +
      e(g.p[2]) +
      "</b><span>" +
      n +
      (f ? (n == 1 ? " festival" : " festivaler") : n == 1 ? " konsert" : " konserter") +
      (km ? " · " + km : "") +
      '</span></div><div class="kp-l" style="max-height:' +
      H +
      'px">' +
      g.L.slice()
        .sort((p, q) => (p[1].i < q[1].i ? -1 : p[1].i > q[1].i ? 1 : 0))
        .map(([k, x]) => {
          const d = K.dt(x.i),
            nm = K.name(x),
            im = K.pic(x);
          return (
            '<button class="kp-i" data-g="' +
            k +
            '" data-d="' +
            slug(x) +
            '"><span class="kp-d"><b>' +
            e(K.dayTxt(x)) +
            "</b><i>" +
            K.MO[d.getMonth()] +
            '</i></span><span class="kp-p' +
            (im ? "" : " ph0") +
            '" data-i="' +
            e(K.ini(nm)) +
            '" style="--h:' +
            K.hue(nm) +
            (im ? ";background-image:url(" + im + ")" : "") +
            '">' +
            (im ? "" : e(K.ini(nm))) +
            '</span><span class="kp-t"><b>' +
            e(nm) +
            "</b><small>" +
            e(f ? x.d : x.v) +
            "</small></span><span>›</span></button>"
          );
        })
        .join("") +
      "</div></div>"
    );
  }
  /* Inzoomad karta: en plats visas med bild och namn på det största bandet (festivalen med flest band).
     Utzoomad, eller när flera platser ligger tätt, visas bara antalet. */
  const FOTOZ = 7;
  function bildnal(ks, fav, f) {
    const B = ks
        .map((q) => q[1])
        .sort((p, q) => (f ? (q.b || []).length - (p.b || []).length : lsn(q.a) - lsn(p.a))),
      x = B.find((y) => K.pic(y)) || B[0],
      u = K.pic(x),
      nm = K.name(x);
    return (
      '<div class="bn1' +
      (fav ? " fv" : "") +
      '"><i' +
      bgs(u) +
      ">" +
      (u ? "" : e(K.ini(nm))) +
      "</i>" +
      (ks.length > 1 ? "<b>" + ks.length + "</b>" : "") +
      '<span translate="no">' +
      e(nm) +
      "</span></div>"
    );
  }
  function paint() {
    if (!MAP) return;
    ML.clearLayers();
    const f = S.mode == "f",
      z = MAP.getZoom(),
      CL = [];
    const kl = $("kl"),
      arFav = (x) => (x.n ? (x.b || []).some(K.fav) : K.fav(x.a));
    if (kl)
      kl.innerHTML =
        "<span>Siffran är antalet " +
        (f ? "festivaler" : "konserter") +
        (z < FOTOZ ? ". Zooma in för att se " + (f ? "vilka" : "banden") : "") +
        ".</span>" +
        (GR.some((g) => g.L.some(([k, x]) => arFav(x))) ? '<span><i class="pv"></i>Favorit</span>' : "");
    GR.slice()
      .sort((a, b) => b.L.length - a.L.length)
      .forEach((g) => {
        const pt = MAP.project([g.p[0], g.p[1]], z),
          c = CL.find((c) => c.pt.distanceTo(pt) < (z < FOTOZ ? 50 : 64));
        if (c) c.G.push(g);
        else CL.push({ pt: pt, G: [g] });
      });
    CL.forEach((c) => {
      const n = c.G.reduce((s, g) => s + g.L.length, 0),
        sz = Math.round(Math.min(28 + Math.sqrt(n) * 5, 54)),
        ks = [].concat(...c.G.map((g) => g.L)),
        hasFav = ks.some(([k, x]) => arFav(x)),
        many = c.G.length > 1,
        foto = !many && z >= FOTOZ,
        g0 = c.G[0];
      const m = LL.marker([g0.p[0], g0.p[1]], {
        title: many ? c.G.map((g) => g.p[2]).join(", ") : g0.p[2],
        icon: LL.divIcon({
          className: "",
          html: foto
            ? bildnal(ks, hasFav, f)
            : '<div class="mk' + (hasFav ? " fv" : "") + (many ? " cl" : "") + '"><span>' + n + "</span></div>",
          iconSize: foto ? [50, 50] : [sz, sz],
          iconAnchor: foto ? [25, 58] : many ? [sz / 2, sz / 2] : [sz / 2, Math.round(sz * 1.2)],
          popupAnchor: foto ? [0, -52] : [0, 0],
        }),
        riseOnHover: true,
      }).addTo(ML);
      if (many && z < 11)
        m.on("click", () =>
          MAP.fitBounds(
            c.G.map((g) => [g.p[0], g.p[1]]),
            { padding: [50, 50], maxZoom: Math.max(z + 2, 11) },
          ),
        );
      else
        m.bindPopup(
          many
            ? popHtml({ p: [g0.p[0], g0.p[1], c.G.map((g) => g.p[2]).join(", ")], L: ks }, f)
            : popHtml(g0, f),
          {
            maxWidth: 500,
            minWidth: 220,
            autoPanPaddingTopLeft: [12, 12],
            autoPanPaddingBottomRight: [12, 12],
          },
        );
    });
    if (NR.o) {
      LL.marker(NR.o.p, {
        icon: LL.divIcon({ className: "", html: '<div class="me"></div>', iconSize: [18, 18] }),
        interactive: false,
        zIndexOffset: 1000,
      }).addTo(ML);
      if (NR.r)
        LL.circle(NR.o.p, {
          radius: NR.r * 1000,
          color: "#1a73e8",
          weight: 1.5,
          fillOpacity: 0.06,
          interactive: false,
        }).addTo(ML);
    }
  }
  function drawMap() {
    if (!mapOn || !LL) return;
    if (!MAP) {
      MAP = LL.map("map", { zoomControl: true, attributionControl: true, tap: true }).setView([58, 14], 5);
      MAP.attributionControl.setPrefix(false);
      tiles();
      ML = LL.layerGroup().addTo(MAP);
      matchMedia("(prefers-color-scheme: dark)").addEventListener("change", tiles);
      const Ctl = LL.Control.extend({
        options: { position: "topright" },
        onAdd() {
          const d = LL.DomUtil.create("div", "leaflet-bar kc");
          d.innerHTML =
            '<a href="#" role="button" data-c="all" title="Visa alla spelningar" aria-label="Visa alla spelningar"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 4l4 0l0 4" /> <path d="M14 10l6 -6" /> <path d="M8 20l-4 0l0 -4" /> <path d="M4 20l6 -6" /> <path d="M16 20l4 0l0 -4" /> <path d="M14 14l6 6" /> <path d="M8 4l-4 0l0 4" /> <path d="M4 4l6 6" /></svg></a><a href="#" role="button" data-c="me" title="Visa spelningar nära mig" aria-label="Nära mig"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="12" cy="12" r="3.5"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/></svg></a>';
          LL.DomEvent.disableClickPropagation(d);
          d.onclick = (ev) => {
            const a = ev.target.closest("a");
            if (!a) return;
            ev.preventDefault();
            if (a.dataset.c == "all") {
              const q = GR.map((g) => [g.p[0], g.p[1]]);
              if (q.length) MAP.fitBounds(q, { padding: [36, 36], maxZoom: 12 });
            } else $("nb").click();
          };
          return d;
        },
      });
      new Ctl().addTo(MAP);
      const Lg = LL.Control.extend({
        options: { position: "bottomleft" },
        onAdd() {
          const d = LL.DomUtil.create("div", "kl");
          d.id = "kl";
          return d;
        },
      });
      new Lg().addTo(MAP);
      MAP.on("zoomend", paint);
      MAP.on("popupclose", () => $("map").classList.remove("pop"));
      MAP.on("popupopen", (ev) => {
        $("map").classList.add("pop");
        ev.popup.getElement().onclick = (e2) => {
          const b = e2.target.closest("[data-g]");
          if (b) {
            MAP.closePopup();
            visaDatum(b.dataset.d);
            showRow(+b.dataset.g);
          }
        };
      });
    }
    const G = {};
    cur.forEach((h, k) =>
      (h._t || [h]).forEach((x) =>
        spots(x).forEach((p) => {
          const key = p[0] + "," + p[1];
          (G[key] = G[key] || { p: p, L: [] }).L.push([k, x]);
        }),
      ),
    );
    GR = Object.values(G);
    paint();
    const pts = GR.map((g) => [g.p[0], g.p[1]]);
    const key = S.mode + "|" + cur.length + "|" + (NR.o ? NR.o.p + NR.r : "");
    setTimeout(() => {
      MAP.invalidateSize();
      if (key == lastFit) return;
      lastFit = key;
      SAVEV = null;
      if (NR.o && NR.r) MAP.fitBounds(LL.latLng(NR.o.p).toBounds(NR.r * 2000), { padding: [20, 20] });
      else if (pts.length)
        MAP.fitBounds(NR.o ? pts.concat([NR.o.p]) : pts, { padding: [36, 36], maxZoom: 12 });
    }, 60);
  }
  function go() {
    $("bk").hidden = true;
    shown = 80;
    $("mc").className = S.mode == "c" && !S.fav ? "on" : "";
    $("mf").className = S.mode == "f" ? "on" : "";
    $("mfav").className = S.fav ? "on" : "";
    actives();
    draw();
    tabs();
    qxv();
  }
  const top = () => {
    scrollTo(0, 0);
    $("out").scrollTop = 0;
  };
  /* Dator: lista till vänster, detaljvy till höger. Mobil: korten viks ut i listan som förut. */
  const DESK = () => matchMedia("(min-width:1000px)").matches;
  let SELX = null;
  function dhead(x) {
    const nm = K.name(x),
      img = K.pic(x);
    const bg =
      (K.isNew(x) ? '<span class="ny">Ny</span>' : "") +
      ((x._t ? x._t.every((y) => K.soldOut(y)) : K.soldOut(x)) ? '<span class="bg2 s">Slutsålt</span>' : "");
    return (
      '<div class="dh">' +
      (img
        ? '<img class="dimg" src="' + e(img) + '" alt="" width="132" height="132" decoding="async">'
        : '<div class="dimg ph0" data-i="' + e(K.ini(nm)) + '" style="--h:' + K.hue(nm) + '">' + e(K.ini(nm)) + "</div>") +
      '<div><div class="ttl"><h2 translate="no">' +
      e(nm) +
      (bg ? ' <span class="bgs">' + bg + "</span>" : "") +
      "</h2>" +
      '</div>' +
      "</div></div>"
    );
  }
  function choose(k) {
    const x = cur[k],
      src = $("x" + k);
    if (!x || !src) return;
    SELX = x;
    document.querySelectorAll(".r.on").forEach((r) => {
      r.classList.remove("on");
      r.setAttribute("aria-expanded", "false");
    });
    const r = document.querySelector('.r[data-o="' + k + '"]');
    if (r) {
      r.classList.add("on");
      r.setAttribute("aria-expanded", "true");
    }
    $("dt").innerHTML = dhead(x) + '<div class="db">' + src.innerHTML.replace(/ id="sg\d+"/g, "") + "</div>";
    passaBand();
    /* Genre, datum, plats och förband hör ihop med namnet: flyttas upp i rubriken */
    const hb = $("dt").querySelector(".db .fk"),
      hd = $("dt").querySelector(".dh > div:last-child");
    if (hb && hd) hd.appendChild(hb);
    const tb = $("dt").querySelector(".db .btns.t");
    if (tb && hd) hd.appendChild(tb);
    $("dt").scrollTop = 0;
    omFill($("dt"));
    anim($("dt"));
    tabs();
    if (DESK() && typeof mapOn !== "undefined" && mapOn && MAP) {
      const p = spots(x)[0];
      if (p) MAP.flyTo([p[0], p[1]], Math.max(MAP.getZoom(), 12), { duration: 0.6 });
    }
  }
  /* Bakåtknappen: varje öppnad spelning, flik, filtrering och karta blir ett eget steg i webbläsarens historik.
     Adressen bär filter (?…) och öppen spelning (#slug); history.state bär det som inte syns i adressen
     (rullning, antal visade rader, karta, och fr = adressen före). steg() lägger till ett steg, allt annat
     uppdaterar det nuvarande. Tas ett steg tillbaka för hand (kortet stängs, sökningen rensas) backar historiken
     också, så att bakåtknappen inte får ett tomt steg. */
  let NYTT = false, // nästa urlWrite blir ett nytt steg
    ISTEG = false, // inne i steg() eller i sidans start
    ATER = false, // ett sparat läge återställs
    BACKAR = false, // väntar på history.back()
    skT;
  const datumI = (x) => ((x._t || [x]).some((y) => slug(y) == VALD) ? VALD : slug(x));
  /* mobil: det senast öppnade kortet */
  const oppet = () =>
    [...document.querySelectorAll("#out .x:not([hidden])")].sort((p, q) => (+q.dataset.ot || 0) - (+p.dataset.ot || 0))[0];
  function oppen() {
    if (DESK()) return SELX ? datumI(SELX) : "";
    const x = oppet();
    return x && cur[+x.id.slice(1)] ? datumI(cur[+x.id.slice(1)]) : "";
  }
  const lage = () => ({
    rk: 1,
    fr: history.state && history.state.rk ? history.state.fr : null,
    y: scrollY,
    o: $("out").scrollTop,
    d: $("dt").scrollTop,
    n: shown,
    m: mapOn,
    b: !$("bk").hidden,
  });
  function sparaLage() {
    clearTimeout(skT);
    if (ATER || BACKAR || !history.state || !history.state.rk) return;
    try {
      history.replaceState(lage(), "");
    } catch (er) {}
  }
  function steg(fn) {
    if (ISTEG || ATER) return fn();
    sparaLage();
    ISTEG = NYTT = true;
    try {
      fn();
      urlWrite();
    } finally {
      ISTEG = NYTT = false;
    }
  }
  function utanSteg(fn) {
    ISTEG = true;
    try {
      fn();
    } finally {
      ISTEG = false;
    }
    urlWrite();
  }
  function aterstall(start) {
    const st = history.state,
      h = hashSlug(location.hash);
    clearTimeout(skT);
    ATER = true;
    try {
      const fore = filterNyckel();
      urlRead();
      if (start || fore != filterNyckel()) {
        SELX = null;
        go();
      }
      if (shown != st.n) {
        shown = st.n;
        draw();
      }
      const x = h && (F.find((y) => slug(y) == h) || C.find((y) => slug(y) == h)),
        k = x ? idx(x) : -1;
      visaDatum(x ? h : "");
      if (k < 0) stangAlla();
      else if (DESK()) {
        if (SELX !== cur[k]) choose(k);
      } else {
        const sist = oppet();
        if (sist && sist.id != "x" + k) fold(sist);
        if ($("x" + k) && $("x" + k).hidden) document.querySelector('.r[data-o="' + k + '"]').click();
        if ($("x" + k)) $("x" + k).dataset.ot = ++OT;
      }
      if (st.m != mapOn) setView(st.m);
      $("bk").hidden = !st.b;
    } finally {
      ATER = false;
    }
    const rulla = () => {
      scrollTo({ top: st.y, behavior: "instant" });
      $("out").scrollTop = st.o;
      $("dt").scrollTop = st.d;
    };
    rulla();
    requestAnimationFrame(() => {
      rulla();
      urlWrite();
    });
  }
  if ("scrollRestoration" in history) history.scrollRestoration = "manual";
  addEventListener("popstate", () => {
    const tyst = BACKAR;
    BACKAR = false;
    if (tyst) urlWrite();
    else if (history.state && history.state.rk) aterstall();
  });
  /* En adress som skrivs in för hand med ny #slug saknar sparat läge */
  addEventListener("hashchange", () => {
    if (!history.state || !history.state.rk) utanSteg(() => openLink(hashSlug(location.hash)));
  });
  const sparaSnart = () => {
    clearTimeout(skT);
    skT = setTimeout(sparaLage, 350);
  };
  addEventListener("scroll", sparaSnart, { passive: true, capture: true });
  addEventListener("pagehide", sparaLage);
  /* Länkar till en annan spelning på sidan (liknande artister, festivaler, kartans rutor) */
  document.addEventListener("click", (ev) => {
    const a = ev.target.closest && ev.target.closest('a[href^="#"]');
    if (!a || ev.defaultPrevented || ev.button || ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.altKey) return;
    const h = hashSlug(a.getAttribute("href"));
    if (!h) return;
    ev.preventDefault();
    steg(() => openLink(h));
  });
  $("dt").onclick = (ev) => {
    const b = ev.target.closest("button");
    if (!b) return;
    const x = SELX;
    if (!x) return;
    if (b.dataset.a != null) {
      const on = K.togFav(b.dataset.a);
      favStars(b.dataset.a, on);
      b.className = "fv" + (on ? " on" : "");
      b.setAttribute("aria-pressed", String(!!on));
      b.innerHTML = STAR + " Favorit";
    } else if (b.dataset.kal != null) calX(b.dataset.kal, b);
    else if (b.dataset.mer != null) merDatum(b);
    else if (b.dataset.s != null) shareX(x, b);
    else if (b.dataset.all != null) {
      const k = cur.indexOf(x);
      b.parentNode.innerHTML = bands(x, k, b.dataset.open != "1");
      passaBand();
    }
  };
  matchMedia("(min-width:1000px)").addEventListener("change", () => draw());
  /* Från 1200 px: allt i en rad i den klibbiga raden (logga, sök med filter, flikar, ikoner för favoriter, nära mig och info).
     Under 1200 px ligger delarna som förut: logga och flikar i toppen, infoband, sökrad. */
  function placeNav() {
    const d = matchMedia("(min-width:1200px)").matches,
      b = $("srchb"),
      hd = document.querySelector("header"),
      info = document.querySelector(".info"),
      nav = $("mc").parentNode,
      brand = document.querySelector(".brand") || b.querySelector(".brand"),
      lab = b.querySelector("label");
    if (!b || !hd || !info || !brand) return;
    if (d) {
      if (brand.parentNode !== b) b.prepend(brand);
      lab.after(nav);
      if (nav.parentNode !== b) b.appendChild(nav);
      lab.after(nav);
      lab.appendChild($("fb"));
      nav.after($("mfav"));
      $("mfav").after($("nb"));
      $("nb").after($("src"));
      const body = $("src").querySelector(".srcb");
      if ($("upd") && !body.contains($("upd"))) body.prepend($("upd"));
    } else if (brand.parentNode === b) {
      hd.prepend(brand);
      hd.appendChild(nav);
      nav.appendChild($("mfav"));
      lab.after($("fb"), $("nb"));
      info.appendChild($("src"));
      info.insertBefore($("upd"), $("src"));
    }
    if (d !== !!placeNav.d) {
      placeNav.d = d;
      dispatchEvent(new Event("resize"));
    }
  }
  /* Info-rutan (källor) stängs vid klick utanför och med Esc */
  document.addEventListener("click", (ev) => {
    const d = $("src");
    if (d && d.open && !d.contains(ev.target)) d.open = false;
  });
  document.addEventListener("keydown", (ev) => {
    const d = $("src");
    if (ev.key == "Escape" && d && d.open) {
      d.open = false;
      d.querySelector("summary").focus();
    }
  });
  /* Kontaktrutan skickar till ägarens Google-formulär. Fältens namn (entry.…) och svarsalternativen i index.html
     måste stämma med formuläret; ändras frågorna där behöver de bytas här också. */
  const KFU =
    "https://docs.google.com/forms/d/e/1FAIpQLSckDdpse3OiWjgZNqsMxGn-OA5wSX-QOYoNtJPcGVpgy89JDA/formResponse";
  const kfErr = (t, falt) => {
    $("kfe").textContent = t;
    $("kfe").hidden = !t;
    [$("kfm"), $("kfp")].forEach((f) => f.setAttribute("aria-invalid", f === falt));
    if (falt) falt.focus();
  };
  $("kfl").onclick = (ev) => {
    const d = $("kf");
    if (!d.showModal || ev.ctrlKey || ev.metaKey || ev.shiftKey) return;
    ev.preventDefault();
    $("src").open = false;
    $("kff").hidden = false;
    $("kft").hidden = true;
    d.showModal();
    if (matchMedia("(pointer:fine)").matches) $("kfm").focus();
  };
  $("kf").onclick = (ev) => {
    if (ev.target === $("kf") || ev.target.closest(".kfx")) $("kf").close();
  };
  $("kff").onsubmit = (ev) => {
    ev.preventDefault();
    const b = $("kff").querySelector(".kfs");
    if (b.disabled) return;
    if (!$("kfm").value.trim()) return kfErr("Skriv ett meddelande först.", $("kfm"));
    if (!$("kfp").validity.valid) return kfErr("Mejladressen ser inte rätt ut.", $("kfp"));
    kfErr("");
    b.disabled = true;
    b.textContent = "Skickar …";
    /* Google låter inte sidan läsa svaret (no-cors): vi ser bara om anropet kom iväg */
    fetch(KFU, { method: "POST", mode: "no-cors", body: new URLSearchParams(new FormData($("kff"))) })
      .then(() => {
        $("kff").reset();
        $("kff").hidden = true;
        $("kft").hidden = false;
        $("kft").querySelector("h2").focus();
      })
      .catch(() => kfErr("Det gick inte att skicka. Försök igen eller använd Google-formuläret nedan."))
      .then(() => {
        b.disabled = false;
        b.textContent = "Skicka";
      });
  };
  /* Från 1000 px ligger Lista/Karta överst i listkolumnen och kartan i detaljytan (listan syns kvar till vänster); ‹ Startsidan ligger på samma rad som Lista/Karta */
  function placeMs() {
    const d = matchMedia("(min-width:1000px)").matches,
      ms = document.querySelector(".ms"),
      c = $("cntw"),
      m = $("map"),
      v = document.querySelector(".vw");
    if (!ms || !c || !m) return;
    /* Under 700 px: Lista/Karta i sökraden och uppdateringsdatumet i inforutan, så att toppen blir låg */
    if (matchMedia("(max-width:699px)").matches) {
      $("srchb").appendChild(v);
      $("src").querySelector(".srcb").prepend($("upd"));
    } else if (v.parentNode === $("srchb")) {
      $("cnt").after(v);
      if (!d) $("src").before($("upd"));
    }
    if (d) {
      if (c.parentNode !== ms) ms.prepend(c);
      if (m.parentNode !== ms) ms.appendChild(m);
      c.appendChild($("bk"));
    } else {
      if (c.parentNode === ms) $("act").after(c);
      if (m.parentNode === ms) $("land").before(m);
      $("tp").before($("bk"));
    }
    if (MAP) MAP.invalidateSize();
  }
  placeMs();
  matchMedia("(min-width:1000px)").addEventListener("change", placeMs);
  matchMedia("(max-width:699px)").addEventListener("change", placeMs);
  /* antalsraden göms när den är tom: månadsrubrikernas fäste räknas om när höjden ändras */
  if (window.ResizeObserver) new ResizeObserver(() => setSh()).observe($("cntw"));
  placeNav();
  matchMedia("(min-width:1200px)").addEventListener("change", placeNav);
  function anim(n) {
    n.classList.remove("sbyte");
    void n.offsetWidth;
    n.classList.add("sbyte");
  }
  function sbyte() {
    ["out", "land", "dt"].forEach((i) => anim($(i)));
  }
  $("mc").onclick = () => steg(() => {
    SELX = null;
    S.mode = "c";
    S.fav = false;
    S.co = "";
    S.ci = [];
    go();
    sbyte();
    top();
  });
  $("mf").onclick = () => steg(() => {
    SELX = null;
    S.mode = "f";
    S.fav = false;
    S.co = "";
    S.ci = [];
    go();
    sbyte();
    top();
  });
  $("mfav").onclick = () => steg(() => {
    SELX = null;
    S.mode = "c";
    S.fav = !S.fav;
    go();
    sbyte();
    top();
  });
  $("q").oninput = (ev) => {
    S.q = ev.target.value;
    shown = 80;
    draw();
    qxv();
  };
  const NWM = ["jan", "feb", "mars", "apr", "maj", "juni", "juli", "aug", "sep", "okt", "nov", "dec"];
  const HEAVY =
      /metal|hård|core|punk|thrash|doom|sludge|grunge|stoner|death|black|heavy|industri|garage|psyk|djent|nwobhm/i,
    SOFT = /pop|rhythm|dance|soul|hip/i;
  function lsn(a) {
    const t = String(
      (typeof LS != "undefined" && (LS[a] || LS[a.replace(/\s+\(.*\)\s*$/, "")])) || "",
    ).toLowerCase();
    let m = t.match(/([\d,.]+)\s*miljon/);
    if (m) return parseFloat(m[1].replace(",", ".")) * 1e6;
    m = t.match(/(\d[\d  ]*)/);
    return m ? +m[1].replace(/\D/g, "") : 0;
  }
  function heavy(a) {
    const g = String(GN[a] || "");
    return HEAVY.test(g) && !SOFT.test(g);
  }
  function lsTxt(a) {
    const n = lsn(a);
    return n
      ? (n >= 1e6
          ? String(Math.round(n / 1e5) / 10).replace(".", ",") + " milj."
          : Math.round(n / 1e3) + " 000") + " lyssnare"
      : "";
  }
  const ARROW =
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 15h-8v3.586a1 1 0 0 1 -1.707 .707l-6.586 -6.586a1 1 0 0 1 0 -1.414l6.586 -6.586a1 1 0 0 1 1.707 .707v3.586h8a1 1 0 0 1 1 1v4a1 1 0 0 1 -1 1" /></svg>';
  const ldHint = (t) =>
    '<div class="ld-hint">' +
    ARROW +
    "<div><b>Välj en " +
    t +
    " i kalendern till vänster</b><br>Då visas allt om den här: " +
    (t == "festival"
      ? "hela line-upen, datum, biljetter och spellista"
      : "band, låtar, biljetter och liknande artister") +
    ".</div></div>";
  const bgs = (u) => (u ? " style=\"background-image:url('" + e(u) + "')\"" : "");
  /* Festivalkortens rader: datum + ort, och på dator de största banden (mobilen visar bara antalet) */
  const festDat = (x) =>
    String(x.d).replace(/\s*20\d\d/, "") + " · " + K.city(x) + (x.co == "Sverige" ? "" : ", " + x.co);
  function festBand(x) {
    const b = (x.b || []).slice().sort((p, q) => lsn(q) - lsn(p));
    return b.length ? b.length + " band: " + b.slice(0, 3).join(", ") : "";
  }
  /* Långa namn får mindre text, så att de ryms på två rader */
  const ldLen = (t) => {
    const n = Math.max(t.length, 1.9 * Math.max(...t.split(/[\s/-]+/).map((w) => w.length)));
    return n > 34 ? " l3" : n > 26 ? " l2" : "";
  };
  /* Festival utan line-up: tejpad affisch med tomma bandrader. Lutning och bredder följer namnet, så att korten skiljer sig lite */
  function affisch(namn) {
    let s = 7;
    for (const c of namn) s = (s * 31 + c.charCodeAt(0)) % 2147483647;
    const slump = (a, b) => {
        s = (s * 16807) % 2147483647;
        return Math.round(a + (s / 2147483647) * (b - a));
      },
      lutning = slump(-35, 35) / 10,
      rad = (y, h, antal, a, b) => {
        const w = Array.from({ length: antal }, () => slump(a, b));
        let x = 150 - (w.reduce((p, q) => p + q, 0) + (antal - 1) * 8) / 2;
        return w
          .map((q) => {
            const ut = '<rect x="' + x + '" y="' + y + '" width="' + q + '" height="' + h + '" rx="4"/>';
            x += q + 8;
            return ut;
          })
          .join("");
      };
    return (
      '<svg class="aff-s" viewBox="0 0 300 300" preserveAspectRatio="xMidYMin slice" aria-hidden="true"><g transform="rotate(' +
      lutning +
      ' 150 120)"><path class="sk" d="M50 21h206v290H50z"/><path class="pa" d="M46 16h208v290H46z"/><text x="150" y="54">Line-up kommer</text><g class="ra">' +
      rad(66, 34, 1, 146, 176) +
      rad(109, 24, 2, 72, 92) +
      rad(142, 17, 3, 46, 60) +
      rad(168, 13, 4, 33, 44) +
      '</g><path class="tj" d="M30 8h48v15H30z" transform="rotate(-38 54 16)"/><path class="tj" d="M222 8h48v15h-48z" transform="rotate(38 246 16)"/></g></svg>'
    );
  }
  function ldCard(q, mode, imgU, title, l1, l2, tag, txt) {
    const d = String(l1 || "").split(" · "),
      aff = !imgU && mode == "f" && !txt;
    return (
      '<button class="ld-cc" data-nq="' +
      mode +
      '" data-q="' +
      e(q) +
      '">' +
      (tag ? '<span class="ld-tag">' + tag + "</span>" : "") +
      '<span class="ld-ci' +
      (imgU ? "" : aff ? " aff" : " ph0") +
      '" data-i="' +
      e(K.ini(title)) +
      '"' +
      bgs(imgU) +
      ">" +
      (imgU
        ? ""
        : aff
          ? affisch(title)
          : '<em class="ld-nm">' + e(title) + "</em>") +
      '</span><span><b class="ld-t' +
      ldLen(title) +
      '">' +
      e(title) +
      "</b><small>" +
      e(d[0]) +
      '</small><small class="ld-o">' +
      e(d.slice(1).join(" · ")) +
      '</small><small class="' +
      (txt ? "ld-n" : aff ? "ld-ej" : "ld-l") +
      '">' +
      e(l2 || "") +
      "</small>" +
      (txt ? '<small class="ld-bd">' + e(txt) + "</small>" : "") +
      "</span></button>"
    );
  }
  function dShort(i) {
    const d = K.dt(i);
    return d.getDate() + " " + NWM[d.getMonth()];
  }
  function landBands() {
    const by = {};
    C.forEach((c) => {
      const h = by[c.a] || (by[c.a] = { a: c.a, c: [] });
      h.c.push(c);
    });
    return Object.values(by)
      .filter((b) => K.img(b.a))
      .sort((p, q) => lsn(q.a) - lsn(p.a));
  }
  function landNew(mode) {
    const f = mode == "f",
      A = f ? F : C,
      /* Senast inlagda först; raden fylls alltid, även när inget nytt kommit på länge */
      L = A.filter((x) => x.ad).sort((p, q) => (p.ad < q.ad ? 1 : p.ad > q.ad ? -1 : 0)),
      N = L.filter(K.isNew),
      tot = A.length;
    let o =
      wheelHTML(mode) +
      '<div class="ld-tiles"><div><b>' +
      N.length +
      "</b>" +
      (f ? "Nya festivaler senaste veckan" : "Nya spelningar senaste veckan") +
      "</div><div><b>" +
      tot +
      "</b>" +
      (f ? "Totalt antal festivaler i kalendern" : "Totalt antal konserter i kalendern") +
      '</div><div><span class="n2"><b>' +
      new Set(A.map((x) => K.city(x))).size +
      '</b><i>/</i><b>' +
      new Set(A.map((x) => x.co)).size +
      "</b></span>Olika städer och länder</div><div><b>" +
      K.genres(false).filter((g) => g != "Okänd genre" && g != "Annat").length +
      "</b>Olika genrer</div></div>";
    if (!L.length) return o;
    const seen = new Set(),
      cards = [];
    L.forEach((x) => {
      const nm = K.name(x);
      if (cards.length >= 16 || seen.has(nm)) return;
      seen.add(nm);
      const ny = K.isNew(x),
        tag = ny ? "Ny" : "",
        n = (ny ? N : L.filter((y) => y.ad == x.ad)).filter((y) => K.name(y) == nm).length;
      cards.push(
        f
          ? ldCard(
              nm,
              "f",
              K.pic(x),
              nm,
              festDat(x),
              (x.b || []).length ? x.b.length + " band" : "Line-up ej släppt",
              tag,
              festBand(x),
            )
          : ldCard(
              nm,
              "c",
              K.img(nm),
              nm,
              (n > 1 ? n + (ny ? " nya datum" : " datum") : dShort(x.i)) + " · " + x.c,
              lsTxt(nm),
              tag,
            ),
      );
    });
    return (
      o +
      '<div class="ld-sec">Senast inlagda</div><div class="ld-cards">' +
      cards.join("") +
      "</div>"
    );
  }
  /* Fokusbilden: bilden ligger i ett eget lager (<i class="ld-bg">) så den kan skärpas/färgkorrigeras utan att texten påverkas */
  /* Högupplöst bild (Deezer 1000 px) för fokusbanden när den finns i HI, annars Spotify-bilden */
  const hiImg = (a) => (typeof HI != "undefined" && HI[a]) || "";
  const heroBg = (u) => (u ? '<i class="ld-bg"' + bgs(u) + '></i><i class="ld-im"' + bgs(u) + "></i>" : "");
  /* Bildens form avgör beskärningen: liggande foton fyller bildytan, kvadratiska omslag/logotyper visas hela */
  const HR = {};
  function fitHeroes() {
    document.querySelectorAll(".ld-im:not([data-fit])").forEach((el) => {
      const m = /url\(["']?([^"')]+)/.exec(el.style.backgroundImage || "");
      if (!m) return;
      el.dataset.fit = "1";
      const set = (r) => {
        el.style.setProperty("--r", String(Math.round(r * 100) / 100));
        el.classList.toggle("wide", r > 1.25);
        el.classList.toggle("tall", r < 0.8);
      };
      if (HR[m[1]]) return set(HR[m[1]]);
      const im = new Image();
      im.onload = () => {
        HR[m[1]] = im.naturalWidth / Math.max(1, im.naturalHeight);
        set(HR[m[1]]);
      };
      im.src = m[1];
    });
  }
  /* Håll över fokusbilden (dator): namnet lyfter och turné/band, låtar och en kort text vecklar ut sig under */
  const SPI =
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 0C5.4 0 0 5.4 0 12s5.4 12 12 12 12-5.4 12-12S18.66 0 12 0zm5.52 17.34c-.24.36-.66.48-1.02.24-2.82-1.74-6.36-2.1-10.56-1.14-.42.12-.78-.18-.9-.54-.12-.42.18-.78.54-.9 4.56-1.02 8.52-.6 11.64 1.32.42.18.48.66.3 1.02zm1.44-3.3c-.3.42-.84.6-1.26.3-3.24-1.98-8.16-2.58-11.94-1.38-.48.12-1.02-.12-1.14-.6-.12-.48.12-1.02.6-1.14C9.6 9.9 15 10.56 18.72 12.84c.36.18.54.78.24 1.2zm.12-3.36C15.24 8.4 8.82 8.16 5.16 9.3c-.6.18-1.2-.18-1.38-.72-.18-.6.18-1.2.72-1.38 4.26-1.26 11.28-1.02 15.72 1.62.54.3.72 1.02.42 1.56-.3.42-1.02.6-1.56.3z"/></svg>';
  const hxLine = (i, html) => '<p style="--i:' + i + '">' + html + "</p>";
  const hxSec = (title, body, cls) =>
    body ? "<section" + (cls ? ' class="' + cls + '"' : "") + "><em>" + title + "</em>" + body + "</section>" : "";
  const hxSong = (a, t, sub) =>
    '<a target="_blank" rel="noopener" href="' + e(K.song(a, t)) + '">' + SPI + "<span>" + e(t) +
    (sub ? "<small>" + e(sub) + "</small>" : "") + "</span></a>";
  const hxLink = (u, t) =>
    /^https:/.test(u || "") ? '<a class="hx-more" target="_blank" rel="noopener" href="' + e(u) + '">' + t + " ↗</a>" : "";
  const hxWiki = (u) => (/^https:\/\/sv\.wikipedia\.org\/wiki\/([^?#]+)/.exec(u || "") || [])[1] || "";
  const hxBox = (body, wiki, must) =>
    '<div class="hx"' + (wiki ? ' data-wiki="' + e(wiki) + '"' : "") + (must ? ' data-must="' + must + '"' : "") + "><div>" + body + "</div></div>";
  function heroInfoC(a) {
    const dates = C.filter((c) => c.a === a && K.daysTo(c.i) >= 0).sort((p, q) => (p.i < q.i ? -1 : 1)),
      songs = ((typeof TT != "undefined" && TT[a]) || []).slice(0, 3),
      w = (typeof WP != "undefined" && WP[a]) || {},
      land = (typeof LB != "undefined" && LB[a]) || "",
      sv = /(sk|skt|ska) .*(band|sångare|sångerska|artist|grupp|musiker|duo)/i.test(w.d || "") ? w.d : "",
      from = [w.o, land].filter(Boolean).join(", "),
      about = [sv, GN[a], from ? "Från " + from : "", w.y ? "Aktiva sedan " + w.y : ""].filter(Boolean).join(". ");
    return hxBox(
      hxSec(
        "Turnén",
        dates.slice(0, 4).map((c, i) => hxLine(i, "<b>" + e(dShort(c.i)) + "</b> " + e(c.c))).join("") +
          (dates.length > 4 ? hxLine(4, "<small>+ " + (dates.length - 4) + " datum till</small>") : ""),
      ) +
        hxSec("Mest spelade", songs.map((t, i) => hxLine(i + 1, hxSong(a, t))).join("")) +
        hxSec(
          "Om artisten",
          about
            ? '<p class="txt" style="--i:2">' + e(about) + ".</p>" +
                hxLine(3, hxLink(w.w, /wikipedia/.test(w.w || "") ? "Läs mer på Wikipedia" : "Läs mer"))
            : "",
          "about",
        ),
      hxWiki(w.w),
    );
  }
  function heroInfoF(f) {
    const b = f.b || [],
      top = b.slice().sort((p, q) => lsn(q) - lsn(p)),
      songs = top.filter((x) => typeof TT != "undefined" && (TT[x] || [])[0]).slice(0, 3),
      when = f.d + " i " + f.pl + ", " + f.co + ".",
      text = [
        f.ds,
        b.length ? b.length + " band " + when : when + " Line-up är inte släppt.",
        top.length > 3 ? "På affischen: " + top.slice(0, 5).join(", ") + "." : "",
        /\d/.test(f.p || "") ? "Pris: " + f.p.replace(/\.$/, "") + "." : "",
      ].filter(Boolean).join(" ");
    return hxBox(
      hxSec(
        "Största namnen",
        top.slice(0, 3).map((x, i) => hxLine(i, e(x))).join("") +
          (top.length > 3 ? hxLine(3, "<small>+ " + (top.length - 3) + " band till</small>") : ""),
      ) +
        hxSec("Lyssna in dig", songs.map((x, i) => hxLine(i + 1, hxSong(x, TT[x][0], x))).join("")) +
        hxSec(
          "Om festivalen",
          '<p class="txt" style="--i:2">' + e(text) + "</p>" +
            hxLine(3, hxLink((typeof W != "undefined" && W[f.n]) || f.u, "Till festivalen")),
          "about",
        ),
      encodeURIComponent(f.n.replace(/ /g, "_")),
      "festival",
    );
  }
  /* Längre text: ingressen från svenska Wikipedia hämtas först när man håller över bilden; annars står våra egna uppgifter kvar */
  const BIO = {};
  function wikiIntro(lang, title, must) {
    const k = lang + ":" + title;
    BIO[k] =
      BIO[k] ||
      fetch("https://" + lang + ".wikipedia.org/api/rest_v1/page/summary/" + title)
        .then((r) => (r.ok ? r.json() : Promise.reject()))
        .then((j) => (j.type === "standard" && j.extract) || "")
        .catch(() => {
          delete BIO[k];
          return "";
        });
    return BIO[k].then((t) => (!must || t.toLowerCase().includes(must) ? t : ""));
  }
  function heroBio(hero) {
    const x = hero.querySelector(".hx[data-wiki]"),
      el = x && x.querySelector(".about .txt");
    if (!el || x.dataset.done) return;
    x.dataset.done = "1";
    const title = x.dataset.wiki,
      must = x.dataset.must;
    wikiIntro("sv", title, must).then((t) => {
      if (t) el.textContent = t;
    });
  }
  document.addEventListener("pointerover", (ev) => {
    const hero = ev.target.closest(".ld-hero.lift");
    if (hero) heroBio(hero);
  });
  /* Slumphjulet bredvid fokusbilden på konsertsidan (dator) */
  const DICE =
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 5a2 2 0 0 1 2 -2h14a2 2 0 0 1 2 2v14a2 2 0 0 1 -2 2h-14a2 2 0 0 1 -2 -2v-14" /><path d="M8.5 8.5h.01M15.5 8.5h.01M12 12h.01M8.5 15.5h.01M15.5 15.5h.01" /></svg>';
  const WH = { i: 0, pick: null };
  const sek = (c) => {
    const m = String(K.price(c)).match(/(\d[\d ]*)\s*(kr|SEK)/i);
    return m ? +m[1].replace(/ /g, "") : 0;
  };
  function wheelSets() {
    const up = C.filter((x) => K.daysTo(x.i) >= 0);
    /* [namn, kort namn för smala rutor, urval, tillägg] */
    return [
      ["Överraska mig", "Överraska", up],
      ["Prisvärda spelningar", "Prisvärda", up.filter((x) => sek(x) > 0 && sek(x) < 300), "under 300\u00a0kr"],
      ["Närmaste veckorna", "Närmast", up.filter((x) => K.daysTo(x.i) <= 31)],
      ["Dolda guldkorn", "Guldkorn", up.filter((x) => lsn(x.a) > 0 && lsn(x.a) < 150000)],
      ["Snart slutsålt", "Få kvar", up.filter((x) => /få/i.test(K.status(x)) && !K.soldOut(x))],
    ];
  }
  function wheelHTML(mode) {
    if (mode == "f") return wayHTML();
    const sets = wheelSets(),
      list = sets[WH.i][2];
    if (list.indexOf(WH.pick) < 0) WH.pick = list[Math.floor(Math.random() * list.length)] || null;
    const x = WH.pick;
    let card = "<p>Inget just nu.</p>";
    if (x) {
      const nm = K.name(x),
        img = K.img(x.a);
      card =
        '<div class="wh-card"' +
        (img
          ? " style=\"background-image:linear-gradient(90deg,rgba(14,16,21,.95) 40%,rgba(14,16,21,.4)),url('" + e(img) + "')\""
          : "") +
        "><em>" + list.length + " att välja på" + (sets[WH.i][3] ? " · " + sets[WH.i][3] : "") + "</em><h3>" + e(nm) + "</h3><p>" +
        e(dShort(x.i) + " · " + x.v + ", " + x.c) +
        '</p><p class="wh-x">' +
        e([GN[x.a], K.price(x)].filter(Boolean).join(" · ")) +
        '</p><div><button type="button" class="ld-btn" data-again>' + DICE + 'Slumpa</button><button type="button" class="ld-btn g" data-nq="c" data-q="' +
        e(nm) + '">Visa</button></div></div>';
    }
    return (
      '<div class="ld-wheel"><h3>Slumpa en spelning</h3><div class="wh-chips">' +
      sets
        .map((o, i) => '<button type="button" data-wf="' + i + '" aria-pressed="' + (i === WH.i) + '" aria-label="' + o[0] + '"><span>' + o[0] + "</span><i>" + o[1] + "</i></button>")
        .join("") +
      "</div>" + card + "</div>"
    );
  }
  /* Vägen till sommaren (festivalsidan): nedräkning, prickrad över festivalerna och senaste line-up-släppen */
  const MON = ["jan", "feb", "mar", "apr", "maj", "jun", "jul", "aug", "sep", "okt", "nov", "dec"];
  const daysTxt = (n) => (n === 0 ? "i dag" : n === 1 ? "i morgon" : "om " + n + " dagar");
  function wayTop(f) {
    const n = K.daysTo(f.i);
    return (
      (n > 1 ? "<b>" + n + "</b>" : '<b class="w">' + (n ? "I morgon" : "I dag") + "</b>") +
      "<span><strong>" + e(f.n.replace(/ Festival$/, "")) + "</strong><small>" +
      e((n > 1 ? "dagar kvar · " : "") + f.d.replace(/ \d{4}$/, "") + " · " + f.co) + "</small></span><i>›</i>"
    );
  }
  function wayDots(list, span) {
    const lanes = [-9, -9, -9, -9];
    return list
      .map((f) => {
        const x = (K.daysTo(f.i) / span) * 100;
        let l = lanes.findIndex((end) => x - end >= 4);
        if (l < 0) l = lanes.indexOf(Math.min(...lanes));
        lanes[l] = x;
        const t = f.n + ", " + f.d + " (" + daysTxt(K.daysTo(f.i)) + ")";
        return (
          '<button type="button" style="left:' + x.toFixed(2) + "%;top:" + l * 7 + 'px" data-nq="f" data-q="' + e(f.n) +
          '" title="' + e(t) + '" aria-label="' + e(t) + '"></button>'
        );
      })
      .join("");
  }
  /* Senaste släppet per festival, högst en månad gammalt */
  function wayNews(up) {
    return up
      .map((f) => {
        const added = Object.entries(f.bad || {}).filter(([b, d]) => b !== f.n && (f.b || []).includes(b) && K.daysTo(d) >= -30),
          d = added.map((x) => x[1]).sort().pop();
        return d && { f: f, d: d, l: added.filter((x) => x[1] === d).map((x) => x[0]) };
      })
      .filter(Boolean)
      .sort((p, q) => q.d.localeCompare(p.d) || q.l.length - p.l.length)
      .slice(0, 3);
  }
  function wayRow(f, sub, when) {
    return (
      '<button type="button" class="wy-row" data-nq="f" data-q="' + e(f.n) + '"><span><b>' + e(f.n) + "</b><small>" + e(sub) +
      "</small></span><em>" + e(when) + "</em></button>"
    );
  }
  function wayHTML() {
    const up = F.filter((f) => K.daysTo(f.i) >= 0).sort((p, q) => p.i.localeCompare(q.i));
    if (!up.length) return '<div class="ld-wheel"></div>';
    /* Målet för nedräkningen: den största svenska festivalen (flest band), annars den närmaste */
    const se = up.filter((f) => f.co == "Sverige"),
      main = se.slice().sort((p, q) => (q.b || []).length - (p.b || []).length)[0] || up[0],
      /* Raden går från i dag till sommarens slut det år huvudfestivalen ligger */
      span = Math.max(90, K.daysTo(main.i.slice(0, 4) + "-09-01")),
      shownUp = up.filter((f) => K.daysTo(f.i) <= span),
      now = new Date(),
      months = [];
    for (let m = 1; m < 13; m++) {
      const d = new Date(now.getFullYear(), now.getMonth() + m, 1),
        x = (Math.round((d - now) / 864e5) / span) * 100;
      if (x < 93) months.push('<span style="left:' + x.toFixed(2) + '%">' + MON[d.getMonth()] + "</span>");
    }
    const row = (lab, cls, list) =>
      '<div class="wy-line ' + cls + '"><em>' + lab + "</em><div>" + wayDots(list, span) + "</div></div>";
    const news = wayNews(up),
      rows = news.length
        ? news.map((x) => {
            const n = -K.daysTo(x.d),
              p = x.d.split("-");
            return wayRow(
              x.f,
              "+ " + x.l.slice(0, 2).join(" · ") + (x.l.length > 2 ? " och " + (x.l.length - 2) + " till" : ""),
              n <= 0 ? "i dag" : n === 1 ? "i går" : +p[2] + " " + MON[+p[1] - 1],
            );
          })
        : up.slice(0, 3).map((f) => wayRow(f, f.d + " · " + f.co, daysTxt(K.daysTo(f.i))));
    return (
      '<div class="ld-wheel ld-way"><h3>Vägen till festivalsommaren</h3>' +
      '<div class="wy-head">' +
      '<button type="button" class="wy-top" data-nq="f" data-q="' + e(main.n) + '" data-main="' + e(main.n) + '">' +
      wayTop(main) +
      '</button></div><div class="wy"><div class="wy-tl">' +
      row("Sverige", "se", shownUp.filter((f) => f.co == "Sverige")) +
      row("Europa", "ut", shownUp.filter((f) => f.co != "Sverige")) +
      '<div class="wy-mon"><em></em><div>' + months.join("") + "</div></div></div>" +
      '<div class="wy-h">' + (news.length ? "Nytt i line-uperna" : "Närmast i tur") + "</div>" +
      '<div class="wy-list">' +
      rows.join("") +
      "</div></div></div>"
    );
  }
  /* Peka på en prick (mus eller tangentbord): nedräkningen visar den festivalen */
  function wayShow(dot, name) {
    const box = dot.closest(".ld-way"),
      top = box && box.querySelector(".wy-top"),
      f = top && F.find((x) => x.n === (name || top.dataset.main));
    if (!f || top.dataset.q === f.n) return;
    top.dataset.q = f.n;
    top.innerHTML = wayTop(f);
  }
  ["pointerover", "focusin"].forEach((t) =>
    document.addEventListener(t, (ev) => {
      const d = ev.target.closest && ev.target.closest(".wy-line button");
      if (d) wayShow(d, d.dataset.q);
    }),
  );
  ["pointerout", "focusout"].forEach((t) =>
    document.addEventListener(t, (ev) => {
      const tl = ev.target.closest && ev.target.closest(".wy-tl");
      if (tl && !tl.contains(ev.relatedTarget)) wayShow(tl);
    }),
  );
  function wheelClick(b) {
    if (b.dataset.wf !== undefined) {
      /* Redan vald kategori: bara Slumpa-knappen ger en ny spelning */
      if (+b.dataset.wf === WH.i) return;
      WH.i = +b.dataset.wf;
      WH.pick = null;
    } else {
      const list = wheelSets()[WH.i][2],
        other = list.filter((x) => x !== WH.pick);
      WH.pick = other[Math.floor(Math.random() * other.length)] || WH.pick;
    }
    const box = b.closest(".ld-wheel"),
      sel = b.dataset.wf !== undefined ? '[data-wf="' + b.dataset.wf + '"]' : "[data-again]";
    const wrap = box.parentNode;
    box.outerHTML = wheelHTML("c");
    const f = wrap.querySelector(".ld-wheel " + sel);
    if (f) f.focus({ preventScroll: true });
  }
  const ROT = { l: [], i: 0, t: 0 };
  function heroC(h, lab, n, tot) {
    const hc = h.c.filter((c) => c.co == "Sverige"),
      first = hc[0] || h.c[0],
      img = hiImg(h.a) || K.img(h.a),
      tour = h.c.length > 1,
      info = tour
        ? dShort(first.i) + " · " + first.c + " + " + (h.c.length - 1) + " datum"
        : dShort(first.i) + " · " + first.c;
    let dots = "";
    if (tot > 1) {
      dots =
        '<span class="ld-dots">';
      for (let j = 0; j < tot; j++)
        dots += '<button type="button" data-rt="' + j + '" aria-label="Visa ' + (j + 1) + '"' + (j == n ? ' class="on"' : "") + "></button>";
      dots += "</span>";
    }
    return {
      img: img,
      ini: K.ini(h.a),
      html:
        heroBg(img) +
        '<div><span class="ld-labs"><span class="ld-lab">' +
        lab +
        "</span>" +
        (tour ? '<span class="ld-lab">Turné</span>' : "") +
        "</span><h2" + (h.a.length > 15 ? ' class="s1"' : "") + ">" +
        e(h.a) +
        "</h2>" +
        heroInfoC(h.a) +
        "<p>" +
        e(info) +
        "</p><p>" +
        e([GN[h.a], lsTxt(h.a)].filter(Boolean).join(" · ")) +
        "</p>" +
        '<a class="ld-btn" href="' +
        K.safe(first.u) +
        '" target="_blank" rel="noopener">Biljetter</a><button class="ld-btn g" data-nq="c" data-q="' +
        e(h.a) +
        '">' +
        (h.c.length > 1 ? "Visa turnén" : "Visa spelningen") +
        "</button></div>" +
        dots,
    };
  }
  function rotTo(i) {
    const el = document.querySelector(".ld-hero[data-rot]");
    if (!el || ROT.l.length < 2) return;
    ROT.i = (i + ROT.l.length) % ROT.l.length;
    const s = ROT.l[ROT.i];
    el.classList.add("sw");
    setTimeout(() => {
      el.classList.toggle("ph0", !s.img);
      el.dataset.i = s.ini;
      el.innerHTML = s.html;
      fitHeroes();
      el.classList.remove("sw");
    }, 220);
  }
  function rotStart() {
    fitHeroes();
    clearInterval(ROT.t);
    ROT.t = setInterval(() => {
      const el = document.querySelector(".ld-hero[data-rot]");
      if (!el || el.matches(":hover") || document.hidden) return;
      rotTo(ROT.i + 1);
    }, 7000);
  }
  function landC(full) {
    const B = landBands(),
      H = B.filter((b) => heavy(b.a)),
      pool = H.length >= 5 ? H : B,
      se = pool.filter((b) => b.c.some((c) => c.co == "Sverige"));
    if (!pool.length) return EMPTY;
    const all = se.concat(pool.filter((b) => se.indexOf(b) < 0)),
      tops = all.slice(0, 3);
    ROT.l = tops.map((h, j) =>
      heroC(h, se.indexOf(h) > -1 ? "Störst i Sverige just nu" : "Stort just nu", j, tops.length),
    );
    ROT.i = 0;
    rotStart();
    const f0 = ROT.l[0];
    let o =
      '<div class="ld nw"><div class="ld-hero lift' +
      (f0.img ? "" : " ph0") +
      '" data-rot="1" data-i="' +
      e(f0.ini) +
      '">' +
      f0.html +
      "</div>";
    const rest = all.slice(3, 19);
    if (rest.length)
      o +=
        '<div class="ld-sec m1">Fler stora spelningar</div><div class="ld-cards m1">' +
        rest
          .map((b) => {
            const c = b.c.find((x) => x.co == "Sverige") || b.c[0];
            return ldCard(
              b.a,
              "c",
              K.img(b.a),
              b.a,
              dShort(c.i) + " · " + c.c + (b.c.length > 1 ? " + " + (b.c.length - 1) + " datum" : ""),
              lsTxt(b.a),
            );
          })
          .join("") +
        "</div>";
    return o + landNew("c") + ldHint("spelning") + "</div>";
  }
  function heroF(h, lab, n, tot) {
    const sp = typeof SP != "undefined" && SP[h.n] && SP[h.n].id,
      hb = K.topBand(h),
      B = h.b.slice().sort((p, q) => lsn(q) - lsn(p)),
      img = (hb && hiImg(hb)) || K.pic(h);
    let dots = "";
    if (tot > 1) {
      dots =
        '<span class="ld-dots">';
      for (let j = 0; j < tot; j++)
        dots += '<button type="button" data-rt="' + j + '" aria-label="Visa ' + (j + 1) + '"' + (j == n ? ' class="on"' : "") + "></button>";
      dots += "</span>";
    }
    return {
      img: img,
      ini: K.ini(h.n),
      html:
        heroBg(img) +
        '<div><span class="ld-labs"><span class="ld-lab">' +
        lab +
        "</span></span><h2" + (h.n.length > 15 ? ' class="s1"' : "") + ">" +
        e(h.n) +
        "</h2>" +
        heroInfoF(h) +
        "<p>" +
        e(h.d + " · " + h.co + ", " + h.pl) +
        "</p><p>" +
        e(h.b.length + " band") +
        " · <b>" +
        e(B[0]) +
        "</b>" +
        e(
          B
            .slice(1, 4)
            .map((x) => " · " + x)
            .join(""),
        ) +
        (h.b.length > 4 ? " och många fler" : "") +
        "</p>" +
        '<button class="ld-btn" data-nq="f" data-q="' +
        e(h.n) +
        '">Se hela line-upen</button>' +
        (sp
          ? '<a class="ld-btn g" href="https://open.spotify.com/playlist/' +
            e(sp) +
            '" target="_blank" rel="noopener">' +
            SPOT +
            "Spellista</a>"
          : "") +
        "</div>" +
        dots,
    };
  }
  function landF() {
    const L = F.filter((f) => (f.b || []).length).sort((p, q) => q.b.length - p.b.length);
    if (!L.length) return EMPTY;
    const h = L.find((f) => f.co == "Sverige" && K.pic(f)) || L.find((f) => K.pic(f)) || L[0],
      tops = [h].concat(L.filter((f) => f !== h && K.pic(f))).slice(0, 3);
    ROT.l = tops.map((t, j) => heroF(t, t.co == "Sverige" ? "Största svenska festivalen" : "Stor festival", j, tops.length));
    ROT.i = 0;
    rotStart();
    const f0 = ROT.l[0];
    let o =
      '<div class="ld nw"><div class="ld-hero lift' +
      (f0.img ? "" : " ph0") +
      '" data-rot="1" data-i="' +
      e(f0.ini) +
      '">' +
      f0.html +
      "</div>";
    const rest = L.filter((f) => tops.indexOf(f) < 0).slice(0, 16);
    if (rest.length)
      o +=
        '<div class="ld-sec m1">Fler stora festivaler</div><div class="ld-cards m1">' +
        rest
          .map((f) => ldCard(f.n, "f", K.pic(f), f.n, festDat(f), f.b.length ? f.b.length + " band" : "Line-up ej släppt", "", festBand(f)))
          .join("") +
        "</div>";
    return o + landNew("f") + ldHint("festival") + "</div>";
  }
  function landFor() {
    return S.mode == "f" ? landF() : landC();
  }
  function dtEmpty() {
    try {
      return landFor();
    } catch (_) {
      return EMPTY;
    }
  }
  function tabs() {
    $("mc").className = S.mode == "c" && !S.fav ? "on" : "";
    $("mf").className = S.mode == "f" ? "on" : "";
    $("mfav").className = S.fav ? "on" : "";
    landMob();
  }
  function landMob() {
    const l = $("land");
    if (!l) return;
    const show = !DESK() && !S.fav && !S.q && !nAct();
    let h = "";
    if (show) {
      try {
        h = S.mode == "f" ? landF() : landC();
      } catch (_) {
        h = "";
      }
    }
    if (l.innerHTML != h) l.innerHTML = h;
  }
  function qxv() {
    $("qx").hidden = !$("q").value;
    landMob();
  }
  function openItem(mode, q) {
    S.mode = mode;
    S.fav = false;
    S.co = S.from = S.to = "";
    S.ci = [];
    S.ge = [];
    S.ny = S.free = false;
    S.q = "";
    $("q").value = "";
    SELX = null;
    go();
    const k = cur.findIndex((x) => K.name(x) == q);
    if (k < 0) return;
    if (k >= shown) {
      shown = k + 1;
      draw();
    }
    const r = document.querySelector('.r[data-o="' + k + '"]');
    if (!r) return;
    const mh = r.closest(".mg,.mb,[class~=c]");
    if (mh && mh.classList.contains("c")) {
      const hd = mh.previousElementSibling;
      if (hd && hd.dataset.mk) togMonth(hd);
    }
    if (DESK()) choose(k);
    else if (!$("x" + k) || $("x" + k).hidden) r.click();
    r.scrollIntoView({ block: "center" });
    $("bk").hidden = false;
  }
  document.addEventListener("click", (ev) => {
    const d = ev.target.closest(".ld-dots button");
    if (d) {
      rotTo(+d.dataset.rt);
      rotStart();
      return;
    }
    const w = ev.target.closest(".ld-wheel [data-wf], .ld-wheel [data-again]");
    if (w) return wheelClick(w);
    const b = ev.target.closest(".nw [data-nq]");
    if (!b) return;
    steg(() => openItem(b.dataset.nq, b.dataset.q));
  });
  function stangAlla() {
    SELX = null;
    document.querySelectorAll(".r.on").forEach((r) => {
      r.classList.remove("on");
      r.setAttribute("aria-expanded", "false");
    });
    document.querySelectorAll(".x:not([hidden])").forEach((x) => fold(x));
    if (DESK()) $("dt").innerHTML = dtEmpty();
    tabs();
  }
  $("bk").onclick = () =>
    steg(() => {
      $("bk").hidden = true;
      stangAlla();
      top();
    });
  $("qx").onclick = () => {
    $("q").value = "";
    S.q = "";
    shown = 80;
    draw();
    qxv();
    $("q").focus();
  };
  if (DESK()) {
    if (!SELX) $("dt").innerHTML = dtEmpty();
    tabs();
  }

  /* högst 3 öppna kort: det äldsta fälls ihop, och kortet man tryckte på ligger kvar på samma plats */
  let OT = 0;
  function limitOpen(x, b) {
    x.dataset.ot = ++OT;
    const op = [...document.querySelectorAll(".x:not([hidden])")];
    if (op.length <= 3) return;
    const old = op.filter((y) => y != x).sort((p, q) => (+p.dataset.ot || 0) - (+q.dataset.ot || 0))[0],
      top = b.getBoundingClientRect().top;
    old.hidden = true;
    const r = document.querySelector('.r[data-o="' + old.id.slice(1) + '"]');
    if (r) {
      r.classList.remove("open");
      r.setAttribute("aria-expanded", "false");
    }
    const d = b.getBoundingClientRect().top - top;
    if (d) scrollBy(0, d);
  }
  function fold(x) {
    const k = x.id.slice(1),
      r = document.querySelector('.r[data-o="' + k + '"]');
    x.hidden = true;
    if (r) {
      r.classList.remove("open");
      r.setAttribute("aria-expanded", "false");
      if (r.getBoundingClientRect().top < (DESK() ? $("out").getBoundingClientRect().top : 0))
        r.scrollIntoView({ block: "center" });
    }
  }
  function togMonth(h) {
    const k = h.dataset.mk,
      c = !COL.has(k);
    c ? COL.add(k) : COL.delete(k);
    h.setAttribute("aria-expanded", String(!c));
    const mg = h.nextElementSibling,
      fran = mg.getBoundingClientRect().height;
    mg.getAnimations?.().forEach((a) => a.cancel());
    if (!mg.animate || matchMedia("(prefers-reduced-motion:reduce)").matches) {
      mg.classList.toggle("c", c);
      return;
    }
    /* Rubriken sitter fast överst: börja från månadens början, annars hoppar listan när raderna försvinner */
    const dold = mg.getBoundingClientRect().top - h.getBoundingClientRect().bottom;
    if (c && dold < -1) $("out").scrollBy({ top: dold, behavior: "instant" });
    mg.classList.remove("c");
    /* bara det som ryms på skärmen animeras, så att långa månader rör sig lika lugnt som korta */
    const till = c ? 0 : Math.min(mg.scrollHeight, innerHeight),
      a = mg.animate(
        [
          { height: Math.min(fran, innerHeight) + "px", opacity: c ? 1 : 0, overflow: "hidden" },
          { height: till + "px", opacity: c ? 0 : 1, overflow: "hidden" },
        ],
        { duration: 280, easing: "cubic-bezier(.4,0,.2,1)", fill: "forwards" },
      );
    a.onfinish = () => {
      mg.classList.toggle("c", c);
      a.cancel();
    };
  }
  $("out").onclick = (ev) => {
    const mh = ev.target.closest(".mh");
    if (mh) {
      togMonth(mh);
      return;
    }
    const xx = ev.target.closest(".x");
    /* tryck på tom yta i ett öppet kort fäller ihop det (länkar, knappar och textmarkering påverkas inte) */
    if (xx && !String(getSelection()).trim()) {
      if (
        !ev.target.closest("a,button,input,select,textarea,label,summary,svg,img") &&
        ![...ev.target.childNodes].some((n) => n.nodeType == 3 && n.textContent.trim())
      ) {
        fold(xx);
        urlWrite();
        return;
      }
    }
    const b = ev.target.closest("button,.r");
    if (!b) return;
    if (b.classList.contains("r") && String(getSelection()).trim() && b.contains(getSelection().anchorNode))
      return;
    if (b.dataset.o != null) {
      if (DESK()) {
        steg(() => choose(+b.dataset.o));
        return;
      }
      const x = $("x" + b.dataset.o),
        vaxla = () => {
          x.hidden = !x.hidden;
          b.classList.toggle("open", !x.hidden);
          b.setAttribute("aria-expanded", String(!x.hidden));
        };
      if (!x.hidden) {
        vaxla();
        urlWrite();
        return;
      }
      steg(() => {
        vaxla();
        limitOpen(x, b);
        omFill(x);
        passaBand();
        anim(x);
      });
    } else if (b.dataset.a != null) {
      const on = K.togFav(b.dataset.a);
      favStars(b.dataset.a, on);
      b.className = "fv" + (on ? " on" : "");
      b.setAttribute("aria-pressed", String(!!on));
      b.innerHTML = STAR + " Favorit";
    } else if (b.dataset.kal != null) calX(b.dataset.kal, b);
    else if (b.dataset.mer != null) merDatum(b);
    else if (b.dataset.s != null) shareX(cur[+b.dataset.s], b);
    else if (b.dataset.all != null) {
      const k = +b.dataset.all;
      b.parentNode.innerHTML = bands(cur[k], k, b.dataset.open != "1");
      passaBand();
    }
  };
  $("out").onkeydown = (ev) => {
    if ((ev.key == "Enter" || ev.key == " ") && ev.target.classList.contains("mh")) {
      ev.preventDefault();
      togMonth(ev.target);
      return;
    }
    if ((ev.key == "Enter" || ev.key == " ") && ev.target.classList.contains("r")) {
      ev.preventDefault();
      ev.target.click();
    }
  };
  const setDtt = () => {
    const m = document.querySelector(".ms");
    if (m)
      document.documentElement.style.setProperty(
        "--dtt",
        Math.round(m.getBoundingClientRect().top + scrollY) + "px",
      );
  };
  const setSh = () => {
    const s = document.documentElement.style;
    s.setProperty("--sh", $("srchb").offsetHeight + "px");
    s.setProperty("--sh2", $("srchb").offsetHeight + ($("cntw").parentNode === $("srchb") || DESK() ? 0 : $("cntw").offsetHeight) + "px");
  };
  setDtt();
  setSh();
  addEventListener("resize", () => {
    setDtt();
    setSh();
    passaBand();
  });
  if (document.fonts)
    document.fonts.ready.then(() => {
      setDtt();
      setSh();
    });
  document.querySelector(".src").addEventListener("toggle", () => {
    setDtt();
    setSh();
  });
  /* Spotify-länkar: på dator försöker vi öppna appen (spotify:-adress) och faller tillbaka på webben. På mobil sköter telefonen det via vanliga länkar. */
  function spUri(h) {
    const m = String(h).match(
      /^https:\/\/open\.spotify\.com\/(artist|album|track|playlist|show|episode)\/([0-9A-Za-z]{22})(?:[?#].*)?$/,
    );
    if (m) return "spotify:" + m[1] + ":" + m[2];
    const q = String(h).match(/^https:\/\/open\.spotify\.com\/search\/([^/?#]+)/);
    return q ? "spotify:search:" + q[1] : "";
  }
  window.spUri = spUri;
  document.addEventListener("click", (ev) => {
    const a = ev.target.closest && ev.target.closest('a[href^="https://open.spotify.com/"]');
    if (
      !a ||
      ev.defaultPrevented ||
      ev.button ||
      ev.ctrlKey ||
      ev.metaKey ||
      ev.shiftKey ||
      ev.altKey ||
      matchMedia("(pointer:coarse)").matches
    )
      return;
    const u = spUri(a.href);
    if (!u) return;
    ev.preventDefault();
    let left = false;
    const gone = () => {
      left = true;
    };
    addEventListener("blur", gone, { once: true });
    document.addEventListener("visibilitychange", gone, { once: true });
    location.href = u;
    setTimeout(() => {
      removeEventListener("blur", gone);
      document.removeEventListener("visibilitychange", gone);
      if (!left) window.open(a.href, "_blank", "noopener");
    }, 1500);
  });
  const START = hashSlug(location.hash),
    sparat = history.state && history.state.rk ? history.state : null;
  if (sparat) aterstall(true);
  else
    utanSteg(() => {
      urlRead();
      go();
      openLink(START);
    });
}
