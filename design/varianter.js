const variants = [
["00 – Original",""],
["01 – Lugn informationsrad",".info{background:var(--hd);color:var(--mu);border-bottom:1px solid var(--bd)}.info .src,.upd{color:var(--mu)}"],
["02 – Dämpad orange",":root{--ac:#c96c43;--acx:#e6ad92;--acs:#30251f}"],
["03 – Neutral grafit",":root{--bg:#202124;--sf:#292b2e;--hd:#17181b;--bd:#3c3e42;--soft:#303236}"],
["04 – Kompakt lista",".r{padding:.35rem .6rem!important;margin-top:.05rem!important}.th{width:2.8rem;height:2.8rem}.r{grid-template-columns:2.8rem 2.8rem 1fr auto}"],
["05 – Tydligare rader",".r{border-bottom-color:var(--bd);border-radius:.35rem}.r.open,.r.on{border-color:var(--ac)}"],
["06 – Fokusbild i full bredd","@media(min-width:1000px){#dt .ld.nw{display:block;height:auto;overflow:visible}#dt:has(.ld.nw){overflow:auto}#dt .ld.nw>.ld-hero{height:300px}#dt .ld.nw>.ld-tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));margin:.7rem 0;padding:0;border-left:0;border-block:1px solid var(--bd)}#dt .ld-cards{grid-auto-rows:auto;overflow:visible;gap:.7rem}#dt .ld-sec.m1{display:block}#dt .ld-cards.m1{display:grid}}"],
["07 – Fler rekommendationer","@media(min-width:1000px){#dt .ld.nw{display:block;height:auto;overflow:visible}#dt:has(.ld.nw){overflow:auto}#dt .ld.nw>.ld-hero{height:220px}#dt .ld.nw>.ld-tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));margin:.7rem 0;padding:0;border-left:0;border-block:1px solid var(--bd)}#dt .ld-cards{grid-auto-rows:auto;overflow:visible;gap:.7rem}#dt .ld-sec.m1{display:block}#dt .ld-cards.m1{display:grid}}"],
["08 – Stramare hörn",".r,.x,.th,.ld-hero,.ld-cc,.ld-tiles div,.ld-btn{border-radius:.4rem}"],
["09 – Petrol",":root{--ac:#29877e;--acx:#a0d4ce;--acs:#19332f}"],
["10 – Samlad UX",".info{background:var(--hd);color:var(--mu)}.info .src,.upd{color:var(--mu)}.r{border-bottom-color:var(--bd);border-radius:.45rem}.ld-cc,.ld-hero{border-radius:.55rem}"]
];
// Behåll index 0–10 för gamla länkar. Nya koncept har stabila ID:n.
// Samtliga arbetar mot originalets DOM, kalender och interaktioner.
const concepts = [
  ["Affischrutnät", "Listan som rutnät med stora bilder (3 kolumner). Startsidan ligger överst; vid val öppnas detaljerna som panel till höger.", `
@media(min-width:1000px){
.ms{display:block!important}
.ms:has(#dt .ld.nw) #dt{position:static;width:auto;height:auto;overflow:visible;border:0;padding:1rem var(--gx) 0}
.ms:has(#dt .ld.nw) #dt .ld.nw{display:block;height:auto;overflow:visible}
.ms:has(#dt .ld.nw) #dt .ld-hero{height:300px}
.ms:not(:has(#dt .ld.nw)) #dt{position:fixed;top:6rem;right:1rem;bottom:1rem;width:min(34rem,45vw);z-index:20;background:var(--bg);border:1px solid var(--bd);border-radius:1rem;box-shadow:0 12px 40px rgba(0,0,0,.6);overflow:auto;padding:1rem}
#out{height:auto!important;overflow:visible!important;padding:1rem var(--gx)!important;max-width:1250px;margin:auto}
.mg{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.9rem}
.mg>.x{display:none!important}
.r{display:flex!important;flex-direction:column;align-items:stretch;padding:0!important;border:1px solid var(--bd)!important;border-radius:.8rem;overflow:hidden;background:var(--sf);position:relative;margin:0!important}
.r .th{order:-1;width:100%!important;height:11rem!important;min-height:11rem;flex:none;aspect-ratio:auto!important;border-radius:0!important}
.r .th img{width:100%;height:100%;object-fit:cover}
.r .d{position:absolute;top:.6rem;left:.6rem;z-index:2;background:var(--ac);color:#fff;border-radius:.5rem;padding:.25rem .5rem;min-width:0;text-align:center}
.r .d *{color:#fff!important}
.r>div:nth-child(3){padding:.7rem .8rem .8rem;position:relative;background:var(--sf)}
.r .ch{display:none}}
`],
  ["Tidslinje", "Lugn lodrät tidslinje: datumprickar på en linje, kort till höger. Detaljerna ligger kvar till höger som förut.", `
@media(min-width:1000px){
.mg{position:relative;margin-left:1.6rem;border-left:2px solid var(--bd);padding-left:1.4rem}
.r{position:relative;border:1px solid var(--bd)!important;border-radius:.7rem;background:var(--sf);margin:.5rem 0!important;padding:.6rem .8rem!important}
.r::before{content:"";position:absolute;left:calc(-1.4rem - 7px);top:1.7rem;width:12px;height:12px;border-radius:50%;background:var(--bg);border:3px solid var(--ac)}
.r.on::before,.r:hover::before{background:var(--ac)}
.r .d{min-width:3.2rem}
.mh{background:none!important;border:0!important;color:var(--acx);font-size:1rem;margin-left:1.6rem}
}
`],
  ["Tabellvy", "Tät, snabbskannad tabell: datum, band, plats och lyssnare på en rad. Bred lista, smal detaljpanel.", `
@media(min-width:1000px){
.ms{grid-template-columns:minmax(0,1.7fr) minmax(21rem,1fr)!important}
.r{grid-template-columns:3.4rem 2.2rem 1fr!important;padding:.3rem .5rem!important;border-bottom:1px solid var(--bd)!important;border-radius:0!important;align-items:center}
.r .th{width:2.2rem!important;height:2.2rem!important;border-radius:.3rem}
.r>div:nth-child(3){display:grid!important;grid-template-columns:1.2fr 1fr 1fr;gap:.9rem;align-items:center}
.r .nm{font-size:.95rem}
.r .ch{display:none}
.r.on{background:color-mix(in srgb,var(--ac) 12%,transparent)!important}
.mh{border-radius:0!important}
}
`],
  ["Programblad", "Bred lista som huvudinnehåll med stora datum och bilder, smal sidopanel för detaljer. Lugn, tidningsaktig.", `
@media(min-width:1000px){
.ms{grid-template-columns:minmax(0,1.5fr) minmax(22rem,1fr)!important}
.r{padding:.9rem .4rem!important;border-bottom:1px solid var(--bd)!important;border-radius:0!important;background:none!important;grid-template-columns:4.6rem 4.4rem 1fr auto!important}
.r .th{width:4.4rem!important;height:4.4rem!important;border-radius:.4rem}
.r .d b{font-size:2.1rem;line-height:1}
.r .nm{font-size:1.2rem}
.r.on,.r:hover{background:color-mix(in srgb,var(--ac) 9%,transparent)!important}
.mh{background:none!important;border:0!important;border-bottom:2px solid var(--ac)!important;border-radius:0;font-size:1.05rem;letter-spacing:.14em}
#dt{background:var(--sf);border-left:1px solid var(--bd)}
}
`],
];
for (const [name, description, css] of concepts) variants.push([name, css, description]);
