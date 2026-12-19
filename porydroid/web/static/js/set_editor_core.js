/*
 * Editor de sets — lógica pura (sin DOM). Plan P1 (A1).
 * Se prueba con Node (tests/js/). La validación local es un ESPEJO de la del servidor
 * (/api/set/validate): el servidor es la autoridad; esto solo da retroalimentación inmediata.
 */
(function (root) {
  "use strict";

  const STATS = ["hp", "atk", "def", "spa", "spd", "spe"];
  // claves heredadas del equipo (team builder): h, a, d, sa, sd, s
  const LEGACY = { hp: "h", atk: "a", def: "d", spa: "sa", spd: "sd", spe: "s" };
  const EV_MAX = 252, EV_TOTAL = 510, IV_MAX = 31, LEVEL_MIN = 1, LEVEL_MAX = 150, MOVES = 4;

  function emptyStats(v) {
    const o = {};
    STATS.forEach(k => (o[k] = v));
    return o;
  }

  function emptySet() {
    return {
      species: "", level: 50, nature: "", ability: "", item: "",
      moves: ["", "", "", ""],
      evs: { hp: 0, atk: 252, def: 0, spa: 0, spd: 0, spe: 252 },
      ivs: emptyStats(31),
    };
  }

  function evTotal(evs) {
    return STATS.reduce((s, k) => s + (Number(evs[k]) || 0), 0);
  }

  // Del miembro del equipo (formato del team builder) al set del editor.
  function fromTeamMon(m) {
    const e = emptySet();
    if (!m) return e;
    e.species = m.name || "";
    e.level = (typeof m.level === "number" && m.level > 0) ? m.level : 50;
    e.nature = m.nature || "";
    e.ability = m.ability || "";
    e.item = m.item || "";
    const mv = Array.isArray(m.moves) ? m.moves.slice(0, MOVES) : [];
    e.moves = [0, 1, 2, 3].map(i => mv[i] || "");
    STATS.forEach(k => {
      const legacy = m.evs && m.evs[LEGACY[k]];
      e.evs[k] = Number.isFinite(Number(legacy)) ? Number(legacy) : e.evs[k];
    });
    if (m.ivs) STATS.forEach(k => { if (Number.isFinite(Number(m.ivs[k]))) e.ivs[k] = Number(m.ivs[k]); });
    return e;
  }

  // Del set del editor al miembro del equipo, conservando lo que el editor no maneja (coverage).
  function toTeamMon(e, prev) {
    const base = prev || {};
    const evs = {};
    STATS.forEach(k => (evs[LEGACY[k]] = Number(e.evs[k]) || 0));
    return Object.assign({}, base, {
      name: e.species, level: e.level, nature: e.nature, ability: e.ability, item: e.item,
      moves: e.moves.filter(Boolean), evs: evs, ivs: Object.assign({}, e.ivs),
      coverage: base.coverage || [],
    });
  }

  // Cuerpo para /api/set/validate
  function toContract(e) {
    return {
      species: e.species, level: Number(e.level), nature: e.nature, ability: e.ability, item: e.item,
      moves: e.moves.filter(Boolean),
      evs: Object.assign({}, e.evs), ivs: Object.assign({}, e.ivs),
    };
  }

  // Validación local (espejo del servidor). Devuelve lista de {nivel:'error'|'aviso', texto}.
  function localIssues(e) {
    const out = [];
    const err = t => out.push({ nivel: "error", texto: t });
    if (!e.species) err("falta la especie");
    const lv = Number(e.level);
    if (!Number.isInteger(lv) || lv < LEVEL_MIN || lv > LEVEL_MAX) err(`nivel fuera de ${LEVEL_MIN}..${LEVEL_MAX}: ${e.level}`);
    if (!e.nature) err("falta la naturaleza");
    if (!e.ability) err("falta la habilidad");
    STATS.forEach(k => {
      const ev = Number(e.evs[k]);
      if (!Number.isInteger(ev) || ev < 0 || ev > EV_MAX) err(`EV ${k} fuera de 0..${EV_MAX}: ${e.evs[k]}`);
      const iv = Number(e.ivs[k]);
      if (!Number.isInteger(iv) || iv < 0 || iv > IV_MAX) err(`IV ${k} fuera de 0..${IV_MAX}: ${e.ivs[k]}`);
    });
    const tot = evTotal(e.evs);
    if (tot > EV_TOTAL) err(`EVs totales ${tot} superan ${EV_TOTAL}`);
    const used = e.moves.filter(Boolean);
    if (used.length > MOVES) err(`más de ${MOVES} movimientos`);
    const norm = s => String(s).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/\s+/g, "");
    if (new Set(used.map(norm)).size !== used.length) err("movimientos repetidos");
    return out;
  }

  // Aprendibles del learnset (respuesta de /api/tre/mon) hasta el nivel dado, con filtro de texto.
  // level_up: [{name, level}], tm: [{name}], egg: [{name}]. Devuelve nombres únicos ordenados.
  function filterMoves(learn, level, query) {
    const q = String(query || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
    const lv = Number(level) || 0;
    const names = new Set();
    const nm = x => (typeof x === "string" ? x : (x && x.name) || "");
    ((learn && learn.level_up) || []).forEach(x => { if ((Number(x.level) || 0) <= lv) names.add(nm(x)); });
    ((learn && learn.tm) || []).forEach(x => names.add(nm(x)));
    ((learn && learn.egg) || []).forEach(x => names.add(nm(x)));
    return [...names].filter(Boolean)
      .filter(n => !q || n.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").includes(q))
      .sort((a, b) => a.localeCompare(b, "es"));
  }

  const api = { STATS, LEGACY, EV_MAX, EV_TOTAL, IV_MAX, LEVEL_MIN, LEVEL_MAX, MOVES,
    emptySet, evTotal, fromTeamMon, toTeamMon, toContract, localIssues, filterMoves };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.SetEditorCore = api;
})(typeof window !== "undefined" ? window : globalThis);
