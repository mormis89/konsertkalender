#!/usr/bin/env node
/*
 * Bygger egna statiska sidor för band, städer och festivaler ur data.js, så att sökmotorer kan
 * visa Riffkalendern för t.ex. "Sabaton konsert Göteborg":
 *   band/<namn>/  stad/<namn>/  festival/<namn>/  samt översikterna band/, stad/, festival/,
 *   sitemap.xml och 404.html.
 * Utseendet kommer från sajt.css (samma klasser som detaljpanelen) och sidor.css.
 * Sidorna är vanliga länkar utan JavaScript, så webbläsarens bakåtknapp fungerar av sig själv.
 * Inga nätanrop och inga nya datafält. Körs av sajt-publicera.yml vid varje publicering.
 *
 * Användning: node verktyg/sidor.js <data.js> <utmapp> [sajtens adress]
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const [dataFil, utMapp, basArg] = process.argv.slice(2);
if (!dataFil || !utMapp) {
  console.error("Användning: node sidor.js <data.js> <utmapp> [bas-url]");
  process.exit(1);
}
const BAS = String(basArg || process.env.SAJT_URL || "https://mormis89.github.io/konsertkalender").replace(/\/+$/, "");

/* Samma data och samma logik (pris, biljettstatus, bild, datum) som sajten */
const ctx = {};
vm.createContext(ctx);
vm.runInContext(
  fs.readFileSync(dataFil, "utf8").replace(/^(const|let) /gm, "var ") + "\n" +
    fs.readFileSync(path.join(__dirname, "..", "sajt-logik.js"), "utf8"),
  ctx,
);
const { K } = ctx;
const tabell = (n) => ctx[n] || {};
const SID = tabell("SID"), GN = tabell("GN"), LS = tabell("LS"), LB = tabell("LB"), WP = tabell("WP"), RA = tabell("RA"),
  TT = tabell("TT"), TK = tabell("TK"), W = tabell("W");

const e = K.esc;
/* Uppslag på artistnamn, även utan parentes och turnénamn (samma ordning som i sajten) */
const sokUpp = (D, a) => {
  const b = String(a).replace(/\s*\(.*\)\s*$/, "");
  return D[a] != null ? D[a] : D[b] != null ? D[b] : D[b.split(/ & | – |: | \+ /)[0].trim()];
};
const liten = (u) => u.replace("/image/ab6761610000e5eb", "/image/ab6761610000f178"); // Spotifys mindre bild
const slugText = (s) =>
  String(s).toLowerCase().replace(/ø/g, "o").replace(/æ/g, "ae").replace(/ß/g, "ss").replace(/ł/g, "l")
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
/* Måste vara samma som slug() i sajt-app.js: länken till spelningen på startsidan */
const slugApp = (x) =>
  (K.name(x) + "-" + x.i).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
const efterDatum = (p, q) => (p.i < q.i ? -1 : p.i > q.i ? 1 : K.name(p).localeCompare(K.name(q), "sv"));
const kommande = (x) => x && /^\d{4}-\d\d-\d\d$/.test(x.i || "") && K.daysTo(x.i) >= 0;
const C = (ctx.C || []).filter((x) => kommande(x) && x.a).sort(efterDatum);
const F = (ctx.F || []).filter((x) => kommande(x) && x.n).sort(efterDatum);

const stor = (t) => t.charAt(0).toUpperCase() + t.slice(1);
const manad = (i) => K.MOL[+i.slice(5, 7) - 1];
const dagManad = (i) => +i.slice(8) + " " + manad(i);
const datumLang = (i) => dagManad(i) + " " + i.slice(0, 4);
const span = (L) => {
  const a = L[0].i, b = L[L.length - 1].i;
  if (a === b) return datumLang(a);
  return (a.slice(0, 4) === b.slice(0, 4) ? dagManad(a) : datumLang(a)) + " – " + datumLang(b);
};
const ar = (L) => [...new Set(L.map((x) => x.i.slice(0, 4)))].join("–");
const antal = (n, en, flera) => n + " " + (n === 1 ? en : flera);
const lista = (A) => (A.length < 2 ? A.join("") : A.slice(0, -1).join(", ") + " och " + A[A.length - 1]);
/* Långa uppräkningar kortas: "Göteborg, Malmö, Oslo och 4 städer till" */
const kortLista = (A, max, rest) => (A.length <= max + 1 ? lista(A) : A.slice(0, max).join(", ") + " och " + (A.length - max) + " " + rest);
const unika = (A) => [...new Set(A.filter(Boolean))];
const fastBelopp = (t) => String(t || "").replace(/(\d) (?=\d{3}\b|kr\b|SEK|NOK|DKK|EUR|PLN|€|£)/g, "$1\u00a0");

