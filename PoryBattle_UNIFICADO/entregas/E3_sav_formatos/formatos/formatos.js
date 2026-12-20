"use strict";
/**
 * Validador de formatos de Competitivo de PoryBattle (FFA, AU, Ubers, OU, UU).
 *
 *   const { validateFormat } = require("./formatos.js");
 *   const r = validateFormat(engine, team, "ou");
 *   // -> { ok, formato, dificultad_motor, usa_clausulas_smogon, errores: [{ pokemon, campo, mensaje, origen, ... }] }
 *
 * - Delega SIEMPRE en `engine.validate(team, dificultad_motor)`: el WASM aplica las cláusulas de Smogon Gen 9 OU solo en las
 *   dificultades "competitivo" e "imposible" (medido), así que los formatos con cláusulas usan "competitivo" y FFA usa "dificil".
 * - Añade las listas del formato (especie, habilidad, objeto, movimiento) con ids internos o nombres de los catálogos.
 * - `pokemon` es 1-based (como en los mensajes del WASM); los índices dentro de `campo` son 0-based (`moves[3]` = movimiento 4).
 * - Una configuración mala (nombre inexistente, ambiguo, dificultad inválida) lanza FormatoError; nunca se ignora en silencio.
 */
const fs = require("fs");
const path = require("path");

class FormatoError extends Error { constructor(m) { super(m); this.name = "FormatoError"; } }

const RUTA_FORMATOS = path.join(__dirname, "formatos.json");
const LISTAS = {                     // lista del formato -> catálogo del motor
  especies_prohibidas: "species", habilidades_prohibidas: "abilities",
  objetos_prohibidos: "items", movimientos_prohibidos: "moves", especies_permitidas: "species",
};
const CAMPOS = ["id", "nombre", "usa_clausulas_smogon", "especies_prohibidas", "especies_permitidas", "habilidades_prohibidas",
  "objetos_prohibidos", "movimientos_prohibidos", "dificultad_motor", "notas"];
const norm = s => String(s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/\s+/g, " ").trim();

// ------------------------------------------------------------------ formatos.json
function validarFormatos(obj) {
  const p = [];
  if (!obj || !Array.isArray(obj.formatos) || !obj.formatos.length) return ["falta la lista `formatos`"];
  const ids = new Set();
  for (const f of obj.formatos) {
    const q = `formato ${JSON.stringify(f && f.id)}`;
    for (const c of CAMPOS) if (!(c in f)) p.push(`${q}: falta el campo ${c}`);
    if (typeof f.id !== "string" || !f.id) p.push(`${q}: id inválido`);
    if (ids.has(f.id)) p.push(`${q}: id repetido`);
    ids.add(f.id);
    if (typeof f.usa_clausulas_smogon !== "boolean") p.push(`${q}: usa_clausulas_smogon debe ser true/false`);
    for (const l of Object.keys(LISTAS)) {
      if (l === "especies_permitidas" ? !(f[l] === null || Array.isArray(f[l])) : !Array.isArray(f[l])) p.push(`${q}: ${l} debe ser ${l === "especies_permitidas" ? "null o lista" : "una lista"}`);
    }
    if (!["competitivo", "dificil"].includes(f.dificultad_motor)) p.push(`${q}: dificultad_motor debe ser "competitivo" o "dificil" (el WASM acepta cualquier texto sin avisar)`);
    else if (f.usa_clausulas_smogon === true && f.dificultad_motor !== "competitivo") p.push(`${q}: con cláusulas de Smogon la dificultad del motor debe ser "competitivo"`);
    else if (f.usa_clausulas_smogon === false && f.dificultad_motor !== "dificil") p.push(`${q}: sin cláusulas la dificultad del motor debe ser "dificil" (las cláusulas del WASM van atadas a la IA competitiva)`);
  }
  return p;
}

function cargarFormatos(ruta = RUTA_FORMATOS) {
  const obj = JSON.parse(fs.readFileSync(ruta, "utf8"));
  const p = validarFormatos(obj);
  if (p.length) throw new FormatoError("formatos.json inválido:\n  - " + p.join("\n  - "));
  return obj;
}

// ------------------------------------------------------------------ resolución de nombres / ids
const cacheIndices = new WeakMap();
function indice(engine, kind) {
  let porKind = cacheIndices.get(engine);
  if (!porKind) cacheIndices.set(engine, porKind = {});
  if (!porKind[kind]) {
    const m = new Map();
    for (const x of engine.byId[kind].values()) {
      if (!x.name || !x.name.trim()) continue;
      const k = norm(x.name);
      m.set(k, (m.get(k) || []).concat(x.id));
    }
    porKind[kind] = m;
  }
  return porKind[kind];
}

function describir(engine, kind, id) {
  const x = engine.byId[kind].get(id);
  if (kind === "species") {
    const habs = x.abilities.filter(Boolean).map(a => { const h = engine.byId.abilities.get(a); return h ? h.name : a; });
    return `${id} (BST ${x.bs.reduce((s, v) => s + v, 0)}${x.mega ? ", mega" : ""}, habilidades: ${habs.join("/")})`;
  }
  return String(id);
}

