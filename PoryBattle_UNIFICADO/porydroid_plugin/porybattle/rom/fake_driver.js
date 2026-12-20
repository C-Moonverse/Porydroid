"use strict";
// Conductor SIMULADO (sin ROM) con la misma forma que RomBattle de driver.js. SOLO para pruebas del protocolo:
// no representa ninguna regla del juego. Determinista: mismas acciones y misma idleFrames dan el mismo combate.
// API 1.1: individual + dobles (actives, chooser, target, resolved, applyTurn).
class UnsupportedAction extends Error { constructor(msg, ctx) { super(msg); this.name = "UnsupportedAction"; this.ctx = ctx || {}; } }

class FakeBattle {
  static async create(romPath) { return new FakeBattle(romPath); }
  constructor(rom) { this.rom = rom; this.started = false; this.spec = null; this.actions = []; this.frames = 0; this.double = false; this.chooser = 0; this.pending = []; }
  _rng() { this.seed = (Math.imul(this.seed, 1103515245) + 12345) >>> 0; return this.seed >>> 16; }
  _mon(spec, i, own) {
    const maxhp = 100 + 10 * (spec.level || 1);
    return { id: i, level: spec.level || 1, hp: maxhp, maxhp, status: 0, ...(own ? { species: "Fake" + spec.species } : {}), _spec: spec };
  }
  start(player, enemy, difficulty, idleFrames = 0, isDouble = false) {
    if (!Array.isArray(player) || !player.length || !Array.isArray(enemy) || !enemy.length) throw new Error("start: equipos vacíos");
    if (isDouble && (player.length < 2 || enemy.length < 2)) throw new Error("start: dobles requiere ≥2 por bando");
    this.spec = { player, enemy, difficulty, idleFrames, double: !!isDouble };
    this.seed = (idleFrames + 1) >>> 0; this.actions = []; this.frames = 300 + idleFrames; this.started = true;
    this.double = !!isDouble; this.pending = []; this.chooser = 0; this.turnFirst = null;
    this.P = player.map((s, i) => this._mon(s, i, true)); this.E = enemy.map((s, i) => this._mon(s, i, false));
    // activos: individual pa=0 ea=0; dobles paSlots=[0,1] indices en party (batalladores 0/2 y 1/3)
    this.pa = [0]; this.ea = [0];
    if (this.double) { this.pa = [0, 1]; this.ea = [0, 1]; }
    this.pp = player.map(s => (s.moves || []).map(m => (m ? 10 : 0)));
    while (this.pp.length < player.length) this.pp.push([10, 10, 10, 10]);
    this.forced = false; this.forceSlots = [];
    return this.phase();
  }
  phase() {
    if (!this.started) return "idle";
    if (this._outcome()) return "ended";
    if (this.forceSlots.length) return "party";
    return "action";
  }
  _outcome() { if (this.P.every(m => m.hp <= 0)) return 2; if (this.E.every(m => m.hp <= 0)) return 1; return 0; }
  _activeFrom(side, partyIdx) {
    const arr = side === "player" ? this.P : this.E;
    const m = arr[partyIdx]; if (!m) return null;
    const spec = m._spec;
    const moves = side === "player"
      ? (spec.moves || []).map((id, slot) => ({ slot, id, pp: (this.pp[m.id] || [])[slot] || 0 })).filter(x => x.id).map(x => ({ ...x, name: "Mov" + x.id }))
      : [];
    return { id: m.id, species: "Fake" + spec.species, hp: m.hp, maxhp: m.maxhp, level: m.level,
      stats: { atk: 100, def: 100, spe: 100, spa: 100, spd: 100 }, stages: [0, 0, 0, 0, 0, 0, 0, 0], ability: "FakeAbility", moves };
  }
  _playerActives() { return this.pa.map(i => this._activeFrom("player", i)).filter(Boolean); }
  _enemyActives() { return this.ea.map(i => this._activeFrom("enemy", i)).filter(Boolean); }
  state() {
    const strip = (arr, own) => arr.map(m => { const { _spec, ...r } = m; if (!own) delete r.species; return r; });
    const pa = this._playerActives(), ea = this._enemyActives();
    return { phase: this.phase(), frames: this.frames, outcome: this.started ? this._outcome() : 0,
      double: this.double, chooser: this.chooser, activeId: this.pa[0],
      player: { active: pa[0], actives: pa, party: strip(this.P, true) },
      enemy: { active: ea[0], actives: ea, party: strip(this.E, false) } };
  }
  legalActions() {
    const p = this.phase(), out = [];
    const usedIds = new Set(this.pending.filter(a => a.kind === "switch").map(a => a.id));
    const sw = () => this.P.forEach(m => {
      if (m.hp > 0 && !this.pa.includes(m.id) && !usedIds.has(m.id)) out.push({ kind: "switch", id: m.id, species: m.species });
    });
    if (p === "party") { sw(); return out; }
    if (p === "action") {
      const chooserPartyIdx = this.double ? (this.chooser === 0 ? this.pa[0] : this.pa[1]) : this.pa[0];
      const mon = this.P[chooserPartyIdx];
      if (mon && mon.hp > 0) {
        const moves = this._activeFrom("player", chooserPartyIdx).moves.filter(m => m.pp > 0);
        for (const m of moves) {
          const a = { kind: "move", slot: m.slot, name: m.name, pp: m.pp };
          if (this.double) {
            // rivales vivos: batalladores 1 y 3 → índices ea[0]/ea[1]
            const targets = [];
            if (this.E[this.ea[0]] && this.E[this.ea[0]].hp > 0) targets.push(1);
            if (this.ea[1] !== undefined && this.E[this.ea[1]] && this.E[this.ea[1]].hp > 0) targets.push(3);
            a.targets = targets;
          }
          out.push(a);
        }
      }
      sw();
    }
    return out;
  }
  unsupportedActions() { return this.phase() === "action" ? [{ kind: "item", reason: "la mochila aún no está implementada en el conductor" }] : []; }
  _legalOk(action) {
    return this.legalActions().some(a => {
      if (a.kind !== action.kind) return false;
      if (action.kind === "move") return a.slot === action.slot;
      return a.id === action.id;
    });
  }
  apply(action) {
    if (action.kind === "item") throw new UnsupportedAction("objeto de combate no soportado todavía en el conductor", { action });
    const ph = this.phase();
    if (ph === "ended" || ph === "idle") throw new Error("acción no legal en fase " + ph + ": " + JSON.stringify(action));
    if (action.kind === "move" && this.double && action.target !== undefined) {
      const la = this.legalActions().find(a => a.kind === "move" && a.slot === action.slot);
      if (la && la.targets && !la.targets.includes(action.target))
        throw new Error("objetivo ilegal: " + action.target + " (válidos: " + la.targets + ")");
    }
    if (!this._legalOk(action)) throw new Error("acción no legal en fase " + ph + ": " + JSON.stringify(action));

    if (ph === "party") {
      // reemplazo forzado
      const slotPos = this.forceSlots.shift();
      const before = this.state();
      this.pa[slotPos] = action.id;
      this.frames += 60; this.actions.push(action);
      const after = this.state();
      return { phase: this.phase(), resolved: true, chooser: this.chooser, events: this._diff(before, after), order: [], timeline: [], state: after };
    }

    // fase action
    if (this.turnFirst === null) this.turnFirst = this.chooser;
    this.pending.push(action);
    this.actions.push(action);

    let resolved = true;
    if (this.double) {
      // tras la primera elección, pasa al otro activo vivo
      const other = this.chooser === 0 ? 2 : 0;
      const otherIdx = other === 0 ? this.pa[0] : this.pa[1];
      const otherAlive = this.P[otherIdx] && this.P[otherIdx].hp > 0;
      if (this.pending.length < this._nNeed() && otherAlive) {
        this.chooser = other;
        resolved = false;
        return { phase: "action", resolved: false, chooser: this.chooser, events: [], order: [], timeline: [], state: this.state() };
      }
    }
    // resolver turno
    return this._resolveTurn();
  }
  _nNeed() {
    let n = 0;
    if (this.P[this.pa[0]] && this.P[this.pa[0]].hp > 0) n++;
    if (this.double && this.P[this.pa[1]] && this.P[this.pa[1]].hp > 0) n++;
    return n;
  }
  _resolveTurn() {
    const before = this.state();
    const acts = this.pending.slice();
    this.pending = []; this.turnFirst = null; this.chooser = 0;
    const order = [];
    // aplicar movimientos del jugador (simplificado)
    for (const action of acts) {
      if (action.kind === "switch") {
        // cambio voluntario: sustituye el slot del chooser que lo eligió (aprox. el primero disponible)
        const slotPos = this.pa[0] === action.id ? 0 : (this.pa.includes(this.pa[0]) ? 0 : 1);
        // find which active slot is switching out: use first active that is not the target
        let pos = 0;
        for (let i = 0; i < this.pa.length; i++) if (this.pa[i] !== action.id && this.P[this.pa[i]] && this.P[this.pa[i]].hp > 0) { /* keep */ }
        // simple: replace lowest index active that isn't already action.id
        for (let i = 0; i < this.pa.length; i++) {
          if (this.pa[i] !== action.id) { this.pa[i] = action.id; break; }
        }
        continue;
      }
      if (action.kind === "move") {
        const dmg = 20 + 5 * action.slot + (this._rng() % 11);
        let ei = this.ea[0];
        if (this.double && action.target === 3 && this.ea[1] !== undefined) ei = this.ea[1];
        const e = this.E[ei];
        if (e && e.hp > 0) { e.hp = Math.max(0, e.hp - dmg); order.push("enemy"); }
        // PP del activo que atacó (aprox. primer activo)
        const pi = this.pa[0];
        if (this.pp[pi] && this.pp[pi][action.slot] !== undefined) this.pp[pi][action.slot]--;
      }
    }
    // rival ataca de vuelta (uno o dos)
    for (let i = 0; i < (this.double ? 2 : 1); i++) {
      const ei = this.ea[i]; if (ei === undefined) continue;
      const e = this.E[ei]; if (!e || e.hp <= 0) continue;
      const dmg = 15 + (this._rng() % 11);
      const pi = this.pa[i] !== undefined ? this.pa[i] : this.pa[0];
      const p = this.P[pi];
      if (p && p.hp > 0) { p.hp = Math.max(0, p.hp - dmg); order.push("player"); }
    }
    // KOs y reemplazos forzados
    this.forceSlots = [];
    for (let i = 0; i < this.pa.length; i++) {
      if (this.P[this.pa[i]] && this.P[this.pa[i]].hp <= 0) {
        const n = this.P.findIndex(m => m.hp > 0 && !this.pa.includes(m.id));
        if (n >= 0) this.forceSlots.push(i);
        else if (this.double) { /* slot dead, no bench */ }
      }
    }
    for (let i = 0; i < this.ea.length; i++) {
      if (this.E[this.ea[i]] && this.E[this.ea[i]].hp <= 0) {
        const n = this.E.findIndex(m => m.hp > 0 && !this.ea.includes(m.id));
        if (n >= 0) this.ea[i] = n;
      }
    }
    this.frames += 120;
    const after = this.state();
    return { phase: this.phase(), resolved: true, chooser: this.chooser, events: this._diff(before, after), order, timeline: [], state: after };
  }
  _diff(before, after) {
    const ev = [];
    for (const side of ["player", "enemy"]) {
      after[side].party.forEach(m => {
        const o = before[side].party.find(q => q.id === m.id);
        if (o && m.hp < o.hp) ev.push({ type: "damage", side, id: m.id, amount: o.hp - m.hp, hp: m.hp });
        if (o && o.hp > 0 && m.hp === 0) ev.push({ type: "faint", side, id: m.id });
      });
    }
    return ev;
  }
  applyTurn(actions) {
    if (!Array.isArray(actions) || !actions.length) throw new Error("applyTurn: actions debe ser una lista no vacía");
    let last = null;
    for (const a of actions) {
      last = this.apply(a);
      if (last.resolved || last.phase !== "action") break;
    }
    return last;
  }
  log() { return { version: 1, spec: this.spec, actions: this.actions }; }
  replay(log) {
    const sp = log.spec;
    this.start(sp.player, sp.enemy, sp.difficulty, sp.idleFrames || 0, !!sp.double);
    for (const a of log.actions) this.apply(a);
    return this.state();
  }
}
module.exports = { RomBattle: FakeBattle, UnsupportedAction, DRIVER_API: "fake" };
