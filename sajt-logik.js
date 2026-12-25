/* Gemensam logik för designförslagen. Läser samma data.js som sajten. */
var K = (function () {
  var WD = ["sön", "mån", "tis", "ons", "tor", "fre", "lör"],
    WDL = ["söndag", "måndag", "tisdag", "onsdag", "torsdag", "fredag", "lördag"],
    MO = ["jan", "feb", "mar", "apr", "maj", "jun", "jul", "aug", "sep", "okt", "nov", "dec"],
    MOL = [
      "januari",
      "februari",
      "mars",
      "april",
      "maj",
      "juni",
      "juli",
      "augusti",
      "september",
      "oktober",
      "november",
      "december",
    ];
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function safe(u) {
    return /^https:\/\//.test(u || "") ? u : "#";
  }
  function dt(i) {
    var p = i.split("-");
    return new Date(+p[0], +p[1] - 1, +p[2]);
  }
  function today() {
    var d = new Date();
    d.setHours(0, 0, 0, 0);
    return d;
  }
  function daysTo(i) {
    return Math.round((dt(i) - today()) / 864e5);
  }
  function base(a) {
    return String(a)
      .replace(/\s+\(.*\)\s*$/, "")
      .split(/ & | – |: /)[0];
  }
  function img(a) {
    var u = IB[a] || IB[base(a)] || "";
    return /^(bilder\/|https:\/\/)/.test(u) ? u : "";
  }
  /* Festivalens största band (flest lyssnare) som har en bild; utan siffror gäller ordningen i line-upen */
  function topBand(x) {
    var bast = "", mest = -1;
    (x.b || []).forEach(function (b) {
      if (!img(b)) return;
      var n = listenerNumber(LS[b] || LS[b.replace(/\s+\(.*\)\s*$/, "")]);
      if (n > mest) { bast = b; mest = n; }
    });
    return bast;
  }
  var FBILD = new Map();
  function fimg(x) {
    if (!FBILD.has(x)) FBILD.set(x, img(topBand(x)));
    return FBILD.get(x);
  }
  function tmb(u) {
    return u.replace(/^bilder\//, "bilder/t/").replace("/image/ab6761610000e5eb", "/image/ab6761610000f178");
  }
  function thi(u, n, nm) {
    return (
      '<img src="' +
      esc(tmb(u)) +
      '" alt="" width="63" height="63" decoding="async"' +
      (n ? ' loading="lazy"' : "") +
      ' data-f="' +
      esc(u) +
      '" data-i="' +
      esc(ini(nm || "")) +
      '" onerror="var s=this;if(s.src!==s.dataset.f){s.src=s.dataset.f}else{s.onerror=null;s.parentNode.textContent=s.dataset.i}">'
    );
  }
  function pic(x) {
    return x.n ? fimg(x) : img(x.a);
  }
  function sp(b) {
    return SID[b]
      ? "https://open.spotify.com/artist/" + SID[b]
      : "https://open.spotify.com/search/" + encodeURIComponent(b) + "/artists";
  }
  function song(a, t) {
    return "https://open.spotify.com/search/" + encodeURIComponent(base(a) + " " + t);
  }
  function isNew(x) {
    return !!x.ad && Date.now() - dt(x.ad).getTime() < 5 * 864e5;
  }
  /* Band som kommit till festivalens line-up under den senaste veckan (x.bad = {band: datum}) */
  function newBand(x, b) {
    var d = x.bad && x.bad[b];
    return !!d && Date.now() - dt(d).getTime() < 5 * 864e5;
  }
  function name(x) {
    return x.n || x.a;
  }
  function place(x) {
    return x.n ? x.pl : x.v + ", " + x.c;
  }
  function city(x) {
    return x.n ? String(x.pl).split(",").pop().trim() : x.c;
  }
  function status(x) {
    return TS[name(x) + "|" + x.i] || "";
  }
  function soldOut(x) {
    /* "4-dagarspass slutsålt" gäller bara en biljettyp, inte hela festivalen */
    return /^(slutsål|utsål)/i.test(status(x));
  }
  function price(x) {
    return x.n ? x.p : CP[x.a + "|" + x.i] || "";
  }
  /* Festivalens pristext (F.p) delad i korta rader: {n: biljettyp, p: pris, s: status}. Texten i datan ändras aldrig.
     Avgifter och meningar utan biljettyp hamnar i ovr. Hittas inga rader är rader tom och ovr har hela texten.
     stangt: inget av det som har pris går att köpa direkt (slutsålt, lottning eller inte släppt). */
  var BELOPP = /(\d{1,3}(?: \d{3})+|\d+)(?:,\d+)?(?:–(?:\d{1,3}(?: \d{3})+|\d+)(?:,\d+)?)? ?(?:kr|SEK|NOK|DKK|EUR|PLN|CZK|€|£)(?![a-zåäö])/i;
  var STANGT = /slutsål|utsål|lottning|släpps/i;
  function stor1(t) {
    return t.charAt(0).toUpperCase() + t.slice(1);
  }
  function biljettdel(del) {
    var r = { n: "", p: "", s: "", avg: "" },
      s = [],
      m = del.match(BELOPP);
    if (!m) {
      m = del.match(/^(.+?)\s+((?:är )?(?:slutsål|utsål)\S*|släpps\s.+|finns)$/i);
      if (!m) return null;
      r.n = stor1(m[1]);
      r.s = stor1(m[2].replace(/^är /i, ""));
      return r;
    }
    var fore = del.slice(0, m.index).trim(),
      efter = del.slice(m.index + m[0].length).trim(),
      pre = fore.match(/(?:^|\s)(från|cirka)$/i);
    if (pre) fore = fore.slice(0, pre.index).trim();
    r.p = (pre ? pre[1].toLowerCase() + " " : "") + m[0];
    efter = efter
      .replace(/\(([^)]*)\)/g, function (_, t) {
        s.push(t);
        return " ";
      })
      .replace(new RegExp("\\+\\s*(" + BELOPP.source + ")?\\s*(avgift)?", "i"), function (h, b, _x, a) {
        if (!b && !a) return h;
        r.avg = b || "ja";
        return " ";
      })
      .replace(/\bvia lottning\b/i, function () {
        s.push("lottning");
        return " ";
      })
      .replace(/\s+/g, " ")
      .trim();
    if (efter && !fore) fore = efter;
    else if (efter) s.unshift(efter);
    r.n = stor1(fore);
    r.s = stor1(s.join(", "));
    return r;
  }
  function biljetter(text, st) {
    var o = { rader: [], ovr: [], st: st || "", stangt: false },
      avg = [];
    String(text || "")
      .split(/\.\s+(?=[A-ZÅÄÖ0-9”"])/)
      .forEach(function (men) {
        men = men.replace(/\.$/, "").trim();
        if (!men) return;
        /* komma inom parentes delar inte */
        var delar = men.split(/,\s+(?![^(]*\))/),
          R = delar.map(biljettdel);
        if (!R.some(Boolean)) return o.ovr.push(men);
        R.forEach(function (r, i) {
          if (!r) return o.ovr.push(stor1(delar[i]));
          /* "VIP 1 dag från 249 €, 3 dagar från 389 €": VIP gäller hela meningen */
          if (i && /^VIP\b/.test(men) && /^\d/.test(r.n)) r.n = "VIP " + r.n;
          if (r.avg) avg.push(r);
          o.rader.push(r);
        });
      });
    o.ovr = o.ovr.map(function (t) {
      return /^\d+ år$/.test(t) ? "Åldersgräns " + t : t;
    });
    if (o.rader.length > 1)
      o.rader.forEach(function (r) {
        if (!r.n) r.n = "Biljett";
      });
    if (avg.length)
      o.ovr.unshift(
        "Avgift tillkommer" +
          (avg.some(function (r) { return r.avg != "ja"; })
            ? ": " +
              avg
                .map(function (r) {
                  return (o.rader.length > 1 ? r.n + " " : "") + r.avg;
                })
                .join(", ")
            : avg.length < o.rader.length
              ? " för " + avg.map(function (r) { return r.n; }).join(", ")
              : ""),
      );
    /* Statusen (TS) visas bara en gång: gäller den en av raderna hamnar den där */
    var m = o.st.match(/^(.+?)\s+(slutsål\S*)$/i);
    o.rader.forEach(function (r) {
      if (m && r.n.toLowerCase() == m[1].toLowerCase()) {
        if (!/slutsål/i.test(r.s)) r.s = stor1(m[2]) + (r.s ? ", " + r.s : "");
        o.st = "";
      }
    });
    var allt = /^slutsål|^utsål/i.test(o.st);
    if (allt)
      o.rader.forEach(function (r) {
        if (/^slutsål\S*$/i.test(r.s)) r.s = "";
      });
    o.stangt =
      allt ||
      (o.rader.some(function (r) { return r.p; }) &&
        o.rader.every(function (r) { return STANGT.test(r.s); }));
    return o;
  }
  /* Raderna som HTML, samma på sajten och på festivalens egen sida */
  function biljettrader(o) {
    var fast = function (t) {
      return esc(t.replace(/(\d) (?=\d{3}\b|kr\b|[A-Z]{3}\b|€|£)/g, "$1\u00a0"));
    };
    return (
      '<ul class="bjt">' +
      o.rader
        .map(function (r) {
          return (
            "<li><b>" + fast(r.n) + "</b> " +
            '<span>' + (r.p ? '<span class="bjp">' + fast(r.p) + "</span>" : "") +
            (r.s ? (r.p ? " · " : "") + '<span class="bjs">' + fast(r.s) + "</span>" : "") +
            "</span></li>"
          );
        })
        .join("") +
      "</ul>" +
      (o.ovr.length ? '<small class="av">' + fast(o.ovr.join(". ")) + "</small>" : "")
    );
  }
  function dayTxt(x) {
    if (x.n) {
      var r = String(x.d).match(/^\s*(\d+\s*[–-]\s*\d+)/);
      if (r) return r[1].replace(/\s/g, "");
    }
    return String(+x.i.slice(8));
  }
  function km(c) {
    var P = CO[c];
    if (!P) return null;
    var t = Math.PI / 180,
      a = 57.78,
      b = 14.16;
    return (
      Math.round(
        (2 *
          6371 *
          Math.asin(
            Math.sqrt(
              Math.pow(Math.sin(((P[0] - a) * t) / 2), 2) +
                Math.cos(a * t) * Math.cos(P[0] * t) * Math.pow(Math.sin(((P[1] - b) * t) / 2), 2),
            ),
          )) /
          10,
      ) * 10
    );
  }
  function nf(n) {
    return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, " ");
  }
  function fans(x) {
    var a = x.a,
      n = typeof DF != "undefined" && (DF[a] || DF[base(a)]);
    return n
      ? (n >= 1e6 ? String(Math.round(n / 1e5) / 10).replace(".", ",") + " miljoner" : nf(n)) +
          " fans på Deezer"
      : "";
  }
  for (const k in LS) LS[k] = String(LS[k]).replace(/\s*\(nära gränsen\)|,?\s*nära gränsen/gi, "");
  function listeners(x) {
    var t = LS[x.a] ? LS[x.a] + " lyssnare per månad på Spotify" : fans(x);
    return t ? t.charAt(0).toUpperCase() + t.slice(1) : t;
  }
  function land(x) {
    return typeof LB != "undefined" ? LB[x.a] || LB[base(x.a)] || "" : "";
  }
  function when(i) {
    var n = daysTo(i);
    if (n < 0) return "";
    if (n == 0) return "i dag";
    if (n == 1) return "i morgon";
    if (n < 7) return "om " + n + " dagar";
    if (n < 60) return "om " + Math.round(n / 7) + " veckor";
    return "om " + Math.round(n / 30.4) + " månader";
  }
  var FAV = {};
  try {
    FAV = JSON.parse(localStorage.getItem("fav") || "{}");
  } catch (e) {}
  function fav(a) {
    return !!FAV[a];
  }
  function togFav(a) {
    if (FAV[a]) delete FAV[a];
    else FAV[a] = 1;
    try {
      localStorage.setItem("fav", JSON.stringify(FAV));
    } catch (e) {}
    return !!FAV[a];
  }
  var S = { mode: "c", q: "", co: "", ci: [], ge: [], from: "", to: "", fav: false, ny: false, free: false };
  function all() {
    return S.mode == "f" ? F : C;
  }
  var GR = [
    ["Thrash & groove", /thrash|groove metal|crossover/],
    ["Death metal", /death(?!core)|grind/],
    ["Black metal", /black|viking/],
    ["Doom, stoner & sludge", /doom|stoner|sludge|postmetal|post-metal|drone|funeral|desert/],
    ["Power & symfonisk", /power|symfonisk|gothic metal/],
    ["Progressivt", /progressiv|djent|teknisk metal/],
    ["Metalcore & hardcore", /metalcore|deathcore|hardcore|mathcore|electronicore|screamo/],
    ["Alternativ, nu & industrial metal", /alternativ metal|nu metal|industrial|neue/],
    ["Punk", /punk/],
    ["Alternativ, indie & grunge", /alternativ rock|indie|grunge|emo\b|garage|shoegaze/],
    ["Blues- & psykedelisk rock", /blues|psykedelisk|stonerrock/],
    ["Rock", /\brock\b|rock$|new wave/],
  ];
  function pk(D, a) {
    var b = a.replace(/\s+\(.*\)\s*$/, "");
    return D[a] != null ? D[a] : D[b] != null ? D[b] : D[b.split(/ & | – |: | \+ /)[0].trim()];
  }
  /* GENRETAXONOMI START (genererad av verktyg/genre_filter.py) */
  var GT = {"genrer":{"alternative metal":["Alternativ metal",[]],"alternative rock":["Alternativ rock",[]],"arena rock":["Arenarock",[]],"atmospheric black metal":["Atmosfärisk black metal",["black metal"]],"beatdown hardcore":["Beatdown hardcore",["hardcore punk"]],"black metal":["Black metal",[]],"blackened death metal":["Blackened death metal",["black metal","death metal"]],"blackened deathcore":["Blackened deathcore",["deathcore"]],"blackgaze":["Blackgaze",["black metal","post-black metal","shoegaze"]],"blues rock":["Bluesrock",[]],"brutal death metal":["Brutal death metal",["death metal"]],"crossover thrash":["Crossover thrash",["hardcore punk","thrash metal"]],"death metal":["Death metal",[]],"death-doom":["Death-doom",["death metal","doom metal"]],"deathcore":["Deathcore",["metalcore"]],"desert rock":["Desert rock",["stoner rock"]],"djent":["Djent",["progressive metal"]],"doom metal":["Doom metal",[]],"drone metal":["Drone metal",["doom metal"]],"electronicore":["Electronicore",["metalcore"]],"emo":["Emo",[]],"epic doom metal":["Epic doom",["doom metal"]],"epic heavy metal":["Epic heavy metal",["heavy metal"]],"folk metal":["Folkmetal",[]],"folk punk":["Folkpunk",["punk rock"]],"funeral doom":["Funeral doom",["doom metal"]],"garage rock":["Garagerock",[]],"glam metal":["Glam metal",["hard rock","heavy metal"]],"glam rock":["Glamrock",[]],"goregrind":["Goregrind",["grindcore"]],"gothic metal":["Gotisk metal",[]],"gothic rock":["Gotisk rock",[]],"grindcore":["Grindcore",[]],"groove metal":["Groove metal",["thrash metal"]],"grunge":["Grunge",[]],"hard rock":["Hårdrock",[]],"hardcore punk":["Hardcore punk",[]],"heavy metal":["Heavy metal",[]],"heavy psych":["Heavy psych",["psychedelic rock"]],"indie rock":["Indierock",["alternative rock"]],"industrial":["Industrial",[]],"industrial metal":["Industrial metal",[]],"mathcore":["Mathcore",["metalcore"]],"melodic black metal":["Melodisk black metal",["black metal"]],"melodic death metal":["Melodisk death metal",["death metal"]],"melodic deathcore":["Melodisk deathcore",["deathcore"]],"melodic hardcore":["Melodisk hardcore",["hardcore punk"]],"melodic metalcore":["Melodisk metalcore",["metalcore"]],"melodic rock":["Melodisk rock",[]],"metalcore":["Metalcore",[]],"new wave":["New wave",[]],"noise rock":["Noiserock",[]],"nu metal":["Nu metal",[]],"nwobhm":["NWOBHM",["traditional heavy metal"]],"old school death metal":["Old school death metal",["death metal"]],"pagan metal":["Pagan metal",["folk metal"]],"pirate metal":["Pirate metal",["folk metal","power metal"]],"pop punk":["Poppunk",["punk rock"]],"post-black metal":["Post-black metal",["black metal"]],"post-grunge":["Post-grunge",["grunge"]],"post-hardcore":["Post-hardcore",[]],"post-metal":["Postmetal",[]],"post-punk":["Postpunk",[]],"post-rock":["Postrock",[]],"power metal":["Power metal",["heavy metal"]],"progressive death metal":["Progressiv death metal",["death metal","progressive metal"]],"progressive metal":["Progressiv metal",[]],"progressive metalcore":["Progressiv metalcore",["metalcore","progressive metal"]],"progressive rock":["Progressiv rock",[]],"psychedelic rock":["Psykedelisk rock",[]],"punk rock":["Punkrock",[]],"raw black metal":["Rå black metal",["black metal"]],"rock":["Rock",[]],"screamo":["Screamo",["post-hardcore"]],"shoegaze":["Shoegaze",["alternative rock"]],"skate punk":["Skatepunk",["punk rock"]],"sludge metal":["Sludge metal",["doom metal"]],"southern rock":["Southern rock",[]],"speed metal":["Speed metal",["heavy metal"]],"stoner metal":["Stonermetal",["doom metal"]],"stoner rock":["Stonerrock",[]],"symphonic black metal":["Symfonisk black metal",["black metal","symphonic metal"]],"symphonic death metal":["Symfonisk death metal",["death metal","symphonic metal"]],"symphonic deathcore":["Symfonisk deathcore",["deathcore","symphonic metal"]],"symphonic metal":["Symfonisk metal",[]],"symphonic power metal":["Symfonisk power metal",["power metal"]],"technical death metal":["Teknisk death metal",["death metal"]],"technical deathcore":["Teknisk deathcore",["deathcore"]],"technical metal":["Teknisk metal",["progressive metal"]],"thrash metal":["Thrash metal",["heavy metal"]],"traditional heavy metal":["Traditional heavy metal",["heavy metal"]],"viking metal":["Viking metal",["folk metal"]]},"alias":{"alt metal":"alternative metal","alt rock":"alternative rock","alternativ metal":"alternative metal","alternativ rock":"alternative rock","alternative":"alternative rock","alternative metal":"alternative metal","alternative rock":"alternative rock","arena rock":"arena rock","arenarock":"arena rock","atmosfärisk black metal":"atmospheric black metal","atmospheric black metal":"atmospheric black metal","beatdown":"beatdown hardcore","beatdown hardcore":"beatdown hardcore","black metal":"black metal","blackened death metal":"blackened death metal","blackened deathcore":"blackened deathcore","blackened hardcore":"blackened death metal","blackened metal":"black metal","blackgaze":"blackgaze","blues rock":"blues rock","bluesrock":"blues rock","brutal death":"brutal death metal","brutal death metal":"brutal death metal","classic heavy metal":"traditional heavy metal","classic metal":"traditional heavy metal","crossover thrash":"crossover thrash","death doom":"death-doom","death doom metal":"death-doom","death metal":"death metal","death-doom":"death-doom","death/doom":"death-doom","deathcore":"deathcore","desert rock":"desert rock","djent":"djent","djent metal":"djent","doom":"doom metal","doom death":"death-doom","doom metal":"doom metal","drone doom":"drone metal","drone doom metal":"drone metal","drone metal":"drone metal","electronic metalcore":"electronicore","electronicore":"electronicore","emo":"emo","emo punk":"emo","emocore":"emo","epic doom":"epic doom metal","epic doom metal":"epic doom metal","epic heavy metal":"epic heavy metal","epic metal":"epic heavy metal","folk":"folk metal","folk metal":"folk metal","folk punk":"folk punk","folkmetal":"folk metal","folkpunk":"folk punk","funeral doom":"funeral doom","funeral doom metal":"funeral doom","garage rock":"garage rock","garagerock":"garage rock","glam metal":"glam metal","glam rock":"glam rock","glamrock":"glam rock","goregrind":"goregrind","goth":"gothic rock","goth rock":"gothic rock","gothic":"gothic rock","gothic metal":"gothic metal","gothic rock":"gothic rock","gotisk metal":"gothic metal","gotisk rock":"gothic rock","grind":"grindcore","grindcore":"grindcore","groove metal":"groove metal","grunge":"grunge","hard rock":"hard rock","hard-rock":"hard rock","hardcore":"hardcore punk","hardcore punk":"hardcore punk","heavy":"heavy metal","heavy metal":"heavy metal","heavy psych":"heavy psych","heavy psychedelic rock":"heavy psych","hårdrock":"hard rock","indie rock":"indie rock","indierock":"indie rock","industrial":"industrial","industrial metal":"industrial metal","industrial rock":"industrial","math core":"mathcore","mathcore":"mathcore","melodeath":"melodic death metal","melodic black metal":"melodic black metal","melodic death":"melodic death metal","melodic death metal":"melodic death metal","melodic deathcore":"melodic deathcore","melodic hardcore":"melodic hardcore","melodic metalcore":"melodic metalcore","melodic rock":"melodic rock","melodisk black metal":"melodic black metal","melodisk death metal":"melodic death metal","melodisk deathcore":"melodic deathcore","melodisk hardcore":"melodic hardcore","melodisk metalcore":"melodic metalcore","melodisk rock":"melodic rock","metal":"heavy metal","metalcore":"metalcore","new wave":"new wave","new wave of british heavy metal":"nwobhm","noise rock":"noise rock","noiserock":"noise rock","nu metal":"nu metal","nu-metal":"nu metal","numetal":"nu metal","nwobhm":"nwobhm","old school death":"old school death metal","old school death metal":"old school death metal","oldschool death metal":"old school death metal","orchestral black metal":"symphonic black metal","pagan":"pagan metal","pagan metal":"pagan metal","pirate metal":"pirate metal","pop punk":"pop punk","pop-punk":"pop punk","poppunk":"pop punk","post black metal":"post-black metal","post hardcore":"post-hardcore","post metal":"post-metal","post-black":"post-black metal","post-black metal":"post-black metal","post-grunge":"post-grunge","post-hardcore":"post-hardcore","post-metal":"post-metal","post-punk":"post-punk","post-rock":"post-rock","postmetal":"post-metal","postpunk":"post-punk","postrock":"post-rock","power metal":"power metal","prog":"progressive rock","prog metal":"progressive metal","prog metalcore":"progressive metalcore","prog rock":"progressive rock","progressiv death metal":"progressive death metal","progressiv extrem metal":"progressive metal","progressiv metal":"progressive metal","progressiv metalcore":"progressive metalcore","progressiv rock":"progressive rock","progressive":"progressive rock","progressive death metal":"progressive death metal","progressive extreme metal":"progressive metal","progressive metal":"progressive metal","progressive metalcore":"progressive metalcore","progressive rock":"progressive rock","psychedelic metal":"heavy psych","psychedelic rock":"psychedelic rock","psykedelisk rock":"psychedelic rock","punk":"punk rock","punk rock":"punk rock","punkrock":"punk rock","raw black metal":"raw black metal","rock":"rock","rå black metal":"raw black metal","screamo":"screamo","shoegaze":"shoegaze","skate punk":"skate punk","skatepunk":"skate punk","sludge":"sludge metal","sludge metal":"sludge metal","southern rock":"southern rock","speed metal":"speed metal","stoner":"stoner rock","stoner doom":"stoner metal","stoner metal":"stoner metal","stoner rock":"stoner rock","stonermetal":"stoner metal","stonerrock":"stoner rock","symfonisk black metal":"symphonic black metal","symfonisk death metal":"symphonic death metal","symfonisk deathcore":"symphonic deathcore","symfonisk metal":"symphonic metal","symfonisk power metal":"symphonic power metal","symphonic":"symphonic metal","symphonic black metal":"symphonic black metal","symphonic death metal":"symphonic death metal","symphonic deathcore":"symphonic deathcore","symphonic metal":"symphonic metal","symphonic power metal":"symphonic power metal","tech death":"technical death metal","tech metal":"technical metal","techdeath":"technical death metal","technical death":"technical death metal","technical death metal":"technical death metal","technical deathcore":"technical deathcore","technical metal":"technical metal","technical thrash metal":"thrash metal","teknisk death metal":"technical death metal","teknisk deathcore":"technical deathcore","teknisk metal":"technical metal","thrash":"thrash metal","thrash metal":"thrash metal","traditional heavy metal":"traditional heavy metal","traditional metal":"traditional heavy metal","viking":"viking metal","viking metal":"viking metal"},"fast":["alternative metal","alternative rock","arena rock","black metal","blues rock","death metal","deathcore","djent","doom metal","emo","folk metal","garage rock","glam rock","gothic metal","gothic rock","grindcore","groove metal","grunge","hard rock","hardcore punk","heavy metal","industrial","industrial metal","melodic death metal","melodic rock","metalcore","new wave","noise rock","nu metal","post-hardcore","post-metal","post-punk","post-rock","power metal","progressive metal","progressive rock","psychedelic rock","punk rock","rock","sludge metal","southern rock","stoner metal","stoner rock","symphonic metal","thrash metal","traditional heavy metal"],"minArtister":3,"minStora":2,"minPoang":0.12,"vikt":[0.4,0.35,0.25]};
  /* GENRETAXONOMI SLUT */
  function genreKey(text) {
    var n = String(text || "").trim().toLowerCase().replace(/\s+music$/, "").replace(/_/g, " ").replace(/\s+/g, " ");
    return Object.prototype.hasOwnProperty.call(GT.alias, n) ? GT.alias[n] : null;
  }
  function genreMatches(label, query) {
    var q = String(query || "").trim().toLowerCase(), k = genreKey(label);
    return String(label).toLowerCase().includes(q) || !!k &&
      (k.includes(q) || Object.keys(GT.alias).some(function (a) { return GT.alias[a] === k && a.includes(q); }));
  }
  function directGenreKeys(text) {
    if (!text) return [];
    var whole = genreKey(text);
    if (whole) return [whole];
    return Array.from(new Set(String(text).split(/\s*[/;]\s*/).map(genreKey).filter(Boolean)));
  }
  function ancestors(k, out) {
    out = out || new Set();
    if (!GT.genrer[k] || out.has(k)) return out;
    out.add(k);
    GT.genrer[k][1].forEach(function (f) { ancestors(f, out); });
    return out;
  }
  function listenerNumber(s) {
    s = String(s || "").toLowerCase().replace(/\u00a0/g, " ");
    // Kombinerade lyssnartexter beskriver flera band, inte en unik artist.
    if ((s.match(/cirka/g) || []).length > 1) return 0;
    var m = s.match(/([\d,.]+)\s*miljon/);
    if (m) return Math.round(Number(m[1].replace(",", ".")) * 1e6) || 0;
    m = s.match(/([\d ]*\d)/);
    return m ? Number(m[1].replace(/ /g, "")) || 0 : 0;
  }
  function artistKey(a) {
    var sid = SID[a];
    // En artist med flera namn eller turnédatum ska inte räknas flera gånger.
    return sid ? "sid:" + sid : "namn:" + String(a).normalize("NFC").trim().toLowerCase();
  }
  function genreRanking() {
    // Alla redan sparade artistgenrer, inte antalet aktuella konserter. Varje
    // artisträkning är unik per genre. Lyssnarantal är en proxy, inte unika fans.
    var artister = new Map(), stats = Object.create(null);
    Object.keys(GN).forEach(function (a) {
      var genres = directGenreKeys(GN[a]);
      if (!genres.length) return;
      var id = artistKey(a), p = artister.get(id);
      if (!p) { p = {n: 0, genrer: new Set()}; artister.set(id, p); }
      p.n = Math.max(p.n, listenerNumber(LS[a]));
      genres.forEach(function (g) { p.genrer.add(g); });
    });
    artister.forEach(function (p) {
      p.genrer.forEach(function (g) {
        var t = stats[g] || (stats[g] = {artister: 0, lyssnare: 0, stora: 0, poang: 0});
        t.artister++;
        t.lyssnare += p.n;
        if (p.n >= 80000) t.stora++;
      });
    });
    var max = {artister: 1, lyssnare: 1, stora: 1};
    Object.values(stats).forEach(function (t) {
      Object.keys(max).forEach(function (k) { max[k] = Math.max(max[k], t[k]); });
    });
    Object.keys(stats).forEach(function (g) {
      var t = stats[g];
      t.poang = GT.vikt[0] * t.lyssnare / max.lyssnare + GT.vikt[1] * t.artister / max.artister +
        GT.vikt[2] * t.stora / max.stora;
    });
    return stats;
  }
  var genreStats = genreRanking();
  var fristaende = new Set(GT.fast);
  Object.keys(genreStats).forEach(function (g) {
    var t = genreStats[g];
    if (t.artister >= GT.minArtister && t.stora >= GT.minStora && t.poang >= GT.minPoang) fristaende.add(g);
  });
  function gamlaGenrer(a) {
    if (!a) return [];
    var g = pk(GN, a);
    if (!g) return [];
    var l = g.toLowerCase(),
      r = [];
    GR.forEach(function (p) {
      if (p[1].test(l)) r.push(p[0]);
    });
    if (
      /heavy metal|glam metal|hårdrock|hard rock|traditional|^metal$|nwobhm/.test(l) ||
      (!r.length && /metal/.test(l))
    )
      r.unshift("Heavy metal & hårdrock");
    if (!r.length) r.push("Annat");
    return r;
  }
  function genOf(a) {
    if (!a) return [];
    var keys = directGenreKeys(pk(GN, a));
    if (!keys.length) return gamlaGenrer(a);
    var allKeys = new Set();
    keys.forEach(function (g) { ancestors(g, allKeys); });
    return Array.from(allKeys).map(function (g) { return GT.genrer[g][0]; });
  }
  function artistNames(x) {
    if (x.n) return x.b || [];
    // Använd redan kända supportgenrer, utan uppslag. Konsertens huvudband
    // fortsätter matcha även om supportuppgift saknas.
    return [x.a].concat(Array.isArray(x.s) ? x.s : String(x.s || "").split(/,\s*/).filter(Boolean));
  }
  function genres(x) {
    var antal = new Map(), kanda = 0;
    artistNames(x).forEach(function (b) {
      var l = genOf(b);
      if (l.length) kanda++;
      new Set(l).forEach(function (g) { antal.set(g, (antal.get(g) || 0) + 1); });
    });
    // En stor festival har något enstaka band i nästan varje genre. Då räknas genren först när den märks i
    // line-upen: minst vart tjugonde band med känd genre (minst två). Små festivaler (under 20 sådana band) räknar varje band.
    var minst = x.n && kanda >= 20 ? Math.ceil(kanda / 20) : 1;
    var ut = Array.from(antal.keys()).filter(function (g) { return antal.get(g) >= minst; });
    return ut.length ? ut : ["Okänd genre"];
  }
  /* Sökningen bortser från prickar, punkter och bindestreck (motley = Mötley, kb = K.B.) */
  function fold(s) {
    return String(s == null ? "" : s)
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/ø/g, "o")
      .replace(/æ/g, "ae")
      .replace(/ß/g, "ss")
      .replace(/[.'’`´]/g, "")
      .replace(/[^\p{L}\p{N}]+/gu, " ")
      .trim();
  }
  var hayCache = new WeakMap();
  function hay(x) {
    var h = hayCache.get(x);
    if (h) return h;
    var namn = [name(x), place(x), x.s || ""].concat(x.b || []),
      falt = namn.concat([x.co, GN[x.a] || "", genres(x).join(" "), land(x)]);
    h = {
      t: fold(falt.join(" ")),
      /* utan mellanslag, fält för fält: "acdc" hittar AC/DC */
      f: falt.map(function (s) { return fold(s).replace(/ /g, ""); }),
      /* ord som får matcha med stavfel: band, arena och stad */
      w: Array.from(new Set(fold(namn.join(" ")).split(" "))),
    };
    hayCache.set(x, h);
    return h;
  }
  function exakt(x, q) {
    var h = hay(x), s = q.replace(/ /g, "");
    return h.t.indexOf(q) > -1 || (s.length >= 4 && h.f.some(function (f) { return f.indexOf(s) > -1; }));
  }
  /* Antal ändringar (byte, extra, saknad eller omkastad bokstav) mellan två ord */
  function avstand(a, b, max) {
    if (Math.abs(a.length - b.length) > max) return max + 1;
    var pp = [], p = [], i, j;
    for (j = 0; j <= b.length; j++) p[j] = j;
    for (i = 1; i <= a.length; i++) {
      var c = [i];
      for (j = 1; j <= b.length; j++) {
        c[j] = Math.min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] == b[j - 1] ? 0 : 1));
        if (i > 1 && j > 1 && a[i - 1] == b[j - 2] && a[i - 2] == b[j - 1]) c[j] = Math.min(c[j], pp[j - 2] + 1);
      }
      pp = p;
      p = c;
    }
    return p[b.length];
  }
  function ungefar(x, q) {
    var h = hay(x);
    return q.split(" ").every(function (o) {
      if (h.t.indexOf(o) > -1) return true;
      if (o.length < 4) return false;
      var max = o.length >= 8 ? 2 : 1;
      return h.w.some(function (w) {
        return avstand(o, w, max) <= max || (o.length >= 5 && avstand(o, w.slice(0, o.length), max) <= max);
      });
    });
  }
  function list() {
    var q = fold(S.q) || S.q.trim().toLowerCase();
    /* Stavfel tolereras bara när inget i hela kalendern matchar exakt */
    var fuzzy = !!q && !C.some(function (x) { return exakt(x, q); }) && !F.some(function (x) { return exakt(x, q); });
    S.approx = fuzzy;
    return all()
      .filter(function (x) {
        return (
          (!S.co || x.co == S.co) &&
          (!S.ci.length || S.ci.indexOf(city(x)) > -1) &&
          (!S.ge.length ||
            genres(x).some(function (g) {
              return S.ge.indexOf(g) > -1;
            })) &&
          (!S.from || x.i >= S.from) &&
          (!S.to || x.i <= S.to) &&
          (!S.ny || isNew(x)) &&
          (!S.free || !soldOut(x)) &&
          (!S.fav || (x.n ? (x.b || []).some(fav) : fav(x.a))) &&
          (!q || (fuzzy ? ungefar(x, q) : exakt(x, q)))
        );
      })
      .sort(function (a, b) {
        return a.i < b.i ? -1 : a.i > b.i ? 1 : 0;
      });
  }
  function countries() {
    var s = {};
    all().forEach(function (x) {
      s[x.co] = (s[x.co] || 0) + 1;
    });
    return Object.keys(s).sort(function (a, b) {
      return s[b] - s[a];
    });
  }
  function cities() {
    var s = {};
    all().forEach(function (x) {
      if (!S.co || x.co == S.co) s[city(x)] = (s[city(x)] || 0) + 1;
    });
    return Object.keys(s).sort(function (a, b) {
      return s[b] - s[a];
    });
  }
  function genreList(allaUndergenrer) {
    var s = Object.create(null);
    all().forEach(function (x) {
      genres(x).forEach(function (g) { s[g] = (s[g] || 0) + 1; });
    });
    return Object.keys(s).filter(function (g) {
      var k = genreKey(g);
      // Även små genrer kan hittas via sökrutan, men tar ingen plats i grundlistan.
      return allaUndergenrer || !k || fristaende.has(k) || S.ge.indexOf(g) > -1;
    }).sort(function (a, b) {
      var u = function (k) { return k == "Okänd genre" || k == "Annat" ? 1 : 0; };
      var p = function (g) { var t = genreStats[genreKey(g)]; return t ? t.poang : 0; };
      return u(a) - u(b) || (p(b) - p(a)) || s[b] - s[a] || a.localeCompare(b, "sv");
    });
  }
  function groupMonth(L) {
    var g = [],
      cur = null;
    L.forEach(function (x) {
      var k = x.i.slice(0, 7);
      if (!cur || cur.k != k) {
        cur = {
          k: k,
          label: MOL[+k.slice(5) - 1] + " " + k.slice(0, 4),
          short: MO[+k.slice(5) - 1],
          y: k.slice(0, 4),
          L: [],
        };
        g.push(cur);
      }
      cur.L.push(x);
    });
    return g;
  }
  function newWeek() {
    var g = Date.now() - 5 * 864e5,
      n = 0,
      f = 0;
    C.forEach(function (x) {
      if (x.ad && dt(x.ad).getTime() >= g) n++;
    });
    F.forEach(function (x) {
      if (x.ad && dt(x.ad).getTime() >= g) f++;
    });
    return { c: n, f: f };
  }
  function share(x, bt) {
    var txt = name(x) + ", " + x.d + ", " + place(x),
      url = safe(x.n ? W[x.n] || x.u : x.u),
      old = bt.textContent;
    var done = function (m) {
      bt.textContent = m;
      setTimeout(function () {
        bt.textContent = old;
      }, 1800);
    };
    if (navigator.share) {
      navigator.share({ title: txt, text: txt, url: url }).catch(function () {});
    } else {
      try {
        navigator.clipboard.writeText(txt + "\n" + url).then(
          function () {
            done("Kopierat!");
          },
          function () {
            done("Gick inte");
          },
        );
      } catch (e) {
        done("Gick inte");
      }
    }
  }
  function hue(s) {
    var h = 0;
    for (var i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) % 360;
    return h;
  }
  function ini(s) {
    return String(s)
      .replace(/^the\s+/i, "")
      .split(/\s+/)
      .slice(0, 2)
      .map(function (w) {
        return w[0] || "";
      })
      .join("")
      .toUpperCase();
  }
  return {
    fold: fold,
    thi: thi,
    nf: nf,
    fans: fans,
    listeners: listeners,
    land: land,
    esc: esc,
    safe: safe,
    dt: dt,
    daysTo: daysTo,
    img: img,
    pic: pic,
    topBand: topBand,
    sp: sp,
    song: song,
    isNew: isNew,
    newBand: newBand,
    name: name,
    place: place,
    city: city,
    status: status,
    soldOut: soldOut,
    price: price,
    biljetter: biljetter,
    biljettrader: biljettrader,
    dayTxt: dayTxt,
    km: km,
    when: when,
    fav: fav,
    togFav: togFav,
    S: S,
    list: list,
    countries: countries,
    cities: cities,
    genres: genreList,
    genOf: genOf,
    genreMatches: genreMatches,
    genresOf: genres,
    genreRanking: function () { return genreStats; },
    groupMonth: groupMonth,
    newWeek: newWeek,
    share: share,
    hue: hue,
    ini: ini,
    WD: WD,
    WDL: WDL,
    MO: MO,
    MOL: MOL,
    FAV: FAV,
  };
})();
