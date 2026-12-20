// Referencia: juega el MISMO combate directamente con driver.js (sin puente) y escribe {log, final, tiempos} en JSON.
// Uso: TRE_ROM=… TRE_SIM=… node directo.js <specs.json> <salida.json>
const fs = require("fs"), path = require("path");
if (process.env.DIRECTO_CLOCK) {   // misma hora fija que el puente (congela Date antes de cargar el emulador)
  const ms = Number(process.env.DIRECTO_CLOCK), RD = Date;
  global.Date = class extends RD { constructor(...a) { if (a.length) super(...a); else super(ms); } static now() { return ms; } };
}
const { RomBattle } = require(path.join(__dirname, "../../../kit/porybattle_rom/driver.js"));
(async () => {
  const { player, enemy, difficulty, idleFrames, maxTurns } = JSON.parse(fs.readFileSync(process.argv[2]));
  const b = await RomBattle.create(process.env.TRE_ROM);
  b.start(player, enemy, difficulty, idleFrames);
  let n = 0;
  while (b.phase() !== "ended" && n < maxTurns) {
    const legal = b.legalActions(), mv = legal.filter(a => a.kind === "move");
    b.apply(mv.length ? mv[0] : legal[0]); n++;
  }
  fs.writeFileSync(process.argv[3], JSON.stringify({ log: b.log(), final: b.state(), aplicados: n }));
  process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
