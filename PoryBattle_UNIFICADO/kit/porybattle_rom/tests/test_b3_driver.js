// B3 (modo ROM): conductor de turnos sobre el combate real de la ROM.
// Uso: TRE_ROM=/ruta/PkmnTeamRocket.gba TRE_SIM=/ruta/simulador-tre/ node tests/test_b3_driver.js   (~2 min)
const path = require("path"), fs = require("fs");
if (!process.env.TRE_ROM || !process.env.TRE_SIM) { console.log("Faltan TRE_ROM y TRE_SIM (ver README)"); process.exit(2); }
const { RomBattle } = require("../driver.js");
(async () => {
  const b = await RomBattle.create(process.env.TRE_ROM), e = b.e;
  const team = JSON.parse(fs.readFileSync(path.join(__dirname, "fixtures/equipo_final_sav.json")));   // equipo del .sav de final de juego
  const sid = n => e.find("species", n).id, mid = n => e.find("moves", n).id;
  const IV = { hp: 31, atk: 31, def: 31, spe: 31, spa: 31, spd: 31 }, EV0 = { hp: 0, atk: 0, def: 0, spe: 0, spa: 0, spd: 0 };
  const P = team.map((c, i) => ({ species: c.species, level: c.level, item: c.item, moves: [...c.moves, 0, 0, 0, 0].slice(0, 4), abilitySlot: c.abilitySlot, nature: c.nature, shiny: false, gender: "", nickname: "", friendship: null, ppBonuses: 0, seed: i, ivs: c.ivs, evs: c.evs }));
  const set = (sp, lv, moves, seed) => ({ species: sid(sp), level: lv, item: 0, moves: [...moves.map(mid), 0, 0, 0, 0].slice(0, 4), abilitySlot: 0, nature: 0, shiny: false, gender: "", nickname: "", friendship: null, ppBonuses: 0, seed, ivs: IV, evs: EV0 });
  const res = []; const ok = (n, c) => { console.log(c ? "PASA " : "FALLA", n); res.push(!!c); };
  const blissey = () => [set("Blissey", 150, ["Salpicadura"], 100)];

  // 1) cada slot de movimiento gasta el PP de SU movimiento
  let good = 0;
  for (const slot of [0, 1, 2, 3]) {
    b.start([P[3], P[5], P[0]], blissey(), "normal");
    const pp0 = b.state().player.active.moves.map(m => m.pp); b.apply({ kind: "move", slot });
    const pp1 = b.state().player.active.moves.map(m => m.pp);
    if (pp1.every((v, i) => v === (i === slot ? pp0[i] - 1 : pp0[i]))) good++;
  }
  ok("navegación de movimientos: los 4 slots gastan el PP correcto", good === 4);
  // 2) cambios encadenados (el orden del menú cambia y el conductor lo sigue)
  b.start([P[3], P[5], P[0], P[1]], blissey(), "normal");
  const seen = [2, 3, 1, 0, 3].map(id => { const r = b.apply({ kind: "switch", id }); return r.state.player.active.id === id; });   // por id (personalidad): un Mew con Impostor muestra otra especie
  ok("cadena de 5 cambios voluntarios: entra siempre el Pokémon pedido", seen.every(Boolean));
  // 3) reemplazo tras KO
  b.start([set("Magikarp", 5, ["Salpicadura"], 1), P[5], P[0]], [set("Solgaleo", 150, ["Meteoimpacto"], 100)], "normal");
  let r = b.apply({ kind: "move", slot: 0 });
  ok("KO del activo: fase 'party', solo cambios legales y evento faint", r.phase === "party" && b.legalActions().length === 2 && b.legalActions().every(a => a.kind === "switch") && r.events.some(x => x.type === "faint" && x.side === "player"));
  r = b.apply({ kind: "switch", id: 2 }); ok("reemplazo forzado: entra el pedido", r.state.player.active.species === "Dun");
  r = b.apply({ kind: "switch", id: 1 }); ok("cambio voluntario tras un reemplazo forzado: entra el pedido", r.state.player.active.species === "Ho-Oh");
  // 4) rechazos sin tocar el emulador
  const f0 = b.frames; let rej = 0;
  for (const a of [{ kind: "item", name: "Poción" }, { kind: "switch", id: 0 }, { kind: "switch", id: 9 }, { kind: "move", slot: 7 }]) { try { b.apply(a); } catch (x) { rej++; } }
  ok("rechaza objeto, cambio a un caído, id inexistente y movimiento inexistente, sin avanzar frames", rej === 4 && b.frames === f0);
  // 5) combate completo + reproducción exacta
  const play = spec => { b.start(...spec); let n = 0; while (b.phase() !== "ended" && n < 60) { const la = b.legalActions(), mv = la.filter(a => a.kind === "move"); b.apply(mv.length ? mv[0] : la[0]); n++; } return { st: b.state(), log: b.log() }; };
  const spec = [[P[3], P[5], P[0]], [set("Tyranitar", 150, ["Triturar"], 100), set("Metagross", 150, ["Puño Bala"], 101)], "normal", 0];
  const g = play(spec); ok("combate completo termina con resultado", g.st.outcome > 0);
  ok("replay del log: estado final idéntico", JSON.stringify(b.replay(g.log)) === JSON.stringify(g.st));
  // 6) orden de resolución
  const first = (pl, en, idle) => { b.start(pl, en, "normal", idle); return b.apply({ kind: "move", slot: 0 }).order[0]; };
  const tie = { p: 0, e: 0 };
  for (let i = 0; i < 16; i++) (first([set("Mew", 50, ["Psíquico"], 1)], [set("Mew", 50, ["Psíquico"], 100)], i * 7) === "enemy" ? tie.p++ : tie.e++);
  ok(`empate de velocidad (Mew vs Mew, 16 semillas): lo resuelve el azar de la ROM, salen ambos órdenes (jugador ${tie.p}, rival ${tie.e})`, tie.p > 0 && tie.e > 0);
  let fast = 0, slow = 0;
  for (let i = 0; i < 6; i++) { if (first([set("Jolteon", 100, ["Rayo"], 1)], [set("Snorlax", 100, ["Golpe Cuerpo"], 100)], i * 11) === "enemy") fast++; if (first([set("Snorlax", 100, ["Golpe Cuerpo"], 1)], [set("Jolteon", 100, ["Rayo"], 100)], i * 11) === "player") slow++; }
  ok("velocidades distintas: el más rápido mueve siempre primero (6 semillas, ambos lados)", fast === 6 && slow === 6);
  // determinismo ENTRE procesos (el reloj del sistema no debe cambiar el combate)
  { const { execFileSync } = require("child_process"), path = require("path");
    const run = () => execFileSync(process.execPath, [path.join(__dirname, "det_child.js"), "single"], { env: process.env }).toString().trim();
    const h1 = run(); const t0 = Date.now(); while (Date.now() - t0 < 1100); const h2 = run();
    ok(`mismo combate single en dos procesos distintos (con >1 s de reloj de diferencia): resultado idéntico [${h1} / ${h2}]`, h1 === h2); }
  ok("ningún menú de movimientos abierto por accidente al avanzar texto", !b.accidentalMoveMenu);
  console.log(`\n${res.filter(Boolean).length}/${res.length} OK`); process.exit(res.every(Boolean) ? 0 : 1);
})().catch(x => { console.log("ERROR", String(x.stack || x).slice(0, 700)); process.exit(2); });
