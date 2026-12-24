// Bakåtknappen: varje öppnad spelning, flik, sökning och karta ska gå att backa ur, till samma plats i listan,
// och de egna sidorna (band/, stad/, festival/) ska fungera ihop med kalendern.
// Kör: node tests/bakat.js   (kräver playwright; bygger sidorna till en tillfällig mapp, ingen nätverkstrafik)
const http = require("http"), fs = require("fs"), os = require("os"), path = require("path");
const { execFileSync } = require("child_process");
const { chromium } = require("playwright");
const root = path.resolve(__dirname, "..");
const ut = fs.mkdtempSync(path.join(os.tmpdir(), "sidor-"));
for (const f of ["index.html", "data.js", "sajt.css", "sidor.css", "sajt-logik.js", "sajt-app.js", "favicon.svg"]) fs.copyFileSync(path.join(root, f), path.join(ut, f));
execFileSync("node", [path.join(root, "verktyg/sidor.js"), path.join(root, "data.js"), ut]);
const types = { ".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml" };
const srv = http.createServer((q, r) => {
  let p = path.join(ut, decodeURIComponent(q.url.split("?")[0]));
  if (p.endsWith(path.sep)) p += "index.html";
  if (!p.startsWith(ut) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { "content-type": types[path.extname(p)] || "application/octet-stream" }); fs.createReadStream(p).pipe(r);
});
const fel = [];
const kolla = (ok, msg) => { if (!ok) fel.push(msg); console.log((ok ? "OK    " : "FEL   ") + msg); };
(async () => {
  await new Promise((r) => srv.listen(0, r));
  const url = "http://127.0.0.1:" + srv.address().port + "/";
  const b = await chromium.launch({ args: ["--no-sandbox"] });
  for (const [namn, vp] of [["dator", { width: 1280, height: 900 }], ["mobil", { width: 390, height: 844 }]]) {
    const D = namn === "dator";
    const pg = await (await b.newContext({ viewport: vp })).newPage();
    const js = [];
    pg.on("pageerror", (e) => js.push(e.message));
    await pg.route(/^https?:\/\/(?!127\.0\.0\.1)/, (r) => r.abort());
    const vila = () => pg.waitForTimeout(500);
    const bak = async () => { await pg.goBack({ waitUntil: "commit" }).catch(() => {}); await vila(); };
    const adr = () => pg.url().replace(url, "");
    const steg = () => pg.evaluate(() => history.length);
    const oppen = () => pg.evaluate((d) => d ? (document.querySelector("#dt .dh h2") || {}).textContent || "" : [...document.querySelectorAll(".r.open .nm span:first-child")].map((x) => x.textContent).join("|"), D);
    const rull = () => pg.evaluate((d) => Math.round(d ? document.getElementById("out").scrollTop : scrollY), D);
    const klicka = (n) => pg.evaluate((k) => document.querySelectorAll(".r")[k].click(), n);
    const start = async () => { await pg.goto("about:blank"); await pg.goto(url); await pg.waitForSelector(".r"); await vila(); };

    await start();
    const h0 = await steg();
    await pg.evaluate((d) => (d ? document.getElementById("out").scrollTo(0, 1500) : scrollTo(0, 3000)), D);
    await vila();
    const y0 = await rull();
    await klicka(22); await vila();
    const a = await oppen(), adrA = adr();
    kolla(a && adrA.startsWith("#") && await steg() === h0 + 1, `${namn}: öppnad spelning får egen adress och ett steg (${a}, ${adrA})`);
    await klicka(24); await vila();
    await bak();
    kolla(adr() === adrA && (await oppen()).includes(a), `${namn}: bakåt visar förra spelningen (${await oppen()})`);
    await bak();
    kolla(adr() === "" && await oppen() === "" && Math.abs(await rull() - y0) < 3, `${namn}: bakåt igen ger listan på samma plats (${await rull()} mot ${y0})`);
    await pg.goForward(); await vila();
    kolla((await oppen()).includes(a), `${namn}: framåt öppnar spelningen igen`);
    await pg.reload(); await vila();
    kolla((await oppen()).includes(a) && adr() === adrA, `${namn}: omladdning behåller spelningen`);
    await bak();
    kolla(await oppen() === "", `${namn}: bakåt fungerar även efter omladdning`);

    if (!D) {
      const n = await pg.evaluate(() => navigation.currentEntry.index);
      await klicka(3); await vila(); await klicka(3); await vila();
      kolla(adr() === "" && await pg.evaluate(() => navigation.currentEntry.index) === n, "mobil: kort som öppnas och stängs lämnar inget tomt steg");
    }

    await start();
    await pg.click("#mf"); await vila();
    kolla(adr() === "?visa=festivaler", `${namn}: Festivaler har egen adress`);
    await pg.fill("#q", "metal"); await vila(); await pg.fill("#q", "metalf"); await vila();
    await klicka(0); await vila();
    kolla(/q=metalf#/.test(adr()), `${namn}: spelning öppnad i en sökning behåller sökningen i adressen (${adr()})`);
    await bak();
    kolla(await pg.inputValue("#q") === "metalf" && await oppen() === "", `${namn}: bakåt ger sökresultatet`);
    await bak();
    kolla(await pg.inputValue("#q") === "" && adr() === "?visa=festivaler", `${namn}: bakåt igen tömmer sökningen`);
    await bak();
    kolla(adr() === "" && await pg.locator("#mc.on").count() === 1, `${namn}: bakåt igen ger Konserter`);
    await pg.click("#vm"); await vila(); await bak();
    kolla(await pg.locator("#vl.on").count() === 1, `${namn}: bakåt från kartan ger listan`);

    // egna sidor -> kalendern -> bakåt
    const egen = await pg.evaluate(() => { const r = [...C].find((x) => x.c !== "Flera städer" && !/[^a-zA-Z ]/.test(x.a)); return [r.a, r.a.toLowerCase().replace(/ +/g, "-"), r.c]; });
    await pg.goto(url + "band/" + egen[1] + "/");
    kolla((await pg.locator("h1").innerText()) === egen[0], `${namn}: bandsidan för ${egen[0]} finns`);
    await pg.click(".sb-knapp"); await pg.waitForSelector(".r"); await vila();
    kolla((await oppen()).includes(egen[0]), `${namn}: "Öppna i kalendern" öppnar bandet`);
    await bak();
    kolla(adr() === "band/" + egen[1] + "/", `${namn}: bakåt ger bandsidan (${adr()})`);
    await pg.locator(".tdt a").first().click(); await pg.waitForLoadState();
    kolla(adr().startsWith("stad/"), `${namn}: staden är en länk till stadssidan (${adr()})`);
    await bak();
    kolla(adr() === "band/" + egen[1] + "/", `${namn}: bakåt från staden ger bandsidan`);
    for (const s of ["band/", "stad/", "festival/", "band/" + egen[1] + "/", "festival/" + (await pg.evaluate(async () => { const t = await (await fetch("../../sitemap.xml")).text(); return /festival\/([a-z0-9-]+)\//.exec(t)[1]; })) + "/"]) {
      await pg.goto(url + s);
      kolla(!(await pg.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1)), `${namn}: ${s} har ingen sidledes scroll`);
    }
    kolla(js.length === 0, `${namn}: inga JS-fel ${js.join(" | ")}`);
    await pg.close();
  }
  await b.close(); srv.close();
  fs.rmSync(ut, { recursive: true, force: true });
  if (fel.length) { console.log("\n" + fel.length + " fel"); process.exit(1); }
  console.log("\nAlla kontroller klarade");
})().catch((e) => { console.error(e); process.exit(1); });
