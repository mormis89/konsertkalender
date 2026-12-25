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
    const migrationPage=await context.newPage();
    await migrationPage.goto(url + "/design/");
    await migrationPage.evaluate(()=>{
      localStorage.clear();
      localStorage.setItem("riffstudio.library.v1",JSON.stringify([{id:"11111111-1111-4111-8111-111111111111",name:"Sparad design",base:11,settings:{},builder:{},created:""}]));
      localStorage.setItem("riffstudio.feedback.v2",JSON.stringify({"14":{comment:"Min feedback"}}));
      localStorage.setItem("riffstudio.drafts.v1",JSON.stringify({"14":{accent:"#123456"}}));
      localStorage.setItem("riffstudio.builder.v1",JSON.stringify({"14":{order:"stats"}}));
    });
    await migrationPage.reload();
    await migrationPage.waitForFunction(()=>localStorage.getItem("riffstudio.migration.builtin-21-25.v1")==="1");
    assert.equal(await migrationPage.evaluate(()=>JSON.parse(localStorage.getItem("riffstudio.feedback.v2"))[25].comment),"Min feedback");
    assert.equal(await migrationPage.evaluate(()=>JSON.parse(localStorage.getItem("riffstudio.drafts.v1"))[25].accent),"#123456");
    assert.equal(await migrationPage.evaluate(()=>JSON.parse(localStorage.getItem("riffstudio.builder.v1"))[25].order),"stats");
    await migrationPage.evaluate(()=>localStorage.clear());
    await migrationPage.close();
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", e => {errors.push(e.message);console.error(e.message);});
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
    assert.equal(await page.locator("#variant option").count(),15);
    assert.equal(await page.locator("#variant").inputValue(),"11");
    await page.click("#next");
    assert.equal(await page.locator("#variant").inputValue(),"12");
    await page.locator("body").click({position:{x:1,y:1}});
    await page.keyboard.press("ArrowLeft");
    assert.equal(await page.locator("#variant").inputValue(),"11");
    await frame.locator("body").click({position:{x:1,y:1}});
    await page.keyboard.press("ArrowRight");
    await page.waitForFunction(()=>document.querySelector("#variant").value==="12");
    assert.equal(await page.locator("#variant").inputValue(),"12");
    await page.click("#prev");
    assert.equal(await page.locator("#variant").inputValue(),"11");
    if(await page.evaluate(()=>document.fullscreenEnabled)) {
      await page.click("#fullscreen");
      await page.waitForFunction(()=>!!document.fullscreenElement);
      await page.click("#fullscreen");
      await page.waitForFunction(()=>!document.fullscreenElement);
    }
    await page.click("#favorite");
    await page.click("#feedback");
    await page.getByRole("button",{name:"4 av 5"}).click();
    await page.fill("#comment","Testkommentar");
    await page.reload();
    await frame.locator("#out .r").first().waitFor();
    assert.equal(await page.locator("#favorite").getAttribute("aria-pressed"),"true");
    await page.click("#feedback");
    assert.equal(await page.locator("#comment").inputValue(),"Testkommentar");
    assert.equal(await page.getByRole("button",{name:"4 av 5"}).getAttribute("aria-pressed"),"true");
    await page.click("#archive");
    assert.equal(await page.locator("#variant option").count(),14);
    await page.selectOption("#filter","archived");
    await page.selectOption("#variant","11");
    await page.click("#restore");
    await page.selectOption("#filter","active");
    await page.selectOption("#variant","11");
    await page.click("#reject");
    await page.selectOption("#filter","rejected");
    assert.equal(await page.locator("#variant").inputValue(),"11");
    await page.click("#restore");
    await page.selectOption("#filter","favorite");
    assert.equal(await page.locator("#variant").inputValue(),"11");
    if(await page.locator("#feedback-panel").isVisible()) await page.click("#close-feedback");
    await page.selectOption("#filter","all");
    assert.equal(await page.locator("#variant option").count(),25);
    for(const mobile of [false,true]) {
      if(mobile) {
        await page.setViewportSize({width:390,height:844});
        await page.selectOption("#size","390");
        await frame.locator("#land .ld-hero").waitFor();
      }
      for(let i=0;i<25;i++) {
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
        if(i>=14&&i<18){
          const hero=frame.locator(mobile?"#land .ld-hero":"#dt .ld-hero");
          assert.equal(await hero.locator('.ld-im').evaluate(el=>getComputedStyle(el).backgroundSize),'contain');
          const noClipping=await hero.evaluate(el=>{const box=el.getBoundingClientRect();return [...el.querySelectorAll('h2,.ld-lab,.ld-btn')].filter(item=>item.getClientRects().length).every(item=>{const rect=item.getBoundingClientRect();return rect.top>=box.top-1&&rect.bottom<=box.bottom+1&&rect.left>=box.left-1&&rect.right<=box.right+1;});});
          assert.ok(noClipping,"Text eller knapp utanför fokusytan, variant "+i+" mobil "+mobile);
        }

        if(i===0 || i>=11) {
          const dir=process.env.DESIGN_SCREENSHOTS;
          if(dir) {require("fs").mkdirSync(dir,{recursive:true});await page.screenshot({path:path.join(dir,(mobile?"mobil":"dator")+"-"+i+".png")});}
        }
      }
      await frame.locator("#mf").click();
      await frame.locator(mobile?"#land .ld-hero":"#dt .ld-hero").waitFor();
      await frame.locator("#mc").click();
      assert.equal(await frame.locator("#mc.on").count(),1);
    }
    // Jämför och byt referens utan att flytta sparad feedback.
    await page.setViewportSize({width:1440,height:1000});
    await page.selectOption("#variant","11");
    await page.selectOption("#size","auto");
    await page.click("#compare");
    const ref = page.frameLocator("#secondary iframe");
    async function checkPair(width, a, b) {
      for (const [pane,index] of [[frame,a],[ref,b]]) {
        const css = await page.evaluate(i => variants[i][1],index);
        await pane.locator(width>=1000?"#dt .ld-hero":"#land .ld-hero").waitFor({timeout:4000});
        await pane.locator("body").evaluate((body,expected) => new Promise((resolve,reject) => {
          const until = Date.now()+3000;
          function check() {
            if (document.querySelector("#designstudio-css")?.textContent === expected) resolve();
            else if (Date.now()>until) reject(Error("Fel design i jämförelsen"));
            else requestAnimationFrame(check);
          }
          check();
        }),css);
        assert.equal(await pane.locator("body").evaluate(()=>innerWidth),width);
      }
      assert.ok(await page.locator("iframe").evaluateAll(frames=>frames.every(f=>{
        const box=f.parentElement.getBoundingClientRect(), rect=f.getBoundingClientRect();
        return rect.left>=box.left-1 && rect.right<=box.right+1 && rect.width>=Math.min(box.width,f.clientWidth)-1;
      })), "Båda vyerna ska rymmas utan beskärning");
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    }
    await ref.locator("#designstudio-css").waitFor({state:"attached"});
    await checkPair(1440,11,0);
    await page.selectOption("#reference","12");
    await page.click("#swap");
    await page.click("#feedback");
    assert.equal(await page.inputValue("#comment"),"");
    await page.click("#close-feedback");
    await page.selectOption("#size","820");
    await page.reload();
    await checkPair(820,12,11);
    await page.click("#swap");
    await page.click("#feedback");
    assert.equal(await page.inputValue("#comment"),"Testkommentar");
    await page.click("#close-feedback");
    await page.click("#original");
    await page.selectOption("#size","1440");
    await page.waitForFunction(()=>document.querySelector("#preview").clientWidth===1440);
    await checkPair(1440,11,0);
    const dir=process.env.DESIGN_SCREENSHOTS;
    if(dir) await page.screenshot({path:path.join(dir,"jamfor-dator.png")});
    await page.selectOption("#size","390");
    await page.setViewportSize({width:390,height:844});
    await checkPair(390,11,0);
    await ref.locator("#mf").click();
    assert.equal(await frame.locator("#mc.on").count(),1);
    if(dir) await page.screenshot({path:path.join(dir,"jamfor-mobil.png")});
    await page.click("#compare");
    assert.equal(await page.locator("iframe").count(),1);
    assert.ok(!new URL(page.url()).searchParams.has("compare"));
    await page.setViewportSize({width:1440,height:1000});
    await page.selectOption("#size","auto");
    await page.click("#feedback");
    await page.selectOption("#review-status","doing");
    await page.locator("#feedback-panel summary").first().click();
    await page.selectOption("#rating-layout","5");
    await page.locator("#point-details summary").click();
    await page.click("#pick-point");
    await frame.locator("#mc").click();
    await page.locator("#point-editor").waitFor();
    assert.match(await page.locator("#point-target").innerText(),/#mc/);
    await page.fill("#point-text","Gör navigeringen tydligare");
    await page.click("#save-point");
    await page.locator("#point-list .note").waitFor();
    assert.match(await page.locator("#point-list").innerText(),/Gör navigeringen tydligare/);
    await page.locator("#point-list select").selectOption("done");
    await page.click("#close-feedback");
    await page.click("#overview");
    await page.locator("#overview-dialog").waitFor();
    assert.match(await page.locator("#overview-list").innerText(),/Layout 5\/5/);
    if(dir) await page.screenshot({path:path.join(dir,"feedback-oversikt.png")});
    await page.setViewportSize({width:390,height:844});
    assert.ok(await page.locator("#overview-dialog").evaluate(el=>el.getBoundingClientRect().width<=innerWidth));
    if(dir) await page.screenshot({path:path.join(dir,"feedback-mobil.png")});
    await page.setViewportSize({width:1440,height:1000});
    assert.match(await page.locator("#overview-list").innerText(),/Gör navigeringen tydligare \(Åtgärdad\)/);
    const download=page.waitForEvent("download");
    await page.click("#export-feedback");
    assert.equal((await download).suggestedFilename(),"riffstudio-feedback.json");
    await page.click("#close-overview");
    await page.reload();
    await frame.locator("#out .r").first().waitFor();
    await page.click("#feedback");
    assert.equal(await page.inputValue("#review-status"),"doing");
    assert.equal(await page.locator("#point-list select").inputValue(),"done");
    await page.click("#close-feedback");
    await page.click("#edit-design");
    await page.locator("#design-editor").waitFor();
    await page.locator("#edit-accent").fill("#2288cc");
    await page.waitForFunction(()=>JSON.parse(localStorage.getItem("riffstudio.drafts.v1"))[11].accent==="#2288cc");
    await frame.locator("#designstudio-css").evaluate(el=>new Promise((resolve,reject)=>{
      const end=Date.now()+3000;function check(){if(el.textContent.includes("--ac:#2288cc"))resolve();else if(Date.now()>end)reject(Error("Accent ej ändrad"));else requestAnimationFrame(check)}check();
    }));
    await page.selectOption("#edit-font","serif");
    await page.selectOption("#edit-buttons","outline");
    await page.selectOption("#edit-placement","right");
    await page.click("#undo-edit");
    assert.equal(await page.inputValue("#edit-placement"),"base");
    await page.click("#close-editor");
    await page.click("#compare");
    await ref.locator("#designstudio-css").waitFor({state:"attached"});
    assert.ok(!(await ref.locator("#designstudio-css").textContent()).includes("--ac:#2288cc"));
    await page.reload();
    await frame.locator("#out .r").first().waitFor();
    await page.click("#edit-design");
    assert.equal(await page.inputValue("#edit-accent"),"#2288cc");
    assert.equal(await page.inputValue("#edit-font"),"serif");
    await frame.locator("#dt .ld-hero").evaluate((el,src)=>el.style.backgroundImage="url("+src+")",url+"/bilder/keemarcello.webp");
    await page.click("#extract-colors");
    await page.locator("#palette button").first().waitFor({timeout:8000});
    const sampled=await page.locator("#palette button").first().innerText();
    await page.locator("#palette button").first().click();
    assert.equal(await page.inputValue("#edit-accent"),sampled);
    await page.click("#undo-edit");
    assert.equal(await page.inputValue("#edit-accent"),"#2288cc");
    if(dir) await page.screenshot({path:path.join(dir,"redigerare-dator.png")});
    await page.setViewportSize({width:390,height:844});
    assert.ok(await page.locator("#design-editor").evaluate(el=>el.getBoundingClientRect().right<=innerWidth));
    if(dir) await page.screenshot({path:path.join(dir,"redigerare-mobil.png")});
    await page.setViewportSize({width:1440,height:1000});
    await page.click("#reset-edit");
    await page.waitForFunction(()=>!JSON.parse(localStorage.getItem("riffstudio.drafts.v1"))[11]);
    await page.click("#close-editor");
    await page.click("#compare");
    await page.selectOption("#filter","all");
    await page.selectOption("#variant","0");
    assert.equal(await page.locator("#edit-design").innerText(),"Redigera kopia");
    await page.selectOption("#variant","11");
    await page.click("#edit-design");
    await page.locator("#builder-section summary").click();
    await page.selectOption("#part-palette","12");
    await page.check("#lock-palette");
    await page.click("#random-combination");
    assert.equal(await page.inputValue("#part-palette"),"12");
    await page.uncheck("#show-hero");
    await frame.locator("#dt .ld-hero").waitFor({state:"hidden"});
    await page.selectOption("#section-order","stats");
    await page.fill("#save-design-name","Testmix");
    await page.click("#save-design");
    assert.equal(await page.inputValue("#variant"),"25");
    assert.match(await page.locator("#variant option:checked").innerText(),/Testmix/);
    await page.reload();
    await frame.locator("#out .r").first().waitFor();
    assert.equal(await page.inputValue("#variant"),"25");
    await page.click("#edit-design");
    await page.locator("#builder-section summary").click();
    assert.equal(await page.inputValue("#part-palette"),"12");
    assert.equal(await page.locator("#show-hero").isChecked(),false);
    await page.check("#show-hero");
    await frame.locator("#dt .ld-hero").waitFor({state:"visible"});
    await page.click("#reset-edit");
    await frame.locator("#dt .ld-hero").waitFor({state:"hidden"});
    if(dir) await page.screenshot({path:path.join(dir,"byggare-dator.png")});
    await page.click("#close-editor");
    await page.click("#compare");
    await page.selectOption("#reference","11");
    await ref.locator("#out .r").first().waitFor();
    assert.equal(await page.inputValue("#reference"),"11");
    await page.click("#compare");
    await page.click("#feedback");
    await page.check("#candidate");
    await page.click("#close-feedback");
    await page.selectOption("#filter","candidate");
    assert.equal(await page.inputValue("#variant"),"25");
    await page.click("#edit-design");
    await page.locator("#edit-accent").fill("#334455");
    await page.click("#close-editor");
    await page.click("#compare");
    await page.selectOption("#reference","0");
    await ref.locator("#out .r").first().waitFor();
    await page.click("#edit-design");
    await page.click("#quality-from-editor");
    await page.locator("#quality-dialog").waitFor();
    await page.waitForFunction(()=>[...document.querySelectorAll("#quality-results section")].length===2&&[...document.querySelectorAll("#quality-results section")].every(el=>el.innerText.includes("DOM-element")));
    await page.click("#quality-reload");
    await page.waitForFunction(()=>[...document.querySelectorAll("#quality-results section")].every(el=>el.innerText.includes("DOM-element")));

    await page.click("#save-version");
    assert.match(await page.locator("#history-caption").innerText(),/1 sparade versioner/);
    const projectDownload=page.waitForEvent("download");
    await page.click("#export-studio");
    const exported=await projectDownload;
    assert.equal(exported.suggestedFilename(),"riffstudio-projekt.json");
    const payload=readFileSync(await exported.path());
    const bundle=JSON.parse(payload);
    assert.equal(bundle.version,3);
    assert.ok(bundle.library.some(v=>v.name==="Testmix"));
    assert.ok(bundle.feedback[25].candidate);
    assert.equal(bundle.history.length,1);
    // Import i en separat kontext med tom lagring.
    const newContext=await browser.newContext({viewport:{width:1440,height:1000}});
    const fresh=await newContext.newPage();
    await fresh.route("**/*",route=>route.request().url().startsWith(url)?route.continue():route.abort());
    await fresh.goto(url+"/design/");
    await fresh.click("#overview");await fresh.click("#quality-open");
    await fresh.locator("#studio-file").setInputFiles({name:"studio.json",mimeType:"application/json",buffer:payload});
    await fresh.waitForFunction(()=>document.querySelector("#workspace-status").textContent.includes("Import klar"));
    assert.ok(await fresh.evaluate(()=>JSON.parse(localStorage.getItem("riffstudio.library.v1")).some(v=>v.name==="Testmix")));
    assert.ok(await fresh.evaluate(()=>JSON.parse(localStorage.getItem("riffstudio.feedback.v2"))[25].candidate));
    await newContext.close();
    if(dir) await page.screenshot({path:path.join(dir,"kvalitet-dator.png")});
    await page.setViewportSize({width:390,height:844});
    assert.ok(await page.locator("#quality-dialog").evaluate(el=>el.getBoundingClientRect().right<=innerWidth));
    if(dir) await page.screenshot({path:path.join(dir,"kvalitet-mobil.png")});
    await page.setViewportSize({width:1440,height:1000});
    await page.click("#quality-close");
    await page.click("#edit-design");
    await page.locator("#edit-accent").fill("#ff0000");
    await page.click("#quality-from-editor");
    await page.locator("#history-list button").first().click();
    await page.click("#quality-close");
    await page.click("#edit-design");
    assert.equal(await page.inputValue("#edit-accent"),"#334455");
    await page.click("#close-editor");
    await page.selectOption("#filter","all");
    await page.selectOption("#variant","0");
    await page.click("#edit-design");
    assert.equal(await page.locator("#variant option:checked").innerText(),"Original – arbetskopia");
    assert.equal(await page.locator("#design-editor").isVisible(),true);
    await page.locator("#edit-accent").fill("#123456");
    await page.waitForFunction(()=>JSON.parse(localStorage.getItem("riffstudio.drafts.v1"))[26]?.accent==="#123456");
    await page.reload();
    await frame.locator("#out .r").first().waitFor();
    assert.equal(await page.inputValue("#variant"),"26");
    await page.click("#edit-design");
    assert.equal(await page.inputValue("#edit-accent"),"#123456");
    await page.click("#reset-edit");
    await page.waitForFunction(()=>!JSON.parse(localStorage.getItem("riffstudio.drafts.v1"))[26]);
    await page.click("#close-editor");
    await page.selectOption("#variant","0");
    assert.equal(await page.locator("#edit-design").innerText(),"Redigera kopia");
    assert.deepEqual(errors,[]);
    console.log("OK: 21 versioner i dator och mobil, feedback, navigering, flikar, isolerad lagring och jämförelse i tre bredder.");
  } finally { if(browser) await browser.close();server.close(); }
})().catch(err=>{console.error(err);process.exitCode=1;});
