"use strict";
// Conductor SIMULADO (sin ROM) con la misma forma que RomBattle de driver.js. SOLO para pruebas del protocolo:
// no representa ninguna regla del juego. Determinista: mismas acciones y misma idleFrames dan el mismo combate.
class UnsupportedAction extends Error { constructor(msg, ctx) { super(msg); this.name = "UnsupportedAction"; this.ctx = ctx || {}; } }

class FakeBattle {
  static async create(romPath) { return new FakeBattle(romPath); }
  constructor(rom) { this.rom = rom; this.started = false; this.spec = null; this.actions = []; this.frames = 0; }
  _rng() { this.seed = (Math.imul(this.seed, 1103515245) + 12345) >>> 0; return this.seed >>> 16; }
  _mon(spec, i, own) {
    const maxhp = 100 + 10 * (spec.level || 1);
    return { id: i, level: spec.level || 1, hp: maxhp, maxhp, status: 0, ...(own ? { species: "Fake" + spec.species } : {}), _spec: spec };
  }
  start(player, enemy, difficulty, idleFrames = 0) {
    if (!Array.isArray(player) || !player.length || !Array.isArray(enemy) || !enemy.length) throw new Error("start: equipos vacíos");
    this.spec = { player, enemy, difficulty, idleFrames };
    this.seed = (idleFrames + 1) >>> 0; this.actions = []; this.frames = 300 + idleFrames; this.started = true;
    this.P = player.map((s, i) => this._mon(s, i, true)); this.E = enemy.map((s, i) => this._mon(s, i, false));
    this.pa = 0; this.ea = 0; this.pp = player.map(s => s.moves.map(m => (m ? 10 : 0)));
    this.forced = false;
    return this.phase();
  }
  phase() {
    if (!this.started) return "idle";
    if (this._outcome()) return "ended";
    return this.forced ? "party" : "action";
  }
  _outcome() { if (this.P.every(m => m.hp <= 0)) return 2; if (this.E.every(m => m.hp <= 0)) return 1; return 0; }
  _active(side) {
    const m = side === "player" ? this.P[this.pa] : this.E[this.ea];
    const spec = m._spec;
    const moves = side === "player" ? spec.moves.map((id, slot) => ({ slot, id, pp: this.pp[m.id][slot] })).filter(x => x.id).map(x => ({ ...x, name: "Mov" + x.id })) : [];
    return { species: "Fake" + spec.species, hp: m.hp, maxhp: m.maxhp, level: m.level, stats: { atk: 100, def: 100, spe: 100, spa: 100, spd: 100 }, stages: [0, 0, 0, 0, 0, 0, 0, 0], ability: "FakeAbility", moves };
  }
  state() {
    const strip = (arr, own) => arr.map(m => { const { _spec, ...r } = m; if (!own) delete r.species; return r; });
    return { phase: this.phase(), frames: this.frames, outcome: this.started ? this._outcome() : 0, activeId: this.pa,
      player: { active: this._active("player"), party: strip(this.P, true) }, enemy: { active: this._active("enemy"), party: strip(this.E, false) } };
  }
  legalActions() {
    const p = this.phase(), out = [];
    const sw = () => this.P.forEach(m => { if (m.id !== this.pa && m.hp > 0) out.push({ kind: "switch", id: m.id, species: m.species }); });
    if (p === "action") { this._active("player").moves.forEach(m => { if (m.pp > 0) out.push({ kind: "move", slot: m.slot, name: m.name, pp: m.pp }); }); sw(); }
    else if (p === "party") sw();
    return out;
  }
  unsupportedActions() { return this.phase() === "action" ? [{ kind: "item", reason: "la mochila aún no está implementada en el conductor" }] : []; }
  apply(action) {
    if (action.kind === "item") throw new UnsupportedAction("objeto de combate no soportado todavía en el conductor", { action });
    const ok = this.legalActions().some(a => a.kind === action.kind && (action.kind === "move" ? a.slot === action.slot : a.id === action.id));
    if (!ok) throw new Error("acción no legal en fase " + this.phase() + ": " + JSON.stringify(action));
    const before = this.state(); const order = [];
    if (action.kind === "switch") { this.pa = action.id; this.forced = false; }
    else {
      const dmg = (side, slot) => 20 + 5 * slot + (this._rng() % 11);
      const d1 = dmg("player", action.slot), d2 = dmg("enemy", 0);
      const e = this.E[this.ea], p = this.P[this.pa];
      e.hp = Math.max(0, e.hp - d1); order.push("enemy");
      if (e.hp > 0) { p.hp = Math.max(0, p.hp - d2); order.push("player"); }
      this.pp[this.pa][action.slot]--;
      if (e.hp === 0) { const n = this.E.findIndex(m => m.hp > 0); if (n >= 0) this.ea = n; }
      if (p.hp === 0 && this.P.some(m => m.hp > 0)) this.forced = true;
    }
    this.frames += 120; this.actions.push(action);
    const after = this.state(), ev = [];
    for (const side of ["player", "enemy"]) after[side].party.forEach(m => { const o = before[side].party.find(q => q.id === m.id); if (o && m.hp < o.hp) ev.push({ type: "damage", side, id: m.id, amount: o.hp - m.hp, hp: m.hp }); if (o && o.hp > 0 && m.hp === 0) ev.push({ type: "faint", side, id: m.id }); });
    return { phase: this.phase(), events: ev, order, timeline: [], state: after };
  }
  log() { return { version: 1, spec: this.spec, actions: this.actions }; }
  replay(log) { this.start(log.spec.player, log.spec.enemy, log.spec.difficulty, log.spec.idleFrames); for (const a of log.actions) this.apply(a); return this.state(); }
}
module.exports = { RomBattle: FakeBattle, UnsupportedAction };
