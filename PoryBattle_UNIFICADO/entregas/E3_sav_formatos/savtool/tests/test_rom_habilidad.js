// El slot de habilidad que savtool exporta es el que la ROM usa: se mide la habilidad activa en RAM (gBattleMons+0x20).
//  - slot 0/1/2 -> catálogo[slot]; slot vacío -> la ROM cae al slot 0 (savtool exporta ya el slot efectivo).
//  - los Pokémon reales del .sav: la habilidad de la ROM == la que savtool dice (nombre).
// Uso: TRE_ROM=... TRE_SIM=... node tests/test_rom_habilidad.js   (~1 min)
const path = require("path"), { execFileSync } = require("child_process");
if (!process.env.TRE_ROM || !process.env.TRE_SIM) { console.log("Faltan TRE_ROM y TRE_SIM"); process.exit(2); }
const SIM = process.env.TRE_SIM.replace(/\/?$/, "/"), AQUI = __dirname, KIT = path.resolve(SIM, "..");
const { RomBattle } = require(path.join(KIT, "porybattle_rom", "driver.js"));
const leer = f => JSON.parse(execFileSync("python3", [path.join(AQUI, "..", "savtool.py"), path.join(AQUI, "fixtures", f), "--catalogos", SIM + "out/catalogos", "--json", "-"], { maxBuffer: 1 << 28, stdio: ["ignore", "pipe", "ignore"] }).toString());
(async () => {
  const b = await RomBattle.create(process.env.TRE_ROM), e = b.e, res = [];
  const ok = (n, c, d) => { console.log((c ? "PASA  " : "FALLA ") + n + (c ? "" : "  -> " + d)); res.push(!!c); };
  const IV = { hp: 31, atk: 31, def: 31, spe: 31, spa: 31, spd: 31 }, EV0 = { hp: 0, atk: 0, def: 0, spe: 0, spa: 0, spd: 0 };
  const mk = (name, slot) => ({ species: e.find("species", name).id, level: 100, item: 0, moves: [e.find("moves", "Salpicadura").id, 0, 0, 0], abilitySlot: slot, nature: 0, shiny: false, gender: "", nickname: "", friendship: null, ppBonuses: 0, seed: 7, ivs: IV, evs: EV0 });
  const rival = [{ ...mk("Blissey", 0), level: 150 }];
  const habilidad = spec => { b.start([spec], rival, "normal"); return b.state().player.active.ability; };
  const nom = id => id ? e.byId.abilities.get(id).name : "(vacío)";
  // Mew/Impostor se omite: copia la habilidad del rival.
  for (const [n, slots] of [["Dun", [0, 1, 2]], ["Ho-Oh", [0, 1, 2]], ["Caterpie", [1]], ["Pupitar", [2]], ["Kyogre", [1, 2]], ["Fennekin", [1]]]) {
    const ab = e.byId.species.get(e.find("species", n).id).abilities;
    for (const s of slots) {
      const esperado = nom(ab[s] || ab[0]), got = habilidad(mk(n, s));
      ok(`${n} slot ${s} (catálogo: ${nom(ab[s])}) -> la ROM usa ${got}` + (ab[s] ? "" : "  [slot vacío: cae al 0]"), got === esperado, `esperado ${esperado}`);
    }
  }
  for (const f of ["sav1_final_de_juego.sav", "sav2_team-rocket_3.sav"]) {
    for (const p of leer(f).pokemon.filter(p => p.ubicacion.tipo === "equipo" && p.nombre !== "Mew")) {
      const got = habilidad(p.spec);
      ok(`${f.slice(0, 4)} ${p.nombre}: savtool dice ${p.habilidad.nombre} (slot guardado ${p.habilidad.slot_guardado}) y la ROM usa ${got}`, got === p.habilidad.nombre, got);
    }
  }
  const n = res.filter(Boolean).length; console.log(`\n${n}/${res.length} OK`); process.exit(n === res.length ? 0 : 1);
})().catch(x => { console.error(x); process.exit(1); });
