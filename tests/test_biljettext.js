// Festivalernas pristext delas i en rad per biljettyp (K.biljetter). Utan nät och utan kalenderdata.
const assert = require("node:assert/strict");
const fs = require("node:fs"), vm = require("node:vm"), path = require("node:path");
for (const k of "GN LS SID TT CO FC IMG IB W TS CP LB RA WP SP TK DF".split(" ")) global[k] = {};
global.F = []; global.C = [];
vm.runInThisContext(fs.readFileSync(path.join(__dirname, "../sajt-logik.js"), "utf8") + ";global.K=K;");
const rader = (t, st) => K.biljetter(t, st).rader.map((r) => [r.n, r.p, r.s].join("|"));
const hell = "4-dagarspass 389 € + 10 € avgift (slutsålt). Extreme Zone 239 € + 7 € via lottning. Endagspass släpps tidigt 2027, officiell återförsäljning pågår.";
const o = K.biljetter(hell, "4-dagarspass slutsålt");
assert.deepEqual(rader(hell), ["4-dagarspass|389 €|Slutsålt", "Extreme Zone|239 €|Lottning", "Endagspass||Släpps tidigt 2027"]);
assert.deepEqual(o.ovr, ["Avgift tillkommer: 4-dagarspass 10 €, Extreme Zone 7 €", "Officiell återförsäljning pågår"]);
assert.equal(o.st, "", "statusen visas bara på raden");
assert(o.stangt);
// status bara i TS hamnar på rätt rad; hela festivalen slutsåld stänger köpknappen
assert.deepEqual(rader("VIP 500 kr, helg 300 kr", "VIP slutsålt"), ["VIP|500 kr|Slutsålt", "Helg|300 kr|"]);
assert(!K.biljetter("VIP 500 kr, helg 300 kr", "VIP slutsålt").stangt);
assert(K.biljetter("VIP 500 kr, helg 300 kr", "Slutsålt").stangt);
assert(K.biljetter("", "Slutsålt").stangt);
// åldern är inget pris, VIP gäller hela meningen, spann och tusental hålls ihop
assert.deepEqual(rader("4 dagar 3 998 kr, ungdom 13–17 år 1 898 kr"), ["4 dagar|3 998 kr|", "Ungdom 13–17 år|1 898 kr|"]);
assert.deepEqual(rader("1 dag från 149 €. VIP 1 dag från 249 €, 3 dagar från 389 €. 18 år."), ["1 dag|från 149 €|", "VIP 1 dag|från 249 €|", "VIP 3 dagar|från 389 €|"]);
assert.deepEqual(rader("Barn 174,50–197,50 £, endagsbiljett 595–1 195 kr"), ["Barn|174,50–197,50 £|", "Endagsbiljett|595–1 195 kr|"]);
assert.deepEqual(rader("550 DKK ståplats + 60 DKK avgift. Köps via Ticketmaster.dk och Live Nation."), ["Ståplats|550 DKK|"]);
assert.deepEqual(rader("Fyrdagars slutsålt, dagsbiljetter finns. Pris ej bekräftat."), ["Fyrdagars||Slutsålt", "Dagsbiljetter||Finns"]);
assert.deepEqual(rader("Helg 235 £ + avgift (inkl. camping)."), ["Helg|235 £|Inkl. camping"]);
assert.deepEqual(rader("från 450 SEK"), ["|från 450 SEK|"]);
// ingen biljettyp: texten lämnas som den är
for (const t of ["Pris ej bekräftat", "Se Tickster.", "”First Strike”-biljetter, 1 666 st."]) {
  assert.deepEqual(K.biljetter(t).rader, []);
  assert.deepEqual(K.biljetter(t).ovr, [t.replace(/\.$/, "")]);
}
assert(!K.biljettrader(K.biljetter("<img> 100 kr, B 200 kr")).includes("<img>"));
TS["H|2027-06-17"] = "4-dagarspass slutsålt"; TS["S|2027-06-17"] = "Slutsålt";
assert(!K.soldOut({ n: "H", i: "2027-06-17" }));
assert(K.soldOut({ n: "S", i: "2027-06-17" }));
console.log("OK biljettext");