/** Entradas aceptadas: id (número), nombre exacto del catálogo (sin distinguir mayúsculas ni tildes) o {nombre, todos:true}. */
function resolverLista(engine, kind, lista, etiquetaLista) {
  const out = new Map();
  for (const e of lista) {
    const ctx = `${etiquetaLista}: ${JSON.stringify(e)}`;
    let ids;
    if (typeof e === "number") {
      if (!Number.isInteger(e) || !engine.byId[kind].has(e)) throw new FormatoError(`${ctx} no es un id de ${kind} del catálogo`);
      ids = [e];
    } else if (typeof e === "string" || (e && typeof e === "object" && typeof e.nombre === "string")) {
      const nombre = typeof e === "string" ? e : e.nombre, todos = typeof e === "object" && e.todos === true;
      const hallados = indice(engine, kind).get(norm(nombre)) || [];
      if (!hallados.length) throw new FormatoError(`${ctx}: no existe ese nombre en el catálogo de ${kind}`);
      if (hallados.length > 1 && !todos) {
        throw new FormatoError(`${ctx}: el nombre es ambiguo (${hallados.length} ids: ${hallados.map(i => describir(engine, kind, i)).join("; ")}). ` +
          `Pon el id, o {"nombre": ${JSON.stringify(nombre)}, "todos": true} para prohibirlos todos.`);
      }
      ids = hallados;
    } else {
      throw new FormatoError(`${ctx}: entrada no válida (usa un id numérico, un nombre o {"nombre": ..., "todos": true})`);
    }
    for (const id of ids) out.set(id, `${engine.byId[kind].get(id).name} [${id}]`);
  }
  return out;
}

// ------------------------------------------------------------------ errores del WASM
function precisarCampo(spec, engine) {
  if (spec && spec.item && !engine.byId.items.has(spec.item)) return "item";
  if (spec && !(Number.isInteger(spec.abilitySlot) && spec.abilitySlot >= 0 && spec.abilitySlot <= 2)) return "abilitySlot";
  if (spec && !(Number.isInteger(spec.nature) && spec.nature >= 0 && spec.nature <= 24)) return "nature";
  return "item/abilitySlot/nature";
}

function parsearWasm(texto, team, engine) {
  let m;
  if ((m = /^Species Clause: especie repetida \(Pokémon (\d+) y (\d+)\)/.exec(texto))) return { pokemon: +m[2], campo: "species", mensaje: texto };
  if (/^el equipo debe tener entre/.test(texto)) return { pokemon: null, campo: "equipo", mensaje: texto };
  if ((m = /^Pokémon (\d+): (.*)$/.exec(texto))) {
    const n = +m[1], r = m[2]; let c, campo = "desconocido";
    if ((c = /^movimiento (\d+) prohibido/.exec(r))) campo = `moves[${c[1] - 1}]`;
    else if (/^objeto prohibido/.test(r)) campo = "item";
    else if (/^habilidad prohibida/.test(r)) campo = "abilitySlot";
    else if (/^nivel fuera de rango/.test(r)) campo = "level";
    else if (/^los EV suman/.test(r)) campo = "evs";
    else if (/^IV fuera de rango/.test(r)) campo = "ivs";
    else if (/^especie fuera de rango/.test(r)) campo = "species";
    else if (/^movimiento fuera de rango/.test(r)) campo = "moves";
    else if (/^objeto, habilidad o naturaleza no válidos/.test(r)) campo = precisarCampo(team[n - 1], engine);
    return { pokemon: n, campo, mensaje: texto };
  }
  return { pokemon: null, campo: "desconocido", mensaje: texto };
}

function llamar(engine, equipo, dificultad) {
  try { return { texto: engine.validate(equipo, dificultad) }; } catch (x) { return { excepcion: x.message }; }
}

function nombreEspecie(engine, spec) {
  const s = spec && engine.byId.species.get(spec.species);
  return s ? s.name : undefined;
}

