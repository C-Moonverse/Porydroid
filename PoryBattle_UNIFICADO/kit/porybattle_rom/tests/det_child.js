// Juega un combate completo y escribe un hash de la trayectoria. Lo usan las pruebas para comparar procesos distintos.
const { RomBattle } = require("../driver.js"); const crypto = require("crypto");
(async () => {
  const dbl = process.argv[2] === "double";
  const b = await RomBattle.create(process.env.TRE_ROM), e = b.e;
  const sid = n => e.find("species", n).id, mid = n => e.find("moves", n).id;
  const set = (sp, lv, moves, seed) => ({ species: sid(sp), level: lv, item: 0, moves: [...moves.map(mid), 0, 0, 0, 0].slice(0, 4), abilitySlot: 0, nature: 0, shiny: false, gender: "", nickname: "", friendship: null, ppBonuses: 0, seed, ivs: { hp: 31, atk: 31, def: 31, spe: 31, spa: 31, spd: 31 }, evs: { hp: 0, atk: 0, def: 0, spe: 0, spa: 0, spd: 0 } });
  const weak = [set("Magikarp", 5, ["Salpicadura", "Placaje"], 1), set("Magikarp", 5, ["Placaje"], 2), set("Metagross", 100, ["Puño Bala"], 3), set("Tyranitar", 100, ["Triturar"], 4)];
  const foes = [set("Salamence", 100, ["Garra Dragón"], 100), set("Scizor", 100, ["Puño Bala"], 101), set("Gengar", 100, ["Bola Sombra"], 102)];
  b.start(weak, foes, "normal", 0, dbl); const trace = []; let n = 0;
  while (b.phase() !== "ended" && n < 80) { const la = b.legalActions(), ph = b.phase(); const r = b.apply(ph === "party" ? la[0] : (la.find(x => x.kind === "move") || la[0])); n++; trace.push(r.state.player.party.map(m => m.hp).join(",") + "|" + r.state.enemy.party.map(m => m.hp).join(",")); }
  console.log(crypto.createHash("md5").update(trace.join(";")).digest("hex").slice(0, 10), n, b.state().outcome);
})();