/* ---------- Band ----------
   "Sabaton – Turnénamn" och "Rush: Turnénamn" hör till bandet. "A & B" delas bara när båda delarna är
   kända band ("In Flames & Trivium"); annars är det bandets namn ("Kenneth & The Knutters"). */
const grundnamn = (a) => String(a).replace(/\s*\(.*\)\s*$/, "").split(/ – |: /)[0].trim();
const kanda = new Set(
  Object.keys(SID).concat(Object.keys(GN), C.map((x) => x.a), ...F.map((f) => f.b || [])).filter((n) => !/ & /.test(n)).map(slugText),
);
const bandNamn = (a) => {
  const g = grundnamn(a), delar = g.split(" & ");
  return delar.length > 1 && delar.every((d) => kanda.has(slugText(d))) ? delar : [g];
};
const forband = (x) => (Array.isArray(x.s) ? x.s : String(x.s || "").split(/,\s*/)).map((s) => s.trim()).filter(Boolean);

const BAND = new Map(); // slug -> { slug, namn, C, F, S }
const viaSid = new Map(), alias = new Map();
C.forEach((x) =>
  bandNamn(x.a).forEach((n) => {
    let s = slugText(n);
    if (!s) return;
    const sid = SID[n];
    if (sid && viaSid.has(sid)) alias.set(s, viaSid.get(sid)); // "Tarja" och "Tarja Turunen" är samma artist
    s = alias.get(s) || s;
    if (sid && !viaSid.has(sid)) viaSid.set(sid, s);
    if (!BAND.has(s)) BAND.set(s, { slug: s, namn: n, C: [], F: [], S: [] });
    const b = BAND.get(s);
    if (!b.C.includes(x)) b.C.push(x);
  }),
);
const hittaBand = (n) => {
  const s = slugText(grundnamn(n));
  return BAND.get(alias.get(s) || s);
};
F.forEach((f) => (f.b || []).forEach((n) => {
  const b = hittaBand(n);
  if (b && !b.F.includes(f)) b.F.push(f);
}));
C.forEach((x) => forband(x).forEach((n) => {
  const b = hittaBand(n);
  if (b && !b.C.includes(x) && !b.S.includes(x)) b.S.push(x);
}));

/* ---------- Städer ---------- */
const STADALIAS = { Helsingfors: "Helsinki" };
const allaStader = unika(C.map((x) => x.c)).filter((c) => c !== "Flera städer");
/* "Jönköping Konsert & Kongress" räknas till Jönköping när den staden finns */
const stadsnamn = (c) => STADALIAS[c] || allaStader.find((k) => k !== c && String(c).startsWith(k + " ")) || c;
const STAD = new Map();
C.forEach((x) => {
  if (!allaStader.includes(x.c)) return;
  const n = stadsnamn(x.c), s = slugText(n);
  if (!STAD.has(s)) STAD.set(s, { slug: s, namn: n, land: x.co, L: [] });
  STAD.get(s).L.push(x);
});
const hittaStad = (n) => STAD.get(slugText(stadsnamn(n)));
F.forEach((f) => {
  const s = hittaStad(K.city(f));
  if (s) s.L.push(f);
});
STAD.forEach((s) => s.L.sort(efterDatum));

/* ---------- Festivaler ---------- Adressen har inget årtal, så att den lever vidare till nästa års festival. */
const FEST = new Map();
F.forEach((f) => {
  let s = slugText(f.n.replace(/\s+20\d\d$/, ""));
  if (FEST.has(s)) s += "-" + f.i;
  FEST.set(s, { slug: s, f });
});
const festSlug = new Map([...FEST.values()].map((q) => [q.f, q.slug]));

