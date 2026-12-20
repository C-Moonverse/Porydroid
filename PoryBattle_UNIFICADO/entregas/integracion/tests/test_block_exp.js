"use strict";
const RD = Date, T = 1700000000000;
global.Date = class extends RD {
  constructor(...a) {
    if (a.length) super(...a);
    else super(T);
  }
  static now() {
    return T;
  }
};
const { RomBattle } = require("../../../kit/porybattle_rom/driver.js");
const { attachTextLog } = require("../../E1_texto/battle_text.js");
const { installBlockExp } = require("../lib/block_exp.js");

let total = 0, bien = 0;
const ok = (n, c, e) => {
  total++;
  if (c) bien++;
  console.log(`${c ? "PASA " : "FALLA"}  ${n}${!c && e ? "\n        " + e : ""}`);
};
const ROM = process.env.TRE_ROM;
if (!ROM) {
  console.error("Falta TRE_ROM");
  process.exit(2);
}

(async () => {
  const b = await RomBattle.create(ROM);
  global.Date = RD;
  const e = b.e;
  const sid = (n) => e.find("species", n).id;
  const mid = (n) => e.find("moves", n).id;
  const set = (sp, lv, moves, seed) => ({
    species: sid(sp),
    level: lv,
    item: 0,
    moves: [...moves.map(mid), 0, 0, 0, 0].slice(0, 4),
    abilitySlot: 0,
    nature: 0,
    shiny: false,
    gender: "",
    nickname: "",
    friendship: null,
    ppBonuses: 0,
    seed,
    ivs: { hp: 31, atk: 31, def: 31, spe: 31, spa: 31, spd: 31 },
    evs: { hp: 0, atk: 0, def: 0, spe: 0, spa: 0, spd: 0 },
  });

  // Control: L50 sin bloqueo → EXP > 0
  attachTextLog(b);
  b.start([set("Mew", 50, ["Psíquico"], 1)], [set("Magikarp", 5, ["Salpicadura"], 100)], "normal", 0);
  let r = b.apply({ kind: "move", slot: 0 });
  let msgs = (r.messages || b.messages || []).map((m) => m.text);
  const expCtrl = msgs.find((t) => /experiencia/i.test(t));
  console.log("   control:", expCtrl);
  ok("control L50 gana EXP > 0", expCtrl && /[1-9][0-9]* puntos/.test(expCtrl), expCtrl);

  // Con bloqueo: L50 → 0 EXP
  installBlockExp(b);
  attachTextLog(b);
  b.start([set("Mew", 50, ["Psíquico"], 2)], [set("Magikarp", 5, ["Salpicadura"], 101)], "normal", 0);
  r = b.apply({ kind: "move", slot: 0 });
  msgs = (r.messages || b.messages || []).map((m) => m.text);
  const expBlocked = msgs.filter((t) => /experiencia/i.test(t));
  console.log("   bloqueado:", expBlocked);
  ok(
    "L50 con block_exp: 0 puntos de experiencia",
    expBlocked.length >= 1 && expBlocked.every((t) => /ganado 0 puntos/i.test(t)),
    expBlocked.join(" | ")
  );
  ok("combate termina o sigue en action/ended", ["action", "ended", "party"].includes(b.phase()), b.phase());

  // L30 también
  attachTextLog(b);
  b.start([set("Mew", 30, ["Psíquico"], 3)], [set("Magikarp", 5, ["Salpicadura"], 102)], "normal", 0);
  r = b.apply({ kind: "move", slot: 0 });
  msgs = (r.messages || b.messages || []).map((m) => m.text);
  const exp30 = msgs.filter((t) => /experiencia/i.test(t));
  console.log("   L30 bloqueado:", exp30);
  ok(
    "L30 con block_exp: 0 EXP",
    exp30.length === 0 || exp30.every((t) => /ganado 0 puntos/i.test(t)),
    exp30.join(" | ")
  );

  console.log(`\n${bien}/${total} OK`);
  process.exit(bien === total ? 0 : 1);
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
