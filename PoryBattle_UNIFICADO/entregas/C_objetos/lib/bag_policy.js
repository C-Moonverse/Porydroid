"use strict";
/**
 * Política de producto (dueño): la mochila está bloqueada en TODAS las dificultades.
 * Capa superior al conductor: no modifica driver.js; unifica el motivo de rechazo.
 */
const { UnsupportedAction } = require("../../../kit/porybattle_rom/driver.js");

const BAG_REASON =
  "mochila bloqueada en todas las dificultades (política de producto PoryBattle); los objetos equipados van en el set (campo item), no desde la mochila";

function assertNotBag(action) {
  if (action && action.kind === "item") {
    throw new UnsupportedAction(BAG_REASON, { action, policy: "bag_locked_all_difficulties" });
  }
}

/** Envuelve battle.apply para aplicar la política antes de delegar. */
function installBagPolicy(battle) {
  const orig = battle.apply.bind(battle);
  battle.apply = function (action) {
    assertNotBag(action);
    return orig(action);
  };
  const origUnsup = battle.unsupportedActions.bind(battle);
  battle.unsupportedActions = function () {
    const list = origUnsup().filter((a) => a.kind !== "item");
    if (battle.phase() === "action") {
      list.unshift({ kind: "item", reason: BAG_REASON });
    }
    return list;
  };
  battle._bagPolicy = { reason: BAG_REASON, detach() { battle.apply = orig; battle.unsupportedActions = origUnsup; delete battle._bagPolicy; } };
  return battle;
}

module.exports = { BAG_REASON, assertNotBag, installBagPolicy };
