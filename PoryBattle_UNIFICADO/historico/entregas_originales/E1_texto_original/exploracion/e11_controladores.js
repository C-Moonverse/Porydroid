// E11: al cambiar el búfer, ¿qué punteros de controlador (4 combatientes) hay, y distinguen "mensaje" de "nombre de caja de vida"?
const L = require("./lib.js"); const BL = require("../battle_text.js");
const h = n => n.toString(16).replace(/^80/, "");
(async () => {
  const b = await L.crearReproducible(process.env.TRE_ROM), { set } = L.sets(b.e);
  const mv = (s = 0) => ({ kind: "move", slot: s });
  let prev = null, prevCtrl = null;
  const ctrls = bb => [0, 1, 2, 3].map(i => bb.r32(0x03002EA8 + 4 * i));
  b.on("step", bb => {
    const by = BL.leerBytes(bb), k = by && by.toString("hex");
    const c = ctrls(bb);
    if (bb.phase() === "busy" && k !== prev && by && by.length) {
      const t = BL.decodificar(by).text;
      console.log(`f${bb.frames} ctrl=[${c.map(h)}] antes=[${(prevCtrl || []).map(h)}]  ${JSON.stringify(t)}`);
    }
    prev = k; prevCtrl = c;
  });
  const { set: S } = { set };
  const go = (titulo, P, E, acts) => { console.log("\n## " + titulo); b.start(P, E, "normal", 0); prev = null; for (const a of acts) b.apply(a); };
  go("cambio + habilidad", [S("Mew", 50, ["Psíquico"], 1), S("Arcanine", 50, ["Lanzallamas"], 2)], [S("Machamp", 50, ["Terremoto"], 100)], [{ kind: "switch", id: 1 }]);
  go("KO propio + forzado", [S("Magikarp", 5, ["Salpicadura"], 1), S("Mew", 50, ["Psíquico"], 2)], [S("Solgaleo", 150, ["Meteoimpacto"], 100)], [mv(), { kind: "switch", id: 1 }]);
})();
