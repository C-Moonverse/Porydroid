"use strict";
/**
 * C3 — Aceleración de combate en conductor ROM (Codespace / Node).
 *
 * Hechos (B3):
 * - tre_core.wasm NO exporta _host_set_speed / _host_set_frameskip.
 * - En Node el driver ya corre run(frames, render=false) sin FRAME_MS de la UI web.
 * - La lentitud percibida viene sobre todo del **ritmo de inputs** (hold/wait en press,
 *   step(0, N) de espera de menús), no de un limitador de FPS en headless.
 *
 * v2:
 * - installFastPacing(battle): reduce hold/wait de press() y los step(0,n) de espera.
 * - No inventa frameskip en el núcleo (no existe export).
 * - Determinismo: mismos settings ⇒ mismo ritmo; FAST on vs off NO son logs intercambiables.
 *
 * Env:
 *   PORYBATTLE_FAST=1
 *   PORYBATTLE_FAST_SCALE=0.35   (0.2..1, default 0.35)
 */
function isFastEnabled(opts = {}) {
  if (opts.fast === true || opts.force === true) return true;
  if (opts.fast === false) return false;
  const v = process.env.PORYBATTLE_FAST;
  return v === "1" || v === "true" || v === "yes";
}

function resolveScale(opts = {}) {
  const raw =
    opts.scale != null
      ? Number(opts.scale)
      : process.env.PORYBATTLE_FAST_SCALE != null
        ? Number(process.env.PORYBATTLE_FAST_SCALE)
        : 0.35;
  if (!Number.isFinite(raw)) return 0.35;
  return Math.min(1, Math.max(0.15, raw));
}

function scaleFrames(n, scale, min) {
  return Math.max(min, Math.round(Number(n) * scale));
}

function describeFastCapability(engine) {
  const M = engine && engine.M;
  const hasSetSpeed = !!(
    M &&
    (typeof M._host_set_speed === "function" || typeof M._host_set_frameskip === "function")
  );
  return {
    env: process.env.PORYBATTLE_FAST || null,
    scale_env: process.env.PORYBATTLE_FAST_SCALE || null,
    wasm_host_set_speed: !!(M && typeof M._host_set_speed === "function"),
    wasm_host_set_frameskip: !!(M && typeof M._host_set_frameskip === "function"),
    available: true, // pacing siempre disponible en driver
    wasm_speed_export: hasSetSpeed,
    note: hasSetSpeed
      ? "WASM expone control de velocidad; además se puede usar pacing del driver."
      : "Sin export WASM de speed (esperado). Aceleración = pacing de inputs del conductor (press/step).",
  };
}

/**
 * Intenta export WASM si existiera; si no, no-op.
 * Preferir installFastPacing para Codespace.
 */
function setFastMode(battle, enabled) {
  const cap = describeFastCapability(battle.e);
  battle._fast = battle._fast || {};
  battle._fast.enabled = !!enabled;
  battle._fast.capability = cap;
  if (!enabled) {
    if (cap.wasm_host_set_speed) battle.e.M._host_set_speed(1);
    return { ok: true, applied: false, mode: "off", ...cap };
  }
  if (cap.wasm_host_set_speed) {
    battle.e.M._host_set_speed(2);
    return { ok: true, applied: true, mode: "wasm_speed", ...cap };
  }
  // Marca enabled; pacing se instala aparte o vía installFastPacing
  return {
    ok: true,
    applied: false,
    mode: "flag_only",
    hint: "llamar installFastPacing(battle) para acelerar inputs",
    ...cap,
  };
}

/**
 * Acelera el conductor reduciendo esperas entre teclas y steps idle.
 * @param {object} battle RomBattle
 * @param {object} [opts]
 * @param {boolean} [opts.fast] forzar on/off
 * @param {number} [opts.scale=0.35] factor de frames de espera
 * @param {number} [opts.minWait=3]
 * @param {number} [opts.minHold=2]
 * @param {boolean} [opts.scaleIdleSteps=true] también acorta step(0, n) con n>8
 */
function installFastPacing(battle, opts = {}) {
  const enabled = isFastEnabled(opts);
  const scale = resolveScale(opts);
  const minWait = opts.minWait != null ? opts.minWait : 3;
  const minHold = opts.minHold != null ? opts.minHold : 2;
  const scaleIdleSteps = opts.scaleIdleSteps !== false;
  const cap = describeFastCapability(battle.e);

  battle._fast = {
    enabled,
    scale,
    pacing: true,
    capability: cap,
  };

  if (!enabled) {
    return { ok: true, applied: false, reason: "fast disabled", scale, ...cap };
  }

  const origPress = battle.press.bind(battle);
  const origStep = battle.step.bind(battle);

  battle.press = function (key, hold = 4, wait = 26) {
    const h = scaleFrames(hold, scale, minHold);
    const w = scaleFrames(wait, scale, minWait);
    return origPress(key, h, w);
  };

  battle.step = function (keys, n) {
    let frames = n;
    if (scaleIdleSteps && (keys === 0 || keys === undefined) && n > 8) {
      frames = scaleFrames(n, scale, 6);
    }
    return origStep(keys, frames);
  };

  // WASM speed si existiera
  if (cap.wasm_host_set_speed) {
    try {
      battle.e.M._host_set_speed(2);
    } catch (_) {}
  }

  return {
    ok: true,
    applied: true,
    mode: "driver_pacing",
    scale,
    minWait,
    minHold,
    detach() {
      battle.press = origPress;
      battle.step = origStep;
      battle._fast.enabled = false;
      battle._fast.pacing = false;
    },
    ...cap,
  };
}

module.exports = {
  isFastEnabled,
  resolveScale,
  scaleFrames,
  describeFastCapability,
  setFastMode,
  installFastPacing,
};
