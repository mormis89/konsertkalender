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
  ["Backstage Magazine", "Bilddriven magasinsstartsida, redaktionell typografi och konsertlista under fokusytan.", `
:root{--bg:#141411;--sf:#22211b;--hd:#141411;--ink:#f7f1e4;--mu:#c2b9a7;--ac:#eebd66;--acx:#f5dba5;--acs:#332718;--bd:#494337;--soft:#302c23;--onac:#16120b}
body{font-family:Georgia,serif} h1{font:900 1.65rem/1 Georgia,serif;letter-spacing:-.06em;text-transform:none}h1 b{display:inline}
.ld-hero,.ld-cc,.r,.ld-btn{border-radius:0}.ld-lab,.ld-btn{background:var(--ac);color:var(--onac);border-radius:0}
.ld-sec{font:700 1.5rem Georgia,serif;text-transform:none;border-bottom:1px solid var(--bd);padding-bottom:.5rem}
.ld-hero h2,#dt .ld-hero h2{font:900 clamp(2.4rem,5vw,5rem)/.95 Georgia,serif;text-transform:none}
@media(min-width:1000px){header{justify-content:space-between} .ms:has(#dt .ld.nw){display:flex;flex-direction:column-reverse}.ms:has(#dt .ld.nw)>*{width:100%;height:auto}.ms:has(#dt .ld.nw) #dt{overflow:visible;padding:1rem var(--gx);border:0}.ms:has(#dt .ld.nw) #out{height:auto;overflow:visible}#dt .ld.nw{display:block;height:auto;overflow:visible}#dt .ld.nw>.ld-hero{height:470px}#dt .ld.nw>.ld-tiles{display:flex;flex-direction:row;justify-content:space-around;border:0;padding:1rem}#dt .ld-cards{grid-auto-rows:auto;overflow:visible;gap:.8rem}#dt .ld-sec.m1{display:block}#dt .ld-cards.m1{display:grid}#dt .ld-ci{height:155px}}
`],
  ["Underground Terminal", "Informationsdens scenkalender, monospaced typografi, högerställd datumlista.", `
:root{--bg:#101513;--sf:#19241c;--hd:#0c110e;--ink:#e0f7d8;--mu:#a4bca3;--mu2:#b6c8b3;--ac:#91ec7b;--acx:#bdeeb2;--acs:#142b16;--bd:#35483a;--soft:#26382c;--onac:#0a1a0c}
body,button,input,h1,h3,.ld-sec,.ld-hero h2,#dt .ld-hero h2{font-family:ui-monospace,monospace!important}h1{font-size:1.2rem;letter-spacing:-.04em}h1 b{display:inline}
.r,.th,.ld-hero,.ld-cc,.ld-btn,.fb,.srch input{border-radius:0}.r{padding:.35rem .4rem;border-bottom:1px dashed var(--bd)}.th{width:2.4rem;height:2.4rem}.ld-btn,.ld-lab{color:var(--onac)}.ld-hero:before{background:linear-gradient(90deg,#0b110eea,transparent)}.ld-hero>div{max-width:85%}
@media(min-width:1000px){.ms{grid-template-columns:1fr minmax(27rem,42%)}#out{grid-column:2;grid-row:1}#dt{grid-column:1;grid-row:1;border:0;border-right:1px solid var(--bd);padding:1rem var(--gx)}#dt .ld.nw{display:block;overflow:auto}#dt .ld.nw>.ld-hero{height:240px}#dt .ld.nw>.ld-tiles{flex-direction:row;border:0;padding:0;gap:1rem}#dt .ld-cards{grid-auto-rows:auto;gap:.4rem}#dt .ld-ci{height:65px}}
`],
  ["Nordic Daylight", "Ljus, sober kulturkalender med luftiga kort och klassisk typografi.", `
:root{color-scheme:light;--bg:#f4f3ef;--sf:#fff;--hd:#e8e7e1;--ink:#222927;--mu:#505e57;--mu2:#47534d;--ac:#246452;--acx:#204f43;--acs:#e2eee7;--bd:#cbd3cc;--soft:#e6ebe7;--onac:#fff;--red:#a12c3b}
header{color:var(--ink)}h1{color:var(--ink);font:800 1.7rem/1 system-ui;letter-spacing:-.07em;text-transform:none}h1 b{display:inline}.srch input{background:#fff;color:var(--ink)}.srch .fb{color:var(--ink);border-color:var(--bd)}nav button.on,nav button.on:hover{background:#fff;color:var(--ink)}nav button:hover{color:var(--ink)}
.ld-cc,.r{border:1px solid var(--bd);background:var(--sf);border-radius:1rem}.ld-sec{font:700 1.3rem Georgia,serif;text-transform:none}.r{margin:.5rem;padding:.7rem}.ld-hero h2,#dt .ld-hero h2{font:700 2.8rem/1 Georgia,serif;text-transform:none}.ld-btn{border-radius:999px}
@media(min-width:1000px){.ms{grid-template-columns:minmax(24rem,34%) 1fr}#dt{border:0;padding:1rem 2rem}#dt .ld.nw{display:block;overflow:auto}#dt .ld.nw>.ld-hero{height:300px}#dt .ld.nw>.ld-tiles{flex-direction:row;border:0;padding:0;gap:1rem}#dt .ld-cards{grid-auto-rows:auto;gap:.9rem}}
`],
  ["Wall of Sound", "Artistvägg: affischliknande konsertkort, stora bilder, stark typografi.", `
:root{--bg:#0e1018;--sf:#1c2030;--hd:#0d0e17;--ac:#bcb0ff;--acx:#d9d2ff;--acs:#25203d;--bd:#38334f;--soft:#24263b;--onac:#151022}
h1{letter-spacing:.03em;font-size:2rem} .ld-btn,.ld-lab{color:var(--onac)}.ld-cc{border:0;border-radius:.2rem}.ld-ci{height:160px}.ld-hero{border-radius:.2rem}.ld-sec{font-size:1.8rem}
@media(min-width:1000px){.ms:has(#dt .ld.nw){display:block}.ms:has(#dt .ld.nw) #out{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));height:auto;padding:1rem var(--gx);gap:.8rem;overflow:visible}.ms:has(#dt .ld.nw) #out h3{grid-column:1/-1}.ms:has(#dt .ld.nw) #out .r{display:flex;flex-wrap:wrap;gap:.4rem;padding:0 0 .7rem;margin:0;background:var(--sf);border-radius:.3rem;overflow:hidden}.ms:has(#dt .ld.nw) #out .th{order:-2;width:100%;height:130px;border-radius:0;object-fit:cover}.ms:has(#dt .ld.nw) #out .th img{width:100%;height:100%;object-fit:cover}.ms:has(#dt .ld.nw) #out .d{padding-left:.5rem}.ms:has(#dt .ld.nw) #dt{height:auto;overflow:visible;border:0;padding:1rem var(--gx)}#dt .ld.nw{display:grid;grid-template-columns:1fr 1fr;grid-template-rows:auto;height:auto;overflow:visible}#dt .ld.nw>.ld-hero{grid-column:1/-1;height:300px}#dt .ld.nw>.ld-tiles{grid-column:1/-1;grid-row:auto;flex-direction:row;border:0;padding:0}#dt .ld-cards{grid-auto-rows:auto;overflow:visible;gap:.6rem}#dt .ld-sec.m1{display:block}#dt .ld-cards.m1{display:grid}}
`],
  ["Tour Ledger", "Turnéprogram och datumfokus, tät tabelliknande lista, typografisk precision.", `
:root{--bg:#191c22;--sf:#202731;--hd:#151923;--ac:#81b8ff;--acx:#afd1ff;--acs:#1c2d42;--bd:#3c4b60;--soft:#263347;--onac:#0e2136}
h1{font:800 1.4rem/1 system-ui;text-transform:none;letter-spacing:-.06em}h1 b{display:inline}.r{border-radius:0;margin:0;border-bottom:1px solid var(--bd);padding:.55rem .6rem}.r:nth-of-type(even){background:var(--sf)}.d{font-family:ui-monospace,monospace;color:var(--ac)}.th{border-radius:.15rem}.ld-btn,.ld-lab{color:var(--onac);border-radius:.2rem}
@media(min-width:1000px){.ms{grid-template-columns:minmax(0,62%) minmax(0,38%)}#out .r{grid-template-columns:5rem 3.1rem 1fr}#dt{padding:1rem}#dt .ld.nw{display:flex;flex-direction:column;overflow:auto}#dt .ld.nw>.ld-hero{height:240px;flex:none}#dt .ld.nw>.ld-tiles{flex-direction:row;border:0;padding:0;gap:.3rem}#dt .ld-cards{display:flex;flex-direction:column;overflow:visible;gap:0}#dt .ld-cc{display:flex;flex-direction:row;border-radius:0}#dt .ld-ci{width:90px;height:68px}}
`],
  ["Festival Poster", "Gigantisk affischtypografi, varma röda toner, block och festivalprogram.", `
:root{--bg:#221719;--sf:#342124;--hd:#2d1719;--ac:#ff835f;--acx:#ffc3b1;--acs:#49201e;--bd:#69413d;--soft:#452c2b;--onac:#2c110d}
h1{font:900 2.2rem/.8 Impact,Teko,sans-serif;letter-spacing:-.02em;color:#ffe9ce}.ld-hero,.ld-cc,.ld-btn,.fb,.r{border-radius:0}.ld-hero h2,#dt .ld-hero h2{font-family:Impact,Teko,sans-serif;font-size:clamp(2.8rem,5vw,5rem);letter-spacing:.01em}.ld-btn,.ld-lab{color:var(--onac)}.ld-sec{background:var(--ac);color:var(--onac);padding:.3rem .6rem;font-size:1.3rem}
@media(min-width:1000px){header{flex-direction:column;align-items:flex-start;gap:.4rem}nav{margin-left:0} .ms{grid-template-columns: minmax(24rem,36%) 1fr}#dt .ld.nw{display:block;overflow:auto}#dt .ld.nw>.ld-hero{height:400px}#dt .ld.nw>.ld-tiles{flex-direction:row;border:0;padding:0}#dt .ld-cards{grid-auto-rows:auto;gap:.4rem}#dt .ld-ci{height:125px}}
`],
  ["Club Circuit", "Klubbkänsla med vänsterställd navigation och bred, asymmetrisk upptäcktsyta.", `
:root{--bg:#101b22;--sf:#172d36;--hd:#0b1920;--ac:#61dddc;--acx:#a1eff0;--acs:#173c42;--bd:#30525c;--soft:#233f49;--onac:#06262c}
.ld-btn,.ld-lab{color:var(--onac)}.ld-hero,.ld-cc,.r{border-radius:.3rem}.ld-hero:before{background:linear-gradient(90deg,#08171cea,transparent 90%)}
@media(min-width:1000px){main{padding-left:12rem}header{position:fixed;inset:0 auto 0 0;width:12rem;display:flex;flex-direction:column;align-items:stretch;padding:1.2rem .8rem;border-right:1px solid var(--bd);z-index:11}header .brand{align-items:flex-start;flex-direction:column}.tag{display:block}nav{display:flex;flex-direction:column;align-items:stretch;margin:1.6rem 0}nav button{justify-content:flex-start}.ms{grid-template-columns:minmax(20rem,41%) 1fr}#dt{padding:1rem}#dt .ld.nw{display:block;overflow:auto}#dt .ld.nw>.ld-hero{height:280px}#dt .ld.nw>.ld-tiles{flex-direction:row;border:0;padding:0;gap:.3rem}#dt .ld-cards{grid-auto-rows:auto;gap:.5rem}.info{flex-wrap:wrap;white-space:normal}.info .src{margin-left:0}}
`],
  ["Black Label", "Avskalad svartvit lyx, tunna linjer, porträtt och diskret navigation.", `
:root{--bg:#121212;--sf:#1d1d1d;--hd:#101010;--ink:#f5f2ed;--mu:#bcb8b3;--mu2:#bcb8b3;--ac:#e6e1d8;--acx:#e6e1d8;--acs:#202020;--bd:#353535;--soft:#282828;--onac:#151515}
h1{font:500 1.55rem/1 Georgia,serif;text-transform:none;letter-spacing:.03em}h1 b{display:inline}.logo{filter:grayscale(1)}.ld-btn,.ld-lab{color:var(--onac);border-radius:0}.ld-cc,.ld-hero,.r,.th{border-radius:0}.th,.ld-ci{filter:grayscale(1)}.ld-sec{font:400 1.4rem Georgia,serif;text-transform:none}.ld-hero h2,#dt .ld-hero h2{font:500 3rem/1 Georgia,serif;text-transform:none}
@media(min-width:1000px){header{justify-content:center}nav{margin-left:3rem}.ms{grid-template-columns:1fr 1fr;max-width:1450px;margin:auto}#dt .ld.nw{display:block;overflow:auto}#dt .ld.nw>.ld-hero{height:340px}#dt .ld.nw>.ld-tiles{flex-direction:row;border:0;padding:0}#dt .ld-cards{grid-auto-rows:auto;gap:.8rem}.r{border-bottom:1px solid var(--bd)}}
`],
  ["Signal Dashboard", "Överblick först: ljusa signalmarkeringar, kompakt statistik och modulära kort.", `
:root{--bg:#171b28;--sf:#262e42;--hd:#111624;--ac:#f3df63;--acx:#fff0a1;--acs:#363323;--bd:#414e68;--soft:#303c55;--onac:#211d05}
h1{font:800 1.45rem/1 system-ui;letter-spacing:-.04em;text-transform:none}h1 b{display:inline}.ld-lab,.ld-btn{color:var(--onac)}.ld-hero{border-radius:.6rem}.ld-tiles div{background:var(--sf);border-radius:.4rem}
@media(min-width:1000px){.ms{grid-template-columns:minmax(22rem,35%) 1fr}#dt .ld.nw{display:flex;flex-direction:column;overflow:auto;gap:.5rem}#dt .ld.nw>.ld-tiles{order:-1;flex-direction:row;justify-content:space-between;border:0;padding:0;gap:.5rem}#dt .ld.nw>.ld-tiles div{flex:1;background:var(--sf);border:1px solid var(--bd);border-radius:.6rem;padding:.7rem}#dt .ld.nw>.ld-hero{flex:none;height:220px}#dt .ld-cards{grid-auto-rows:auto;gap:.6rem}#dt .ld-sec.m1{display:block}#dt .ld-cards.m1{display:grid}}
`],
  ["Amplifier", "Storskalig konsertupplevelse med skarpa knappar och liggande artistkort.", `
:root{--bg:#1a1025;--sf:#2a1c37;--hd:#190f23;--ac:#ff9bd1;--acx:#ffc6e5;--acs:#41203f;--bd:#624367;--soft:#392746;--onac:#301128}
h1{font-size:2rem;letter-spacing:.05em}.ld-btn,.ld-lab{color:var(--onac);border-radius:999px}.ld-cc{border-radius:1rem}.ld-hero:before{background:linear-gradient(0deg,#180b26,transparent 80%)}.ld-hero h2,#dt .ld-hero h2{font-size:clamp(3rem,5vw,5rem)}.ld-sec{font-size:1.7rem}
@media(min-width:1000px){.ms{grid-template-columns:minmax(22rem,31%) 1fr}#dt .ld.nw{display:block;overflow:auto}#dt .ld.nw>.ld-hero{height:380px}#dt .ld.nw>.ld-tiles{flex-direction:row;border:0;padding:0}#dt .ld-cards{grid-template-columns:repeat(2,minmax(0,1fr));grid-auto-rows:auto;gap:.5rem}#dt .ld-cc{flex-direction:row}#dt .ld-ci{width:40%;height:auto;min-height:110px}}
`],
  ["Sand & grafit", "Menyn i sand, sidan i varm grafit med bärnstensaccent. Mjukare än originalets blågrå.", `
:root{--bg:#1f1c19;--sf:#2a2622;--hd:#161412;--bd:#443d35;--soft:#322d28;--ink:#f4efe6;--mu:#c2b8a8;--mu2:#b3a998;--ac:#e8923a;--acx:#f5be84;--acs:#33241a}
.r:hover,.r.on{background:var(--soft)}.ld-hero{border-radius:.9rem}
`],
  ["Sandkort", "Mörk sida men kort och rader i dämpad sand, så menyn och innehållet hör ihop.", `
:root{--bg:#1c1a17;--sf:#3a3329;--hd:#14120f;--bd:#5a4f40;--soft:#473e32;--ink:#f6efe0;--mu:#d2c6b0;--mu2:#c4b8a2;--ac:#e0652f;--acx:#f3b08c;--acs:#3a2418}
.r{background:var(--sf);border:1px solid var(--bd);border-radius:.7rem;margin-top:.35rem}.r:hover,.r.on,.r.open{background:var(--soft);border-color:var(--ac)}.ld-cc{border-radius:.8rem}
`],
  ["Skog & sand", "Djup skogsgrön sida med sandmeny och ockra som accent. Lugn och naturlig.", `
:root{--bg:#131a16;--sf:#1d2822;--hd:#0e1311;--bd:#33463c;--soft:#25332b;--ink:#eef2ea;--mu:#b5c3b8;--mu2:#a4b4a8;--ac:#d9a21b;--acx:#f1cf74;--acs:#2d2810;--onac:#1b1604}
.ld-btn,.ld-lab{color:var(--onac)}.r.on,.r.open{border-color:var(--ac)}
`],
  ["Midnatt & koppar", "Marinblå natt, kopparaccent och sandmeny. Mer scenkänsla, fortfarande mörkt.", `
:root{--bg:#121826;--sf:#1b2436;--hd:#0c111b;--bd:#2f3b54;--soft:#222d44;--ink:#f1f3f8;--mu:#aab5cb;--mu2:#9ba7bf;--ac:#d9825a;--acx:#f0b49a;--acs:#2e1d18}
.ld-hero{border-radius:1rem}.r{border-radius:.5rem}
`],
];
for (const [name, description, css] of concepts) variants.push([name, css, description]);
