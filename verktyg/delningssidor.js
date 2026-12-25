#!/usr/bin/env node
/*
 * Bygger en liten statisk sida per spelning och festival (s/<slug>.html) med og:-taggar,
 * så att en delad länk visas som ett kort med bandbild, namn, datum och plats i
 * Messenger, WhatsApp, sms och liknande. Sidan skickar sedan vidare till spelningen
 * på sajten (../#<slug>). Länkförhandsvisare kör inte JavaScript, därför statiska sidor.
 *
 * Användning: node verktyg/delningssidor.js <data.js> <utmapp> [sajtens adress]
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const [dataFil, utMapp, basArg] = process.argv.slice(2);
if (!dataFil || !utMapp) {
  console.error("Användning: node delningssidor.js <data.js> <utmapp> [bas-url]");
  process.exit(1);
}
const BAS = String(basArg || process.env.SAJT_URL || "https://mormis89.github.io/konsertkalender").replace(/\/+$/, "");

const ctx = {};
vm.createContext(ctx);
vm.runInContext(
  fs.readFileSync(dataFil, "utf8").replace(/^(const|let) /gm, "var ") + "\n" +
    fs.readFileSync(path.join(__dirname, "..", "sajt-logik.js"), "utf8"),
  ctx,
);
const C = ctx.C || [], F = ctx.F || [], IB = ctx.IB || {};
const { K } = ctx;

const MOL = ["januari", "februari", "mars", "april", "maj", "juni", "juli", "augusti", "september", "oktober", "november", "december"];
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const base = a => String(a).replace(/\s+\(.*\)\s*$/, "").split(/ & | – |: /)[0];
const img = a => { const u = IB[a] || IB[base(a)] || ""; return /^(bilder\/|https:\/\/)/.test(u) ? u : ""; };
const namn = x => x.n || x.a;
// Måste vara samma som slug() i sajt-logik.js/sajt-app.js
const slug = x => (namn(x) + "-" + x.i).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
const datum = x => { const [y, m, d] = x.i.split("-"); return (+d) + " " + MOL[+m - 1] + " " + y; };

function info(x) {
  if (x.n) {
    const bild = K.pic(x); // samma bild som på sajten: festivalens största band
    return { titel: x.n, plats: x.pl + (x.co ? ", " + x.co : ""), nar: x.d || datum(x), bild };
  }
  return { titel: x.a, plats: x.v + ", " + x.c, nar: datum(x), bild: img(x.a) };
}

function sida(x) {
  const s = slug(x), i = info(x), mal = "../#" + s;
  const besk = i.plats + " · " + i.nar;
  // Saknas bandbild används sajtens egen delningsbild
  const bild = i.bild ? (/^https:/.test(i.bild) ? i.bild : BAS + "/" + i.bild) : BAS + "/delningsbild.png";
  return `<!DOCTYPE html>
<html lang="sv"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(i.titel)} · ${esc(besk)}</title>
<link rel="icon" type="image/svg+xml" href="../favicon.svg">
<meta name="description" content="${esc(besk)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Riffkalendern">
<meta property="og:locale" content="sv_SE">
<meta property="og:title" content="${esc(i.titel)}">
<meta property="og:description" content="${esc(besk)}">
<meta property="og:url" content="${esc(BAS + "/s/" + s)}">
<meta property="og:image" content="${esc(bild)}">
<meta property="og:image:alt" content="${esc(i.titel)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="${esc(bild)}">
<meta name="twitter:title" content="${esc(i.titel)}">
<meta name="twitter:description" content="${esc(besk)}">
<script>location.replace(${JSON.stringify(mal)})</script>
<noscript><meta http-equiv="refresh" content="0;url=${esc(mal)}"></noscript>
<style>body{font:18px/1.4 system-ui,sans-serif;max-width:32rem;margin:3rem auto;padding:0 1rem}a{color:#b3261e}</style>
</head><body>
<h1>${esc(i.titel)}</h1><p>${esc(besk)}</p>
<p><a href="${esc(mal)}">Öppna i Riffkalendern</a></p>
</body></html>
`;
}

const mapp = path.join(utMapp, "s");
fs.mkdirSync(mapp, { recursive: true });
let n = 0;
const sedda = new Set();
for (const x of F.concat(C)) {
  if (!x || !x.i || !namn(x)) continue;
  const s = slug(x);
  if (!s || sedda.has(s)) continue;
  sedda.add(s);
  fs.writeFileSync(path.join(mapp, s + ".html"), sida(x));
  n++;
}
console.log(`Skrev ${n} delningssidor till ${mapp} (bas ${BAS})`);
