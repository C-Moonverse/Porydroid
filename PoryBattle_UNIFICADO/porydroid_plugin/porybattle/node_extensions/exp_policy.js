"use strict";
/**
 * Política de experiencia para simulador TRE.
 *
 * Preferida en competitivo (niveles 100/150): no hace falta tocar RAM —
 * a L≥100 el juego ya reporta 0 EXP (verificado).
 *
 * Para sets a nivel <100 en ROM: usar installBlockExp (party-only v2).
 */
const { installBlockExp } = require("./block_exp.js");

const DEFAULT_MIN = 100;

const POLICY_NOTE = {
  preferred: "sets a level ≥ 100 (o 150) ⇒ 0 EXP sin parche RAM",
  rom_low_level: "installBlockExp(battle) fuerza nivel de PARTY ≥100 solo para el cálculo de EXP; no toca gBattleMons por defecto",
  verified: "L30 y L50 → mensaje '0 puntos de experiencia adicionales' con block_exp",
  pending_rom_flag: "flag RAM nativa que desactive EXP a cualquier nivel: NO VERIFICADA",
};

/** Sube level de specs a minLevel si está por debajo (sin ROM). */
function applyBlockExpToSpecs(specs, minLevel = DEFAULT_MIN) {
  return (specs || []).map((s) => {
    if (!s || typeof s !== "object") return s;
    const lv = s.level == null ? minLevel : Number(s.level);
    if (lv >= minLevel) return s;
    return { ...s, level: minLevel };
  });
}

module.exports = { applyBlockExpToSpecs, installBlockExp, POLICY_NOTE, DEFAULT_MIN };
