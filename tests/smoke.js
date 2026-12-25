// Snabbt röktest av sajten: laddar index.html i en riktig webbläsare och letar efter uppenbara fel.
// Kör: node tests/smoke.js   (kräver playwright; startar en egen liten server, ingen nätverkstrafik behövs)
const http = require("http"), fs = require("fs"), path = require("path");
const { chromium } = require("playwright");
const root = path.resolve(__dirname, "..");
const types = { ".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".webp": "image/webp", ".json": "application/json" };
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
    // bandbilderna ligger hos Spotify (i.scdn.co): svara med en liten bild så att testet inte beror på nätet
    const PNG = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==", "base64");
    await pg.route(/^https:\/\/i\.scdn\.co\//, r => r.fulfill({ status: 200, contentType: "image/png", body: PNG }));
    await pg.route(/^https?:\/\/(?!127\.0\.0\.1|i\.scdn\.co)/, r => r.abort());
    await pg.goto(url, { waitUntil: "load" });
    await pg.waitForSelector(".r", { timeout: 10000 }).catch(() => {});
    // startsida: Konserter är första fliken, med fokusbild och "nytt senaste veckan"
    kolla(await pg.locator("#mc.on").count() === 1 && await pg.locator("#mn").count() === 0, `${namn}: Konserter är första fliken och Nyheter-fliken är borta`);
    kolla(await pg.locator((namn === "dator" ? "#dt" : "#land") + " .ld-tiles").count() === 1, `${namn}: startsidan visar nya spelningar senaste veckan`);
    if (namn === "dator") {
      const akt = () => pg.locator(".wh-card h3").innerText();
      const fore = await akt();
      for (let i = 0; i < 4; i++) await pg.click('.wh-chips [aria-pressed="true"]');
      kolla(await akt() === fore, `${namn}: klick på redan vald kategori slumpar inte om`);
      const rad = await pg.locator(".wh-chips button").evaluateAll((l) => new Set(l.map((b) => b.offsetTop)).size);
      kolla(rad === 1, `${namn}: slumphjulets kategorier får plats på en rad`);
    }
    if (namn === "mobil") await pg.click("#mc");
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
    // sidans nya layout: mörk toppbalk, flikar, sök och Lista/Karta finns
    kolla(await pg.locator("#mc, #mf, #mfav").count() === 3, `${namn}: flikarna Konserter/Festivaler/Favoriter finns`);
    await pg.click("#mf");
    kolla(await pg.locator((namn === "dator" ? "#dt" : "#land") + " .ld-hero").count() === 1, `${namn}: Festivaler har en startsida med fokusbild`);
    await pg.click("#mc");
    kolla(await pg.locator((namn === "dator" ? "#dt" : "#land") + " .ld-hero").count() === 1, `${namn}: Konserter har en startsida med fokusbild`);
    // klick på ett kort på startsidan öppnar spelningen direkt (sökrutan fylls inte), och line-upen ska aldrig visa [object Object]
    await pg.click("#mf");
    const kort = pg.locator((namn === "dator" ? "#dt" : "#land") + " .ld-cc, " + (namn === "dator" ? "#dt" : "#land") + " .ld-btn[data-nq]").first();
    if (await kort.count()) {
      await kort.click(); await pg.waitForTimeout(300);
      kolla(await pg.inputValue("#q") === "", `${namn}: klick på startsidans kort lämnar sökrutan tom`);
      const txt = await pg.evaluate(() => document.body.innerText);
      kolla(!/\[object Object\]/.test(txt), `${namn}: inget [object Object] i festivalens line-up`);
    }
    await pg.click("#mc");
    await pg.fill("#q", "sabaton");
    kolla(await pg.locator("#qx:visible").count() === 1, `${namn}: sökrutan har ett X när den innehåller text`);
    await pg.click("#qx");
    kolla(await pg.inputValue("#q") === "" && await pg.locator("#qx:visible").count() === 0, `${namn}: X rensar sökrutan`);
    if (namn === "dator") kolla(await pg.locator("#q:visible, #fb:visible, #nb:visible, #vl:visible, #vm:visible").count() === 5, `${namn}: sök, Filter, Nära mig och Lista/Karta syns`);
    else {
      // mobil: en knapp byter mellan lista och karta, Nära mig ligger först i filtret och datumfälten bakom "Egna datum"
      const syns = async (q) => (await pg.locator(q + ":visible").count()) === 1;
      kolla(await syns("#q") && await syns("#fb") && await syns("#vm") && !(await syns("#vl")), `${namn}: sök, Filter och kartknappen syns`);
      // kartbiblioteket är blockerat i testet och då går sidan tillbaka till listan: läs av i samma steg som klicket
      const byte = await pg.evaluate(() => {
        const vis = (i) => getComputedStyle(document.getElementById(i)).display !== "none";
        document.getElementById("vm").click();
        const karta = vis("vl") && !vis("vm");
        document.getElementById("vl").click();
        return karta && vis("vm") && !vis("vl");
      });
      kolla(byte, `${namn}: kartknappen blir en listknapp när kartan visas, och tillbaka`);
      await pg.click("#fb");
      const y = async (q) => (await pg.locator(q).boundingBox()).y;
      kolla(await syns("#pgps") && (await y("#pno")) < (await y("#pci")), `${namn}: Nära mig ligger först i filtret`);
      const fore = await syns("#pdf");
      await pg.click("#pdv");
      kolla(!fore && await syns("#pdf") && await syns("#pdt"), `${namn}: Egna datum fäller ut datumfälten`);
      await pg.click("#pdv");
      await pg.click("#px");
    }
    kolla(await pg.locator("#intro").innerText().then(t => /konserter och \d+ festivaler/.test(t)), `${namn}: inforaden visar antal`);
    if (namn === "dator") {
      // lista till vänster, detaljvy till höger, första spelningen vald direkt
      const l = await pg.locator("#out").boundingBox(), d = await pg.locator("#dt").boundingBox();
      kolla(d && l && d.x >= l.x + l.width - 2 && d.width > 400, "dator: detaljvyn ligger till höger om listan");
      kolla(await pg.locator(".r.on").count() === 0 && await pg.locator("#dt .nw").count() === 1, "dator: ingen spelning vald vid start, panelen visar startsidan");
      const före = "(tom)";
      await pg.locator(".r").nth(3).click();
      const efter = await pg.locator("#dt h2").innerText();
      kolla(efter !== före && await pg.locator(".r.on").count() === 1 && await pg.locator(".r.on").getAttribute("data-o") === "3", `dator: klick på rad 4 byter detaljvy (${före} till ${efter})`);
      kolla(await pg.locator(".x:visible").count() === 0, "dator: inga uppfällda kort i listan");
      const mh = pg.locator("h3.mh").first(), mg = pg.locator(".mg").first(), n0 = await pg.locator(".r:visible").count();
      await mh.click();
      await mg.waitFor({ state: "hidden" });
      kolla(await mg.isHidden() && await mh.getAttribute("aria-expanded") === "false" && await pg.locator(".r:visible").count() < n0, "dator: klick på månadsrubrik fäller ihop månaden");
      await mh.click();
      await pg.waitForTimeout(400);
      kolla(await mg.isVisible() && await pg.locator(".r:visible").count() === n0, "dator: andra klicket fäller ut månaden igen");
      kolla(await pg.locator("#dt .rd").count() > 0 && await pg.locator("#dt .dh .fkn").count() === 1 && await pg.locator("#dt .btns a.go, #dt .btns button").count() >= 2, "dator: detaljvyn har info och knappar");
      // Turnéer med fler än 7 datum: resten ligger bakom "Visa fler datum" (hoppas över om ingen sådan turné finns)
      const lang = await pg.evaluate(() => { const m = [...document.querySelectorAll("#out .x .mer")][0]; return m ? m.closest(".x").id.slice(1) : null; });
      if (lang !== null) {
        await pg.evaluate((k) => document.querySelector('.r[data-o="' + k + '"]').click(), lang);
        const alla = await pg.locator("#dt .td").count(), forst = await pg.locator("#dt .td:visible").count();
        await pg.locator("#dt .mer").click();
        kolla(forst === 7 && alla > 7 && await pg.locator("#dt .td:visible").count() === alla, `dator: lång turné visar 7 datum, knappen visar alla ${alla}`);
      }
      const kort = await pg.evaluate(() => [...document.querySelectorAll("#out .x")].filter(x => (x.querySelectorAll(".td").length > 7) !== !!x.querySelector(".mer")).length);
      kolla(kort === 0, "dator: knappen för fler datum finns bara vid fler än 7");
      const dela = pg.locator("#dt button[data-s]");
      kolla(await dela.count() > 0, "dator: Dela-knapp finns i detaljvyn");
      if (await dela.count()) { await dela.click(); await pg.waitForTimeout(300); kolla(await pg.locator("#dsh:not([hidden])").count() === 1, "dator: delningsrutan öppnas"); await pg.keyboard.press("Escape"); }
      const gr = await pg.evaluate(() => [...document.querySelectorAll("#dt img,#dt svg.ic")].filter(e => { const r = e.getBoundingClientRect(); return r.width > 220 || r.height > 220; }).length);
      kolla(gr === 0, "dator: inga jätteikoner eller jättebilder i detaljvyn");
      await pg.click("#mf"); const kop = await pg.evaluate(() => [...document.querySelectorAll("#out .x a.go")].filter(a => a.textContent.includes("Köp biljett") && /^https:/.test(a.href)).length);
      kolla(kop >= 5, `dator: festivaler har knappen Köp biljett med direktlänk (${kop})`); await pg.click("#mc");
      const kd = await pg.locator("#dt .ld-cc").count(); await pg.click("#mf"); await pg.waitForTimeout(300);
      const fkort = await pg.evaluate(() => [...document.querySelectorAll("#dt .ld-cc")].map(c => { const k = c.getBoundingClientRect(), t = c.lastElementChild.getBoundingClientRect(); return { ryms: t.top >= k.top, band: /^\d+ band: /.test((c.querySelector(".ld-bd") || {}).textContent || ""), utan: /Line-up ej släppt/.test(c.textContent) }; }));
      kolla(kd > 0 && fkort.length > 0 && fkort.every(f => f.ryms && (f.band || f.utan)), `dator: ${fkort.length} festivalkort visar band eller "Line-up ej släppt" och texten ryms`);
      const kapad = await pg.evaluate(() => [...document.querySelectorAll("#dt .ld-cc")].filter(c => c.getBoundingClientRect().top < c.parentNode.getBoundingClientRect().bottom - 5).flatMap(c => [...c.querySelectorAll(".ld-t,small:not(.ld-ej)")].filter(q => q.offsetHeight && (q.scrollWidth > q.clientWidth + 1 || getComputedStyle(q).overflowY !== "visible" || q.getBoundingClientRect().top < c.getBoundingClientRect().top)).map(q => q.textContent)));
      kolla(!kapad.length, "dator: ingen text på korten kapas " + kapad.slice(0, 3).join(" | "));
      const aff = await pg.evaluate(() => { const k = [...document.querySelectorAll("#dt .ld-cc")]; return { n: k.filter(c => c.querySelector(".aff-s")).length, fel: k.filter(c => !!c.querySelector(".aff-s") !== /Line-up ej släppt/.test(c.textContent)).length }; });
      kolla(!aff.fel, `dator: ${aff.n} festivalkort utan line-up har den tomma affischen`);
      const bl = await pg.evaluate(() => { const g = [...document.querySelectorAll("#out .sg")].filter(s => s.querySelector("a.fa")); return { n: g.length, fel: g.filter(s => { const a = [...s.querySelectorAll("a.fa")], ny = a.filter(q => q.querySelector(".ny")).length; return a.slice(0, ny).some(q => !q.querySelector(".ny")) || !!s.querySelector("h4"); }).length }; });
      kolla(bl.n > 0 && !bl.fel, `dator: nya band ligger överst i alla ${bl.n} line-uper`);
      await pg.click("#mf"); const fk = await pg.evaluate(() => [...document.querySelectorAll("#out .x")].map(x => ({ go: x.querySelectorAll("a.go").length, pris: !!x.querySelector(".tkp,.bjt"), tillg: /illgänglighet|Slutsåld|Slutsålt|Biljetter|kvar/i.test(x.textContent), dub: /Se priser hos|Webbplats/.test(x.textContent) })));
      kolla(fk.length > 0 && fk.every(f => f.go === 1 && f.pris && f.tillg && !f.dub), `dator: alla ${fk.length} festivaler har samma biljettblock med en huvudknapp`); await pg.click("#mc");
      await pg.click("#fb"); const pop = await pg.locator("#sh.pop .pn").boundingBox(), fb = await pg.locator("#fb").boundingBox();
      kolla(pop && fb && pop.y >= fb.y + fb.height && pop.y < fb.y + fb.height + 60 && pop.x >= await pg.evaluate(() => document.getElementById("out").getBoundingClientRect().right), "dator: Filter öppnas under sidhuvudet till höger om listan, så att listan syns");
      await pg.fill("#pci", "gö"); const f1 = await pg.locator("#pcis .sg1").count();
      kolla(f1 > 0 && f1 <= 8, `dator: skriv i Stad ger förslag (${f1})`);
      const stad = await pg.locator("#pcis .sg1").first().innerText(); await pg.locator("#pcis .sg1").first().click();
      kolla(await pg.locator("#act .pill").first().innerText().then(t => t.includes(stad)) && await pg.locator("#pciv .bv.on").first().innerText().then(t => t.includes(stad)), `dator: val av ${stad} filtrerar och markeras bland städerna`);
      await pg.fill("#pci", "sto"); await pg.locator("#pcis .sg1").first().click(); kolla(await pg.locator("#pciv .bv.on").count() === 2, "dator: flera städer kan väljas samtidigt");
      await pg.locator("#pciv .bv.on").first().click(); await pg.locator("#pciv .bv.on").first().click(); kolla(await pg.locator("#pciv .bv.on").count() === 0, "dator: valda städer tas bort med ett klick till");
      const man = pg.locator(".bm button"), antalM = async (i) => +(await man.nth(i).locator("em").innerText()), m2 = await antalM(1), m3 = await antalM(2);
      await man.nth(1).click(); kolla(await pg.locator(".bm .on").count() === 1 && (await pg.innerText("#po")).includes(" " + m2 + " "), "dator: klick på en månad filtrerar, och antalet på knappen stämmer");
      await man.nth(2).click(); kolla(await pg.locator(".bm .on").count() === 2 && (await pg.innerText("#po")).includes(" " + (m2 + m3) + " "), "dator: nästa månad sträcker ut perioden");
      await man.nth(1).click(); await man.nth(1).click(); kolla(await pg.locator(".bm .on").count() === 0, "dator: klick på en ensam vald månad tar bort valet");
      const g0 = pg.locator("#pgev .bv").first(), gn = await g0.locator("small").innerText(); await g0.click(); kolla((await pg.innerText("#po")).includes(" " + gn + " "), "dator: klick på en genre ger det antal som står vid den"); await pg.locator("#pgev .bv.on").first().click();
      await pg.fill("#pno", "sto"); kolla(await pg.locator("#pnos .sg1").count() > 0 && await pg.locator("#pno option, select#pno").count() === 0 && await pg.locator("#pgps").count() === 1, "dator: Nära mig har sökruta med förslag och GPS-knapp, ingen lång lista");
            await pg.keyboard.press("Escape");
      kolla(/biljettillgänglighet/i.test(await pg.evaluate(() => { const c = document.createElement("div"); return [...document.querySelectorAll("#out .x")].map(x => x.textContent).join(" "); })), "dator: biljettillgänglighet står under biljettinfon (eller 'Ingen info')");
      kolla(await pg.locator("h3").first().evaluate(h => getComputedStyle(h).color !== getComputedStyle(document.body).color), "dator: månadsrubrikerna har egen färg");
      await pg.click("#vm");
      if (await pg.waitForSelector("#map .mk", { timeout: 8000 }).catch(() => 0)) {
        kolla(await pg.locator("#map .bn1").count() === 0, "dator: utzoomad karta visar bara antal");
        for (let i = 0; i < 4; i++) { await pg.click(".leaflet-control-zoom-in"); await pg.waitForTimeout(500); }
        kolla(await pg.evaluate(() => { const n = [...document.querySelectorAll("#map .bn1")]; return n.length > 0 && n.every(x => x.querySelector("span").textContent.trim()); }), "dator: inzoomad karta visar bild och bandnamn");
      } else console.log("HOPPAR dator: kartbiblioteket gick inte att hämta");
      await pg.click("#vl");
      await pg.fill("#q", "zzzzqq"); kolla(await pg.locator("#dt").innerText().then(t => t.trim() === ""), "dator: tom sökning tömmer detaljvyn");
      await pg.fill("#q", "");
    } else {
      // mobil: korten viks ut i listan, högst tre öppna, bottenflik syns
      for (let i = 0; i < 5; i++) { await pg.locator(".r").nth(i).scrollIntoViewIfNeeded(); await pg.locator(".r").nth(i).click({ position: { x: 20, y: 10 } }); }
      const oppna = await pg.locator(".r.open").count();
      kolla(oppna >= 1 && oppna <= 3, `${namn}: högst 3 öppna kort (${oppna})`);
      kolla(await pg.locator("#dt:visible").count() === 0, "mobil: detaljvyn till höger är dold");
      const nb = await pg.locator("nav").boundingBox();
      kolla(nb && nb.y + nb.height >= 843 - 2, "mobil: bottenfliken ligger längst ner");
      const dela = pg.locator(".x:not([hidden]) button[data-s]:visible").first();
      kolla(await dela.count() > 0, "mobil: Dela-knapp finns i öppet kort");
    }
    if (namn === "dator") kolla(await pg.evaluate(() => spUri("https://open.spotify.com/artist/" + "a".repeat(22)) === "spotify:artist:" + "a".repeat(22) && spUri("https://open.spotify.com/search/Iron%20Maiden/artists") === "spotify:search:Iron%20Maiden" && spUri("https://example.com/") === ""), "dator: Spotify-länkar görs om till spotify:-adresser");
    await pg.close();
  }
  await b.close(); srv.close();
  if (fel.length) { console.log("\n" + fel.length + " fel"); process.exit(1); }
  console.log("\nAlla kontroller klarade");
})().catch(e => { console.error(e); process.exit(1); });
