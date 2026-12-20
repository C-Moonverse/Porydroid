"use strict";
// PoryBattle (modo ROM): conduce el combate REAL de la ROM turno a turno, traduciendo acciones a teclas.
// Requiere el simulador de TRE (libretro-mgba en WASM): variable de entorno TRE_SIM = carpeta simulador-tre/.
// La IA rival, el daño, las habilidades, los objetos equipados y el clima los resuelve la propia ROM.
const fs = require("fs");
const SIM = (process.env.TRE_SIM || "/home/claude/sim/simulador-tre/").replace(/\/?$/, "/");
const rawFactory = require(SIM + "app/tre_core.js");
const wasmBinary = fs.readFileSync(SIM + "app/tre_core.wasm");
const TRE = require(SIM + "app/bridge.js");
const K = TRE.KEYS;
// Direcciones (hallazgos de TRE ES 3.1 + trazas propias, ver HANDOFF)
const AD = { ctrl: 0x03002EA8, partyCursor: 0x02038D81, targetCursor: 0x020003DC, cb2: 0x03005CCC + 4, bm: 0x0200055C, bmSize: 0x68,
  playerParty: 0x020395C8, enemyParty: 0x02039370, playerCount: 0x02039369, enemyCount: 0x0203936A };
const CTRL = { ACTION: 0x0805500D, MOVE: 0x08054031, TARGET: 0x08053B7D };
const BATTLE_CB2 = 0x0807798D, PARTY_CB2 = 0x0814FF35;

// El juego lee la hora del sistema (RTC) y eso cambia su azar de un proceso a otro. Para que un mismo log dé el mismo combate en
// cualquier proceso, el reloj se congela SOLO mientras corre el emulador (el resto del programa conserva Date.now real).
const FIXED_NOW = 1700000000000;
function frozen(fn) { const real = Date.now; Date.now = () => FIXED_NOW; try { return fn(); } finally { Date.now = real; } }
class UnsupportedAction extends Error { constructor(msg, ctx) { super(msg); this.name = "UnsupportedAction"; this.ctx = ctx || {}; } }

