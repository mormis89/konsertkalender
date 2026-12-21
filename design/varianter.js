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

  ["Fokus 4 – Konsertbiljetten", "En konsertbiljett med artistbilden i sin helhet och en diskret perforering mellan bild och information.", `
.ld-hero{background:#20252d}
.ld-hero .ld-bg{display:none}
.ld-hero:before{display:none}
.ld-hero .ld-im{position:absolute;left:auto;right:0;top:0;bottom:0;height:100%;width:42%;max-width:none;aspect-ratio:auto;background-size:contain;background-position:center;background-repeat:no-repeat;background-color:#161a20;-webkit-mask-image:none;mask-image:none;border-left:2px dashed #7e8993}
.ld-hero>div:not(.ld-dots){width:58%;max-width:58%;padding:1.2rem}
.ld-hero h2,#dt .ld-hero h2{font-size:clamp(2rem,4vw,3rem);overflow-wrap:anywhere}
@media(max-width:999px){#land .ld-hero{height:auto;min-height:0;display:flex;flex-direction:column;align-items:stretch}
#land .ld-hero .ld-im{position:relative;width:100%;height:220px;border-left:0;border-bottom:2px dashed #7e8993;order:-1}
#land .ld-hero>div:not(.ld-dots){width:100%;max-width:none;padding:1rem}
#land .ld-hero h2{font-size:2.5rem}}
`],
  ["Fokus 5 – Scenen", "Hela bilden får stå i centrum med samma bild mjukt tonad i bakgrunden och en separat läsbar textyta.", `
.ld-hero{background:#1b2028}
.ld-hero .ld-bg{display:block;filter:blur(35px) brightness(.32) saturate(.8)}
.ld-hero:before{background:linear-gradient(90deg,rgba(18,20,26,.96) 0%,rgba(18,20,26,.84) 38%,transparent 80%)}
.ld-hero .ld-im{position:absolute;left:auto;right:2%;top:6%;bottom:6%;height:88%;width:48%;max-width:none;aspect-ratio:auto;background-size:contain;background-position:center;background-repeat:no-repeat;-webkit-mask-image:none;mask-image:none;filter:drop-shadow(0 10px 24px rgba(0,0,0,.7))}
.ld-hero>div:not(.ld-dots){width:52%;max-width:52%;padding:1.2rem}
.ld-hero h2,#dt .ld-hero h2{font-size:clamp(2rem,4vw,3rem);overflow-wrap:anywhere}
@media(max-width:999px){#land .ld-hero{height:auto;min-height:0;display:flex;flex-direction:column;align-items:stretch}
#land .ld-hero .ld-im{position:relative;inset:auto;width:100%;height:220px;order:-1}
#land .ld-hero:before{background:linear-gradient(0deg,rgba(18,20,26,.96),rgba(18,20,26,.24))}
#land .ld-hero>div:not(.ld-dots){width:100%;max-width:none;padding:1rem}
#land .ld-hero h2{font-size:2.5rem}}
`],
  ["Fokus 6 – Affischen", "En affisch med hel artistbild på mörk yta och stora bokstäver på en separat varm färgyta.", `
.ld-hero{background:#e8dfcd;color:#252018;border-radius:.35rem}
.ld-hero .ld-bg{display:none}
.ld-hero:before{display:none}
.ld-hero .ld-im{position:absolute;left:0;right:auto;top:0;bottom:0;height:100%;width:43%;max-width:none;aspect-ratio:auto;background-size:contain;background-position:center;background-repeat:no-repeat;background-color:#181b20;-webkit-mask-image:none;mask-image:none}
.ld-hero>div:not(.ld-dots){width:57%;max-width:57%;margin-left:auto;padding:1rem 1.1rem;border-left:4px solid var(--ac)}
.ld-hero h2,#dt .ld-hero h2{color:#252018;font-size:clamp(2rem,4vw,3.2rem);line-height:.95;overflow-wrap:anywhere}
.ld-hero p{color:#51473d}.ld-hero .ld-btn.g{color:#252018;background:transparent;border-color:#85786a}
@media(max-width:999px){#land .ld-hero{height:auto;min-height:0;display:flex;flex-direction:column;align-items:stretch}
#land .ld-hero .ld-im{position:relative;inset:auto;width:100%;height:220px;order:-1}
#land .ld-hero>div:not(.ld-dots){width:100%;max-width:none;margin:0;padding:1rem;border-left:0;border-top:4px solid var(--ac)}
#land .ld-hero h2{font-size:2.5rem}}
`],
  ["Fokus 7 – Upptäck", "Ett större utvalt artistkort med hela bilden och en luftigare startsida med fler spelningar intill.", `
.ld-hero{background:#242a32;box-shadow:inset 0 0 0 1px #46505c}
.ld-hero .ld-bg{display:none}
.ld-hero:before{display:none}
.ld-hero .ld-im{position:absolute;left:auto;right:1rem;top:1rem;bottom:1rem;width:38%;height:calc(100% - 2rem);max-width:none;aspect-ratio:auto;background-size:contain;background-position:center;background-repeat:no-repeat;background-color:#171a1f;border-radius:.65rem;-webkit-mask-image:none;mask-image:none}
.ld-hero>div:not(.ld-dots){width:60%;max-width:60%;padding:1.2rem}
.ld-hero h2,#dt .ld-hero h2{font-size:clamp(2rem,4vw,2.7rem);overflow-wrap:anywhere}
@media(min-width:1000px){
#dt .ld.nw{grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);grid-template-rows:var(--hh) auto auto auto}
#dt .ld.nw>.ld-hero{grid-column:1;grid-row:1}
#dt .ld.nw>.ld-cards.m1{display:grid!important;grid-column:2;grid-row:1;grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:minmax(0,1fr);grid-auto-rows:0;gap:.45rem;overflow:hidden}
#dt .ld-cards.m1>.ld-cc{margin:0;min-height:0}
#dt .ld-cards.m1>.ld-cc:nth-child(n+3){display:none}
#dt .ld-cards.m1 .ld-cc small:last-child{display:none}
#dt .ld-cards.m1 .ld-ci{height:48%;min-height:0;background-size:contain;background-repeat:no-repeat}
#dt .ld-sec.m1{display:none!important}
#dt .ld.nw>.ld-tiles{grid-column:1/-1;grid-row:2;display:flex;flex-direction:row;flex-wrap:wrap;border-left:0;border-block:1px solid var(--bd);padding:.5rem 0;margin:.5rem 0}
#dt .ld.nw>.ld-tiles div{padding:.2rem .7rem;border-top:0}
#dt .ld.nw>.ld-tiles b{font-size:1.5rem}
}
@media(max-width:999px){#land .ld-hero{height:auto;min-height:0;display:flex;flex-direction:column;align-items:stretch;padding:1rem}
#land .ld-hero .ld-im{position:relative;inset:auto;width:100%;height:210px;order:-1}
#land .ld-hero>div:not(.ld-dots){width:100%;max-width:none;padding:1rem 0 0}
#land .ld-hero h2{font-size:2.5rem}}
`],
  ["Fokus 8 – Spotify-header", "Helbild som en artistheader: stor, kraftigt vinjetterad, lätt kornig och med lite mer kontrast. Bildbrus och vinjett döljer att bilden är 640 px.", `
@media(min-width:1000px){
#dt .ld-hero .ld-bg{display:none}
#dt .ld-hero{background:#12141a}
#dt .ld-hero .ld-im{left:0;right:0;width:auto;aspect-ratio:auto;background-size:cover;background-position:center 18%;filter:contrast(1.1) saturate(1.12);-webkit-mask-image:none;mask-image:none}
#dt .ld-hero:before{background:radial-gradient(120% 90% at 70% 30%,transparent 35%,rgba(10,12,16,.7)),linear-gradient(0deg,rgba(10,12,16,.92),transparent 62%);z-index:2}
#dt .ld-hero:after{content:"";position:absolute;inset:0;z-index:2;background:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/></filter><rect width='100%' height='100%' filter='url(%23n)' opacity='.55'/></svg>");opacity:.16;mix-blend-mode:overlay;pointer-events:none}
#dt .ld-hero>div{z-index:3}
}
`],
  ["Fokus 9 – Dice-kort", "Bilden fyller kortets övre del och tonas lodrätt in i infokortet under. Fade i samma färg som kortet, så ingen kant syns.", `
@media(min-width:1000px){
#dt .ld-hero{background:#171a20;align-items:flex-end}
#dt .ld-hero .ld-bg{display:none}
#dt .ld-hero .ld-im{left:0;right:0;top:0;bottom:36%;width:auto;aspect-ratio:auto;background-size:cover;background-position:center 20%;-webkit-mask-image:linear-gradient(180deg,#000 40%,transparent);mask-image:linear-gradient(180deg,#000 40%,transparent)}
#dt .ld-hero:before{display:none}
#dt .ld-hero>div{max-width:100%;width:100%;padding-top:.2rem}
#dt .ld-hero h2{font-size:2.3rem!important}
}
`],
  ["Fokus 10 – Fade + kvalitetsfilter", "Bild i rätt proportion med lång, mjuk fade (flera steg, ingen synlig startkant) in i en suddig version av samma bild, plus lätt kontrast och korn.", `
@media(min-width:1000px){
#dt .ld-hero .ld-bg{filter:blur(30px) brightness(.7) saturate(1.15)}
#dt .ld-hero .ld-im{left:auto;right:0;top:0;bottom:0;height:100%;width:auto;aspect-ratio:var(--r,1);max-width:64%;background-size:contain;background-position:right center;background-repeat:no-repeat;filter:contrast(1.08) saturate(1.1);-webkit-mask-image:linear-gradient(90deg,rgba(0,0,0,0) 0%,rgba(0,0,0,0.02) 8%,rgba(0,0,0,0.07) 16%,rgba(0,0,0,0.16) 24%,rgba(0,0,0,0.3) 32%,rgba(0,0,0,0.47) 40%,rgba(0,0,0,0.65) 48%,rgba(0,0,0,0.8) 56%,rgba(0,0,0,0.92) 64%,rgba(0,0,0,0.98) 72%,rgba(0,0,0,1) 80%),linear-gradient(180deg,rgba(0,0,0,0) 0%,rgba(0,0,0,0.06) 4%,rgba(0,0,0,0.25) 8%,rgba(0,0,0,0.6) 12%,rgba(0,0,0,1) 16%,rgba(0,0,0,1) 84%,rgba(0,0,0,0.6) 88%,rgba(0,0,0,0.25) 92%,rgba(0,0,0,0.06) 96%,rgba(0,0,0,0) 100%);-webkit-mask-composite:source-in;mask-image:linear-gradient(90deg,rgba(0,0,0,0) 0%,rgba(0,0,0,0.02) 8%,rgba(0,0,0,0.07) 16%,rgba(0,0,0,0.16) 24%,rgba(0,0,0,0.3) 32%,rgba(0,0,0,0.47) 40%,rgba(0,0,0,0.65) 48%,rgba(0,0,0,0.8) 56%,rgba(0,0,0,0.92) 64%,rgba(0,0,0,0.98) 72%,rgba(0,0,0,1) 80%),linear-gradient(180deg,rgba(0,0,0,0) 0%,rgba(0,0,0,0.06) 4%,rgba(0,0,0,0.25) 8%,rgba(0,0,0,0.6) 12%,rgba(0,0,0,1) 16%,rgba(0,0,0,1) 84%,rgba(0,0,0,0.6) 88%,rgba(0,0,0,0.25) 92%,rgba(0,0,0,0.06) 96%,rgba(0,0,0,0) 100%);mask-composite:intersect}
#dt .ld-hero:before{background:linear-gradient(90deg,rgba(14,16,21,0.8) 0%,rgba(14,16,21,0.78) 15%,rgba(14,16,21,0.7) 30%,rgba(14,16,21,0.52) 45%,rgba(14,16,21,0.3) 60%,rgba(14,16,21,0.12) 75%,rgba(14,16,21,0.03) 90%,rgba(14,16,21,0) 100%)}
#dt .ld-hero:after{content:"";position:absolute;inset:0;z-index:2;background:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/></filter><rect width='100%' height='100%' filter='url(%23n)' opacity='.55'/></svg>");opacity:.14;mix-blend-mode:overlay;pointer-events:none}
#dt .ld-hero>div{max-width:56%;z-index:3}
}
`],
  ["Fokus 11 – Header + gradient-scrim","Spotify-header med en mörk toning från vänster och nerifrån, bara där texten ligger. Resten av bilden förblir ren.",`
@media(min-width:1000px){
#dt .ld-hero .ld-bg{display:none}
#dt .ld-hero{background:#12141a}
#dt .ld-hero .ld-im{left:0;right:0;width:auto;aspect-ratio:auto;background-size:cover;background-position:center 18%;filter:contrast(1.1) saturate(1.12);-webkit-mask-image:none;mask-image:none}
#dt .ld-hero:before{background:linear-gradient(90deg,rgba(10,12,16,.92) 0%,rgba(10,12,16,.8) 24%,rgba(10,12,16,.45) 46%,rgba(10,12,16,0) 68%),linear-gradient(0deg,rgba(10,12,16,.8),transparent 55%),radial-gradient(120% 90% at 75% 30%,transparent 40%,rgba(10,12,16,.55));z-index:2}
#dt .ld-hero:after{content:"";position:absolute;inset:0;z-index:2;background:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/></filter><rect width='100%' height='100%' filter='url(%23n)' opacity='.55'/></svg>");opacity:.14;mix-blend-mode:overlay;pointer-events:none}
#dt .ld-hero>div{z-index:3;max-width:46%}
}
`],
  ["Fokus 12 – Header + glasruta","Spotify-header där texten ligger i en halvtransparent glasruta med backdrop-blur, så bilden syns men texten alltid är läsbar.",`
@media(min-width:1000px){
#dt .ld-hero .ld-bg{display:none}
#dt .ld-hero{background:#12141a}
#dt .ld-hero .ld-im{left:0;right:0;width:auto;aspect-ratio:auto;background-size:cover;background-position:center 18%;filter:contrast(1.1) saturate(1.12);-webkit-mask-image:none;mask-image:none}
#dt .ld-hero:before{background:linear-gradient(0deg,rgba(10,12,16,.55),transparent 50%),radial-gradient(120% 90% at 75% 30%,transparent 40%,rgba(10,12,16,.55));z-index:2}
#dt .ld-hero:after{content:"";position:absolute;inset:0;z-index:2;background:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/></filter><rect width='100%' height='100%' filter='url(%23n)' opacity='.55'/></svg>");opacity:.14;mix-blend-mode:overlay;pointer-events:none}
#dt .ld-hero>div{z-index:3;max-width:46%}
#dt .ld-hero>div:not(.ld-dots){background:rgba(14,16,21,.45);-webkit-backdrop-filter:blur(14px) saturate(1.2);backdrop-filter:blur(14px) saturate(1.2);border:1px solid rgba(255,255,255,.12);border-radius:14px;padding:1rem 1.2rem;margin:1.2rem}
}
`],
  ["Fokus 13 – Header + progressiv blur","Spotify-header där bilden blir gradvis suddigare och mörkare mot textens hörn, utan någon synlig ruta.",`
@media(min-width:1000px){
#dt .ld-hero .ld-bg{display:none}
#dt .ld-hero{background:#12141a}
#dt .ld-hero .ld-im{left:0;right:0;width:auto;aspect-ratio:auto;background-size:cover;background-position:center 18%;filter:contrast(1.1) saturate(1.12);-webkit-mask-image:none;mask-image:none}
#dt .ld-hero:before{background:linear-gradient(90deg,rgba(10,12,16,.6),rgba(10,12,16,.15) 45%,transparent 65%),radial-gradient(120% 90% at 75% 30%,transparent 40%,rgba(10,12,16,.55));z-index:2}
#dt .ld-hero:after{content:"";position:absolute;inset:0;z-index:2;background:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/></filter><rect width='100%' height='100%' filter='url(%23n)' opacity='.55'/></svg>");opacity:.14;mix-blend-mode:overlay;pointer-events:none}
#dt .ld-hero>div{z-index:3;max-width:46%}
#dt .ld-hero .ld-im:after{content:"";position:absolute;inset:0;background:inherit;background-size:cover;background-position:center 18%;filter:blur(22px) brightness(.7);-webkit-mask-image:linear-gradient(90deg,#000 0%,rgba(0,0,0,.85) 22%,rgba(0,0,0,.4) 40%,transparent 58%);mask-image:linear-gradient(90deg,#000 0%,rgba(0,0,0,.85) 22%,rgba(0,0,0,.4) 40%,transparent 58%)}
}
`],
  ["Fokus 14 – Header + textskugga","Spotify-header med lätt toning och en mjuk, bred skugga bakom rubrik och text i stället för en ruta.",`
@media(min-width:1000px){
#dt .ld-hero .ld-bg{display:none}
#dt .ld-hero{background:#12141a}
#dt .ld-hero .ld-im{left:0;right:0;width:auto;aspect-ratio:auto;background-size:cover;background-position:center 18%;filter:contrast(1.1) saturate(1.12);-webkit-mask-image:none;mask-image:none}
#dt .ld-hero:before{background:linear-gradient(90deg,rgba(10,12,16,.5),transparent 55%),linear-gradient(0deg,rgba(10,12,16,.6),transparent 50%),radial-gradient(120% 90% at 75% 30%,transparent 40%,rgba(10,12,16,.55));z-index:2}
#dt .ld-hero:after{content:"";position:absolute;inset:0;z-index:2;background:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/></filter><rect width='100%' height='100%' filter='url(%23n)' opacity='.55'/></svg>");opacity:.14;mix-blend-mode:overlay;pointer-events:none}
#dt .ld-hero>div{z-index:3;max-width:46%}
#dt .ld-hero h2,#dt .ld-hero p,#dt .ld-hero b{text-shadow:0 1px 3px rgba(0,0,0,.9),0 2px 18px rgba(0,0,0,.85),0 0 40px rgba(0,0,0,.6)}
}
`],
];
const focusReadable = `
@media(min-width:1000px){
#dt .ld-hero>div:not(.ld-dots){align-self:center;padding:.7rem}
#dt .ld-hero h2{font-size:clamp(1.45rem,3vw,2rem)!important;line-height:1;margin:.25rem 0;overflow-wrap:anywhere}
#dt .ld-hero p{font-size:.75rem;line-height:1.2;margin:.1rem 0}
#dt .ld-hero p:last-of-type{margin-bottom:.4rem}
#dt .ld-hero .ld-lab{font-size:.58rem;padding:.15rem .35rem}
#dt .ld-hero .ld-btn{font-size:.72rem;padding:.35rem .55rem}
}`;
for (const [index, [name, description, css]] of concepts.entries()) variants.push([name, css+(/^Fokus [4-7] /.test(name)?focusReadable:''), description]);