/** Errores que reporta el WASM. El primero del equipo completo va literal; el resto salen de validar cada Pokémon por separado. */
function erroresWasm(engine, team, dificultad) {
  const out = [], vistos = new Set();
  const add = e => { const k = e.pokemon + "|" + e.mensaje; if (vistos.has(k)) return; vistos.add(k); out.push({ ...e, origen: e.origen || "wasm", especie: nombreEspecie(engine, team[e.pokemon - 1]) }); };
  const completo = llamar(engine, team, dificultad);
  if (completo.texto) add(parsearWasm(completo.texto, team, engine));
  team.forEach((spec, i) => {
    const r = llamar(engine, [spec], dificultad);
    if (r.texto) add(parsearWasm(r.texto.replace(/^Pokémon 1:/, `Pokémon ${i + 1}:`), team, engine));
    else if (r.excepcion) add({ pokemon: i + 1, campo: /Mote/.test(r.excepcion) ? "nickname" : "desconocido", mensaje: `Pokémon ${i + 1}: ${r.excepcion}`, origen: "puente" });
  });
  // La cláusula de especie repetida es del equipo, no de un Pokémon: si otro error sale antes, el WASM no la mostraría.
  // Se aísla pidiéndole al propio WASM que valide un equipo "limpio" que conserva solo las especies (no se reimplementa la regla).
  if (team.length >= 2 && team.length <= 6 && team.every(s => s && engine.byId.species.has(s.species))) {
    const limpio = team.map(s => ({ species: s.species, level: 100, item: 0, moves: [1, 0, 0, 0], abilitySlot: 0, nature: 0, ivs: { hp: 31, atk: 31, def: 31, spe: 31, spa: 31, spd: 31 }, evs: { hp: 0, atk: 0, def: 0, spe: 0, spa: 0, spd: 0 } }));
    const c = llamar(engine, limpio, dificultad);
    if (c.texto && /^Species Clause/.test(c.texto)) add(parsearWasm(c.texto, team, engine));
  }
  if (completo.excepcion && !out.length) add({ pokemon: null, campo: "equipo", mensaje: completo.excepcion, origen: "puente" });
  return out;
}

// ------------------------------------------------------------------ listas del formato
function erroresListas(engine, team, fmt) {
  const R = (lista, kind) => resolverLista(engine, kind, fmt[lista], `${fmt.id}.${lista}`);
  const proh = { sp: R("especies_prohibidas", "species"), hab: R("habilidades_prohibidas", "abilities"), it: R("objetos_prohibidos", "items"), mv: R("movimientos_prohibidos", "moves") };
  const perm = fmt.especies_permitidas === null ? null : R("especies_permitidas", "species");
  const out = [], E = (pokemon, campo, mensaje, valor, spec) => out.push({ pokemon, campo, mensaje, origen: "lista", valor, especie: nombreEspecie(engine, spec) });
  team.forEach((s, i) => {
    const n = i + 1, sp = engine.byId.species.get(s.species);
    if (!sp) return;                                           // especie inexistente: ya lo reporta el WASM
    if (proh.sp.has(s.species)) E(n, "species", `Pokémon ${n}: especie prohibida en ${fmt.nombre} (${proh.sp.get(s.species)})`, s.species, s);
    if (perm && !perm.has(s.species)) E(n, "species", `Pokémon ${n}: especie no permitida en ${fmt.nombre} (${sp.name} [${sp.id}] no está en la lista de permitidas)`, s.species, s);
    const slot = s.abilitySlot, hab = Number.isInteger(slot) && slot >= 0 && slot <= 2 ? (sp.abilities[slot] || sp.abilities[0]) : 0;
    if (hab && proh.hab.has(hab)) E(n, "abilitySlot", `Pokémon ${n}: habilidad prohibida en ${fmt.nombre} (${proh.hab.get(hab)}, slot ${slot}${sp.abilities[slot] ? "" : " vacío: la ROM usa el 0"})`, hab, s);
    if (s.item && proh.it.has(s.item)) E(n, "item", `Pokémon ${n}: objeto prohibido en ${fmt.nombre} (${proh.it.get(s.item)})`, s.item, s);
    (s.moves || []).forEach((m, j) => { if (m && proh.mv.has(m)) E(n, `moves[${j}]`, `Pokémon ${n}: movimiento ${j + 1} prohibido en ${fmt.nombre} (${proh.mv.get(m)})`, m, s); });
  });
  return out;
}

// ------------------------------------------------------------------ API
function validateFormat(engine, team, formatId, opts = {}) {
  if (!Array.isArray(team)) throw new FormatoError("`team` debe ser una lista de specs");
  const formatos = opts.formatos || cargarFormatos();
  const p = validarFormatos(formatos);
  if (p.length) throw new FormatoError("formatos inválidos:\n  - " + p.join("\n  - "));
  const fmt = formatos.formatos.find(f => f.id === formatId);
  if (!fmt) throw new FormatoError(`formato desconocido: ${JSON.stringify(formatId)} (disponibles: ${formatos.formatos.map(f => f.id).join(", ")})`);
  const errores = [...erroresWasm(engine, team, fmt.dificultad_motor), ...erroresListas(engine, team, fmt)];
  const orden = e => [e.pokemon === null ? 0 : e.pokemon, e.origen === "lista" ? 1 : 0];
  errores.sort((a, b) => { const x = orden(a), y = orden(b); return x[0] - y[0] || x[1] - y[1]; });
  return { ok: errores.length === 0, formato: fmt.id, dificultad_motor: fmt.dificultad_motor, usa_clausulas_smogon: fmt.usa_clausulas_smogon, errores };
}

module.exports = { validateFormat, cargarFormatos, validarFormatos, resolverLista, parsearWasm, FormatoError };
