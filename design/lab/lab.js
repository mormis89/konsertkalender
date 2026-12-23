'use strict';
const $ = id => document.getElementById(id);
const base = new URL('../', location.href);
const key = 'riffstudio.grapeslab.v1';
const widths = {Dator:1440, Surfplatta:820, Mobil:390};
let editor, sourceHtml, busy = false, original = {}, projects = {}, activeDevice = "Dator", artistImages = new Set();
const status = text => $('status').textContent = text;

// Kör bara den befintliga kalenderkoden i en ogenomskinlig sandbox, aldrig i editorn.
function bridge() {
  const values = new Map();
  Object.defineProperty(window, 'localStorage', {value:{
    getItem:k=>values.has(String(k))?values.get(String(k)):null,
    setItem:(k,v)=>values.set(String(k),String(v)),removeItem:k=>values.delete(String(k)),clear:()=>values.clear()
  }});
  window.open = () => null;
  document.addEventListener('click', e => { if(e.target.closest('a')) e.preventDefault(); }, true);
  document.addEventListener('submit', e => e.preventDefault(), true);
  function sendSnapshot(){
    const token=document.documentElement.dataset.labToken;
    if(token)parent.postMessage({type:'lab-snapshot',token,html:document.body.innerHTML},'*');
  }
  addEventListener('DOMContentLoaded',sendSnapshot,{once:true});
}
async function loadSource() {
  if(sourceHtml) return sourceHtml;
  const response = await fetch(new URL('index.html',base));
  if(!response.ok) throw Error('Originalet kunde inte hämtas ('+response.status+')');
  const doc = new DOMParser().parseFromString(await response.text(),'text/html');
  const baseTag = doc.createElement('base');baseTag.href=base.href;doc.head.prepend(baseTag);
  const script=doc.createElement('script');script.textContent='('+bridge.toString()+')();';doc.head.append(script);
  sourceHtml='<!doctype html>'+doc.documentElement.outerHTML;
  return sourceHtml;
}
function snapshot(width) {
  return new Promise((resolve,reject) => {
    const frame=$('source'), token=crypto.randomUUID();
    let timer;
    function cleanup(){clearTimeout(timer);removeEventListener('message',receive);}
    function receive(e){
      if(e.source!==frame.contentWindow||e.data?.type!=='lab-snapshot'||e.data.token!==token||typeof e.data.html!=='string')return;
      cleanup();resolve(e.data.html);
    }
    timer=setTimeout(()=>{cleanup();reject(Error('Originalets förhandsvisning svarade inte.'));},20000);
    addEventListener('message',receive);
    frame.style.width=width+'px';frame.srcdoc=sourceHtml.replace('<html ', '<html data-lab-token="'+token+'" ');
  });
}
// Ta endast statisk markup från den betrodda originalkällan. Inga skript, länkar,
// formuläråtgärder eller GrapesJS-attribut får följa med till den redigerbara ramen.
function clean(html) {
  const doc=new DOMParser().parseFromString(html,'text/html');
  doc.querySelectorAll('script,iframe,object,embed,link,meta,base,style,foreignObject,animate,set').forEach(el=>el.remove());
  for(const el of doc.body.querySelectorAll('*')){
    for(const attr of [...el.attributes]){
      const k=attr.name.toLowerCase();
      if(k.startsWith('on')||k.startsWith('data-gjs')||['srcdoc','action','formaction','autofocus','target','ping','srcset','href','xlink:href'].includes(k))el.removeAttribute(attr.name);
      else if(k==='style'){
        el.setAttribute(attr.name,attr.value.replace(/url\(\s*(['"]?)(.*?)\1\s*\)/gi,(_,quote,value)=>{
          try{const u=new URL(value,base);if(!['http:','https:'].includes(u.protocol))throw Error();return 'url("'+u.href.replace(/"/g,'%22')+'")';}
          catch{return 'none';}
        }));
      }
      else if(k==='src'||k==='poster'){
        try{const u=new URL(attr.value,base);if(!['http:','https:'].includes(u.protocol))throw Error();el.setAttribute(attr.name,u.href);}
        catch{el.removeAttribute(attr.name);}
      }
    }
  }
  // Ett representativt urval håller GrapesJS komponentträd och historik snabba.
  // Interaktiv testvy använder fortfarande hela den ordinarie kalenderlistan.
  [...doc.querySelectorAll('#out .r')].slice(20).forEach(row=>{
    if(row.nextElementSibling?.classList.contains('x'))row.nextElementSibling.remove();
    row.remove();
  });
  for(const group of doc.querySelectorAll('#out .mg'))if(!group.querySelector('.r')){
    if(group.previousElementSibling?.classList.contains('mh'))group.previousElementSibling.remove();
    group.remove();
  }
  doc.querySelector('#out #more')?.remove();
  return doc;
}
async function createOriginal() {
  await loadSource();
  const result={};
  for(const [device,width] of Object.entries(widths)){
    const doc=clean(await snapshot(width));
    if(!doc.querySelector('#out .r')||!doc.querySelector(device==='Dator'?'#dt .ld-hero':'#land .ld-hero'))throw Error('Kalenderns innehåll kunde inte läsas in för '+device+'.');
    for(const img of doc.images)if(img.src.startsWith('http'))artistImages.add(img.src);
    for(const el of doc.querySelectorAll('[style]'))for(const match of el.getAttribute('style').matchAll(/url\(["']?(https?:[^"')]+)["']?\)/g))artistImages.add(match[1]);
    result[device]=doc.body.innerHTML;
  }
  $('source').srcdoc='';
  return result;
}

function colorHex(value){
  const rgb=value.match(/\d+/g);return rgb&&rgb.length>=3?'#'+rgb.slice(0,3).map(v=>Number(v).toString(16).padStart(2,'0')).join(''):'#000000';
}
function readQuickControls(){
  const doc=editor?.Canvas.getDocument();if(!doc)return;
  const win=doc.defaultView, menu=doc.querySelector('#srchb'),tour=doc.querySelector('.tur'),card=doc.querySelector('.ld-cc small'),tag=doc.querySelector('.ld-tag');
  if(menu){const pseudo=win.getComputedStyle(menu,'::before');const value=pseudo.content!=='none'?pseudo.backgroundColor:win.getComputedStyle(menu).backgroundColor;$('menu-color').value=colorHex(value);}
  if(tour)$('tour-color').value=colorHex(win.getComputedStyle(tour).color);
  if(card)$('card-size').value=Math.round(parseFloat(win.getComputedStyle(card).fontSize));
  if(tag){$('new-color').value=colorHex(win.getComputedStyle(tag).backgroundColor);$('new-text-color').value=colorHex(win.getComputedStyle(tag).color);}
}
function quickRule(selectors,style){
  editor.Css.setRule(selectors,style,{addStyles:true});
  status('Ändringen gäller den valda vyn. Välj Spara lokalt för att behålla den.');
}
function measureCanvas(){
  const doc=editor?.Canvas.getDocument();
  if(!doc)return;
  const ms=doc.querySelector('.ms'),search=doc.querySelector('#srchb'),count=doc.querySelector('#cntw');
  if(ms&&search&&count){
    const root=doc.documentElement.style;
    root.setProperty('--dtt',Math.round(ms.getBoundingClientRect().top+doc.defaultView.scrollY)+'px');
    root.setProperty('--sh',search.offsetHeight+'px');
    root.setProperty('--sh2',(search.offsetHeight+(activeDevice==='Dator'?0:count.offsetHeight))+'px');
  }
}
function zoomCanvas(){
  if(!editor)return;
  editor.Canvas.setZoom(Math.min(100,Math.floor(($('gjs').clientWidth-100)/widths[activeDevice]*100)));
}
function setDevice() {
  const next=$('lab-device').value;
  $('live').style.width=widths[next]+'px';
  if(!editor)return;
  if(next!==activeDevice){
    projects[activeDevice]=editor.getProjectData();
    activeDevice=next;
    if(projects[next])editor.loadProjectData(projects[next]);
    else{editor.setComponents(original[next]);editor.setStyle('');}
    editor.UndoManager.clear();
  }
  editor.setDevice(next);
  zoomCanvas();
  setTimeout(()=>{measureCanvas();readQuickControls();},350);
}
function resetEditor() {
  projects={};
  editor.setComponents(original[activeDevice]);
  editor.setStyle('');
  editor.UndoManager.clear();
  setDevice();
}
function collect(){
  projects[activeDevice]=editor.getProjectData();
  return {version:2,activeDevice,projects};
}
function save(){
  try{localStorage.setItem(key,JSON.stringify(collect()));status('Utkast sparat i denna webbläsare.');}
  catch{status('Kunde inte spara lokalt – exportera utkastet istället.');}
}
function exportProject(){
  const data={...collect(),html:editor.getHtml(),css:editor.getCss()};
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='riffkalendern-designlab.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  status('Utkast exporterat som JSON (projekt, HTML och CSS).');
}
async function init(){
  try{
    if(!window.grapesjs)throw Error('GrapesJS kunde inte laddas.');
    original=await createOriginal();
    editor=grapesjs.init({
      container:'#gjs',height:'100%',width:'auto',storageManager:false,allowScripts:false,noticeOnUnload:false,
      components:original.Dator,selectorManager:{componentFirst:true},
      panels:{defaults:[]},styleManager:{appendTo:'#styles'},traitManager:{appendTo:'#traits'},layerManager:{appendTo:'#layers'},
      plugins:[window['gjs-blocks-basic']],
      canvas:{frameStyle:'',styles:[new URL('sajt.css',base).href,'https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@500;700;800&family=Teko:wght@600&display=swap']},
      deviceManager:{devices:Object.entries(widths).map(([name,width])=>({id:name,name,width:width+'px',...(name==='Dator'?{}:{widthMedia:width+'px'})}))},
      blockManager:{appendTo:'#blocks',blocks:[
        {id:'section',label:'Sektion',content:'<section style="padding:24px"><h2>Ny sektion</h2><p>Redigera innehållet här.</p></section>'},
        {id:'heading',label:'Rubrik',content:'<h2>Rubrik</h2>'},
        {id:'text',label:'Text',content:'<p>Text</p>'},
        {id:'button',label:'Knapp',content:'<button type="button">Knapp</button>'}
      ]}
    });
    editor.on('load',()=>{
      // Redigeraren får aldrig navigera bort eller skicka formulär.
      const doc=editor.Canvas.getDocument();
      doc.addEventListener('click', e=>{if(e.target.closest('a'))e.preventDefault();},true);
      doc.addEventListener('submit',e=>e.preventDefault(),true);
      measureCanvas();
      // Stilsektionerna startar ihopfällda, vilket gjorde att färg- och bakgrundsfälten inte syntes.
      editor.StyleManager.getSectors().forEach(sector=>sector.set('open',true));
    });
    // Färgväljaren (Spectrum) placeras med en gammal position från när den skapades, så den hamnar långt utanför bilden.
// Vid öppning flyttas den till fältets position i bilden.
document.addEventListener('click',e=>{
  const swatch=e.target.closest?.('.gjs-field-colorp');
  if(!swatch)return;
  setTimeout(()=>{
    const r=swatch.getBoundingClientRect();
    document.querySelectorAll('.sp-container').forEach(c=>{
      if(getComputedStyle(c).display==='none')return;
      const h=c.offsetHeight||0;
      const top=Math.min(r.bottom+6,innerHeight-h-8);
      Object.assign(c.style,{position:'fixed',top:Math.max(8,top)+'px',left:Math.max(8,Math.min(r.left-120,innerWidth-c.offsetWidth-8))+'px',zIndex:'10000'});
    });
  },0);
},true);
// Stiländringar från Stil-panelen ska vinna över sajtens egna regler (till exempel .srch label #fb), för alla element.
// Värden som saknar !important får det här, en gång. Snabbval använder redan !important.
editor.on('component:styleUpdate',component=>{
  const style=component.getStyle();
  let changed=false;
  const next={};
  for(const [prop,value] of Object.entries(style)){
    if(typeof value==='string'&&value.trim()&&!/!important/.test(value)){next[prop]=value.trim()+' !important';changed=true;}
    else next[prop]=value;
  }
  if(changed)component.setStyle(next);
});
// Tydligt besked om vilket element som är markerat, och ett sätt att gå upp till överordnat element.
    editor.on('component:selected component:deselected',updateSelection);
    try{const saved=JSON.parse(localStorage.getItem(key)||'null');if(saved?.version===2){projects=saved.projects;activeDevice=Object.hasOwn(widths,saved.activeDevice)?saved.activeDevice:'Dator';$('lab-device').value=activeDevice;if(projects[activeDevice])editor.loadProjectData(projects[activeDevice]);}}
    catch{status('Lokalt utkast kunde inte läsas. Originalkopian visas.');}
    editor.AssetManager.add([...artistImages]);
    editor.UndoManager.clear();setDevice();
    for(const id of ['undo','redo','preview','save','export'])$(id).disabled=false;
    status('Separata utkast per skärmstorlek · 20 konsert­rader · Klicka på ett element för att redigera.');
  }catch(error){status(error.message+' Ladda om sidan för att försöka igen.');}
}

$('menu-color').addEventListener('input',e=>{
  const color=e.target.value;
  editor.Css.setRule('#srchb',{'background-color':color+' !important'},{atRuleType:'media',atRuleParams:'(max-width: 1199px)',addStyles:true});
  quickRule('#srchb::before',{'background-color':color+' !important'});
});
$('tour-color').addEventListener('input',e=>quickRule('.tur',{'color':e.target.value+' !important'}));
$('card-size').addEventListener('change',e=>{
  const size=Number(e.target.value);if(!Number.isFinite(size)||size<8||size>72)return;
  quickRule('.ld-cc b, .ld-cc small',{'font-size':size+'px !important'});
});
$('card-font').addEventListener('change',e=>{
  if(e.target.value)quickRule('.ld-cc, .ld-cc b, .ld-cc small',{'font-family':e.target.value+' !important'});
});
$('new-color').addEventListener('input',e=>quickRule('.ld-tag',{'background-color':e.target.value+' !important'}));
$('new-text-color').addEventListener('input',e=>quickRule('.ld-tag',{'color':e.target.value+' !important'}));
addEventListener('resize',zoomCanvas);
document.querySelectorAll('[data-panel]').forEach(button=>button.onclick=()=>{
  document.querySelectorAll('[data-panel]').forEach(b=>{b.setAttribute('aria-pressed',String(b===button));$(b.dataset.panel).hidden=b!==button;});
});
function updateSelection(){
  const sel=editor.getSelected(),info=$('sel-text'),up=$('sel-parent');
  if(!sel){info.textContent='Inget markerat. Klicka på ett element i förhandsvisningen.';up.disabled=true;return;}
  const parent=sel.parent();
  const tag=sel.get('tagName')||'element';
  const classes=sel.getClasses().map(c=>'.'+c).join('');
  const hasParent=!!parent&&parent!==editor.getWrapper();
  info.textContent='Markerat: '+tag.toLowerCase()+classes+(hasParent?' (i '+parent.get('tagName').toLowerCase()+(parent.getClasses().length?'.'+parent.getClasses().join('.'):'')+')':'');
  up.disabled=!hasParent;
}
$('sel-parent').onclick=()=>{const parent=editor.getSelected()?.parent();if(parent&&parent!==editor.getWrapper())editor.select(parent);};
$('lab-device').addEventListener('change',setDevice);
$('undo').onclick=()=>editor.UndoManager.undo();
$('redo').onclick=()=>editor.UndoManager.redo();
$('save').onclick=save;$('export').onclick=exportProject;
$('assets').onclick=()=>editor?.AssetManager.open();
$('code').onclick=()=>{if(!editor)return;$('html-code').value=editor.getHtml();$('css-code').value=editor.getCss();$('code-dialog').showModal();};
$('close-code').onclick=()=>$('code-dialog').close();
$('apply-code').onclick=()=>{
  const html=$('html-code').value, css=$('css-code').value;
  if(/<\s*(script|iframe|object|embed|style|link|meta|base|svg|math)\b|\son[a-z]+\s*=|javascript\s*:/i.test(html)||/@import|javascript\s*:|expression\s*\(/i.test(css)){status('Koden innehåller element eller instruktioner som inte stöds.');return;}
  const doc=clean(html);editor.setComponents(doc.body.innerHTML);editor.setStyle(css);$('code-dialog').close();status('HTML och CSS har uppdaterats i den aktuella vyn.');
};
$('import').onclick=()=>$('import-file').click();
$('import-file').onchange=async e=>{
  const file=e.target.files[0];e.target.value='';if(!file)return;
  try{
    if(file.size>5000000)throw Error('Filen är för stor.');
    const data=JSON.parse(await file.text());
    if(data.version!==2||!data.projects||!Object.hasOwn(widths,data.activeDevice))throw Error('Filen är inte en export från Design Lab.');
    const raw=JSON.stringify(data.projects);
    if(/<\s*(script|iframe|object|embed|style|link|meta|base)\b|javascript\s*:|"script"\s*:|"on[a-z]+"\s*:|"tagName"\s*:\s*"(script|iframe|object|embed|style|link|meta|base)"/i.test(raw))throw Error('Filen innehåller kod som inte stöds.');
    if(!confirm('Importera utkastet? Aktuella osparade ändringar ersätts.'))return;
    projects=data.projects;activeDevice=data.activeDevice;$('lab-device').value=activeDevice;
    editor.loadProjectData(projects[activeDevice]);editor.UndoManager.clear();setDevice();status('Utkast importerat. Välj Spara lokalt för att behålla det.');
  }catch(error){status('Importen misslyckades: '+error.message);}
};
$('reset').onclick=async()=>{
  if(!editor||busy||!confirm('Skapa en ny kopia av originalet? Ditt lokalt sparade utkast skrivs inte över förrän du sparar.'))return;
  busy=true;
  try{sourceHtml=null;original=await createOriginal();resetEditor();status('Ny originalkopia. Spara lokalt för att ersätta det sparade utkastet.');}
  catch(error){status(error.message);}finally{busy=false;}
};
$('preview').onclick=()=>{$('test-view').hidden=false;setDevice();$('live').srcdoc=sourceHtml;};
$('close-preview').onclick=()=>{$('test-view').hidden=true;$('live').srcdoc='';};
init();
