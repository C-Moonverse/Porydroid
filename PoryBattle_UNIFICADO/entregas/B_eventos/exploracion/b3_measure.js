"use strict";
// Mide duración de N turns headless (ya sin FRAME_MS).
const RD = Date, T = 1700000000000;
global.Date = class extends RD {
  constructor(...a) { if (a.length) super(...a); else super(T); }
  static now() { return T; }
};
const { RomBattle } = require("../../../kit/porybattle_rom/driver.js");
const ROM = process.env.TRE_ROM;
if (!ROM) { console.error("Falta TRE_ROM"); process.exit(2); }

(async () => {
  const b = await RomBattle.create(ROM);
  global.Date = RD;
  const e = b.e;
  const sid = (n) => e.find("species", n).id;
  const mid = (n) => e.find("moves", n).id;
  const set = (sp, seed) => ({
    species: sid(sp), level: 100, item: 0, moves: [mid("Placaje"), mid("Salpicadura"), 0, 0],
    abilitySlot: 0, nature: 0, shiny: false, gender: "", nickname: "", friendship: null,
    ppBonuses: 0, seed, ivs: { hp: 31, atk: 31, def: 31, spe: 31, spa: 31, spd: 31 },
    evs: { hp: 0, atk: 0, def: 0, spe: 0, spa: 0, spd: 0 },
  });
  const N = 5;
  const t0 = Date.now();
  b.start([set("Mew", 1)], [set("Magikarp", 100)], "normal", 0);
  let applies = 0;
  for (let i = 0; i < N && b.phase() !== "ended"; i++) {
    const la = b.legalActions();
    const mv = la.find((a) => a.kind === "move") || la[0];
    if (!mv) break;
    b.apply(mv.kind === "move" ? { kind: "move", slot: mv.slot } : mv);
    applies++;
  }
  const ms = Date.now() - t0;
  console.log(JSON.stringify({ applies, ms, ms_per_apply: applies ? ms / applies : null, note: "headless run(render=false); sin control de speed en WASM" }));
})().catch((e) => { console.error(e); process.exit(1); });
