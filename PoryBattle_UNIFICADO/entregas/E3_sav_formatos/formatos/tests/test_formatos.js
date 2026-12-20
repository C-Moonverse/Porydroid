// Pruebas del validador de formatos. Las listas de bans de estas pruebas son SINTÉTICAS (para probar el mecanismo), no bans reales.
// Uso: TRE_ROM=/ruta/PkmnTeamRocket.gba TRE_SIM=/ruta/kit/simulador-tre/ node tests/test_formatos.js
const fs = require("fs"), path = require("path");
if (!process.env.TRE_ROM || !process.env.TRE_SIM) { console.log("Faltan TRE_ROM y TRE_SIM"); process.exit(2); }
const SIM = process.env.TRE_SIM.replace(/\/?$/, "/");
const raw = require(SIM + "app/tre_core.js"), TRE = require(SIM + "app/bridge.js");
const F = require("../formatos.js");
(async () => {
  const e = await TRE.Engine.create(() => raw({ wasmBinary: fs.readFileSync(SIM + "app/tre_core.wasm") }), fs.readFileSync(process.env.TRE_ROM));
  const res = []; const ok = (n, c, d) => { console.log((c ? "PASA  " : "FALLA ") + n + (c ? "" : "  -> " + d)); res.push(!!c); };
  const lanza = (fn, re) => { try { fn(); return false; } catch (x) { return x instanceof F.FormatoError && re.test(x.message) ? x.message : false; } };
  const team = JSON.parse(fs.readFileSync(path.join(__dirname, "fixtures", "equipo_final_sav.json"), "utf8"));
  const BASE = F.cargarFormatos();
  const con = (id, cambios) => ({ ...BASE, formatos: BASE.formatos.map(f => f.id === id ? { ...f, ...cambios } : f) });
  const nom = (k, id) => e.byId[k].get(id).name;
  const IV = { hp: 31, atk: 31, def: 31, spe: 31, spa: 31, spd: 31 }, EV0 = { hp: 0, atk: 0, def: 0, spe: 0, spa: 0, spd: 0 };
  const mk = (sp, o = {}) => ({ species: e.find("species", sp).id, level: 100, item: 0, moves: [e.find("moves", "Salpicadura").id, 0, 0, 0], abilitySlot: 0, nature: 0, shiny: false, gender: "", nickname: "", friendship: null, ppBonuses: 0, seed: 0, ivs: IV, evs: EV0, ...o });

  // ---------------- formatos.json
  ok("formatos.json: los cinco formatos (ffa, au, ubers, ou, uu) con todos los campos", JSON.stringify(BASE.formatos.map(f => f.id)) === '["ffa","au","ubers","ou","uu"]' && F.validarFormatos(BASE).length === 0);
  ok("formatos.json: NINGUNA lista trae datos (sin bans inventados) y especies_permitidas es null en todos",
     BASE.formatos.every(f => ["especies_prohibidas", "habilidades_prohibidas", "objetos_prohibidos", "movimientos_prohibidos"].every(l => f[l].length === 0) && f.especies_permitidas === null));
  ok("formatos.json: FFA = sin cláusulas y dificultad 'dificil'; AU/Ubers/OU/UU = cláusulas y 'competitivo'",
     BASE.formatos.every(f => f.id === "ffa" ? (!f.usa_clausulas_smogon && f.dificultad_motor === "dificil") : (f.usa_clausulas_smogon && f.dificultad_motor === "competitivo")));
  ok("esquema: detecta dificultad inventada, FFA con competitivo, campo que falta e id repetido", (() => {
    const mal = F.validarFormatos({ formatos: [{ ...BASE.formatos[0], dificultad_motor: "foo" }, { ...BASE.formatos[0], id: "x", dificultad_motor: "competitivo" }, { ...BASE.formatos[3], notas: undefined, id: "ffa" }].map(f => { if (f.notas === undefined) delete f.notas; return f; }) });
    return mal.some(m => /dificultad_motor debe ser/.test(m)) && mal.some(m => /sin cláusulas la dificultad/.test(m)) && mal.some(m => /falta el campo notas/.test(m)) && mal.some(m => /id repetido/.test(m));
  })());

  // ---------------- el caso del encargo: equipo_final_sav.json
  ok("equipo de ejemplo: el Pokémon 5 es Crobat-& y su movimiento 4 es Hipnosis", nom("species", team[4].species) === "Crobat-&" && nom("moves", team[4].moves[3]) === "Hipnosis");
  const wasm = e.validate(team, "competitivo");
  const ou = F.validateFormat(e, team, "ou");
  ok("OU: el equipo FALLA", ou.ok === false && ou.dificultad_motor === "competitivo" && ou.usa_clausulas_smogon === true);
  ok("OU: UN solo error, del Pokémon 5, campo moves[3] (movimiento 4 = Hipnosis), origen wasm", ou.errores.length === 1 && ou.errores[0].pokemon === 5 && ou.errores[0].campo === "moves[3]" && ou.errores[0].origen === "wasm" && ou.errores[0].especie === "Crobat-&", JSON.stringify(ou.errores));
  ok(`OU: el mensaje es literalmente el del WASM ("${wasm}")`, ou.errores[0].mensaje === wasm && wasm === "Pokémon 5: movimiento 4 prohibido por Smogon", ou.errores[0].mensaje);
  const ffa = F.validateFormat(e, team, "ffa");
  ok("FFA: el mismo equipo PASA y pide la IA 'dificil' (sin cláusulas)", ffa.ok === true && ffa.errores.length === 0 && ffa.dificultad_motor === "dificil" && ffa.usa_clausulas_smogon === false, JSON.stringify(ffa));
  ok("AU, Ubers y UU con listas vacías dan el mismo resultado que OU (las cláusulas son las del WASM)", ["au", "ubers", "uu"].every(id => JSON.stringify(F.validateFormat(e, team, id).errores) === JSON.stringify(ou.errores)));
  ok("el equipo no se modifica al validar", (() => { const c = JSON.stringify(team); F.validateFormat(e, team, "ou"); return c === JSON.stringify(team); })());

  // ---------------- hechos medidos del WASM que la documentación afirma
  const mew = mk("Mew"), hip = e.find("moves", "Hipnosis").id;
  const dif = d => ({ hip: e.validate([mk("Mew", { moves: [hip, 0, 0, 0] })], d), dup: e.validate([mew, mew], d) });
  ok("WASM: las cláusulas solo actúan en 'competitivo' e 'imposible' (no en facil/normal/dificil)",
     ["facil", "normal", "dificil"].every(d => dif(d).hip === null && dif(d).dup === null) && ["competitivo", "imposible"].every(d => dif(d).hip !== null && dif(d).dup !== null));
  ok("WASM: una dificultad inventada se acepta sin error (por eso formatos.js la valida aparte)", e.validate([mew], "inventada") === null);
  const bans = { mov: [...e.byId.moves.values()].filter(m => e.validate([mk("Mew", { moves: [m.id, 0, 0, 0] })], "competitivo")).map(m => m.name).sort(),
    obj: [...e.byId.items.values()].filter(i => i.id && e.validate([mk("Mew", { item: i.id })], "competitivo")).map(i => i.name).sort() };
  ok(`WASM: prohíbe exactamente 15 movimientos y 5 objetos (los de LISTAS.md); ${bans.mov.length}/${bans.obj.length} medidos`,
     JSON.stringify(bans) === JSON.stringify({ mov: ["Acupresión", "Autonomía", "Beso Amoroso", "Bostezo", "Brecha Negra", "Canto", "Doble Equipo", "Espora", "Homenaje Póstumo", "Hipnosis", "Reducción", "Relevo", "Silbato", "Somnífero", "Teraexplosión"].sort(), obj: ["Colm.Agudo", "Inc.Suave", "Polvo Brillo", "Polvo Brillo", "Roca del Rey"].sort() }), JSON.stringify(bans));
  const habs = [...new Set([...e.byId.species.values()].flatMap(s => s.abilities.map((a, i) => a ? [a, s.id, i] : null).filter(Boolean)).filter(([a, s, i]) => e.validate([mk("Mew", { species: s, abilitySlot: i })], "competitivo")).map(x => nom("abilities", x[0])))].sort();
  ok("WASM: prohíbe exactamente 5 habilidades (Velo Arena, Manto Níveo, Trampa Arena, Sombratrampa, Veleta)", JSON.stringify(habs) === JSON.stringify(["Manto Níveo", "Sombratrampa", "Trampa Arena", "Veleta", "Velo Arena"].sort()), JSON.stringify(habs));

  const mk2 = e.byId.species.get(e.find("species", "Magikarp").id), legales = new Set([...mk2.lvl, ...mk2.tm, ...mk2.egg]);
  const ilegal = [...e.byId.moves.values()].find(m => m.name && !legales.has(m.id));
  ok(`WASM: no valida la legalidad de movimientos (Magikarp con ${ilegal.name}, que no aprende, pasa en dificil y competitivo)`,
     ["dificil", "competitivo"].every(d => e.validate([mk("Magikarp", { moves: [ilegal.id, 0, 0, 0] })], d) === null));

  // ---------------- listas sintéticas, una por tipo de bloqueo (formato FFA modificado: sin WASM de por medio)
  const sol = e.find("species", "Solgaleo").id;
  let r = F.validateFormat(e, team, "ffa", { formatos: con("ffa", { especies_prohibidas: ["Solgaleo"] }) });
  ok("lista de especies: prohibir Solgaleo -> error del Pokémon 4, campo species, origen lista", r.ok === false && r.errores.length === 1 && r.errores[0].pokemon === 4 && r.errores[0].campo === "species" && r.errores[0].origen === "lista" && /Solgaleo \[791\]/.test(r.errores[0].mensaje), JSON.stringify(r.errores));
  const porId = F.validateFormat(e, team, "ffa", { formatos: con("ffa", { especies_prohibidas: [sol] }) });
  const porNombre = F.validateFormat(e, team, "ffa", { formatos: con("ffa", { especies_prohibidas: ["  SOLGALEO "] }) });
  ok("por id, por nombre y por nombre con otras mayúsculas/espacios: mismo resultado", JSON.stringify(porId.errores) === JSON.stringify(r.errores) && JSON.stringify(porNombre.errores) === JSON.stringify(r.errores));
  r = F.validateFormat(e, team, "ffa", { formatos: con("ffa", { especies_permitidas: ["Dun", "Mew"] }) });
  ok("especies_permitidas: solo Dun y Mew -> fallan los Pokémon 3, 4, 5 y 6 (campo species)", JSON.stringify(r.errores.map(x => [x.pokemon, x.campo])) === JSON.stringify([[3, "species"], [4, "species"], [5, "species"], [6, "species"]]) && /no permitida/.test(r.errores[0].mensaje), JSON.stringify(r.errores));
  const efectiva = m => { const s = e.byId.species.get(m.species); return s.abilities[m.abilitySlot] || s.abilities[0]; };
  const hab6 = efectiva(team[5]), quienes = team.map((m, i) => efectiva(m) === hab6 ? i + 1 : null).filter(Boolean);
  r = F.validateFormat(e, team, "ffa", { formatos: con("ffa", { habilidades_prohibidas: [nom("abilities", hab6).toLowerCase()] }) });
  ok(`habilidades: el fixture trae el slot antiguo (Ho-Oh slot ${team[5].abilitySlot} = ${nom("abilities", hab6)}); prohibirla afecta justo a los Pokémon ${quienes.join(", ")} (campo abilitySlot)`,
     quienes.length >= 1 && JSON.stringify(r.errores.map(x => [x.pokemon, x.campo])) === JSON.stringify(quienes.map(n => [n, "abilitySlot"])), JSON.stringify(r.errores));
  const real = JSON.parse(JSON.stringify(team)); real[5].abilitySlot = 2;   // el slot que savtool lee del .sav para Ho-Oh
  r = F.validateFormat(e, real, "ffa", { formatos: con("ffa", { habilidades_prohibidas: ["regeneracion"] }) });
  ok("habilidades: con el slot real de Ho-Oh (2) prohibir Regeneración -> Pokémon 6, campo abilitySlot, y el mensaje cita el slot", r.errores.length === 1 && r.errores[0].pokemon === 6 && r.errores[0].campo === "abilitySlot" && /Regeneración \[144\], slot 2/.test(r.errores[0].mensaje), JSON.stringify(r.errores));
  const restos = e.find("items", "Restos").id, tienen = team.map((m, i) => m.item === restos ? i + 1 : null).filter(Boolean);
  r = F.validateFormat(e, team, "ffa", { formatos: con("ffa", { objetos_prohibidos: ["Restos"] }) });
  ok(`objetos: prohibir Restos -> falla justo quien lo lleva (Pokémon ${tienen.join(", ")}), campo item`, tienen.length > 0 && JSON.stringify(r.errores.map(x => [x.pokemon, x.campo])) === JSON.stringify(tienen.map(n => [n, "item"])), JSON.stringify(r.errores));
  r = F.validateFormat(e, team, "ffa", { formatos: con("ffa", { movimientos_prohibidos: ["Hipnosis"] }) });
  ok("movimientos: prohibir Hipnosis en FFA -> Pokémon 5, campo moves[3], origen lista", r.errores.length === 1 && r.errores[0].pokemon === 5 && r.errores[0].campo === "moves[3]" && r.errores[0].origen === "lista" && /movimiento 4 prohibido en FFA \(Hipnosis \[95\]\)/.test(r.errores[0].mensaje), JSON.stringify(r.errores));
  r = F.validateFormat(e, team, "ou", { formatos: con("ou", { movimientos_prohibidos: ["Hipnosis"], especies_prohibidas: ["Solgaleo"] }) });
  ok("OU con lista: salen JUNTOS el error del WASM (Pokémon 5) y los de la lista (Pokémon 4 y 5), ordenados por Pokémon",
     JSON.stringify(r.errores.map(x => [x.pokemon, x.campo, x.origen])) === JSON.stringify([[4, "species", "lista"], [5, "moves[3]", "wasm"], [5, "moves[3]", "lista"]]), JSON.stringify(r.errores.map(x => [x.pokemon, x.campo, x.origen])));
  const slotVacio = e.byId.species.get(e.find("species", "Caterpie").id), cat = mk("Caterpie", { abilitySlot: 1 });
  r = F.validateFormat(e, [cat], "ffa", { formatos: con("ffa", { habilidades_prohibidas: [nom("abilities", slotVacio.abilities[0])] }) });
  ok("habilidad con slot vacío: se compara la habilidad efectiva (slot 0, medido en la ROM) y el mensaje lo dice", r.errores.length === 1 && /slot 1 vacío: la ROM usa el 0/.test(r.errores[0].mensaje), JSON.stringify(r.errores));

  // ---------------- nombres: exactitud, ambigüedad y errores de configuración
  const mAmb = lanza(() => F.validateFormat(e, team, "ffa", { formatos: con("ffa", { especies_prohibidas: ["Crobat-&"] }) }), /ambiguo/);
  ok("'Crobat-&' tiene DOS formas con el mismo nombre (ids 1659 y 1660): por nombre es ambiguo y el error lo explica", mAmb && /1659 \(BST 660/.test(mAmb) && /1660 \(BST 660/.test(mAmb), mAmb);
  r = F.validateFormat(e, team, "ffa", { formatos: con("ffa", { especies_prohibidas: [1659] }) });
  const r2 = F.validateFormat(e, team, "ffa", { formatos: con("ffa", { especies_prohibidas: [169] }) });  // "Crobat" a secas también es ambiguo (169 y 1671)
  const r3 = F.validateFormat(e, team, "ffa", { formatos: con("ffa", { especies_prohibidas: [{ nombre: "Crobat-&", todos: true }] }) });
  ok("por id 1659 se prohíbe justo el Crobat-& del equipo; el Crobat base (id 169) no lo afecta; {todos:true} prohíbe ambas formas",
     r.errores.length === 1 && r.errores[0].pokemon === 5 && team[4].species === 1659 && r2.ok === true && r3.errores.length === 1 && r3.errores[0].pokemon === 5, JSON.stringify([r.errores, r2.errores, r3.errores]));
  const m1 = lanza(() => F.validateFormat(e, team, "ffa", { formatos: con("ffa", { especies_prohibidas: ["Charizard"] }) }), /ambiguo/);
  const bst = i => e.byId.species.get(i).bs.reduce((s, v) => s + v, 0);
  ok("nombre ambiguo ('Charizard' = varias formas) -> FormatoError con los ids, BST y si es mega, para elegir", m1 && m1.includes(`6 (BST ${bst(6)}`) && m1.includes(`907 (BST ${bst(907)}, mega`), m1);
  const todas = F.validateFormat(e, [mk("Mew"), { ...mk("Mew"), species: 907 }], "ffa", { formatos: con("ffa", { especies_prohibidas: [{ nombre: "Charizard", todos: true }] }) });
  ok("{nombre, todos:true} prohíbe todas las formas con ese nombre (aquí la forma 907)", todas.errores.length === 1 && todas.errores[0].pokemon === 2 && /Charizard \[907\]/.test(todas.errores[0].mensaje), JSON.stringify(todas.errores));
  ok("nombre inexistente -> FormatoError (no se ignora en silencio)", !!lanza(() => F.validateFormat(e, team, "ffa", { formatos: con("ffa", { objetos_prohibidos: ["Objeto Inventado"] }) }), /no existe ese nombre/));
  ok("id inexistente -> FormatoError", !!lanza(() => F.validateFormat(e, team, "ffa", { formatos: con("ffa", { movimientos_prohibidos: [999999] }) }), /no es un id de moves/));
  ok("entrada rara (booleano) -> FormatoError", !!lanza(() => F.validateFormat(e, team, "ffa", { formatos: con("ffa", { movimientos_prohibidos: [true] }) }), /entrada no válida/));
  ok("formato desconocido -> FormatoError con la lista de ids disponibles", !!lanza(() => F.validateFormat(e, team, "monotype"), /formato desconocido.*ffa, au, ubers, ou, uu/));
  ok("dificultad inventada en el formato -> FormatoError (el WASM no avisaría)", !!lanza(() => F.validateFormat(e, team, "ffa", { formatos: con("ffa", { dificultad_motor: "foo" }) }), /dificultad_motor debe ser/));
  ok("FFA marcado con cláusulas pero IA 'dificil' -> FormatoError (combinación imposible)", !!lanza(() => F.validateFormat(e, team, "ffa", { formatos: con("ffa", { usa_clausulas_smogon: true }) }), /con cláusulas de Smogon la dificultad/));

  // ---------------- errores del WASM que se citan con Pokémon y campo exactos
  const caso = (nombre, equipo, id, pokemon, campo, patron, origen = "wasm") => {
    const x = F.validateFormat(e, equipo, id), c = x.errores.find(y => y.pokemon === pokemon && y.campo === campo);
    ok(nombre, !!c && c.origen === origen && patron.test(c.mensaje), JSON.stringify(x.errores));
  };
  caso("Species Clause (OU): dos Mew -> Pokémon 2 (el repetido), campo species, mensaje del WASM", [mk("Mew"), mk("Mew")], "ou", 2, "species", /^Species Clause: especie repetida \(Pokémon 1 y 2\)$/);
  ok("Species Clause no aplica en FFA", F.validateFormat(e, [mk("Mew"), mk("Mew")], "ffa").ok === true);
  caso("objeto prohibido por el WASM (Inc.Suave) -> campo item", [mk("Mew"), mk("Eevee", { item: e.find("items", "Inc.Suave").id })], "uu", 2, "item", /objeto prohibido por Smogon/);
  const velo = [...e.byId.species.values()].find(s => s.abilities.includes(e.find("abilities", "Velo Arena").id));
  caso("habilidad prohibida por el WASM (Velo Arena) -> campo abilitySlot", [mk("Mew"), mk("Mew", { species: velo.id, abilitySlot: velo.abilities.indexOf(e.find("abilities", "Velo Arena").id) })], "au", 2, "abilitySlot", /habilidad prohibida por Smogon/);
  caso("nivel 151 -> campo level (también en FFA)", [mk("Mew", { level: 151 })], "ffa", 1, "level", /nivel fuera de rango/);
  caso("EVs > 510 -> campo evs", [mk("Mew"), mk("Mew", { species: e.find("species", "Eevee").id, evs: { ...EV0, hp: 252, atk: 252, def: 7 } })], "ffa", 2, "evs", /los EV suman más de 510/);
  caso("IV 32 -> campo ivs", [mk("Mew", { ivs: { ...IV, hp: 32 } })], "ffa", 1, "ivs", /IV fuera de rango/);
  caso("especie fuera de rango -> campo species", [mk("Mew", { species: 99999 })], "ffa", 1, "species", /especie fuera de rango/);
  caso("objeto inexistente -> el campo se precisa como item", [mk("Mew", { item: 99999 })], "ffa", 1, "item", /objeto, habilidad o naturaleza no válidos/);
  caso("slot de habilidad 3 -> el campo se precisa como abilitySlot", [mk("Mew", { abilitySlot: 3 })], "ffa", 1, "abilitySlot", /objeto, habilidad o naturaleza no válidos/);
  caso("naturaleza 30 -> el campo se precisa como nature", [mk("Mew", { nature: 30 })], "ffa", 1, "nature", /objeto, habilidad o naturaleza no válidos/);
  caso("movimiento fuera de catálogo -> campo moves", [mk("Mew", { moves: [99999, 0, 0, 0] })], "ffa", 1, "moves", /movimiento fuera de rango/);
  caso("mote de más de 39 bytes (excepción del puente) -> campo nickname, origen puente", [mk("Mew"), mk("Eevee", { nickname: "x".repeat(40) })], "ffa", 2, "nickname", /Mote demasiado largo/, "puente");
  caso("equipo de 7 -> pokemon null, campo equipo", Array.from({ length: 7 }, (_, i) => mk([..."Mew,Eevee,Snorlax,Gengar,Alakazam,Machamp,Gyarados".split(",")][i])), "ffa", null, "equipo", /el equipo debe tener entre 1 y 6/);
  r = F.validateFormat(e, [], "ou");
  ok("equipo vacío -> error de equipo", r.ok === false && r.errores[0].campo === "equipo");
  // Equipo con un error distinto en cada Pokémon: nivel 0 (1), Hipnosis (2) y Mew repetido (3). Esperado calculado a mano.
  const multiples = F.validateFormat(e, [mk("Mew", { level: 0 }), mk("Eevee", { moves: [hip, 0, 0, 0] }), mk("Mew")], "ou");
  const vista = multiples.errores.map(x => [x.pokemon, x.campo, x.origen, x.mensaje]);
  ok("varios errores a la vez: nivel del 1, Hipnosis del 2 y Mew repetido (3), los tres citados aunque el WASM devuelve uno por llamada",
     JSON.stringify(vista) === JSON.stringify([[1, "level", "wasm", "Pokémon 1: nivel fuera de rango (1-150)"], [2, "moves[0]", "wasm", "Pokémon 2: movimiento 1 prohibido por Smogon"],
       [3, "species", "wasm", "Species Clause: especie repetida (Pokémon 1 y 3)"]]), JSON.stringify(vista));
  const sinSolape = F.validateFormat(e, [mk("Mew"), mk("Mew")], "ou");
  ok("la cláusula aislada no duplica el error cuando ya sale sola", sinSolape.errores.length === 1 && sinSolape.errores[0].pokemon === 2, JSON.stringify(sinSolape.errores));
  const velo2 = [...e.byId.species.values()].find(s => s.abilities[0] === e.find("abilities", "Velo Arena").id);
  const conVelo = F.validateFormat(e, [mk("Mew", { moves: [hip, 0, 0, 0] }), mk("Mew", { species: velo2.id })], "ou");
  ok("una especie cuyo slot 0 está prohibido no rompe la detección: se reportan los errores individuales y no se inventa una cláusula",
     conVelo.errores.every(x => x.campo !== "species") && conVelo.errores.length >= 2, JSON.stringify(conVelo.errores));
  const n = res.filter(Boolean).length; console.log(`\n${n}/${res.length} OK`); process.exit(n === res.length ? 0 : 1);
})().catch(x => { console.error(x); process.exit(1); });