/* ---------- Delar ---------- */
const LOGGA =
  '<svg width="36" height="36" viewBox="0 0 64 64" fill="none" stroke-width="4" stroke-linecap="round" aria-hidden="true"><path d="M14 10v44M32 10v44M50 10v44" stroke="#5a606c" stroke-width="3"/><rect x="8" y="34" width="12" height="7" rx="2" fill="#3a2a1c"/><rect x="26" y="26" width="12" height="7" rx="2" fill="#3a2a1c"/><rect x="44" y="9" width="12" height="7" rx="2" fill="#e0652f"/></svg>';
const SPOT =
  '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 0C5.4 0 0 5.4 0 12s5.4 12 12 12 12-5.4 12-12S18.66 0 12 0zm5.52 17.34c-.24.36-.66.48-1.02.24-2.82-1.74-6.36-2.1-10.56-1.14-.42.12-.78-.18-.9-.54-.12-.42.18-.78.54-.9 4.56-1.02 8.52-.6 11.64 1.32.42.18.48.66.3 1.02zm1.44-3.3c-.3.42-.84.6-1.26.3-3.24-1.98-8.16-2.58-11.94-1.38-.48.12-1.02-.12-1.14-.6-.12-.48.12-1.02.6-1.14C9.6 9.9 15 10.56 18.72 12.84c.36.18.54.78.24 1.2zm.12-3.36C15.24 8.4 8.82 8.16 5.16 9.3c-.6.18-1.2-.18-1.38-.72-.18-.6.18-1.2.72-1.38 4.26-1.26 11.28-1.02 15.72 1.62.54.3.72 1.02.42 1.56-.3.42-1.02.6-1.56.3z"/></svg>';
/* Bandets sida hos Spotify (öppnas i appen på telefonen); saknas id blir det en sökning på bandet */
const spotKnapp = (n) => {
  const id = sokUpp(SID, n);
  return '<a class="sb-knapp sb-spot" href="' + e(id ? "https://open.spotify.com/artist/" + id : K.sp(n)) + '" target="_blank" rel="noopener" aria-label="' + e("Öppna " + n + " i Spotify") + '">' + SPOT + "Spotify</a>";
};
const absBild = (u) => (!u ? BAS + "/delningsbild.png" : /^https:/.test(u) ? u : BAS + "/" + u);
const jsonLd = (o) => '<script type="application/ld+json">' + JSON.stringify(o).replace(/</g, "\\u003c") + "</script>";

/* rot: vägen tillbaka till sajtens rot ("../" för översikter, "../../" för enskilda sidor) */
function sida({ rot, adress, titel, besk, bild, stig, inne, ld, flik }) {
  const url = BAS + "/" + adress;
  const lank = (h, t, k) => '<a href="' + rot + h + '"' + (flik === k ? ' aria-current="true"' : "") + ">" + t + "</a>";
  return `<!DOCTYPE html>
<html lang="sv"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>${e(titel)} | Riffkalendern</title>
<meta name="description" content="${e(besk)}">
<link rel="canonical" href="${e(url)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Riffkalendern">
<meta property="og:locale" content="sv_SE">
<meta property="og:title" content="${e(titel)}">
<meta property="og:description" content="${e(besk)}">
<meta property="og:url" content="${e(url)}">
<meta property="og:image" content="${e(absBild(bild))}">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@500;700;800&family=Teko:wght@600&display=swap" rel="stylesheet">
<link rel="icon" type="image/svg+xml" href="${rot}favicon.svg">
<link rel="stylesheet" href="${rot}sajt.css">
<link rel="stylesheet" href="${rot}sidor.css">
${ld ? jsonLd(ld) : ""}
</head><body class="sida">
<div class="sb-topp"><a class="sb-logo" href="${rot}" aria-label="Riffkalendern, startsidan">${LOGGA}<span>Riff<b>kalendern</b></span></a>
<div class="sb-meny" role="navigation" aria-label="Meny">${lank("", "Kalendern")}${lank("band/", "Band", "band")}${lank("stad/", "Städer", "stad")}${lank("festival/", "Festivaler", "festival")}</div></div>
<main>
<p class="sb-stig"><a href="${rot}">Riffkalendern</a>${stig.map((s) => ' <i aria-hidden="true">›</i> ' + (s[1] ? '<a href="' + rot + s[1] + '">' + e(s[0]) + "</a>" : "<span>" + e(s[0]) + "</span>")).join("")}</p>
${inne}
</main>
<div class="sb-fot"><p>Uppdateras varje dag. Kolla alltid datum och pris hos biljettsäljaren innan du köper.</p></div>
</body></html>
`;
}
const rad = (rubrik, inne) => (inne ? '<section class="rd"><h2 class="rdt">' + rubrik + '</h2><div class="rdi">' + inne + "</div></section>" : "");
const bildHuvud = (u, n) =>
  u
    ? '<img class="dimg" src="' + e(/^https:/.test(u) ? u : "../../" + u) + '" alt="' + e(n) + '" width="204" height="204">'
    : '<div class="dimg ph0" data-i="' + e(K.ini(n)) + '" style="--h:' + K.hue(n) + '" aria-hidden="true">' + e(K.ini(n)) + "</div>";
