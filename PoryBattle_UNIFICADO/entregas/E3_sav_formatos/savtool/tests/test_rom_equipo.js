// El equipo de cada .sav, exportado por savtool, se lleva a la ROM real:
//  (1) los stats/nivel/PS que la ROM calcula == los que guardó el juego en el .sav (12 Pokémon, incl. 2 con menta);
//  (2) la estructura viva en RAM (gPlayerParty) se decodifica con savtool y devuelve el spec de entrada.
// Uso: TRE_ROM=... TRE_SIM=... node tests/test_rom_equipo.js   (~1 min)
const fs = require("fs"), path = require("path"), { execFileSync } = require("child_process");
if (!process.env.TRE_ROM || !process.env.TRE_SIM) { console.log("Faltan TRE_ROM y TRE_SIM"); process.exit(2); }
const SIM = process.env.TRE_SIM.replace(/\/?$/, "/"), AQUI = __dirname, KIT = path.resolve(SIM, "..");
const { RomBattle, AD } = require(path.join(KIT, "porybattle_rom", "driver.js"));
const leer = f => JSON.parse(execFileSync("python3", [path.join(AQUI, "..", "savtool.py"), path.join(AQUI, "fixtures", f), "--catalogos", SIM + "out/catalogos", "--json", "-"], { maxBuffer: 1 << 28, stdio: ["ignore", "pipe", "ignore"] }).toString());
const decodificar = hexes => JSON.parse(execFileSync("python3", [path.join(AQUI, "decodificar_hex.py")], { input: JSON.stringify(hexes), env: process.env }).toString());
(async () => {
  const b = await RomBattle.create(process.env.TRE_ROM), res = [];
  const ok = (n, c, d) => { console.log((c ? "PASA  " : "FALLA ") + n + (c ? "" : "  -> " + d)); res.push(!!c); };
  const blissey = { species: b.e.find("species", "Blissey").id, level: 150, item: 0, moves: [b.e.find("moves", "Salpicadura").id, 0, 0, 0], abilitySlot: 0, nature: 0, shiny: false, gender: "", nickname: "", friendship: null, ppBonuses: 0, seed: 100,
    ivs: { hp: 31, atk: 31, def: 31, spe: 31, spa: 31, spd: 31 }, evs: { hp: 0, atk: 0, def: 0, spe: 0, spa: 0, spd: 0 } };
  const filas = [];
  for (const f of ["sav1_final_de_juego.sav", "sav2_team-rocket_3.sav"]) {
    const eq = leer(f).pokemon.filter(p => p.ubicacion.tipo === "equipo");
    for (const p of eq) {
      b.start([p.spec], [blissey], "normal");
      const base = AD.playerParty, g = o => b.r16(base + o);
      const ram = { nivel: b.r8(base + 0x54), hp: g(0x58), atk: g(0x5A), def: g(0x5C), spe: g(0x5E), spa: g(0x60), spd: g(0x62) };
      const sg = p.meta.stats_guardados;
      const igual = ram.nivel === p.spec.level && ram.hp === sg.hp && ram.atk === sg.atk && ram.def === sg.def && ram.spe === sg.spe && ram.spa === sg.spa && ram.spd === sg.spd;
      ok(`${f.slice(0, 4)} ${p.nombre}: la ROM calcula los mismos stats que guardó el juego (nv ${ram.nivel}, PS ${ram.hp}, naturaleza ${p.naturaleza.nombre})`, igual, JSON.stringify({ ram, guardado: sg }));
      const hex = Array.from({ length: 100 }, (_, i) => b.r8(base + i).toString(16).padStart(2, "0")).join("");
      filas.push({ p, hex });
    }
  }
  const dec = decodificar(filas.map(x => x.hex));
  filas.forEach(({ p }, i) => {
    const d = dec[i], s = p.spec, mv = s.moves.filter(Boolean);
    const coincide = d.estado === "valido" && d.especie_id === s.species && JSON.stringify(d.movimientos) === JSON.stringify(mv)
      && JSON.stringify(d.ivs) === JSON.stringify(s.ivs) && JSON.stringify(d.evs) === JSON.stringify(s.evs) && d.slot_habilidad_guardado === s.abilitySlot
      && d.item === s.item && d.nivel_equipo === s.level && d.pid % 25 === s.nature && d.modificador_naturaleza === 0 && d.idioma === 7;
    ok(`RAM de la ROM -> savtool: ${p.nombre} se decodifica igual que el spec (especie, movs, IV, EV, slot ${s.abilitySlot}, objeto, nivel)`, coincide, JSON.stringify({ d, s }));
  });
  const n = res.filter(Boolean).length; console.log(`\n${n}/${res.length} OK`); process.exit(n === res.length ? 0 : 1);
})().catch(x => { console.error(x); process.exit(1); });