class RomBattle {
  static async create(romPath) {
    const real = Date.now; Date.now = () => FIXED_NOW;
    let engine; try { engine = await TRE.Engine.create(() => rawFactory({ wasmBinary }), fs.readFileSync(romPath)); } finally { Date.now = real; }
    return new RomBattle(engine);
  }
  constructor(engine) { this.e = engine; this.frames = 0; this.actions = []; this.started = false; this.timeline = [];
    this.hooks = { step: [], tick: [], applied: [] };   // puntos de extensión: (battle) tras cada step, (battle) en cada vuelta de advance, (battle, resultado) tras apply
  }
  on(event, fn) { if (!this.hooks[event]) throw new Error("evento desconocido: " + event); this.hooks[event].push(fn); return this; }
  // --- RAM ---
  r32(a) { return this.e.M._host_read32(a) >>> 0; }
  r16(a) { const v = this.r32(a & ~3); return (a & 2) ? (v >>> 16) : (v & 0xFFFF); }
  r8(a) { return (this.r32(a & ~3) >>> (8 * (a & 3))) & 0xFF; }
  // --- entrada (calendario de teclas fijo: es lo que hace reproducible el combate) ---
  frozen(fn) { return frozen(fn); }
  step(keys, n) {
    this.e.setKeys(keys);
    const chunk = this.hooks.step.length ? 16 : n;   // con hooks, trozos de ≤16 frames para que vean los textos (sin hooks no cambia nada); dividir run() no altera el estado
    for (let left = n; left > 0;) { const c = Math.min(chunk, left); frozen(() => this.e.run(c, false)); left -= c; this.frames += c; for (const f of this.hooks.step) f(this); }
  }
  press(key, hold = 4, wait = 26) { this.step(1 << key, hold); this.step(0, wait); }
  // --- fase ---
  ctrl(k) { return this.r32(AD.ctrl + 4 * k); }
  // Batallador del jugador que está decidiendo (0 = izquierdo, 2 = derecho en dobles) y su fase local
  _chooser() {
    for (const k of (this.double ? [0, 2] : [0])) {
      const c = this.ctrl(k);
      if (c === CTRL.ACTION) return { k, ph: "action" };
      if (c === CTRL.MOVE) return { k, ph: "move" };
      if (c === CTRL.TARGET) return { k, ph: "target" };
    }
    return null;
  }
  phase() {
    if (!this.started) return "idle";
    if (this.e.outcome()) return "ended";
    const ch = this._chooser();
    if (ch) { this.chooser = ch.k; return ch.ph; }
    if (this.r32(AD.cb2) === PARTY_CB2) return "party";
    return "busy";
  }
  // Avanza textos con A (los "se debilitó" solo avanzan con A) hasta una fase de decisión.
  _hps() { return [0, 1, 2, 3].slice(0, this.double ? 4 : 2).map(k => this.r16(AD.bm + AD.bmSize * k + 0x2A)); }
  advance(maxFrames = 60000) {
    const t0 = this.frames;
    let hp = this._hps();
    for (;;) {
      const now = this._hps();              // línea de tiempo: cambios de HP de los activos, con el frame en que se ven
      now.forEach((v, k) => { if (v !== hp[k]) this.timeline.push({ frame: this.frames, side: k % 2 === 0 ? "player" : "enemy", battler: k, from: hp[k], to: v }); });
      hp = now;
      for (const f of this.hooks.tick) f(this);
      const p = this.phase();
      if (p === "action" || p === "party" || p === "ended") return p;
      if (p === "move" || p === "target") { this.accidentalMoveMenu = (this.accidentalMoveMenu || 0) + 1; this.press(K.B, 4, 20); continue; }
      if (this.frames - t0 > maxFrames) throw new Error("advance: sin fase de decisión tras " + maxFrames + " frames (ctrl=" + this.r32(AD.ctrl).toString(16) + ")");
      this.press(K.A, 2, 14);
    }
  }
  waitFor(phase, max = 400) { let n = 0; while (this.phase() !== phase && n < max) { this.step(0, 6); n += 6; } return this.phase() === phase; }
  // player/enemy: arrays de specs del simulador. idleFrames = semilla de azar (frames de espera antes de la primera entrada).
  start(player, enemy, difficulty, idleFrames = 0, isDouble = false) {
    this.spec = { player, enemy, difficulty, idleFrames, double: !!isDouble };
    this.double = !!isDouble; this.pending = []; this.turnFirst = null; this.chooser = 0;
    frozen(() => this.e.start(player, enemy, difficulty, this.double));
    this.started = true; this.frames = 0; this.actions = []; this.difficulty = difficulty;
    const ids = (base, n) => { const m = new Map(); for (let i = 0; i < n; i++) { const pid = this.r32(base + 100 * i); if (m.has(pid)) throw new Error("dos Pokémon del mismo equipo tienen la misma personalidad: usa semillas (seed) distintas"); m.set(pid, i); } return m; };
    this.pidMap = ids(AD.playerParty, player.length); this.epidMap = ids(AD.enemyParty, enemy.length);
    this.menuOrder = player.map((_, i) => i);          // orden de la pantalla de equipo: [0] = activo
    this.step(0, 300 + idleFrames);
    this.press(K.A, 4, 700);                            // confirma la pantalla inicial del combate de depuración
    return this.advance();
  }
  _name(kind, id) { const r = this.e.catalog[kind].find(x => x.id === id); return r ? r.name : String(id); }
  _specName(i) { return this._name("species", this.spec.player[i].species); }
  _party(base, count, own) {
    // La memoria del equipo SÍ se reordena en dobles: cada Pokémon se identifica por su personalidad (única), no por su posición.
    const map = own ? this.pidMap : this.epidMap, out = [];
    for (let i = 0; i < count; i++) {
      const b = base + 100 * i, id = map.has(this.r32(b)) ? map.get(this.r32(b)) : i;
      out.push({ id, slot: i, level: this.r8(b + 0x54), hp: this.r16(b + 0x56), maxhp: this.r16(b + 0x58), status: this.r32(b + 0x50), ...(own ? { species: this._specName(id) } : {}) });
    }
    return out.sort((x, y) => x.id - y.id);
  }
  _active(k) {
    const b = AD.bm + AD.bmSize * k;
    const moves = [0, 1, 2, 3].map(i => ({ slot: i, id: this.r16(b + 0xC + 2 * i), pp: this.r8(b + 0x25 + i) })).filter(m => m.id).map(m => ({ ...m, name: this._name("moves", m.id) }));
    const pid = this.r32(b + 0x4C), map = k % 2 === 0 ? this.pidMap : this.epidMap;   // la personalidad no cambia con Transformación/Impostor/Ilusión
    return { id: map.has(pid) ? map.get(pid) : undefined, species: this._name("species", this.r16(b)), hp: this.r16(b + 0x2A), maxhp: this.r16(b + 0x2E), level: this.r8(b + 0x2C),
      stats: { atk: this.r16(b + 2), def: this.r16(b + 4), spe: this.r16(b + 6), spa: this.r16(b + 8), spd: this.r16(b + 10) },
      stages: [0, 1, 2, 3, 4, 5, 6, 7].map(i => this.r8(b + 0x18 + i) - 6), ability: this._name("abilities", this.r16(b + 0x20)), moves };
  }
  _nAct() { return this.double ? 2 : 1; }
  _alive(k) { return this.r16(AD.bm + AD.bmSize * k + 0x2A) > 0; }
  state() {
    const n = this._nAct();
    const pa = [0, 2].slice(0, n).map(k => this._active(k)), ea = [1, 3].slice(0, n).map(k => this._active(k));
    return { phase: this.phase(), frames: this.frames, outcome: this.e.outcome(), double: this.double, chooser: this.chooser,
      activeId: this.menuOrder[0], activeIds: this.menuOrder.slice(0, n),
      player: { active: pa[0], actives: pa, party: this._party(AD.playerParty, this.r8(AD.playerCount), true) },
      enemy: { active: ea[0], actives: ea, party: this._party(AD.enemyParty, this.r8(AD.enemyCount), false) } };
  }
  _reserves(st) {
    const act = this.menuOrder.slice(0, this._nAct()), pend = this.pending.map(x => x.id);
    return st.player.party.filter(m => !act.includes(m.id) && !pend.includes(m.id) && m.hp > 0);
  }
  legalActions() {
    const p = this.phase(), st = this.state(), out = [];
    const sw = () => this._reserves(st).forEach(m => out.push({ kind: "switch", id: m.id, species: m.species }));
    if (p === "action") {
      const k = this.chooser, mon = this._active(k);
      let targets;
      if (this.double) {   // objetivos posibles (batalladores vivos): rivales 1 y 3, y el aliado
        const ally = k === 0 ? 2 : 0;
        targets = [1, 3].filter(x => this._alive(x)).concat(this._alive(ally) ? [ally] : []);
      }
      mon.moves.forEach(m => { if (m.pp > 0) out.push({ kind: "move", slot: m.slot, name: m.name, pp: m.pp, ...(targets ? { targets } : {}) }); });
      sw();
    } else if (p === "party") sw();
    return out;
  }
  unsupportedActions() {
    return this.phase() === "action" ? [{ kind: "item", reason: "la mochila de Fácil está vacía y en el resto de dificultades está bloqueada por el simulador" }] : [];
  }
  _pickParty(id) {
    const pos = this.menuOrder.indexOf(id);
    for (let i = 0; i < 14 && this.r8(AD.partyCursor) !== pos; i++) this.press(this.r8(AD.partyCursor) < pos ? K.DOWN : K.UP, 4, 14);
    if (this.r8(AD.partyCursor) !== pos) throw new Error("no se pudo situar el cursor del equipo en la posición " + pos);
    this.press(K.A, 4, 30); this.press(K.A, 4, 30);
    if (this.double) { let n = 0; while (this.r32(AD.cb2) === PARTY_CB2 && n < 300) { this.step(0, 6); n += 6; } }   // esperar a que la pantalla se cierre (solo dobles: no altera el calendario de los individuales)
    return pos;
  }
  _pickTarget(t) {
    const keys = [K.RIGHT, K.UP, K.LEFT, K.DOWN];
    for (let i = 0; i < 12 && this.r8(AD.targetCursor) !== t; i++) this.press(keys[i % 4], 4, 14);
    if (this.r8(AD.targetCursor) !== t) throw new Error("no se pudo situar el cursor de objetivo en " + t);
    this.press(K.A, 4, 10);
  }
  // Una elección del jugador. En dobles, un turno son dos elecciones (una por Pokémon); el turno se resuelve tras la última.
  apply(action) {
    const ph = this.phase();
    if (action.kind === "item") throw new UnsupportedAction("objeto de combate no soportado todavía en el conductor", { action });
    const legal = this.legalActions();
    const la = legal.find(a => a.kind === action.kind && (action.kind === "move" ? a.slot === action.slot : a.id === action.id));
    if (!la) throw new Error("acción no legal en fase " + ph + ": " + JSON.stringify(action));
    if (action.kind === "move" && this.double && action.target !== undefined && la.targets && !la.targets.includes(action.target))
      throw new Error("objetivo no legal: " + action.target + " (posibles " + la.targets.join(",") + ")");
    const before = this.state();
    this.timeline = [];
    const k = this.chooser;
    if (ph === "action" && this.pending.length === 0 && !this.choosing) { this.turnFirst = k; }
    let pos = null, slotPos = 0;
    if (action.kind === "switch") slotPos = ph === "action" ? (k === 0 ? 0 : 1) : (this.double && !this._alive(0) ? 0 : (this.double && !this._alive(2) ? 1 : 0));
    if (ph === "action" && action.kind === "move") {
      this.press(K.LEFT, 4, 8); this.press(K.UP, 4, 8); this.press(K.A, 4, 10);          // cursor a Luchar y abrir
      if (!this.waitFor("move")) throw new Error("no se abrió el menú de movimientos");
      this.press(K.LEFT, 4, 8); this.press(K.UP, 4, 8);                                  // cursor al movimiento 0
      if (action.slot === 1 || action.slot === 3) this.press(K.RIGHT, 4, 8);
      if (action.slot >= 2) this.press(K.DOWN, 4, 8);
      this.press(K.A, 4, 10);
      if (this.double) {
        this.step(0, 30);
        if (this.ctrl(k) === CTRL.TARGET) this._pickTarget(action.target !== undefined ? action.target : la.targets[0]);
      }
    } else if (ph === "action") {
      this.press(K.LEFT, 4, 8); this.press(K.UP, 4, 8); this.press(K.DOWN, 4, 8); this.press(K.A, 4, 10);   // Pokémon
      if (!this.waitFor("party")) throw new Error("no se abrió el equipo");
      this.step(0, 60); pos = this._pickParty(action.id);
    } else {                                   // fase party: reemplazo forzado
      this.step(0, 60); pos = this._pickParty(action.id);
    }
    const forced = ph === "party";
    if (action.kind === "switch" && !forced) this.pending.push({ id: action.id, pos, slotPos, battler: k });
    this.choosing = true;
    const next = this.advance();
    let resolved = true;
    if (!forced && next === "action" && this.double) resolved = this.chooser === this.turnFirst || !this._chooserIsNewMenu(k);
    if (!forced && !this.double) resolved = true;
    const after = this.state();
    if (forced && action.kind === "switch") {
      if (next === "party" && !this.double) throw new Error("el cambio no se efectuó (la pantalla de equipo sigue abierta): " + JSON.stringify(action));
      [this.menuOrder[slotPos], this.menuOrder[pos]] = [this.menuOrder[pos], this.menuOrder[slotPos]];
      const kb = slotPos === 0 ? 0 : 2, real = this.pidMap.get(this.r32(AD.bm + AD.bmSize * kb + 0x4C));
      if (real !== action.id) throw new Error(`el cambio entró otro Pokémon: esperado id ${action.id} (${this._specName(action.id)}), activo id ${real}`);
    }
    if (!forced && resolved) {
      for (const sw of this.pending) {
        if (this.double === false && next === "party") throw new Error("el cambio no se efectuó (la pantalla de equipo sigue abierta): " + JSON.stringify(action));
        [this.menuOrder[sw.slotPos], this.menuOrder[sw.pos]] = [this.menuOrder[sw.pos], this.menuOrder[sw.slotPos]];
        const kb = sw.slotPos === 0 ? 0 : 2, real = this.pidMap.get(this.r32(AD.bm + AD.bmSize * kb + 0x4C));
        if (real !== sw.id) throw new Error(`el cambio entró otro Pokémon: esperado id ${sw.id} (${this._specName(sw.id)}), activo id ${real}`);
      }
      this.pending = []; this.choosing = false;
    }
    if (forced) { this.pending = []; this.choosing = false; }
    after.activeId = this.menuOrder[0]; after.activeIds = this.menuOrder.slice(0, this._nAct());
    this.actions.push(action);
    const result = { phase: next, resolved, chooser: this.chooser, events: this._diff(before, after), order: this.timeline.filter(t => t.to < t.from).map(t => t.side), orderBattlers: this.timeline.filter(t => t.to < t.from).map(t => t.battler), timeline: this.timeline, state: after };
    for (const f of this.hooks.applied) f(this, result);
    return result;
  }
  // el menú de acción que aparece tras elegir es el de OTRO Pokémon del mismo turno (no un turno nuevo)
  _chooserIsNewMenu(prevK) { return this.chooser !== prevK; }
  // Un turno completo en dobles: una acción por cada Pokémon que debe elegir, en orden.
  applyTurn(actions) {
    let last = null;
    for (const a of actions) { last = this.apply(a); if (last.resolved || last.phase !== "action") break; }
    return last;
  }
  _diff(a, b) {
    const ev = [];
    const n = this._nAct();
    for (let i = 0; i < n; i++) {
      if (a.player.actives[i].species !== b.player.actives[i].species) ev.push({ type: "switch", side: "player", slot: i, to: b.player.actives[i].species });
      if (a.enemy.actives[i].species !== b.enemy.actives[i].species) ev.push({ type: "switch", side: "enemy", slot: i, to: b.enemy.actives[i].species });
    }
    for (const side of ["player", "enemy"]) b[side].party.forEach(m => {
      const o = a[side].party.find(q => q.id === m.id); if (!o) return;
      if (m.hp < o.hp) ev.push({ type: "damage", side, id: m.id, amount: o.hp - m.hp, hp: m.hp });
      if (m.hp > o.hp) ev.push({ type: "heal", side, id: m.id, amount: m.hp - o.hp, hp: m.hp });
      if (o.hp > 0 && m.hp === 0) ev.push({ type: "faint", side, id: m.id });
    });
    return ev;
  }
  log() { return { version: 1, spec: this.spec, actions: this.actions }; }
  // Reproduce un log desde cero. Devuelve el estado final.
  replay(log) { this.start(log.spec.player, log.spec.enemy, log.spec.difficulty, log.spec.idleFrames, !!log.spec.double); for (const a of log.actions) this.apply(a); return this.state(); }
}
const DRIVER_API = "1.1";   // 1.0 (individual) + dobles, aditivo. Firmas congeladas para las instancias delegadas
module.exports = { RomBattle, TRE, AD, CTRL, K, UnsupportedAction, DRIVER_API };
