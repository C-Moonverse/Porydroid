// Pruebas de la lógica del editor de sets. Ejecutar: node --test tests/js/
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const C = require("../../web/static/js/set_editor_core.js");

const base = () => ({
  species: "Garchomp", level: 100, nature: "Firme", ability: "Piel Tosca", item: "",
  moves: ["Terremoto", "Garra Dragón", "Guillotina", "Roca Afilada"],
  evs: { hp: 0, atk: 252, def: 0, spa: 0, spd: 0, spe: 252 },
  ivs: { hp: 31, atk: 31, def: 31, spa: 31, spd: 31, spe: 31 },
});

test("set limpio no tiene errores", () => {
  assert.deepEqual(C.localIssues(base()), []);
});

test("nivel 151 y nivel 0 se rechazan", () => {
  for (const lv of [151, 0]) {
    const e = { ...base(), level: lv };
    assert.ok(C.localIssues(e).some(i => i.texto.includes("nivel")), `nivel ${lv}`);
  }
});

test("EV por stat > 252 se rechaza", () => {
  const e = base(); e.evs.atk = 253;
  assert.ok(C.localIssues(e).some(i => i.texto.includes("EV atk")));
});

test("EVs totales > 510 se rechazan (511 falla, 510 pasa)", () => {
  const ok = base(); ok.evs = { hp: 6, atk: 252, def: 0, spa: 0, spd: 0, spe: 252 };
  assert.equal(C.evTotal(ok.evs), 510);
  assert.deepEqual(C.localIssues(ok), []);
  const bad = base(); bad.evs = { hp: 7, atk: 252, def: 0, spa: 0, spd: 0, spe: 252 };
  assert.ok(C.localIssues(bad).some(i => i.texto.includes("superan 510")));
});

test("IV fuera de 0..31 se rechaza", () => {
  const e = base(); e.ivs.hp = 32;
  assert.ok(C.localIssues(e).some(i => i.texto.includes("IV hp")));
});

test("movimientos repetidos (ignorando mayúsculas) se rechazan", () => {
  const e = base(); e.moves = ["Terremoto", "terremoto", "", ""];
  assert.ok(C.localIssues(e).some(i => i.texto.includes("repetidos")));
});

test("falta de especie, naturaleza o habilidad se marca", () => {
  const e = { ...base(), species: "", nature: "", ability: "" };
  const t = C.localIssues(e).map(i => i.texto).join("|");
  assert.ok(t.includes("especie") && t.includes("naturaleza") && t.includes("habilidad"));
});

test("ida y vuelta miembro del equipo <-> set conserva los datos", () => {
  const m = { name: "Garchomp", level: 100, nature: "Firme", ability: "Piel Tosca", item: "Cinta Elegida",
    moves: ["Terremoto", "Guillotina"], evs: { h: 0, a: 252, d: 0, sa: 0, sd: 0, s: 252 },
    ivs: { hp: 31, atk: 0, def: 31, spa: 31, spd: 31, spe: 31 }, coverage: ["Dragon", "Ground"] };
  const back = C.toTeamMon(C.fromTeamMon(m), m);
  assert.equal(back.name, "Garchomp");
  assert.equal(back.evs.a, 252);
  assert.equal(back.ivs.atk, 0);
  assert.deepEqual(back.moves, ["Terremoto", "Guillotina"]);
  assert.deepEqual(back.coverage, ["Dragon", "Ground"]);
});

test("toContract envía solo movimientos rellenos y los valores completos", () => {
  const c = C.toContract({ ...base(), moves: ["Terremoto", "", "", ""] });
  assert.deepEqual(c.moves, ["Terremoto"]);
  assert.equal(Object.keys(c.evs).length, 6);
  assert.equal(Object.keys(c.ivs).length, 6);
});

test("filterMoves: solo aprendibles hasta el nivel, con filtro sin tildes", () => {
  const learn = {
    level_up: [{ name: "Garra Dragón", level: 0 }, { name: "Dragoaliento", level: 80 }],
    tm: [{ name: "Terremoto" }], egg: [{ name: "Hidrobomba" }],
  };
  assert.deepEqual(C.filterMoves(learn, 50, ""), ["Garra Dragón", "Hidrobomba", "Terremoto"]);
  assert.deepEqual(C.filterMoves(learn, 100, "dragon"), ["Garra Dragón"]);
  assert.deepEqual(C.filterMoves(learn, 100, "drago"), ["Dragoaliento", "Garra Dragón"]);
  assert.deepEqual(C.filterMoves(learn, 50, "dragoaliento"), []);
});

test("nivel 150 es válido (tope del motor)", () => {
  assert.deepEqual(C.localIssues({ ...base(), level: 150 }), []);
});