const mini = (u, n) =>
  u
    ? '<img class="sb-mini" src="' + e(/^https:/.test(u) ? liten(u) : "../../" + u) + '" alt="" width="54" height="54" loading="lazy" decoding="async">'
    : '<span class="sb-mini th ph0" data-i="' + e(K.ini(n)) + '" style="--h:' + K.hue(n) + '" aria-hidden="true">' + e(K.ini(n)) + "</span>";
/* Radens uppgifter: kort veckodag på mobil, och slutsålda datum visar inget pris där (sidor.css) */
const uppg = (x, fore, efterDag) => {
  const d = K.dt(x.i).getDay(), so = K.soldOut(x), pris = fastBelopp(K.price(x));
  return fore.filter(Boolean).map((t) => e(t) + " · ").join("") +
    '<span class="vdl">' + stor(K.WDL[d]) + '</span><span class="vdk">' + K.WD[d] + "</span>" + e(efterDag || "") +
    (pris ? '<span class="tpr"> · ' + e(pris) + "</span>" : "") + (so || !K.status(x) ? "" : " · " + e(K.status(x)));
};
const dag = (i) => '<span class="tdd"><b>' + +i.slice(8) + "</b><i>" + K.MO[+i.slice(5, 7) - 1] + "</i></span>";
const huvud = (bild, namn, fakta, knappar) =>
  '<div class="dh">' + bildHuvud(bild, namn) + '<div class="sb-namn"><h1 translate="no">' + e(namn) + '</h1><div class="fk">' + fakta + '</div></div><div class="sb-knappar">' + knappar + "</div></div>";

/* Biljettknapp för en konsert */
function kopKnapp(x, etikett) {
  const so = K.soldOut(x), t = so ? "Slutsålt" : "Biljetter";
  return '<a class="tdb" href="' + e(K.safe(x.u)) + '" target="_blank" rel="noopener" aria-label="' + e(t + ", " + etikett + " " + dagManad(x.i)) + '">' + t + "</a>";
}
/* Klickbar rubrik om sidan finns, annars bara text */
const lankTill = (typ, q, text) => (q ? '<a href="../../' + typ + "/" + q.slug + '/">' + e(text) + "</a>" : e(text));
/* "In Flames & Trivium": varje band får sin egen länk */
const bandLankar = (a) => {
  const D = bandNamn(a);
  return D.length > 1 ? D.map((n) => lankTill("band", hittaBand(n), n)).join(" &amp; ") : lankTill("band", hittaBand(D[0]), a);
};

function konsertRad(x, som, medAr) {
  const so = K.soldOut(x);
  return (
    '<div class="td' + (so ? " so" : "") + '">' + dag(x.i) + '<span class="tdt"><b>' + lankTill("stad", hittaStad(x.c), x.c) +
    (som ? ' <span class="fe-b">Förband</span>' : "") + "</b><small>" +
    uppg(x, [x.v, som ? "Till " + x.a : ""], medAr ? " " + datumLang(x.i) : "") +
    "</small></span>" + kopKnapp(x, x.c) + "</div>"
  );
}
function festRad(f) {
  return (
    '<div class="td fe">' + dag(f.i) + '<span class="tdt"><b>' + lankTill("festival", { slug: festSlug.get(f) }, f.n) +
    ' <span class="fe-b">Festival</span></b><small>' + [f.d, f.pl, f.co].filter(Boolean).map(e).join(" · ") +
    '</small></span><a class="tdb" href="../../festival/' + festSlug.get(f) + '/" aria-label="' + e("Visa festivalen " + f.n) + '">Visa festivalen</a></div>'
  );
}

