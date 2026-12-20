// E05: ¿es determinista el mismo turno? Repite N veces en el mismo proceso y devuelve una huella.
const L = require("./lib.js");
(async () => {
  const b = await L.RomBattle.create(process.env.TRE_ROM), { set } = L.sets(b.e);
  const huellas = [];
  for (let i = 0; i < (parseInt(process.argv[2]) || 3); i++) {
    b.start([set("Mew", 50, ["Psíquico"], 1)], [set("Machamp", 50, ["Puño Dinámico", "Terremoto"], 100)], "normal", 0);
    const r = b.apply({ kind: "move", slot: 0 });
    huellas.push(`frames=${b.frames} hp=${r.state.player.active.hp}/${r.state.enemy.active.hp}`);
  }
  console.log(huellas.join(" | "));
})();
