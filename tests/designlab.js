// Röktest av det självständiga GrapesJS-labbet med samma paketering som Pages.
const {chromium}=require('playwright');
const {createServer}=require('http');
const {readFileSync,mkdtempSync,rmSync}=require('fs');
const {execFileSync}=require('child_process');
const path=require('path'),os=require('os'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..'), built=mkdtempSync(path.join(os.tmpdir(),'designlab-'));
execFileSync('bash',[path.join(root,'design/lab/publicera.sh'),built]);
const server=createServer((req,res)=>{
  let name=new URL(req.url,'http://localhost').pathname;
  if(name.endsWith('/'))name+='index.html';
  const base=name.startsWith('/design-lab/')?built:root;
  const file=path.resolve(base,'.'+name);
  if(!file.startsWith(base+path.sep))return res.writeHead(403).end();
  try{res.writeHead(200,{'Content-Type':{'.html':'text/html','.css':'text/css','.js':'text/javascript','.svg':'image/svg+xml','.webp':'image/webp'}[path.extname(file)]||'application/octet-stream'});res.end(readFileSync(file));}
  catch{res.writeHead(404).end();}
});
(async()=>{
  let browser;
  try{
    await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
    const url='http://127.0.0.1:'+server.address().port;
    browser=await chromium.launch({args:['--no-sandbox']});
    const page=await browser.newPage({viewport:{width:1600,height:1000}});
    const errors=[];
    page.on('pageerror',e=>{errors.push(e.message);console.error(e.message);});
    await page.route('**/*',r=>r.request().url().startsWith(url)?r.continue():r.abort());
    await page.goto(url+'/design-lab/');
    await page.waitForFunction(()=>!document.querySelector('#save').disabled,{},{timeout:45000}).catch(async e=>{throw Error(await page.locator('#status').innerText()+' '+e.message);});
    const canvas=page.frameLocator('.gjs-frame');
    await canvas.locator('#out .r').first().waitFor({state:'attached'});
    assert(await canvas.locator('#dt .ld-hero').count()>0,'Desktop hero');
    assert(await canvas.locator('#srchb .brand').count()>0,'Desktop navigation');
    assert.equal(await canvas.locator('script,[onclick]').count(),0);
    assert(await canvas.locator('#dt .ld-tag').count()>0,'NY-märkning finns');
    await page.locator('#menu-color').fill('#126543');
    assert.equal(await canvas.locator('#srchb').evaluate(el=>getComputedStyle(el,'::before').backgroundColor),'rgb(18, 101, 67)');
    await page.locator('#tour-color').fill('#136897');
    assert.equal(await canvas.locator('.tur').first().evaluate(el=>getComputedStyle(el).color),'rgb(19, 104, 151)');
    await page.locator('#card-size').fill('24');
    await page.locator('#card-size').dispatchEvent('change');
    assert.equal(await canvas.locator('#dt .ld-cc small').first().evaluate(el=>getComputedStyle(el).fontSize),'24px');
    await page.selectOption('#card-font','Georgia, serif');
    assert((await canvas.locator('#dt .ld-cc small').first().evaluate(el=>getComputedStyle(el).fontFamily)).includes('Georgia'));
    await page.locator('#new-color').fill('#428651');
    assert.equal(await canvas.locator('#dt .ld-tag').first().evaluate(el=>getComputedStyle(el).backgroundColor),'rgb(66, 134, 81)');
    await page.locator('#new-text-color').fill('#123456');
    assert.equal(await canvas.locator('#dt .ld-tag').first().evaluate(el=>getComputedStyle(el).color),'rgb(18, 52, 86)');
    // Ett kort i ett nytt block ska behålla sitt textutseende.
    await page.evaluate(()=>{
      const wrapper=editor.getWrapper(),card=wrapper.find('#dt .ld-cc')[0],block=wrapper.append({tagName:'section'})[0];
      block.append(card);
    });
    assert.equal(await canvas.locator('section .ld-cc small').first().evaluate(el=>getComputedStyle(el).fontSize),'24px');
    assert((await canvas.locator('section .ld-cc small').first().evaluate(el=>getComputedStyle(el).fontFamily)).includes('Georgia'));

    await page.evaluate(()=>{localStorage.setItem('fav','original-test');editor.select(editor.getWrapper().find('h1')[0]);editor.getSelected().addStyle({color:'rgb(12, 144, 99)'});});
    assert.equal(await canvas.locator('h1').evaluate(el=>getComputedStyle(el).color),'rgb(12, 144, 99)');
    await page.click('#undo');
    assert.notEqual(await canvas.locator('h1').evaluate(el=>getComputedStyle(el).color),'rgb(12, 144, 99)');
    await page.click('#redo');
    assert.equal(await canvas.locator('h1').evaluate(el=>getComputedStyle(el).color),'rgb(12, 144, 99)');
    await page.click('[data-panel=traits]');
    assert(await page.locator('#traits').isVisible());
    assert(await page.evaluate(()=>!!editor.BlockManager.get('column2')));
    await page.click('#code');
    assert((await page.locator('#html-code').inputValue()).includes('Riff'));
    await page.click('#close-code');
    await page.click('#assets');
    assert(await page.locator('.gjs-mdl-container').isVisible());
    await page.locator('.gjs-mdl-btn-close').click();
    await page.click('#save');
    const downloadPromise=page.waitForEvent('download');
    await page.click('#export');
    const download=await downloadPromise;
    const exported=await download.path();
    page.once('dialog', d=>d.accept());
    await page.setInputFiles('#import-file', exported);
    await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('importerat'));
    await page.reload();
    await page.waitForFunction(()=>!document.querySelector('#save').disabled,{},{timeout:45000});
    assert.equal(await canvas.locator('#srchb').evaluate(el=>getComputedStyle(el,'::before').backgroundColor),'rgb(18, 101, 67)');
    assert.equal(await canvas.locator('section .ld-cc small').first().evaluate(el=>getComputedStyle(el).fontSize),'24px');
    assert.equal(await canvas.locator('h1').evaluate(el=>getComputedStyle(el).color),'rgb(12, 144, 99)');
    await page.selectOption('#lab-device','Mobil');
    await page.waitForFunction(()=>document.querySelector('.gjs-frame').clientWidth===390);
    await canvas.locator('#land .ld-hero').waitFor({state:'visible'});
    assert(await canvas.locator('header .brand').count()>0,'Mobile navigation');
    await page.locator('#menu-color').fill('#543210');
    assert.equal(await canvas.locator('#srchb').evaluate(el=>getComputedStyle(el).backgroundColor),'rgb(84, 50, 16)');
    await page.locator('#new-color').fill('#653421');
    assert.equal(await canvas.locator('#land .ld-tag').first().evaluate(el=>getComputedStyle(el).backgroundColor),'rgb(101, 52, 33)');
    await page.click('[data-panel=blocks]');
    assert(await page.locator('#blocks').getByText('Sektion').isVisible());
    await page.click('[data-panel=layers]');
    assert(await page.locator('#layers').isVisible());
    await page.click('[data-panel=styles]');
    if(process.env.DESIGN_SCREENSHOTS){
      require('fs').mkdirSync(process.env.DESIGN_SCREENSHOTS,{recursive:true});
      await page.screenshot({path:path.join(process.env.DESIGN_SCREENSHOTS,'lab-mobil.png')});
      await page.selectOption('#lab-device','Dator');
      await page.waitForFunction(()=>document.querySelector('.gjs-frame').clientWidth===1440);
      await page.screenshot({path:path.join(process.env.DESIGN_SCREENSHOTS,'lab-dator.png')});
      await page.selectOption('#lab-device','Mobil');
    }
    await page.click('#preview');
    const live=page.frameLocator('#live');
    await live.locator('#land .ld-hero').waitFor();
    await live.locator('#mf').click();
    assert(await live.locator('#mf.on').count()===1,'Interaktivt original');
    assert.equal(await page.evaluate(()=>localStorage.getItem('fav')),'original-test');
    await page.click('#close-preview');
    assert.deepEqual(errors,[]);
    console.log('OK: originalkopia, komponentstil, ångra/gör om, lagring, mobil, interaktiv sandbox och isolering.');
  }finally{await browser?.close();server.close();rmSync(built,{recursive:true,force:true});}
})().catch(e=>{console.error(e);process.exitCode=1;});
