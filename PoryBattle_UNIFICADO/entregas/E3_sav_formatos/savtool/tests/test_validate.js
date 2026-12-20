// Cada Pokémon exportado pasa engine.validate(team, "normal") por lotes de 6.
// Uso: TRE_ROM=/ruta/PkmnTeamRocket.gba TRE_SIM=/ruta/kit/simulador-tre/ node tests/test_validate.js
const fs = require("fs"), path = require("path"), { execFileSync } = require("child_process");
if (!process.env.TRE_ROM || !process.env.TRE_SIM) { console.log("Faltan TRE_ROM y TRE_SIM"); process.exit(2); }
const SIM = process.env.TRE_SIM.replace(/\/?$/, "/"), AQUI = __dirname;
const raw = require(SIM + "app/tre_core.js"), TRE = require(SIM + "app/bridge.js");
const leer = f => JSON.parse(execFileSync("python3", [path.join(AQUI, "..", "savtool.py"), path.join(AQUI, "fixtures", f), "--catalogos", SIM + "out/catalogos", "--json", "-"], { maxBuffer: 1 << 28 }).toString());
(async () => {
  const e = await TRE.Engine.create(() => raw({ wasmBinary: fs.readFileSync(SIM + "app/tre_core.wasm") }), fs.readFileSync(process.env.TRE_ROM));
  const res = []; const ok = (n, c, d) => { console.log((c ? "PASA  " : "FALLA ") + n + (c ? "" : "  -> " + d)); res.push(!!c); };
  for (const f of ["sav1_final_de_juego.sav", "sav2_team-rocket_3.sav"]) {
    const r = leer(f), specs = r.pokemon.map(p => p.spec);
    const fallos = [];
    for (let i = 0; i < specs.length; i += 6) {
      const lote = specs.slice(i, i + 6), err = e.validate(lote, "normal");
      if (err) fallos.push({ lote: i / 6, desde: i, err, pokemon: lote.map(s => e.byId.species.get(s.species).name) });
    }
    ok(`${f}: los ${specs.length} Pokémon exportados pasan validate(equipo, "normal") en ${Math.ceil(specs.length / 6)} lotes de 6`, fallos.length === 0, JSON.stringify(fallos));
    // cada uno por separado (un lote de 1): localiza cuál falla si alguno falla
    const solos = specs.map((s, i) => [i, e.validate([s], "normal")]).filter(x => x[1]);
    ok(`${f}: y también cada Pokémon por separado`, solos.length === 0, JSON.stringify(solos.slice(0, 3)));
    // el simulador y savtool coinciden en lo no exportable
    const lug = r.no_validos.find(p => p.estado === "datos_invalidos");
    const err = e.validate([lug.spec], "normal");
    ok(`${f}: el Lugia que savtool marca como no válido (EVs ${Object.values(lug.spec.evs).reduce((a, b) => a + b)}) también lo rechaza el simulador`, !!err && /EV/.test(err), err);
    // con los EVs recortados al límite (corrección explícita del usuario, no del lector) sí pasa
    const rec = JSON.parse(JSON.stringify(lug.spec)); let exceso = Object.values(rec.evs).reduce((a, b) => a + b) - 510;
    for (const k of ["hp", "spe", "atk", "spa", "def", "spd"]) { const q = Math.min(rec.evs[k], exceso); rec.evs[k] -= q; exceso -= q; }
    ok(`${f}: con los EVs recortados a 510 ese Lugia pasa`, e.validate([rec], "normal") === null, e.validate([rec], "normal"));
    const huevo = r.no_validos.find(p => p.estado === "huevo");
    ok(`${f}: el huevo no lleva spec (no se puede mandar a un combate)`, huevo && !("spec" in huevo), JSON.stringify(huevo && Object.keys(huevo)));
  }
  const n = res.filter(Boolean).length; console.log(`\n${n}/${res.length} OK`); process.exit(n === res.length ? 0 : 1);
})().catch(x => { console.error(x); process.exit(1); });
