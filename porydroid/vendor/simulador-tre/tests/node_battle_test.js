// Test del build WASM en Node: carga la ROM, comprueba SHA-1, catálogo, cláusulas,
// combate individual y doble completos, y bloqueo de la mochila.
// Uso: node tests/node_battle_test.js ruta/PkmnTeamRocket.gba
const fs = require("fs");
const path = require("path");
const assert = require("assert");
const rawFactory = require(path.join(__dirname, "..", "app", "tre_core.js"));
const wasmBinary = fs.readFileSync(path.join(__dirname, "..", "app", "tre_core.wasm"));
const factory = () => rawFactory({ wasmBinary });
const TRE = require(path.join(__dirname, "..", "app", "bridge.js"));

(async () => {
  const rom = fs.readFileSync(process.argv[2]);
  // ROM incorrecta -> rechazo
  const bad = Buffer.from(rom); bad[0x100] ^= 1;
  await assert.rejects(TRE.Engine.create(factory, bad), /SHA-1/);

  let t = Date.now();
  const e = await TRE.Engine.create(factory, rom);
  console.log(`carga + estado base: ${Date.now() - t} ms; especies=${e.catalog.species.length} movs=${e.catalog.moves.length}`);

  const player = TRE.parseShowdown(`Tiburón (Garchomp) @ Restos
Habilidad: Piel Tosca
Nivel: 100
EVs: 252 Atk / 4 SpD / 252 Spe
Jolly Nature
- Terremoto
- Garra Dragón`, e);
  const enemy = TRE.parseShowdown(`Pikachu\nNivel: 40\n- Impactrueno\n\nRaichu\nNivel: 40\n- Impactrueno`, e);
  enemy.forEach((m, i) => (m.seed = 100 + i));
  assert.strictEqual(TRE.parseShowdown(TRE.toShowdown(player, e), e)[0].evs.atk, 252);

  // cláusulas
  assert.strictEqual(e.validate(player, "competitivo"), null);
  const dup = TRE.parseShowdown("Pikachu\n- Hipnosis\n\nPikachu", e);
  assert.strictEqual(e.validate(dup, "facil"), null);
  assert.match(e.validate(dup, "competitivo"), /prohibido por Smogon/);
  assert.match(e.validate(TRE.parseShowdown("Pikachu\n\nPikachu", e), "imposible"), /Species Clause/);

  // combate individual con dificultad Normal: la MOCHILA no debe abrirse
  t = Date.now();
  e.start(player, enemy, "normal", false);
  let frames = 0;
  const step = (keys, n) => { e.setKeys(keys); e.run(n, false); frames += n; };
  step(0, 300); step(1 << TRE.KEYS.A, 4); step(0, 700);           // hasta el menú de acción
  step(1 << TRE.KEYS.RIGHT, 4); step(0, 30);                     // cursor en MOCHILA
  const MENU = 0x0805500D, ctrl = () => e.M._host_read32(0x03002EA8) >>> 0;
  assert.strictEqual(ctrl(), MENU, "no se llegó al menú de acción");
  assert.strictEqual(e.M._host_read32(0x020003D4) & 0xFF, 1, "cursor no está en MOCHILA");
  step(1 << TRE.KEYS.A, 4); step(0, 120);                        // intento de abrirla
  assert.strictEqual(ctrl(), MENU, "la MOCHILA se abrió en dificultad Normal");
  step(1 << TRE.KEYS.LEFT, 4); step(0, 30);                      // volver a LUCHAR
  while (!e.outcome() && frames < 30000) { step(1 << TRE.KEYS.A, 4); step(0, 26); }
  const s = e.summary();
  console.log(`individual: ${s.outcome} en ${frames} frames (${Date.now() - t} ms reales)`);
  assert.strictEqual(s.outcome, "victoria");
  assert.ok(s.rival.every(m => m.hp === 0));

  // combate doble
  const p2 = TRE.parseShowdown("Garchomp\nNivel: 100\n- Terremoto\n\nMewtwo\nNivel: 100\n- Psíquico", e);
  e.start(p2, enemy, "dificil", true);
  frames = 0;
  while (!e.outcome() && frames < 40000) { step(1 << TRE.KEYS.A, 4); step(0, 26); }
  console.log(`doble: ${e.summary().outcome} en ${frames} frames`);
  assert.ok(["victoria", "derrota"].includes(e.summary().outcome));

  // velocidad: frames por segundo emulados con render
  t = Date.now(); e.start(player, enemy, "facil", false);
  for (let i = 0; i < 600; i++) e.run(1, true);
  const fps = 600 / ((Date.now() - t) / 1000);
  console.log(`rendimiento: ${fps.toFixed(0)} fps con render (objetivo 60)`);
  assert.ok(fps > 60);
  console.log("OK");
})().catch(err => { console.error(err); process.exit(1); });
