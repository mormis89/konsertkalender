// Snabbt röktest av sajten: laddar index.html i en riktig webbläsare och letar efter uppenbara fel.
// Kör: node tests/smoke.js   (kräver playwright; startar en egen liten server, ingen nätverkstrafik behövs)
const http = require("http"), fs = require("fs"), path = require("path");
const { chromium } = require("playwright");
const root = path.resolve(__dirname, "..");
const types = { ".html": "text/html", ".js": "text/javascript", ".webp": "image/webp", ".json": "application/json" };
const srv = http.createServer((q, r) => {
  let p = path.join(root, decodeURIComponent(q.url.split("?")[0]));
  if (p.endsWith(path.sep)) p += "index.html";
  if (!p.startsWith(root) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { "content-type": types[path.extname(p)] || "application/octet-stream" }); fs.createReadStream(p).pipe(r);
});
const fel = [];
const kolla = (ok, msg) => { if (!ok) fel.push(msg); console.log((ok ? "OK    " : "FEL   ") + msg); };
(async () => {
  await new Promise(r => srv.listen(0, r));
  const url = "http://127.0.0.1:" + srv.address().port + "/";
  const b = await chromium.launch({ args: ["--no-sandbox"] });
  for (const [namn, vp] of [["dator", { width: 1280, height: 900 }], ["mobil", { width: 390, height: 844 }]]) {
    const pg = await (await b.newContext({ viewport: vp })).newPage();
    const js = [], bild = [];
    pg.on("pageerror", e => js.push(e.message));
    pg.on("console", m => { if (m.type() === "error" && !/net::|Failed to load resource/.test(m.text())) js.push(m.text()); });
    pg.on("response", r => { if (r.url().startsWith(url) && r.status() >= 400) bild.push(r.url().replace(url, "")); });
    // externa tjänster (typsnitt, karta) behövs inte för testet
    await pg.route(/^https?:\/\/(?!127\.0\.0\.1)/, r => r.abort());
    await pg.goto(url, { waitUntil: "load" });
    await pg.waitForSelector(".r", { timeout: 10000 }).catch(() => {});
    const rader = await pg.locator(".r").count();
    kolla(rader >= 10, `${namn}: listan visar ${rader} rader (minst 10)`);
    kolla(js.length === 0, `${namn}: inga JS-fel ${js.join(" | ")}`);
    kolla(bild.length === 0, `${namn}: inga egna filer saknas ${bild.slice(0, 5).join(", ")}`);
    // jätteikoner: ingen SVG-ikon eller bild får vara större än 200 px
    const stora = await pg.evaluate(() => [...document.querySelectorAll("svg.ic,.th img,.th")].filter(e => { const r = e.getBoundingClientRect(); return r.width > 200 || r.height > 200; }).length);
    kolla(stora === 0, `${namn}: inga jätteikoner (${stora} för stora)`);
    await pg.evaluate(() => window.scrollTo(0, 0));
    await pg.waitForTimeout(400);
    const trasiga = await pg.evaluate(() => [...document.querySelectorAll(".th img")].filter(i => i.complete && i.naturalWidth === 0).length);
    kolla(trasiga === 0, `${namn}: inga trasiga miniatyrer (${trasiga})`);
    const horisontell = await pg.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1);
    kolla(!horisontell, `${namn}: ingen sidledes scroll`);
    // öppna fem kort: högst tre får vara öppna
    for (let i = 0; i < 5; i++) { await pg.locator(".r").nth(i).scrollIntoViewIfNeeded(); await pg.locator(".r").nth(i).click({ position: { x: 20, y: 10 } }); }
    const oppna = await pg.locator(".r.open").count();
    kolla(oppna >= 1 && oppna <= 3, `${namn}: högst 3 öppna kort (${oppna})`);
    if (namn === "dator") {
      const dela = pg.locator("button[data-s]:visible").first();
      kolla(await dela.count() > 0, "dator: Dela-knapp finns i öppet kort");
      if (await dela.count()) { await dela.click(); await pg.waitForTimeout(300); kolla(await pg.locator("#dsh:not([hidden])").count() === 1, "dator: delningsrutan öppnas"); }
    }
    await pg.close();
  }
  await b.close(); srv.close();
  if (fel.length) { console.log("\n" + fel.length + " fel"); process.exit(1); }
  console.log("\nAlla kontroller klarade");
})().catch(e => { console.error(e); process.exit(1); });
