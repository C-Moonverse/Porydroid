// E16: ¿Dónde queda el nombre del movimiento usado? Hallo "Psíquico" tras el turno 1 y compruebo cuáles de esas direcciones
// pasan a contener "Rayo Hielo" tras el turno 2 (= buffers que guardan el último movimiento usado).
const L = require("./lib.js");
const hex = a => "0x" + a.toString(16);
(async () => {
  const b = await L.crearReproducible(process.env.TRE_ROM), { set } = L.sets(b.e);
  b.start([set("Mew", 50, ["Psíquico", "Rayo Hielo"], 1)], [set("Blissey", 100, ["Salpicadura"], 100)], "normal", 0);
  b.apply({ kind: "move", slot: 0 });
  const A = L.findAll(b, L.text.encode("Psíquico")), ctx = a => L.text.decode(L.dump32(b, a & ~3, 48).slice(a & 3));
  console.log("tras usar Psíquico:", A.map(a => `${hex(a)} «${ctx(a)}»`).join("\n                   "));
  b.apply({ kind: "move", slot: 1 });
  const cambiaron = A.filter(a => L.text.decode(L.dump32(b, a & ~3, 48).slice(a & 3)).startsWith("Rayo Hielo"));
  const siguen = A.filter(a => L.text.decode(L.dump32(b, a & ~3, 48).slice(a & 3)).startsWith("Psíquico"));
  console.log("\ntras usar Rayo Hielo, pasan a «Rayo Hielo»:", cambiaron.map(hex).join(", ") || "ninguna");
  console.log("siguen con «Psíquico» (catálogo/lista de movimientos del Pokémon):", siguen.map(hex).join(", ") || "ninguna");
  const B = L.findAll(b, L.text.encode("Blissey")), ctxB = a => L.text.decode(L.dump32(b, a & ~3, 24).slice(a & 3));
  console.log("\nnombre «Blissey» (rival):", B.map(a => `${hex(a)} «${ctxB(a)}»`).join(" | "));
  const M = L.findAll(b, L.text.encode("Mew")).filter(a => ctxB(a).startsWith("Mew"));
  console.log("nombre «Mew» (jugador): ", M.map(a => `${hex(a)} «${ctxB(a)}»`).join(" | "));
})();
