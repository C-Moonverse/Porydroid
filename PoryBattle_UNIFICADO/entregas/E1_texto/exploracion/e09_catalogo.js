const L = require("./lib.js");
(async () => {
  const b = await L.crearReproducible(process.env.TRE_ROM), c = b.e.catalog;
  const q = (k, names) => names.map(n => { const r = c[k].find(x => x.name === n); return `${n}:${r ? "ok" : "NO"}`; }).join("  ");
  console.log("moves  ", q("moves", ["Pistola Agua","Placaje","Cuchillada","Tajo Aéreo","Electrocañón","Trueno","Hidrobomba","Terremoto","Psíquico","Meteoimpacto","Salpicadura","Surf","Rayo","Lanzallamas","Doble Patada","Tajo Umbrío","Golpe Cuerpo","Pulso Dragón"]));
  console.log("species", q("species", ["Gengar","Arcanine","Blastoise","Charizard","Metagross","Snorlax","Gyarados","Mew","Machamp","Blissey","Magikarp","Solgaleo","Pidgeot","Skarmory"]));
  console.log("abil   ", q("abilities", ["Intimidación","Levitación","Mar Llamas"]));
  console.log("claves de un move:", Object.keys(c.moves[0]).join(","));
  const mv = n => c.moves.find(x => x.name === n); for (const n of ["Cuchillada","Electrocañón","Trueno","Tajo Aéreo"]) { const m = mv(n); if (m) console.log(n, JSON.stringify(m)); }
  const sp = n => c.species.find(x => x.name === n); console.log("Arcanine", JSON.stringify(sp("Arcanine")).slice(0, 220));
})();
