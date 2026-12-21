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
  ["Fokus A – Helbild", "Bilden fyller hela fokusytan, text över en mörk gradient. Bäst för liggande foton, kapar logotyper.", `
@media(min-width:1000px){
#dt .ld-hero .ld-bg{display:none}
#dt .ld-hero .ld-im{left:0;right:0;width:auto;aspect-ratio:auto;background-size:cover;background-position:center 22%;-webkit-mask-image:none;mask-image:none}
#dt .ld-hero:before{background:linear-gradient(90deg,rgba(18,20,26,.88),rgba(18,20,26,.15) 70%),linear-gradient(0deg,rgba(18,20,26,.85),transparent 55%)}
}
`],
  ["Fokus B – Delad", "Text till vänster på en ren yta, bilden i egen halva till höger. Texten ligger aldrig över bilden.", `
@media(min-width:1000px){
#dt .ld-hero{background:var(--sf)}
#dt .ld-hero .ld-bg{display:none}
#dt .ld-hero:before{display:none}
#dt .ld-hero .ld-im{left:50%;right:0;width:auto;aspect-ratio:auto;background-size:cover;background-position:center 20%;-webkit-mask-image:none;mask-image:none}
#dt .ld-hero>div{max-width:48%}
}
`],
  ["Fokus C – Bildband", "Bilden som brett band överst, texten under. Rent och förutsägbart för alla bildformer.", `
@media(min-width:1000px){
#dt .ld-hero .ld-bg{display:none}
#dt .ld-hero{background:var(--sf)}
#dt .ld-hero:before{display:none}
#dt .ld-hero .ld-im{left:0;right:0;bottom:48%;width:auto;aspect-ratio:auto;background-size:cover;background-position:center 20%;-webkit-mask-image:linear-gradient(180deg,#000 70%,transparent);mask-image:linear-gradient(180deg,#000 70%,transparent)}
#dt .ld-hero>div{max-width:100%;padding-top:0}
#dt .ld-hero h2{font-size:2.2rem!important}
}
`],
  ["Fokus D – Ram", "Bilden hel i en rundad ram till höger över suddig bakgrund. Fungerar för både foton och logotyper.", `
@media(min-width:1000px){
#dt .ld-hero .ld-im{left:auto;right:1.2rem;top:1.2rem;bottom:1.2rem;width:42%;aspect-ratio:auto;background-size:contain;background-position:center;background-repeat:no-repeat;background-color:rgba(0,0,0,.35);border-radius:.9rem;box-shadow:0 10px 30px rgba(0,0,0,.55);-webkit-mask-image:none;mask-image:none}
#dt .ld-hero .ld-bg{filter:blur(34px) brightness(.45)}
#dt .ld-hero:before{background:linear-gradient(90deg,rgba(18,20,26,.6),transparent 60%)}
#dt .ld-hero>div{max-width:52%}
}
`],
  ["Fokus E – Duoton", "Alla bilder får samma orange duoton och helbild bakom texten, så foton, logotyper och omslag ser ut som en enhetlig serie.", `
@media(min-width:1000px){
#dt .ld-hero .ld-bg{display:none}
#dt .ld-hero{background:#1a1d22}
#dt .ld-hero .ld-im{left:0;right:0;width:auto;aspect-ratio:auto;background-size:cover;background-position:center 22%;filter:grayscale(1) contrast(1.1);-webkit-mask-image:none;mask-image:none}
#dt .ld-hero:before{background:linear-gradient(90deg,rgba(224,101,47,.92),rgba(224,101,47,.35) 70%,rgba(224,101,47,.15));mix-blend-mode:multiply;z-index:2}
#dt .ld-hero:after{content:"";position:absolute;inset:0;z-index:2;background:linear-gradient(0deg,rgba(18,20,26,.85),transparent 60%)}
#dt .ld-hero>div{z-index:3}
}
`],
  ["Fokus F – Glasremsa", "Bilden helt ren och stor, all text och knappar samlade i en frostad remsa längst ner.", `
@media(min-width:1000px){
#dt .ld-hero .ld-bg{display:none}
#dt .ld-hero:before{display:none}
#dt .ld-hero .ld-im{left:0;right:0;width:auto;aspect-ratio:auto;background-size:cover;background-position:center 20%;-webkit-mask-image:none;mask-image:none}
#dt .ld-hero{align-items:flex-end}
#dt .ld-hero>div{position:absolute;left:0;right:0;bottom:0;max-width:none;padding:.9rem 1.2rem;background:rgba(18,20,26,.62);-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px)}
#dt .ld-hero h2{font-size:2.2rem!important;margin:.3rem 0 .1rem}
#dt .ld-hero p{font-size:.85rem}
}
`],
  ["Fokus G – Skivomslag", "Bilden som ett lätt vinklat kort med skugga till höger, ljusare suddig bakgrund bakom. Känns som ett omslag eller en affisch.", `
@media(min-width:1000px){
#dt .ld-hero .ld-bg{filter:blur(30px) brightness(.7) saturate(1.3)}
#dt .ld-hero .ld-im{left:auto;right:1.6rem;top:1.4rem;bottom:1.4rem;width:40%;aspect-ratio:auto;background-size:cover;background-position:center 20%;border-radius:.6rem;border:3px solid rgba(255,255,255,.9);box-shadow:0 14px 34px rgba(0,0,0,.6);transform:rotate(3deg);-webkit-mask-image:none;mask-image:none}
#dt .ld-hero:before{background:linear-gradient(90deg,rgba(18,20,26,.75),transparent 65%)}
#dt .ld-hero>div{max-width:54%}
}
`],
  ["Fokus H – Diagonal", "Bilden i en snett skuren halva till höger, ren text på mörk yta till vänster. Skarp kant i stället för tonad.", `
@media(min-width:1000px){
#dt .ld-hero .ld-bg{display:none}
#dt .ld-hero{background:var(--sf)}
#dt .ld-hero:before{display:none}
#dt .ld-hero .ld-im{left:36%;right:0;width:auto;aspect-ratio:auto;background-size:cover;background-position:center 20%;clip-path:polygon(22% 0,100% 0,100% 100%,0 100%);-webkit-mask-image:none;mask-image:none}
#dt .ld-hero>div{max-width:56%}
}
`],
];
for (const [name, description, css] of concepts) variants.push([name, css, description]);
