// La regla de género de savtool (hembra <=> (personalidad & 0xFF) < proporción de la especie) se contrasta con las personalidades que genera la ROM.
// Uso: TRE_ROM=... TRE_SIM=... node tests/test_rom_genero.js
const path = require("path");
if (!process.env.TRE_ROM || !process.env.TRE_SIM) { console.log("Faltan TRE_ROM y TRE_SIM"); process.exit(2); }
const SIM = process.env.TRE_SIM.replace(/\/?$/, "/"), KIT = path.resolve(SIM, "..");
const { RomBattle, AD } = require(path.join(KIT, "porybattle_rom", "driver.js"));
(async () => {
  const b = await RomBattle.create(process.env.TRE_ROM), e = b.e, res = [];
  const ok = (n, c, d) => { console.log((c ? "PASA  " : "FALLA ") + n + (c ? "" : "  -> " + d)); res.push(!!c); };
  const IV = { hp: 31, atk: 31, def: 31, spe: 31, spa: 31, spd: 31 }, EV0 = { hp: 0, atk: 0, def: 0, spe: 0, spa: 0, spd: 0 };
  const mk = (id, gender, seed) => ({ species: id, level: 50, item: 0, moves: [e.find("moves", "Salpicadura").id, 0, 0, 0], abilitySlot: 0, nature: 0, shiny: false, gender, nickname: "", friendship: null, ppBonuses: 0, seed, ivs: IV, evs: EV0 });
  const rival = [{ ...mk(e.find("species", "Blissey").id, "F", 1), level: 100 }];
  const rel = (pid, ratio) => (pid & 0xFF) < ratio ? "F" : "M";
  for (const [nombre, ratio] of [["Eevee", 31], ["Pikachu", 127], ["Marill", 127]]) {
    const sp = e.byId.species.get(e.find("species", nombre).id); if (sp.gender !== ratio) { ok(`${nombre}: la proporción del catálogo es ${sp.gender}, no ${ratio}`, false, ""); continue; }
    for (const g of ["M", "F"]) for (const seed of [1, 2, 3]) {
      b.start([mk(sp.id, g, seed)], rival, "normal");
      const pid = (b.r16(AD.playerParty) | (b.r16(AD.playerParty + 2) << 16)) >>> 0;
      ok(`${nombre} (proporción ${ratio}) pedido ${g}, semilla ${seed}: la ROM genera personalidad con byte bajo ${pid & 0xFF} -> la regla de savtool dice ${rel(pid, ratio)}`, rel(pid, ratio) === g, `pid ${pid.toString(16)}`);
    }
  }
  const n = res.filter(Boolean).length; console.log(`\n${n}/${res.length} OK`); process.exit(n === res.length ? 0 : 1);
})().catch(x => { console.error(x); process.exit(1); });
