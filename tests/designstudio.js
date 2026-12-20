// Röktest av designstudion. Samma sajt och data som produktion; inga externa nätanrop.
const { chromium } = require("playwright");
const { createServer } = require("http");
const { readFileSync } = require("fs");
const path = require("path");
const assert = require("node:assert/strict");
const root = path.resolve(__dirname, "..");
const server = createServer((req,res) => {
  const name = new URL(req.url,"http://localhost").pathname;
  const rel = name.endsWith("/") ? name + "index.html" : name;
  const file = path.resolve(root, "." + rel);
  if (!file.startsWith(root + path.sep)) return res.writeHead(403).end();
  try {
    const mime = {".html":"text/html",".css":"text/css",".js":"text/javascript",".svg":"image/svg+xml",".webp":"image/webp"};
    res.writeHead(200,{"Content-Type":mime[path.extname(file)] || "application/octet-stream"});
    res.end(readFileSync(file));
  } catch { res.writeHead(404).end(); }
});
(async () => {
  await new Promise(resolve => server.listen(0,"127.0.0.1",resolve));
  let browser;
  try {
    browser = await chromium.launch({args:["--no-sandbox"]});
    const url = "http://127.0.0.1:" + server.address().port;
    const context = await browser.newContext({viewport:{width:1440,height:1000}});
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    const png = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==","base64");
    await page.route("**/*",route => {
      if(route.request().url().startsWith(url)) return route.continue();
      if(route.request().resourceType()==="image") return route.fulfill({contentType:"image/png",body:png});
      return route.abort();
    });
    await page.goto(url + "/design/");
    await page.evaluate(() => localStorage.setItem("fav", '{"designstudio-test":true}'));
    const frame = page.frameLocator("#preview");
    await frame.locator("#out .r").first().waitFor();
    await frame.locator("#dt .ld-hero").waitFor();
    assert.equal(await frame.locator("body").evaluate(() => localStorage.getItem("fav")), null);
    await frame.locator("body").evaluate(() => localStorage.setItem("fav","{}"));
    assert.equal(await page.evaluate(() => localStorage.getItem("fav")), '{"designstudio-test":true}');
    assert.equal(await page.locator("#variant option").count(),11);
    for(const mobile of [false,true]) {
      if(mobile) {
        await page.setViewportSize({width:390,height:844});
        await page.click("#mobile");
        await frame.locator("#land .ld-hero").waitFor();
      }
      for(let i=0;i<11;i++) {
        await page.selectOption("#variant",String(i));
        const style = frame.locator("#designstudio-css");
        const expected = await page.evaluate(i => variants[i][1],i);
        await style.evaluate((el,css) => new Promise((resolve,reject) => {
          const until=Date.now()+3000;
          function check(){if(el.textContent===css)resolve();else if(Date.now()>until)reject(Error("CSS ej uppdaterad"));else setTimeout(check,20)}
          check();
        }),expected);
        assert.equal(await frame.locator("html").evaluate(el=>el.scrollWidth<=innerWidth+1),true, "Sidledes scroll variant "+i);
        await frame.locator(mobile?"#land .ld-hero":"#dt .ld-hero").waitFor();
        if([0,6,7,10].includes(i)) {
          const dir=process.env.DESIGN_SCREENSHOTS;
          if(dir) {require("fs").mkdirSync(dir,{recursive:true});await page.screenshot({path:path.join(dir,(mobile?"mobil":"dator")+"-"+i+".png")});}
        }
      }
      await frame.locator("#mf").click();
      await frame.locator(mobile?"#land .ld-hero":"#dt .ld-hero").waitFor();
      await frame.locator("#mc").click();
      assert.equal(await frame.locator("#mc.on").count(),1);
    }
    assert.deepEqual(errors,[]);
    console.log("OK: 11 versioner i dator och mobil, flikar och isolerad lagring.");
  } finally { if(browser) await browser.close();server.close(); }
})().catch(err=>{console.error(err);process.exitCode=1;});
