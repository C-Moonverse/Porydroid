// E06: ¿en qué momento toma el emulador la hora real? Congelo Date.now solo durante create() o solo durante start().
const L = require("./lib.js");
const modo = process.argv[2];   // "create" | "start" | "nada"
const RD = Date, T0 = 1700000000000;
const congelar = () => { global.Date = class extends RD { constructor(...a) { if (a.length) super(...a); else super(T0); } static now() { return T0; } }; };
const liberar = () => { global.Date = RD; };
(async () => {
  if (modo === "create") congelar();
  const b = await L.RomBattle.create(process.env.TRE_ROM);
  if (modo === "create") liberar();
  const { set } = L.sets(b.e);
  const out = [];
  for (let i = 0; i < 2; i++) {
    if (modo === "start") congelar();
    b.start([set("Mew", 50, ["Psíquico"], 1)], [set("Machamp", 50, ["Puño Dinámico", "Terremoto"], 100)], "normal", 0);
    if (modo === "start") liberar();
    const r = b.apply({ kind: "move", slot: 0 }); out.push(`${b.frames}/${r.state.player.active.hp}/${r.state.enemy.active.hp}`);
  }
  console.log(modo.padEnd(7), out.join("  "));
})();
