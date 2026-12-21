// Förslag för ytan bredvid fokusbilden. Körs ovanpå riktiga sajten (bara i förhandsvisningen).
var PANELS = [
  ["Riffpulsen", "Ett ämne i taget med stor siffra eller bild. Byter var 8:e sekund, går att pausa och bläddra."],
  ["Upptäck mer", "Tre stora ingångar: nytt i veckan, få biljetter kvar och en slumpad spelning."],
  ["Vad är du sugen på?", "Sex val efter humör. Varje val slumpar fram en passande spelning."],
  ["Nästa för dig + Just nu", "Din närmaste favorit med nedräkning, ett nyhetsflöde och siffrorna som en smal rad."],
  ["Blandningen", "Nedräkningen överst och humörvalen under. Personligt och lekfullt."],
  ["Bandet i fokus", "Rutan följer fokusbilden: turnédatum, mest spelade låtar och liknande band som också kommer. Byter när bilden byter."],
  ["Slumphjulet", "Roliga filter. Välj ett och få ett förslag direkt i rutan, och slumpa igen tills det sitter."],
  ["Lugnare startsida", "Håll över fokusbilden så visas turnén, låtar och liknande band. Slumphjul med lugnare rubrik och mindre kort under."],
];
function panelStart(start) {
  const e = K.esc, today = new Date(new Date().setHours(0, 0, 0, 0));
  const up = C.filter((c) => K.dt(c.i) >= today).sort((a, b) => (a.i < b.i ? -1 : 1));
  const MON = "jan feb mar apr maj jun jul aug sep okt nov dec".split(" ");
  const day = (i) => +i.slice(8) + " " + MON[+i.slice(5, 7) - 1];
  const num = (a) => {
    const t = String(LS[a] || ""), m = t.match(/([\d,.]+)\s*milj/);
    return m ? parseFloat(m[1].replace(",", ".")) * 1e6 : +t.replace(/\D/g, "") || 0;
  };
  const big = (list) => list.slice().sort((a, b) => num(b.a) - num(a.a));
  const uniq = (list) => list.filter((c, i) => list.findIndex((d) => d.a === c.a) === i);
  const fresh = up.filter(K.isNew).sort((a, b) => (a.ad < b.ad ? 1 : -1));
  const few = up.filter((c) => /få|slutsål|utsåld/i.test(K.status(c)));
  const favs = up.filter((c) => K.fav(c.a));
  const next = favs[0] || big(up.filter((c) => c.co === "Sverige" && K.daysTo(c.i) <= 90))[0] || up[0];
  const nextLab = favs.length ? "Nästa för dig" : "Nästa stora i Sverige";
  const cities = new Set(C.map((x) => x.c)).size, lands = new Set(C.map((x) => x.co)).size;
  const genres = K.genres(false).filter((g) => g != "Okänd genre" && g != "Annat").length;
  const byCity = Object.entries(up.reduce((o, c) => ((o[c.c] = (o[c.c] || 0) + 1), o), {})).sort((a, b) => b[1] - a[1]);
  const byMonth = Array.from({ length: 12 }, (_, k) => {
    const d = new Date(today.getFullYear(), today.getMonth() + k, 1);
    const key = d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0");
    return [MON[d.getMonth()], up.filter((c) => c.i.startsWith(key)).length];
  });
  const I = (d) => '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + d + "</svg>";
  const IC = {
    new: I('<path d="M4 7a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2zM16 3v4M8 3v4M4 11h16M10 16h4M12 14v4"/>'),
    ticket: I('<path d="M15 5v2M15 11v2M15 17v2M5 5h14a2 2 0 0 1 2 2v3a2 2 0 0 0 0 4v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-3a2 2 0 0 0 0-4V7a2 2 0 0 1 2-2"/>'),
    dice: I('<path d="M18 4l3 3-3 3M18 20l3-3-3-3M3 7h3a5 5 0 0 1 5 5 5 5 0 0 0 5 5h5M21 7h-5a5 5 0 0 0-5 5 5 5 0 0 1-5 5H3"/>'),
    fire: I('<path d="M12 12c2-3 0-7-1-8 0 3-6 5-6 11a7 6 0 0 0 14 0c0-2-1-4-2-5-1 3-3 3-5 2"/>'),
    note: I('<path d="M6 20a3 3 0 1 0 0-6 3 3 0 0 0 0 6M16 20a3 3 0 1 0 0-6 3 3 0 0 0 0 6M9 17V4h10v13M9 8h10"/>'),
    arena: I('<path d="M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8M3 21v-2a4 4 0 0 1 4-4h4a4 4 0 0 1 4 4v2M16 3a4 4 0 0 1 0 8M21 21v-2a4 4 0 0 0-3-4"/>'),
    club: I('<path d="M9 5a3 3 0 0 1 6 0v5a3 3 0 0 1-6 0zM5 10a7 7 0 0 0 14 0M12 17v4M8 21h8"/>'),
    tent: I('<path d="M11 14l4 6h6L12 4 3 20h6z"/>'),
  };
  const genre = (c) => String(GN[c.a] || "");
  const MOODS = [
    ["Tungt & brutalt", IC.fire, up.filter((c) => /death|black|thrash|core|doom|sludge|grind/i.test(genre(c)))],
    ["Melodiskt", IC.note, up.filter((c) => /melodisk|power|symfonisk|aor|progressiv/i.test(genre(c)))],
    ["Stora arenor", IC.arena, up.filter((c) => /arena|globe|ullevi|stadion|stadium|hovet|spektrum|forum|parken/i.test(c.v))],
    ["Små klubbar", IC.club, up.filter((c) => num(c.a) > 0 && num(c.a) < 200000)],
    ["Festivaler", IC.tent, []],
    ["Överraska mig", IC.dice, up],
  ];
  const q = (c) => 'data-nq="c" data-q="' + e(c.a) + '"';
  const rnd = (l) => l[Math.floor(Math.random() * l.length)];
  const moods = (cls) => '<div class="pm ' + cls + '">' + MOODS.map((m, i) =>
    '<button data-mood="' + i + '">' + m[1] + "<span>" + m[0] + "</span><small>" + (i === 4 ? F.length + " st" : i === 5 ? "slumpa" : uniq(m[2]).length + " band") + "</small></button>").join("") + "</div>";
  const nextCard = () => {
    if (!next) return "";
    const n = K.daysTo(next.i), img = K.img(next.a), pr = K.price(next);
    return '<div class="pn1" style="background-image:linear-gradient(90deg,rgba(14,16,21,.95) 35%,rgba(14,16,21,.45)),url(\'' + e(img) + "')\"><div><em>" + nextLab + "</em><h3>" + e(next.a) + "</h3><p>" +
      e(day(next.i) + " · " + next.v + ", " + next.c) + (pr ? " · " + e(pr) : "") + '</p><a class="ld-btn" target="_blank" rel="noopener" href="' + e(K.safe(next.u)) + '">Biljetter</a><button class="ld-btn g" ' + q(next) + '>Visa</button></div><strong>' + n + "<small>" + (n === 1 ? "dag kvar" : "dagar kvar") + "</small></strong></div>";
  };
  const stats = () => '<div class="ps">' +
    '<span><b data-count="' + fresh.length + '">0</b>nya</span><span><b data-count="' + up.length + '">0</b>konserter</span><span><b data-count="' + cities + '">0</b>städer</span><span><b data-count="' + genres + '">0</b>genrer</span></div>';

  // Riffpulsen
  const top = byCity[0] || ["", 0], mx = Math.max(1, ...byMonth.map((m) => m[1]));
  const SLIDES = [
    ["Veckans nytt", () => '<strong data-count="' + fresh.length + '">0</strong><h3>nya spelningar senaste veckan</h3><p>' + e(uniq(fresh).slice(0, 4).map((c) => c.a).join(" · ")) + "</p>"],
    ["Geografi", () => '<strong data-count="' + cities + '">0</strong><h3>städer. Otaliga scener.</h3><p>Från små klubbar till stora arenor i ' + lands + " länder.</p>"],
    ["Konsertåret", () => "<h3>Spelningar per månad</h3><div class=\"pg\">" + byMonth.map((m) => "<i><u>" + m[1] + '</u><s style="height:' + Math.round((m[1] / mx) * 130) + 'px"></s>' + m[0] + "</i>").join("") + "</div>"],
    ["Metalstaden", () => '<strong data-count="' + top[1] + '">0</strong><h3>spelningar i ' + e(top[0]) + "</h3><p>Tvåa " + e(byCity[1][0]) + " (" + byCity[1][1] + "), trea " + e(byCity[2][0]) + " (" + byCity[2][1] + ").</p>"],
    ["Sista chansen", () => "<h3>Få biljetter kvar</h3><ul>" + few.filter((c) => !K.soldOut(c)).slice(0, 4).map((c) => "<li><button " + q(c) + ">" + e(c.a) + "<small>" + e(day(c.i) + " · " + c.c) + "</small></button></li>").join("") + "</ul>"],
  ];
  const news = uniq(fresh).slice(0, 6).map((c) => ["Nytt", c]).concat(uniq(few).slice(0, 6).map((c) => [K.soldOut(c) ? "Slutsålt" : "Få kvar", c]));
  news.sort((a, b) => (a[1].a < b[1].a ? -1 : 1));
  const feed = (off) => [0, 1].map((k) => news[(off + k) % news.length]).map(([t, c]) =>
    "<button " + q(c) + '><em class="' + (t === "Nytt" ? "" : "w") + '">' + t + "</em><b>" + e(c.a) + "</b><small>" + e(day(c.i) + " · " + c.c) + "</small></button>").join("");
  const row = (icon, title, sub, attr) => "<button class=\"pr\" " + attr + ">" + icon + "<span><b>" + e(title) + "</b><small>" + e(sub) + "</small></span><i>↗</i></button>";

  // Bandet i fokus
  const focusName = () => { const h = document.querySelector("#dt .ld-hero h2"); return h ? h.textContent : ""; };
  let tab = 0, shown = "";
  const focusBox = () => {
    const a = (shown = focusName());
    const dates = up.filter((c) => c.a === a), songs = (TT[a] || []).slice(0, 3), w = (typeof WP != "undefined" && WP[a]) || {};
    const sim = uniq((RA[a] || []).map((n) => up.find((c) => c.a === n)).filter(Boolean)).slice(0, 3);
    const line = (c, left, right) => "<button " + q(c) + "><b>" + e(left) + "</b><span>" + e(right) + "</span><small>" + e(K.soldOut(c) ? "Slutsålt" : K.status(c) ? "Få kvar" : K.price(c)) + "</small></button>";
    const T = [
      ["Turnén", dates.slice(0, 4).map((c) => line(c, day(c.i), c.c)).join("") + (dates.length > 4 ? "<p>+ " + (dates.length - 4) + " datum till</p>" : "")],
      ["Låtarna", songs.map((t, i) => '<a target="_blank" rel="noopener" href="' + e(K.song(a, t)) + '"><b>' + (i + 1) + "</b><span>" + e(t) + "</span><small>Spela ↗</small></a>").join("")],
      ["Gillar du det här?", sim.map((c) => line(c, c.a, day(c.i) + " · " + c.c)).join("")],
    ];
    if (!T[tab][1]) tab = 0;
    const facts = [w.o && "Från " + w.o, w.y && "bildat " + w.y, dates.length && K.daysTo(dates[0].i) + " dagar till första spelningen"].filter(Boolean).join(" · ");
    return '<div class="fx"><em>Mer om</em><h3>' + e(a) + "</h3><p>" + e(facts) + '</p><div class="tabs">' +
      T.map((t, i) => t[1] ? '<button data-tab="' + i + '" class="' + (i === tab ? "on" : "") + '">' + t[0] + "</button>" : "").join("") +
      '</div><div class="fl">' + T[tab][1] + "</div></div>";
  };
  // Slumphjulet: roliga filter
  const sek = (c) => { const m = String(K.price(c)).match(/(\d[\d ]*)\s*(kr|SEK)/i); return m ? +m[1].replace(/ /g, "") : 0; };
  const WHEEL = [
    ["Överraska mig", up],
    ["Under 300 kr", up.filter((c) => sek(c) > 0 && sek(c) < 300)],
    ["Inom en månad", up.filter((c) => K.daysTo(c.i) <= 31)],
    ["Okänt guld", up.filter((c) => num(c.a) > 0 && num(c.a) < 150000)],
    ["Fredag eller lördag", up.filter((c) => [5, 6].includes(K.dt(c.i).getDay()))],
    ["Sista biljetterna", few.filter((c) => !K.soldOut(c))],
  ];
  let wf = 0, pick = null;
  const wheel = () => {
    const list = WHEEL[wf][1];
    if (!pick && list.length) pick = rnd(list);
    const c = pick;
    return '<div class="sw1"><h3>Slumpa en spelning</h3><div class="chips">' +
      WHEEL.map((f, i) => '<button data-wf="' + i + '" class="' + (i === wf ? "on" : "") + '">' + f[0] + "</button>").join("") + "</div>" +
      (c ? '<div class="pn1 res" style="background-image:linear-gradient(90deg,rgba(14,16,21,.95) 40%,rgba(14,16,21,.4)),url(\'' + e(K.img(c.a)) + "')\"><div><em>" + list.length + " att välja på</em><h3>" + e(c.a) + "</h3><p>" +
        e(day(c.i) + " · " + c.v + ", " + c.c) + "</p><p>" + e([GN[c.a], K.price(c)].filter(Boolean).join(" · ")) + '</p><button class="ld-btn" data-again>Slumpa igen</button><button class="ld-btn g" ' + q(c) + ">Visa</button></div></div>" : "<p>Inget just nu.</p>") + "</div>";
  };

  const BUILD = [
    () => '<div class="pp"><div class="ph1"><em>Riffpulsen</em><em class="t"></em></div><div class="pc"></div><footer><button data-p="-1" aria-label="Föregående">‹</button>' + SLIDES.map((_, i) => '<button class="d" data-s="' + i + '" aria-label="Vy ' + (i + 1) + '"></button>').join("") + '<button data-p="1" aria-label="Nästa">›</button><button data-pause aria-label="Pausa">II</button></footer></div>',
    () => '<div class="pu"><h3>Upptäck mer</h3>' +
      row(IC.new, fresh.length + " nya spelningar", uniq(fresh).slice(0, 3).map((c) => c.a).join(", ") + " med flera", fresh[0] ? q(fresh[0]) : "") +
      row(IC.ticket, few.length + " med få eller inga biljetter", uniq(few).slice(0, 3).map((c) => c.a).join(", ") + " med flera", few[0] ? q(few[0]) : "") +
      row(IC.dice, "Överraska mig", "Slumpa bland " + up.length + " konserter i " + lands + " länder", 'data-mood="5"') + "</div>",
    () => '<div class="pv"><em>Hitta din nästa konsert</em><h3>Vad är du sugen på?</h3>' + moods("big") + "</div>",
    () => '<div class="pd">' + nextCard() + '<div class="pf"><em>Just nu</em><div class="pfl">' + feed(0) + "</div></div>" + stats() + "</div>",
    () => '<div class="pd">' + nextCard() + '<div class="pv"><h3>Vad är du sugen på?</h3>' + moods("small") + "</div></div>",
    focusBox,
    wheel,
    () => wheel().replace("<h3>Slumpa en spelning</h3>", '<h3 class="soft">Hitta något oväntat</h3>').replace("Fredag eller lördag", "Helgspelning").replace("Inom en månad", "Snart"),
  ];

  const css = document.createElement("style");
  css.textContent = `
#px0{min-width:0;min-height:0;height:100%;display:flex;flex-direction:column;overflow:hidden;text-align:left}
#px0 button{font:inherit;color:inherit;cursor:pointer;border:0;background:none;text-align:left}
#px0 em{font-style:normal;font-size:.68rem;letter-spacing:.12em;text-transform:uppercase;color:var(--ac)}
#px0 h3{margin:.1rem 0 .4rem;font-size:1.15rem}#px0 p{margin:0;color:var(--mu);font-size:.82rem}
#px0 small{display:block;color:var(--mu);font-size:.74rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#px0>div{flex:1;min-height:0;display:flex;flex-direction:column;gap:.45rem}
.pp{background:var(--sf);border-radius:12px;padding:.9rem 1.1rem}
.ph1{display:flex;justify-content:space-between;gap:1rem}.ph1 em:first-child{color:var(--mu)}
.pp .pc{flex:1;min-height:0;display:flex;flex-direction:column;justify-content:center;animation:pin .45s ease}
.pp strong{font:600 6.5rem/.85 Teko,sans-serif;color:var(--ac)}
.pp footer{display:flex;gap:.35rem;align-items:center}
#px0 .pp footer button{padding:.1rem .4rem;font-size:1.1rem}
#px0 .pp footer .d{flex:1;height:4px;padding:0;background:var(--bd);overflow:hidden}
#px0 .pp footer .d.on{background:linear-gradient(90deg,var(--ac) 50%,var(--bd) 50%) right/200% 100%;animation:pbar 8s linear forwards}
#px0 .pp.stop .d.on{animation-play-state:paused}
.pp ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:1fr 1fr;gap:.4rem}
#px0 .pp li button{display:block;width:100%;background:var(--soft);border-radius:8px;padding:.4rem .6rem}
.pg{display:flex;align-items:flex-end;gap:5px}.pg i{flex:1;font-style:normal;font-size:.68rem;color:var(--mu);text-align:center}
.pg u{display:block;text-decoration:none;color:var(--tx,#eee)}.pg s{display:block;background:var(--ac);border-radius:3px 3px 0 0;margin-bottom:3px;animation:pup .7s ease;transform-origin:bottom}
.pu h3,.pv h3{margin:0}
#px0 .pr{flex:1;min-height:0;display:flex;align-items:center;gap:.8rem;background:var(--sf);border-radius:12px;padding:.4rem 1rem;transition:transform .15s,background .15s}
#px0 .pr:hover{background:var(--soft);transform:translateX(-4px)}
.pr svg{width:30px;height:30px;color:var(--ac);flex:none}.pr span{flex:1;min-width:0}.pr b{font-size:1.1rem}.pr i{font-style:normal}
.pm{display:grid;grid-template-columns:1fr 1fr;grid-auto-rows:1fr;gap:.45rem;flex:1;min-height:0}
#px0 .pm button{display:grid;align-content:center;background:var(--sf);border-radius:10px;padding:.3rem .8rem;transition:transform .15s,background .15s;min-width:0}
#px0 .pm button:hover{background:var(--soft);transform:translateY(-2px)}
.pm svg{width:22px;height:22px;color:var(--ac)}.pm span{font-weight:600}
#px0 .pm.small{grid-template-columns:1fr 1fr 1fr}#px0 .pm.small small{display:none}#px0 .pm.small button{justify-items:center;font-size:.78rem}
.pn1{display:flex;align-items:center;gap:1rem;background-size:cover;background-position:center 25%;border-radius:12px;padding:.4rem .9rem;flex:none}
.pn1>div{flex:1;min-width:0}.pn1 h3{font:600 1.7rem/1 Teko,sans-serif!important;margin:0 0 .15rem!important}
.pn1 p{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-bottom:.4rem!important;color:#dde2e8!important}
#px0 .pn1 .ld-btn{font-size:.75rem;padding:.25rem .6rem;text-align:center}#px0 .pn1 button.ld-btn{border:1px solid #666}#px0 .pn1 button[data-again]{background:var(--ac);border-color:var(--ac)}
.pn1>strong{font:600 3.6rem/.9 Teko,sans-serif;color:var(--ac);text-align:center}.pn1>strong small{font:400 .72rem system-ui;color:#dde2e8}
.pf{flex:1;min-height:0;display:flex;flex-direction:column}
.pfl{flex:1;display:flex;flex-direction:column;justify-content:space-around;min-height:0;animation:pin .45s ease}
#px0 .pfl button{display:grid;grid-template-columns:4.6rem 1fr auto;gap:.5rem;align-items:center;border-bottom:1px solid var(--bd);padding:.2rem 0;width:100%}
#px0 .pfl em.w{color:#e8b13a}.pfl b{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#px0 .pfl{overflow:hidden}#px0 .pfl button{height:2rem;flex:none;margin:0;padding:0;border-radius:0}
.ps{flex:none;line-height:1.3;display:flex;justify-content:space-between;color:var(--mu);font-size:.78rem}.ps b{font:600 1.5rem Teko,sans-serif;color:var(--ac);margin-right:.3rem}
.fx{background:var(--sf);border-radius:12px;padding:.8rem 1rem}
#px0 .fx h3{font:600 1.7rem/1.05 Teko,sans-serif;margin:0}
#px0 .tabs{display:flex;gap:.3rem;margin:.3rem 0}
#px0 .tabs button,#px0 .chips button{font-size:.75rem;padding:.25rem .65rem;border-radius:99px;background:var(--soft);margin:0}
#px0 .tabs button.on,#px0 .chips button.on{background:var(--ac);color:#111}
.fl{flex:1;min-height:0;overflow:hidden;display:flex;flex-direction:column;animation:pin .4s ease}
#px0 .fl>button,.fl>a{display:grid;grid-template-columns:auto 1fr auto;gap:.7rem;align-items:center;width:100%;padding:.32rem 0;margin:0;border-bottom:1px solid var(--bd);border-radius:0;color:inherit;text-decoration:none;font-size:.85rem}
.fl span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.chips{display:flex;flex-wrap:wrap;gap:.3rem}
#px0 .pn1.res{flex:1;min-height:0;background-position:center 25%}
#dt .ld-hero>div.hx{position:absolute;z-index:4;top:0;right:0;bottom:0;width:49%;max-width:none;padding:1rem 1.1rem 2.8rem;display:flex;flex-direction:column;justify-content:space-between;gap:.5rem;background:linear-gradient(90deg,transparent,rgba(12,14,18,.92) 18%);opacity:0;transform:translateX(14px);transition:opacity .25s,transform .25s;pointer-events:none;overflow:hidden}
#dt .ld-hero:hover>div.hx,#dt .ld-hero:focus-within>div.hx{opacity:1;transform:none;pointer-events:auto}
.hx .cols{display:flex;gap:1rem;padding-left:1.5rem;min-width:0}.hx section{flex:1;min-width:0}
.hx em{font-style:normal;font-size:.66rem;letter-spacing:.12em;text-transform:uppercase;color:var(--ac)}
#dt .ld-hero .hx p{margin:.3rem 0 0;font-size:.82rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.hx a{color:inherit;text-decoration:none}
.hx footer{padding-left:2rem}.hx footer div{display:flex;flex-wrap:wrap;gap:.3rem;margin-top:.3rem}.hx footer span{font-size:.72rem;background:#ffffff1a;border-radius:99px;padding:.15rem .55rem}
#px0 h3.soft{font:600 1.5rem Teko,sans-serif;letter-spacing:.02em;text-transform:none;border:0;padding:0;color:inherit}
body.calm #dt .ld-cards{grid-template-columns:repeat(auto-fill,minmax(245px,1fr));gap:0 .6rem}
body.calm #dt .ld-cc{display:flex;flex-direction:row;align-items:center;gap:.6rem;padding:.4rem;background:none;border:1px solid var(--bd);margin-bottom:.6rem}
body.calm #dt .ld-ci{width:48px;height:48px;flex:none;border-radius:8px}
body.calm #dt .ld-cc>span:last-child{min-width:0;padding:0}
body.calm #dt .ld-cc b,body.calm #dt .ld-cc small{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
body.calm #dt .ld-cc small+small,body.calm #dt .ld-tag{display:none}
.pbar{position:fixed;z-index:99;left:50%;bottom:10px;transform:translateX(-50%);display:flex;gap:.3rem;background:#202733;border:1px solid #465162;border-radius:99px;padding:.3rem .5rem;white-space:nowrap;box-shadow:0 8px 30px #0009}
.pbar a,.pbar button{font:13px system-ui;color:#ecebe6;background:none;border:0;border-radius:99px;padding:.3rem .7rem;cursor:pointer;text-decoration:none}
.pbar .on{background:var(--ac);color:#111}
@keyframes pin{from{opacity:0;transform:translateY(8px)}}@keyframes pup{from{transform:scaleY(0)}}@keyframes pbar{to{background-position:left}}
@media(prefers-reduced-motion:reduce){#px0 *{animation:none!important;transition:none!important}}`;
  document.head.appendChild(css);

  // Utökad info när man håller över fokusbilden
  const hover = () => {
    const hero = document.querySelector("#dt .ld-hero"), a = focusName();
    const old = hero && hero.querySelector(".hx");
    if (!hero || cur !== 7) return old && old.remove();
    if (old && old.dataset.a === a) return;
    if (old) old.remove();
    const dates = up.filter((c) => c.a === a), songs = (TT[a] || []).slice(0, 3);
    const sim = uniq((RA[a] || []).map((n) => up.find((c) => c.a === n)).filter(Boolean)).slice(0, 3);
    const x = document.createElement("div");
    x.className = "hx";
    x.dataset.a = a;
    x.innerHTML = '<div class="cols"><section><em>Turnén</em>' + dates.slice(0, 4).map((c) => "<p><b>" + e(day(c.i)) + "</b> " + e(c.c) + "</p>").join("") +
      (dates.length > 4 ? "<small>+ " + (dates.length - 4) + " datum till</small>" : "") + "</section>" +
      (songs.length ? "<section><em>Mest spelade</em>" + songs.map((t) => '<p><a target="_blank" rel="noopener" href="' + e(K.song(a, t)) + '">▶ ' + e(t) + "</a></p>").join("") + "</section>" : "") + "</div>" +
      (sim.length ? '<footer><em>Gillar du det här?</em><div>' + sim.map((c) => "<span>" + e(c.a) + " · " + e(day(c.i)) + "</span>").join("") + "</div></footer>" : "");
    hero.appendChild(x);
  };

  let cur = start, slide = 0, off = 0, stop = false, timer = 0, tick = 0;
  const bar = document.createElement("nav");
  bar.className = "pbar";
  bar.innerHTML = '<a href="design/panel/">‹ Alla förslag</a>' + PANELS.map((p, i) => '<button data-v="' + i + '" title="' + p[0] + '">' + (i + 1) + "</button>").join("");
  document.body.appendChild(bar);

  const count = (root) => root.querySelectorAll("[data-count]").forEach((el) => {
    const to = +el.dataset.count;
    delete el.dataset.count;
    const t0 = performance.now();
    const step = (t) => {
      const k = Math.min(1, (t - t0) / 900);
      el.textContent = Math.round(to * (1 - Math.pow(1 - Math.max(0, k), 3)));
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  });
  const show = (i) => {
    const root = document.getElementById("px0"), pc = root.querySelector(".pc");
    slide = (i + SLIDES.length) % SLIDES.length;
    pc.innerHTML = SLIDES[slide][1]();
    pc.style.animation = "none";
    pc.offsetHeight;
    pc.style.animation = "";
    root.querySelector(".ph1 .t").textContent = SLIDES[slide][0];
    root.querySelectorAll(".d").forEach((d, k) => (d.classList.remove("on"), d.offsetWidth, d.classList.toggle("on", k === slide)));
    count(pc);
    tick = 0;
  };
  const render = () => {
    const root = document.getElementById("px0");
    if (!root) return;
    document.body.classList.toggle("calm", cur === 7);
    root.innerHTML = BUILD[cur]();
    hover();
    bar.querySelectorAll("button").forEach((b) => b.classList.toggle("on", +b.dataset.v === cur));
    stop = false;
    if (cur === 0) show(slide);
    count(root);
  };
  // Sajten ritar om startsidan ibland; lägg då tillbaka förslaget.
  const mount = () => {
    hover();
    const t = document.querySelector("#dt .ld-tiles");
    if (!t) {
      if (cur === 5 && focusName() !== shown && document.getElementById("px0")) render();
      return;
    }
    const d = document.createElement("div");
    d.id = "px0";
    d.className = "ld-tiles-x";
    d.style.cssText = "grid-column:2;grid-row:1";
    t.replaceWith(d);
    render();
  };
  new MutationObserver(mount).observe(document.getElementById("dt"), { childList: true, subtree: true });
  mount();
  clearInterval(timer);
  timer = setInterval(() => {
    const root = document.getElementById("px0");
    if (!root || document.hidden || stop || root.matches(":hover")) return;
    tick++;
    if (cur === 0 && tick >= 8) show(slide + 1);
    const fl = cur === 3 && tick % 5 === 0 && root.querySelector(".pfl");
    if (fl) {
      off = (off + 2) % news.length;
      fl.outerHTML = '<div class="pfl">' + feed(off) + "</div>";
    }
  }, 1000);
  document.addEventListener("click", (ev) => {
    const b = ev.target.closest(".pbar button,#px0 button");
    if (!b) return;
    const d = b.dataset;
    if (d.v !== undefined) { cur = +d.v; history.replaceState(null, "", location.pathname + location.search); return render(); }
    if (d.s !== undefined) return show(+d.s);
    if (d.p !== undefined) return show(slide + +d.p);
    if (d.pause !== undefined) {
      stop = !stop;
      b.textContent = stop ? "▶" : "II";
      return b.closest(".pp").classList.toggle("stop", stop);
    }
    if (d.tab !== undefined) { tab = +d.tab; return render(); }
    if (d.wf !== undefined) { wf = +d.wf; pick = null; return render(); }
    if (d.again !== undefined) { pick = null; return render(); }
    if (d.mood !== undefined) {
      if (+d.mood === 4) return document.getElementById("mf").click();
      const pick = rnd(MOODS[+d.mood][2]);
      if (!pick) return;
      const h = document.createElement("button");
      h.dataset.nq = "c";
      h.dataset.q = pick.a;
      h.hidden = true;
      document.getElementById("px0").appendChild(h);
      h.click();
      h.remove();
    }
  });
}