/* Strukturerad data så att sökmotorn förstår datum, plats och biljettlänk */
const LANDKOD = { Sverige: "SE", Norge: "NO", Danmark: "DK", Finland: "FI", Tyskland: "DE", England: "GB", Skottland: "GB", Storbritannien: "GB", Nederländerna: "NL", Belgien: "BE", Polen: "PL", Tjeckien: "CZ", Estland: "EE", Lettland: "LV", Litauen: "LT", Frankrike: "FR" };
const adressLd = (ort, land) => ({ "@type": "PostalAddress", addressLocality: ort, ...(LANDKOD[land] ? { addressCountry: LANDKOD[land] } : {}) });
const konsertLd = (x) => ({
  "@type": "MusicEvent",
  name: x.a + " – " + x.v + ", " + x.c,
  startDate: x.i,
  eventAttendanceMode: "https://schema.org/OfflineEventAttendanceMode",
  location: { "@type": "MusicVenue", name: x.v, address: adressLd(x.c, x.co) },
  performer: bandNamn(x.a).concat(forband(x)).map((n) => ({ "@type": "MusicGroup", name: n })),
  image: absBild(K.img(x.a)),
  ...(K.safe(x.u) !== "#"
    ? { offers: { "@type": "Offer", url: x.u, availability: "https://schema.org/" + (K.soldOut(x) ? "SoldOut" : "InStock") } }
    : {}),
});

/* ---------- Skriv ---------- */
const adresser = [""];
function skriv(adress, s) {
  const mapp = path.join(utMapp, adress);
  fs.mkdirSync(mapp, { recursive: true });
  fs.writeFileSync(path.join(mapp, "index.html"), sida({ adress, ...s }));
  adresser.push(adress);
}
const sla = (D, b) => sokUpp(D, b.namn) || sokUpp(D, b.C[0].a) || "";

