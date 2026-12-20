const L = require("./lib.js"); const BT = require("../battle_text.js");
(async () => {
  console.log("AD del conductor:", Object.entries(L.AD).map(([k, v]) => `${k}=0x${v.toString(16)}`).join(" "));
  const b = await L.crearReproducible(process.env.TRE_ROM), { set } = L.sets(b.e);
  const log = BT.attachTextLog(b, { raw: true });
  const P = [set("Blissey", 100, ["Cuchillada", "Electrocañón", "Doble Patada", "Salpicadura"], 1), set("Snorlax", 100, ["Golpe Cuerpo", "Terremoto", "Placaje", "Salpicadura"], 2), set("Arcanine", 100, ["Lanzallamas", "Cuchillada", "Trueno", "Salpicadura"], 3)];
  const E = [set("Blissey", 100, ["Cuchillada", "Electrocañón", "Placaje"], 100), set("Blissey", 100, ["Placaje", "Doble Patada"], 101), set("Blissey", 100, ["Cuchillada", "Placaje"], 102)];
  b.start(P, E, "normal", 0); let max = 0, mx = "";
  for (let i = 0; i < 12; i++) { const la = b.legalActions(); if (b.phase() === "ended") break; const mvs = la.filter(a => a.kind === "move"); b.apply(b.phase() === "party" ? la[0] : (i % 5 === 4 ? la.find(a => a.kind === "switch") || mvs[0] : mvs[i % mvs.length]));
    for (const m of b.messages) { const n = m.raw.length / 2; if (n > max) { max = n; mx = m.text; } } }
  console.log(`mensaje más largo observado: ${max} bytes (sin el terminador) «${mx}»`);
  // ¿qué hay tras el terminador? primeros 24 bytes tras el 0xFF del último texto, para el informe
  const raw = L.dump32(b, 0x02000738, 96); const i = raw.indexOf(0xFF); console.log("bytes tras el 0xFF (resto de la cadena anterior):", raw.slice(i + 1, i + 17).toString("hex"));
})();
