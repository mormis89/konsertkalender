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
  ["Fokus 1 – Fade vänster", "Bilden i sin rätta form till höger, med mjuk fade åt vänster in i textytan. Bakgrunden är en mörk, suddig version av samma bild.", `
@media(min-width:1000px){
#dt .ld-hero .ld-bg{filter:blur(36px) brightness(.32) saturate(1.2)}
#dt .ld-hero .ld-im{left:auto;right:0;top:0;bottom:0;height:100%;width:auto;aspect-ratio:var(--r,1);max-width:60%;background-size:contain;background-position:right center;background-repeat:no-repeat}
#dt .ld-hero:before{background:linear-gradient(90deg,rgba(18,20,26,.75),transparent 62%)}
#dt .ld-hero>div{max-width:56%}
#dt .ld-hero .ld-im{-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 38%);mask-image:linear-gradient(90deg,transparent 0,#000 38%)}
}
`],
  ["Fokus 2 – Fade runt om", "Som 1 men bilden tonas också mjukt uppe och nere, så den känns som att den svävar i ytan och aldrig får en hård kant.", `
@media(min-width:1000px){
#dt .ld-hero .ld-bg{filter:blur(36px) brightness(.32) saturate(1.2)}
#dt .ld-hero .ld-im{left:auto;right:0;top:0;bottom:0;height:100%;width:auto;aspect-ratio:var(--r,1);max-width:60%;background-size:contain;background-position:right center;background-repeat:no-repeat}
#dt .ld-hero:before{background:linear-gradient(90deg,rgba(18,20,26,.75),transparent 62%)}
#dt .ld-hero>div{max-width:56%}
#dt .ld-hero .ld-im{-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 38%),linear-gradient(180deg,transparent 0,#000 14%,#000 86%,transparent 100%);-webkit-mask-composite:source-in;mask-image:linear-gradient(90deg,transparent 0,#000 38%),linear-gradient(180deg,transparent 0,#000 14%,#000 86%,transparent 100%);mask-composite:intersect}
}
`],
  ["Fokus 3 – Infokort", "Bilden i sin rätta form hela höjden, infokortet som en halvgenomskinlig panel som glider över bildens vänsterkant med mjuk skugga.", `
@media(min-width:1000px){
#dt .ld-hero .ld-bg{filter:blur(36px) brightness(.32) saturate(1.2)}
#dt .ld-hero .ld-im{left:auto;right:0;top:0;bottom:0;height:100%;width:auto;aspect-ratio:var(--r,1);max-width:60%;background-size:contain;background-position:right center;background-repeat:no-repeat}
#dt .ld-hero:before{background:linear-gradient(90deg,rgba(18,20,26,.75),transparent 62%)}
#dt .ld-hero>div{max-width:56%}
#dt .ld-hero .ld-bg{filter:blur(30px) brightness(.55)}
#dt .ld-hero>div{position:absolute;left:0;top:0;bottom:0;max-width:none;width:56%;display:flex;flex-direction:column;justify-content:flex-end;background:linear-gradient(90deg,rgba(22,25,31,.96) 0,rgba(22,25,31,.92) 70%,rgba(22,25,31,0) 100%);padding-right:3rem}
#dt .ld-hero h2{font-size:clamp(1.8rem,9cqw,2.6rem)!important}
#dt .ld-hero .ld-btn,#dt .ld-hero button.ld-btn{white-space:nowrap}
}
`],
  ["Fokus 4 – Spotify-header", "Helbild som en artistheader: stor, kraftigt vinjetterad, lätt kornig och med lite mer kontrast. Bildbrus och vinjett döljer att bilden är 640 px.", `
@media(min-width:1000px){
#dt .ld-hero .ld-bg{display:none}
#dt .ld-hero{background:#12141a}
#dt .ld-hero .ld-im{left:0;right:0;width:auto;aspect-ratio:auto;background-size:cover;background-position:center 18%;filter:contrast(1.1) saturate(1.12);-webkit-mask-image:none;mask-image:none}
#dt .ld-hero:before{background:radial-gradient(120% 90% at 70% 30%,transparent 35%,rgba(10,12,16,.7)),linear-gradient(0deg,rgba(10,12,16,.92),transparent 62%);z-index:2}
#dt .ld-hero:after{content:"";position:absolute;inset:0;z-index:2;background:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/></filter><rect width='100%' height='100%' filter='url(%23n)' opacity='.55'/></svg>");opacity:.16;mix-blend-mode:overlay;pointer-events:none}
#dt .ld-hero>div{z-index:3}
}
`],
  ["Fokus 5 – Dice-kort", "Bilden fyller kortets övre del och tonas lodrätt in i infokortet under. Fade i samma färg som kortet, så ingen kant syns.", `
@media(min-width:1000px){
#dt .ld-hero{background:#171a20;align-items:flex-end}
#dt .ld-hero .ld-bg{display:none}
#dt .ld-hero .ld-im{left:0;right:0;top:0;bottom:36%;width:auto;aspect-ratio:auto;background-size:cover;background-position:center 20%;-webkit-mask-image:linear-gradient(180deg,#000 40%,transparent);mask-image:linear-gradient(180deg,#000 40%,transparent)}
#dt .ld-hero:before{display:none}
#dt .ld-hero>div{max-width:100%;width:100%;padding-top:.2rem}
#dt .ld-hero h2{font-size:2.3rem!important}
}
`],
  ["Fokus 6 – Fade + kvalitetsfilter", "Som Fade vänster (bild i rätt proportion) men med lätt skärpa, kontrast och korn för att dölja låg upplösning.", `
@media(min-width:1000px){
#dt .ld-hero .ld-bg{filter:blur(36px) brightness(.32) saturate(1.2)}
#dt .ld-hero .ld-im{left:auto;right:0;top:0;bottom:0;height:100%;width:auto;aspect-ratio:var(--r,1);max-width:60%;background-size:contain;background-position:right center;background-repeat:no-repeat;filter:contrast(1.08) saturate(1.1);-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 38%),linear-gradient(180deg,transparent 0,#000 14%,#000 86%,transparent 100%);-webkit-mask-composite:source-in;mask-image:linear-gradient(90deg,transparent 0,#000 38%),linear-gradient(180deg,transparent 0,#000 14%,#000 86%,transparent 100%);mask-composite:intersect}
#dt .ld-hero:before{background:linear-gradient(90deg,rgba(18,20,26,.75),transparent 62%)}
#dt .ld-hero:after{content:"";position:absolute;inset:0;z-index:2;background:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/></filter><rect width='100%' height='100%' filter='url(%23n)' opacity='.55'/></svg>");opacity:.14;mix-blend-mode:overlay;pointer-events:none}
#dt .ld-hero>div{max-width:56%;z-index:3}
}
`],
];
for (const [name, description, css] of concepts) variants.push([name, css, description]);
