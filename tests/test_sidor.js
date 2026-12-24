// verktyg/sidor.js med påhittade data: sammanslagning av bandnamn, länkar, escaping och strukturerad data.
const fs = require("fs"), os = require("os"), path = require("path"), assert = require("assert");
const { execFileSync } = require("child_process");
const ut = fs.mkdtempSync(path.join(os.tmpdir(), "sidor-test-"));
const dag = (n) => new Date(Date.now() + n * 864e5).toISOString().slice(0, 10);
const k = (a, c, n, extra) => ({ a, c, v: "Klubben", co: "Sverige", i: dag(n), d: "", u: "https://example.com/b", ...extra });
const D = {
  C: [
    k("Alfa", "Göteborg", 20), k("Alfa – Stora Turnén", "Malmö", 30), k("Alfa & Beta", "Göteborg", 40), k("Beta", "Lund", 50),
    k("Kalle & The Knutters", "Lund", 60), k("Gammal", "Lund", -3), k("<b>Elak</b>\"", "Lund", 70, { u: "javascript:alert(1)" }),
    k("Møl", "Köpenhamn", 25, { s: "Alfa, Okänd" }), k("Alfa", "Flera städer", 20), k("Slut", "Lund", 80),
  ],
  F: [{ n: "Testfesten 2030", i: dag(100), d: "snart", pl: "Parken, Göteborg", co: "Sverige", u: "https://example.com/f", b: ["Alfa", "Bara Festival"], p: "" }],
  SID: { Alfa: "1234567890123456789012" }, GN: { Alfa: "Metal" }, LS: {}, LB: {}, WP: {}, RA: { Alfa: ["Beta", "Finns Inte"] }, TT: {}, TS: { ["Slut|" + dag(80)]: "Slutsålt" }, CP: {}, CO: {}, IB: {}, W: {}, TK: {},
};
const data = path.join(ut, "data.js");
fs.writeFileSync(data, Object.entries(D).map(([n, v]) => `const ${n} = ${JSON.stringify(v)};`).join("\n"));
execFileSync("node", [path.join(__dirname, "../verktyg/sidor.js"), data, ut, "https://exempel.se/x/"]);
const las = (p) => fs.readFileSync(path.join(ut, p, p.includes(".") ? "" : "index.html"), "utf8");
const finns = (p) => fs.existsSync(path.join(ut, p));

const alfa = las("band/alfa");
assert(alfa.includes("4 konserter") && alfa.includes("Till Møl") && !alfa.includes("Flera städer"), "turnénamn, delad spelning och förband samlas på bandets sida");
assert(alfa.includes('href="../../stad/goteborg/"') && alfa.includes('href="../../festival/testfesten/"') && alfa.includes('href="../../band/beta/"'), "länkar till stad, festival och liknande band");
assert(alfa.includes('href="https://open.spotify.com/artist/1234567890123456789012"') && las("band/beta").includes("https://open.spotify.com/search/Beta/artists"), "Spotify-knappen går till bandet, annars till en sökning");
assert(!alfa.includes("Finns Inte"), "liknande band utan egen sida länkas inte");
assert(alfa.includes('<link rel="canonical" href="https://exempel.se/x/band/alfa/">'));
assert(finns("band/kalle-the-knutters") && !finns("band/kalle") && !finns("band/alfa-beta"), "& delas bara mellan kända band");
assert(finns("band/mol") && !finns("band/gammal") && !finns("band/bara-festival"), "ø blir o; passerade och rena festivalband får ingen sida");
assert(!finns("stad/flera-stader"));
assert(las("stad/goteborg").includes("Testfesten"), "stadssidan visar stadens festivaler");
assert(las("band/slut").includes("Slutsålt") && las("band/slut").includes("schema.org/SoldOut"));

const alla = [], ga = (m) => fs.readdirSync(m, { withFileTypes: true }).forEach((f) => (f.isDirectory() ? ga(path.join(m, f.name)) : f.name.endsWith(".html") && alla.push(path.join(m, f.name))));
ga(ut);
for (const f of alla) {
  const h = fs.readFileSync(f, "utf8"), n = path.relative(ut, f);
  assert(!h.includes("<b>Elak") && !/href="javascript:/.test(h) && !/undefined|\[object Object\]|NaN/.test(h), n + ": osäker eller trasig text");
  assert.strictEqual((h.match(/<h1/g) || []).length, 1, n + ": en h1");
  for (const m of h.matchAll(/<script type="application\/ld\+json">(.*?)<\/script>/g)) JSON.parse(m[1]);
  if (n === "404.html") continue;
  for (const m of h.matchAll(/href="(\.\.?\/[^"#?]*)/g)) {
    const mal = path.join(path.dirname(f), m[1]);
    if (mal === ut || mal + "/" === ut || path.relative(ut, mal) === "" || /\.(css|svg)$/.test(mal)) continue;
    assert(fs.existsSync(path.join(mal, "index.html")), n + ": trasig länk " + m[1]);
  }
}
const karta = las("sitemap.xml");
assert.strictEqual((karta.match(/<loc>/g) || []).length, alla.length, "sitemap har startsidan och alla sidor utom 404");
fs.rmSync(ut, { recursive: true, force: true });
console.log(`OK: ${alla.length} sidor kontrollerade`);
