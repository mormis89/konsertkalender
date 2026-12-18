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
      .replace(/\s*\(.*\)\s*$/, "")
      .split(/ & | – |: /)[0];
  }
  function img(a) {
    var u = IB[a] || IB[base(a)] || "";
    return /^(bilder\/|https:\/\/)/.test(u) ? u : "";
  }
  function fimg(x) {
    for (var i = 0; i < (x.b || []).length; i++) {
      var u = img(x.b[i]);
      if (u) return u;
    }
    return "";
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
    return /slutsål|utsåld/i.test(status(x));
  }
  function price(x) {
    return x.n ? x.p : CP[x.a + "|" + x.i] || "";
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
    var b = a.replace(/\s*\(.*\)\s*$/, "");
    return D[a] != null ? D[a] : D[b] != null ? D[b] : D[b.split(/ & | – |: | \+ /)[0].trim()];
  }
  function genOf(a) {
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
  function genres(x) {
    var a = x.n ? x.b || [] : [x.a],
      s = [];
    a.forEach(function (b) {
      genOf(b).forEach(function (g) {
        if (s.indexOf(g) < 0) s.push(g);
      });
    });
    if (!s.length) s.push("Okänd genre");
    return s;
  }
  function hay(x) {
    return (
      name(x) +
      " " +
      place(x) +
      " " +
      x.co +
      " " +
      (x.s || "") +
      " " +
      (x.b || []).join(" ") +
      " " +
      (GN[x.a] || "") +
      " " +
      land(x)
    ).toLowerCase();
  }
  function list() {
    var q = S.q.trim().toLowerCase();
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
          (!q || hay(x).indexOf(q) > -1)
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
  function genreList() {
    var s = {};
    all().forEach(function (x) {
      genres(x).forEach(function (g) {
        s[g] = (s[g] || 0) + 1;
      });
    });
    return Object.keys(s).sort(function (a, b) {
      var u = function (k) {
        return k == "Okänd genre" || k == "Annat" ? 1 : 0;
      };
      return u(a) - u(b) || s[b] - s[a];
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
    genresOf: genres,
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
