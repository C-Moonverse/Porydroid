// B3c (modo ROM): combates dobles. TRE_ROM=… TRE_SIM=… node tests/test_b3_doubles.js
if (!process.env.TRE_ROM || !process.env.TRE_SIM) { console.log("Faltan TRE_ROM y TRE_SIM (ver README)"); process.exit(2); }
const { RomBattle } = require("../driver.js");
(async () => {
  const b = await RomBattle.create(process.env.TRE_ROM), e = b.e;
  const sid = n => e.find("species", n).id, mid = n => e.find("moves", n).id;
  const IV = { hp: 31, atk: 31, def: 31, spe: 31, spa: 31, spd: 31 }, EV0 = { hp: 0, atk: 0, def: 0, spe: 0, spa: 0, spd: 0 };
  const set = (sp, lv, moves, seed) => ({ species: sid(sp), level: lv, item: 0, moves: [...moves.map(mid), 0, 0, 0, 0].slice(0, 4), abilitySlot: 0, nature: 0, shiny: false, gender: "", nickname: "", friendship: null, ppBonuses: 0, seed, ivs: IV, evs: EV0 });
  const mine = () => [set("Metagross", 100, ["Puño Bala", "Terremoto"], 1), set("Tyranitar", 100, ["Triturar", "Roca Afilada"], 2), set("Blissey", 100, ["Rayo Hielo", "Onda Certera"], 3), set("Mew", 100, ["Psíquico", "Bola Sombra"], 4)];
  const walls = () => [set("Blissey", 150, ["Salpicadura"], 100), set("Snorlax", 150, ["Salpicadura"], 101), set("Chansey", 150, ["Salpicadura"], 102)];
  const res = []; const ok = (n, c) => { console.log(c ? "PASA " : "FALLA", n); res.push(!!c); };
  const names = st => st.player.actives.map(a => a.species).join("+");

  // 1) estado inicial y acciones legales
  b.start(mine(), walls(), "normal", 0, true);
  let st = b.state(), la = b.legalActions();
  ok("dobles: 2 activos por bando, elige primero el batallador 0", st.double && st.player.actives.length === 2 && st.enemy.actives.length === 2 && st.chooser === 0 && b.phase() === "action");
  ok("movimientos con objetivos posibles (rivales 1 y 3 y aliado 2); cambios solo a los 2 de reserva",
     la.filter(a => a.kind === "move").every(a => [1, 3, 2].every(t => a.targets.includes(t))) && la.filter(a => a.kind === "switch").map(a => a.id).sort().join() === "2,3");
  // 2) elección de objetivo: cada golpe aislado (el otro Pokémon usa Salpicadura)
  const duo = () => [set("Mew", 100, ["Salpicadura", "Psíquico"], 1), set("Metagross", 100, ["Puño Bala", "Salpicadura"], 2), set("Tyranitar", 100, ["Triturar"], 3), set("Blissey", 100, ["Rayo Hielo"], 4)];
  b.start(duo(), walls(), "normal", 0, true);
  const hp2 = () => b.state().enemy.party.slice(0, 2).map(m => m.hp);
  const turn = (a0, a1) => { const before = hp2(); const r = b.applyTurn([a0, a1]); const now = hp2(); return { d: [before[0] - now[0], before[1] - now[1]], r }; };
  let tr = turn({ kind: "move", slot: 0 }, { kind: "move", slot: 0, target: 3 });
  ok(`Metagross (batallador 2) con objetivo 3: solo cae el rival 3 (daños ${tr.d.join(" / ")})`, tr.r.resolved && tr.d[0] === 0 && tr.d[1] > 0);
  tr = turn({ kind: "move", slot: 0 }, { kind: "move", slot: 0, target: 1 });
  ok(`Metagross (batallador 2) con objetivo 1: solo cae el rival 1 (daños ${tr.d.join(" / ")})`, tr.d[0] > 0 && tr.d[1] === 0);
  tr = turn({ kind: "move", slot: 1, target: 3 }, { kind: "move", slot: 1 });
  ok(`Mew (batallador 0) con objetivo 3: solo cae el rival 3 (daños ${tr.d.join(" / ")})`, tr.d[0] === 0 && tr.d[1] > 0);
  tr = turn({ kind: "move", slot: 1, target: 1 }, { kind: "move", slot: 1 });
  ok(`Mew (batallador 0) con objetivo 1: solo cae el rival 1 (daños ${tr.d.join(" / ")})`, tr.d[0] > 0 && tr.d[1] === 0);
  b.start(mine(), walls(), "normal", 0, true);
  let r1 = b.apply({ kind: "move", slot: 0, target: 3 });
  ok("tras la 1ª elección el turno NO se resuelve y pasa a elegir el batallador 2", r1.resolved === false && r1.phase === "action" && r1.chooser === 2);
  let r2 = b.apply({ kind: "move", slot: 0, target: 3 }); ok("tras la 2ª elección el turno se resuelve", r2.resolved === true);
  // 3) cambios en dobles
  b.start(mine(), walls(), "normal", 0, true);
  b.apply({ kind: "switch", id: 2 }); let r = b.apply({ kind: "move", slot: 0, target: 1 });
  ok("cambio del batallador 0 por la reserva 2: entra Blissey (activos " + names(r.state) + ")", r.resolved && names(r.state) === "Blissey+Tyranitar");
  b.apply({ kind: "move", slot: 0, target: 1 }); r = b.apply({ kind: "switch", id: 3 });
  ok("cambio del batallador 2 por la reserva 3: entra Mew (activos " + names(r.state) + ")", r.resolved && names(r.state) === "Blissey+Mew");
  b.apply({ kind: "switch", id: 0 }); r = b.apply({ kind: "switch", id: 1 });
  ok("dos cambios en el mismo turno: vuelven Metagross y Tyranitar (activos " + names(r.state) + ")", r.resolved && names(r.state) === "Metagross+Tyranitar");
  // 4) rechazos
  const f0 = b.frames; let rej = 0;
  for (const a of [{ kind: "item", name: "Poción" }, { kind: "switch", id: 0 }, { kind: "switch", id: 9 }, { kind: "move", slot: 0, target: 0 }, { kind: "move", slot: 7 }]) { try { b.apply(a); } catch (x) { rej++; } }
  ok("rechaza objeto, cambio a un activo, id inexistente, objetivo propio y movimiento inexistente, sin avanzar frames", rej === 5 && b.frames === f0);
  // 5) reemplazos forzados tras KO + combate completo + replay
  const weak = () => [set("Magikarp", 5, ["Salpicadura", "Placaje"], 1), set("Magikarp", 5, ["Placaje"], 2), set("Metagross", 100, ["Puño Bala"], 3), set("Tyranitar", 100, ["Triturar"], 4)];
  const foes = () => [set("Salamence", 100, ["Garra Dragón"], 100), set("Scizor", 100, ["Puño Bala"], 101), set("Gengar", 100, ["Bola Sombra"], 102)];
  const play = (start) => { b.start(...start); let n = 0, forced = 0, bad = 0;
    while (b.phase() !== "ended" && n < 80) {
      const la = b.legalActions(), ph = b.phase(); if (!la.length) break;
      const a = ph === "party" ? la[0] : (la.find(x => x.kind === "move") || la[0]);
      const r = b.apply(a); n++; if (ph === "party") { forced++; const nph = b.phase(); if (nph !== "party" && nph !== "ended" && b.state().player.actives.some(x => x.hp === 0) && b.legalActions().some(x => x.kind === "switch")) bad++; }
    }
    return { n, forced, bad, st: b.state(), log: b.log() }; };
  const g = play([weak(), foes(), "normal", 0, true]);
  ok(`combate doble completo con reemplazos forzados: termina (resultado ${g.st.outcome}) en ${g.n} elecciones, ${g.forced} reemplazos, sin activos caídos si había reserva`, g.st.outcome > 0 && g.forced >= 2 && g.bad === 0);
  ok("replay del log doble: estado final idéntico", JSON.stringify(b.replay(g.log)) === JSON.stringify(g.st));
  const g2 = play([mine(), foes(), "dificil", 9, true]);
  ok(`otra dificultad y semilla: combate doble completo (resultado ${g2.st.outcome}, ${g2.n} elecciones) y replay idéntico`, g2.st.outcome > 0 && JSON.stringify(b.replay(g2.log)) === JSON.stringify(g2.st));
  // determinismo ENTRE procesos (el reloj del sistema no debe cambiar el combate)
  { const { execFileSync } = require("child_process"), path = require("path");
    const run = () => execFileSync(process.execPath, [path.join(__dirname, "det_child.js"), "double"], { env: process.env }).toString().trim();
    const h1 = run(); const t0 = Date.now(); while (Date.now() - t0 < 1100); const h2 = run();
    ok(`mismo combate double en dos procesos distintos (con >1 s de reloj de diferencia): resultado idéntico [${h1} / ${h2}]`, h1 === h2); }
  ok("ningún menú de movimientos abierto por accidente", !b.accidentalMoveMenu);
  console.log(`\n${res.filter(Boolean).length}/${res.length} OK`); process.exit(res.every(Boolean) ? 0 : 1);
})().catch(x => { console.log("ERROR", String(x.stack || x).slice(0, 800)); process.exit(2); });