/* Bandsidor */
for (const b of BAND.values()) {
  const n = b.namn, allt = b.C.concat(b.S).sort(efterDatum);
  /* "Flera städer" är källans samlingspost för turnén: visas bara när de enskilda datumen saknas */
  const enskilda = allt.filter((x) => x.c !== "Flera städer"), alla = enskilda.length ? enskilda : allt;
  b.antal = alla.length;
  const flerAr = new Set(alla.map((x) => x.i.slice(0, 4))).size > 1;
  const stader = unika(alla.map((x) => x.c)), bild = K.img(n) || K.img(b.C[0].a);
  const wp = sla(WP, b) || {}, ls = String(LS[n] || LS[b.C[0].a] || "").replace(/^cirka /i, "");
  const nasta = alla[0];
  const rader = alla.map((x) => [x.i, konsertRad(x, b.S.includes(x), flerAr)]).concat(b.F.map((f) => [f.i, festRad(f)])).sort((p, q) => (p[0] < q[0] ? -1 : p[0] > q[0] ? 1 : 0));
  const lik = (RA[n] || RA[b.C[0].a] || []).map((a) => [a, hittaBand(a)]).filter((q) => q[1] && q[1] !== b);
  const latar = (sla(TT, b) || []).slice(0, 3);
  const om = [
    [wp.y ? "Bildat " + wp.y : "", wp.o ? e(wp.o) : "", /^https:\/\/(sv|en)\.wikipedia\.org\//.test(wp.w || "") ? '<a href="' + e(wp.w) + '" target="_blank" rel="noopener">Wikipedia</a>' : ""].filter(Boolean).join(" · "),
    ls ? e(ls) + " lyssnare per månad på Spotify" : "",
  ].filter(Boolean).map((t) => '<p class="mu">' + t + "</p>").join("");
  skriv("band/" + b.slug + "/", {
    rot: "../../",
    flik: "band",
    titel: n + " konserter " + ar(alla) + ": datum och biljetter",
    besk:
      n + " spelar i " + kortLista(stader, 4, "städer till") + ". " +
      (alla.length > 1 ? alla.length + " konserter, " + span(alla) : stor(K.WDL[K.dt(nasta.i).getDay()]) + " " + datumLang(nasta.i) + ", " + nasta.v) +
      ". Datum, arenor och biljettlänkar.",
    bild,
    stig: [["Band", "band/"], [n]],
    ld: { "@context": "https://schema.org", "@graph": alla.map(konsertLd) },
    inne:
      huvud(bild, n,
          ([sla(GN, b), sla(LB, b)].filter(Boolean).length ? '<div class="fkg">' + [sla(GN, b), sla(LB, b)].filter(Boolean).map(e).join(" · ") + "</div>" : "") +
          '<div class="fkn">' + (alla.length > 1 ? antal(alla.length, "konsert", "konserter") + ", " + span(alla) : stor(K.WDL[K.dt(nasta.i).getDay()]) + " " + datumLang(nasta.i)) + "</div>" +
          '<div class="fkv">' + e(alla.length > 1 ? kortLista(stader, 5, "städer till") : nasta.v + ", " + nasta.c + ", " + nasta.co) + "</div>",
        '<a class="sb-knapp" href="../../#' + slugApp(b.C[0]) + '">Öppna i kalendern</a>' + spotKnapp(n)) +
      rad(b.F.length ? "Konserter och festivaler" : "Konserter", '<div class="tl">' + rader.map((r) => r[1]).join("") + "</div>") +
      rad("Om bandet", om) +
      rad("Mest spelade låtar", latar.length ? '<div class="lnk" translate="no">' + latar.map((t) => '<a href="' + e(K.song(n, t)) + '" target="_blank" rel="noopener">' + e(t) + "</a>").join("") + "</div>" : "") +
      rad("Liknande band på turné", lik.length ? '<div class="lnk" translate="no">' + lik.map((q) => lankTill("band", q[1], q[0])).join("") + "</div>" : ""),
  });
}

/* Rader grupperade per månad (stadssidor och festivalöversikten) */
function manader(L, radFn) {
  let h = "", m = "";
  L.forEach((x) => {
    const k = x.i.slice(0, 7);
    if (k !== m) {
      h += (m ? "</div></section>" : "") + '<section class="sb-man"><h2>' + stor(manad(x.i)) + " " + x.i.slice(0, 4) + '</h2><div class="tl">';
      m = k;
    }
    h += radFn(x);
  });
  return h + (m ? "</div></section>" : "");
}
const forstaBild = (f) => (f.b || []).map((n) => K.img(n)).find(Boolean) || "";
const festListRad = (rot) => (f) =>
  '<div class="td bi fe">' + dag(f.i) + mini(forstaBild(f), f.n).replace('src="../../', 'src="' + rot) + '<span class="tdt"><b><a href="' + rot + "festival/" + festSlug.get(f) + '/">' + e(f.n) +
  "</a>" + (rot === "../../" ? ' <span class="fe-b">Festival</span>' : "") + "</b><small>" + [f.d, f.pl, f.co, (f.b || []).length ? antal(f.b.length, "band", "band") : "Line-up ej släppt"].filter(Boolean).map(e).join(" · ") + "</small></span></div>";

/* Stadssidor */
for (const s of STAD.values()) {
  const kons = s.L.filter((x) => !x.n), fest = s.L.filter((x) => x.n), nasta = kons[0];
  const namnL = unika(kons.map((x) => grundnamn(x.a)));
  skriv("stad/" + s.slug + "/", {
    rot: "../../",
    flik: "stad",
    titel: "Rock- och metalkonserter i " + s.namn + " " + ar(kons),
    besk: antal(kons.length, "rock- och metalkonsert", "rock- och metalkonserter") + " i " + s.namn + ": " + kortLista(namnL, 5, "till") + ". Datum, scener och biljettlänkar.",
    bild: K.img(nasta.a),
    stig: [["Städer", "stad/"], [s.namn]],
    ld: { "@context": "https://schema.org", "@graph": kons.map(konsertLd) },
    inne:
      '<div class="sb-hv"><h1>Konserter i ' + e(s.namn) + '</h1><p class="sb-in">' + stor(antal(kons.length, "rock- och metalkonsert", "rock- och metalkonserter")) +
      (fest.length ? " och " + antal(fest.length, "festival", "festivaler") : "") + "." + '<span class="sb-nast"> Närmast: ' + bandLankar(nasta.a) + " på " + e(nasta.v) + " " + datumLang(nasta.i) + '.</span></p><div class="sb-knappar"><a class="sb-knapp" href="../../?stad=' + encodeURIComponent(nasta.c) + '">Öppna i kalendern</a></div></div>' +
      manader(s.L, (x) =>
        x.n
          ? festListRad("../../")(x)
          : '<div class="td bi' + (K.soldOut(x) ? " so" : "") + '">' + dag(x.i) + mini(K.img(x.a), x.a) + '<span class="tdt"><b translate="no">' + bandLankar(x.a) + "</b><small>" +
            uppg(x, [x.v]) +
            (x.s ? '<span class="sb-med">Med ' + forband(x).map((n) => lankTill("band", hittaBand(n), n)).join(", ") + "</span>" : "") + "</small></span>" + kopKnapp(x, x.a) + "</div>"),
  });
}

/* Festivalsidor */
for (const { slug: s, f } of FEST.values()) {
  const B = f.b || [], bild = forstaBild(f), kop = K.safe(TK[f.n]) !== "#" ? TK[f.n] : "", webb = K.safe(W[f.n] || f.u);
  const wp = sokUpp(WP, f.n) || {}, stad = hittaStad(K.city(f)), pris = String(f.p || "").replace(/^Pris syns hos.*$/i, ""), bilj = K.biljetter(pris, K.status(f));
  skriv("festival/" + s + "/", {
    rot: "../../",
    flik: "festival",
    titel: f.n.replace(/\s+20\d\d$/, "") + " " + f.i.slice(0, 4) + ": band, datum och biljetter",
    besk: f.n + ", " + f.d + ", " + f.pl + ", " + f.co + ". " + (B.length ? B.length + " band: " + kortLista(B, 6, "till") + "." : "Line-up ej släppt än."),
    bild,
    stig: [["Festivaler", "festival/"], [f.n]],
    ld: {
      "@context": "https://schema.org", "@type": "Festival", name: f.n, startDate: f.i, eventAttendanceMode: "https://schema.org/OfflineEventAttendanceMode",
      location: { "@type": "Place", name: f.pl, address: adressLd(K.city(f), f.co) }, image: absBild(bild),
      ...(B.length ? { performer: B.map((n) => ({ "@type": "MusicGroup", name: n })) } : {}),
      ...(kop ? { offers: { "@type": "Offer", url: kop } } : {}),
    },
    inne:
      huvud(bild, f.n,
        '<div class="fkn">' + e(f.d) + '</div><div class="fkv">' + e(f.pl + ", " + f.co) + '</div><div class="fkm">' + (B.length ? antal(B.length, "bokat band", "bokade band") : "Line-up ej släppt än") + "</div>",
          (kop ? '<a class="sb-knapp fylld" href="' + e(kop) + '" target="_blank" rel="noopener">' + (bilj.stangt ? "Till biljettsidan" : "Köp biljett") + "</a>" : "") +
          (webb !== "#" && webb !== kop ? '<a class="sb-knapp' + (kop ? "" : " fylld") + '" href="' + e(webb) + '" target="_blank" rel="noopener">Till festivalen</a>' : "") +
          '<a class="sb-knapp" href="../../#' + slugApp(f) + '">Öppna i kalendern</a>') +
      rad("Om festivalen", (f.ds ? "<p>" + e(f.ds) + "</p>" : wp.d ? "<p>" + e(stor(wp.d)) + "</p>" : "") + (/^https:\/\/(sv|en)\.wikipedia\.org\//.test(wp.w || "") ? '<p class="mu"><a href="' + e(wp.w) + '" target="_blank" rel="noopener">Wikipedia</a></p>' : "")) +
      rad("Biljetter", bilj.rader.length && (bilj.rader[1] || bilj.rader[0].n) ? K.biljettrader(bilj) : pris ? "<p>" + e(fastBelopp(pris)) + "</p>" : "") +
      rad("Bokade band", B.length ? '<div class="lnk" translate="no">' + B.map((n) => (hittaBand(n) ? lankTill("band", hittaBand(n), n) : "<span>" + e(n) + "</span>")).join("") + "</div>" : "") +
      rad("Mer i " + e(stad ? stad.namn : ""), stad ? '<div class="lnk">' + lankTill("stad", stad, "Konserter i " + stad.namn) + "</div>" : ""),
  });
}

/* Översikter */
const sv = (a, b) => a.namn.localeCompare(b.namn, "sv");
const rutnat = (L, typ, text) => '<div class="sb-rut">' + L.map((q) => '<a href="../' + typ + "/" + q.slug + '/"><span translate="no">' + e(q.namn) + "</span><small>" + text(q) + "</small></a>").join("") + "</div>";
const oversikt = (typ, stig, titel, h1, besk, inne) =>
  skriv(typ + "/", { rot: "../", flik: typ, titel, besk, stig: [[stig]], inne: '<div class="sb-hv"><h1>' + h1 + '</h1><p class="sb-in">' + besk + "</p></div>" + inne });

const bokstav = (n) => {
  const c = n.replace(/^[^\p{L}\p{N}]+/u, "").charAt(0).toUpperCase();
  return /[A-ZÅÄÖ]/.test(c) ? c : /\d/.test(c) ? "0–9" : c.normalize("NFD").charAt(0);
};
const grupper = (L, nyckel) => L.reduce((m, q) => m.set(nyckel(q), (m.get(nyckel(q)) || []).concat(q)), new Map());
const sektion = (rubrik, inne) => '<section class="sb-man"><h2>' + e(rubrik) + "</h2>" + inne + "</section>";

oversikt("band", "Band", "Alla band med kommande konserter", "Band", "Alla " + BAND.size + " rock- och metalband med kommande konserter i kalendern.",
  [...grupper([...BAND.values()].sort(sv), (b) => bokstav(b.namn))].map(([k, L]) => sektion(k, rutnat(L, "band", (b) => antal(b.antal, "konsert", "konserter")))).join(""));
oversikt("stad", "Städer", "Rock- och metalkonserter stad för stad", "Städer", "Rock- och metalkonserter i " + STAD.size + " städer i Norden och Tyskland.",
  [...grupper([...STAD.values()].sort(sv), (s) => s.land)].sort((a, b) => (b[0] === "Sverige") - (a[0] === "Sverige") || a[0].localeCompare(b[0], "sv"))
    .map(([k, L]) => sektion(k, rutnat(L, "stad", (s) => antal(s.L.filter((x) => !x.n).length, "konsert", "konserter")))).join(""));
oversikt("festival", "Festivaler", "Rock- och metalfestivaler " + ar(F.length ? F : C), "Festivaler", F.length + " rock- och metalfestivaler i Sverige och Europa, i datumordning.", manader(F, festListRad("../")));

/* 404: en bandsida försvinner när bandet inte har fler spelningar. Adressen kan ha vilket djup som helst, därför hela adresser. */
fs.writeFileSync(path.join(utMapp, "404.html"),
  sida({ rot: BAS + "/", adress: "", titel: "Sidan finns inte", besk: "Sidan finns inte längre.", stig: [["Sidan finns inte"]],
    inne: '<div class="sb-hv"><h1>Sidan finns inte</h1><p class="sb-in">Spelningen kan ha varit, eller så har bandet inga fler datum just nu.</p><div class="sb-knappar"><a class="sb-knapp fylld" href="' + BAS + '/">Till kalendern</a><a class="sb-knapp" href="' + BAS + '/band/">Alla band</a></div></div>' })
    .replace('<link rel="canonical" href="' + e(BAS + "/") + '">', '<meta name="robots" content="noindex">'));

fs.writeFileSync(path.join(utMapp, "sitemap.xml"),
  '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    adresser.map((a) => "<url><loc>" + e(BAS + "/" + a) + "</loc></url>").join("\n") + "\n</urlset>\n");
console.log(`Skrev ${BAND.size} band, ${STAD.size} städer och ${FEST.size} festivaler till ${utMapp} (bas ${BAS})`);
