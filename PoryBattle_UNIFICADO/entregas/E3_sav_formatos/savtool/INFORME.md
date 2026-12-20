# INFORME — Parte A: lector de .sav (`savtool`)

## Resumen
`savtool.py` lee el `.sav` de TRE ES 3.1 completo (equipo, cajas y estructuras extra) y exporta cada Pokémon como **spec del simulador**, con el origen de la naturaleza, la habilidad y el nivel. Se probó con los dos `.sav` disponibles y contra la **ROM real** (`PkmnTeamRocket.gba`, SHA-1 verificado `32d9e438ab791a0477fffe9f1cca750cab5a4a80`; prueba de arranque `11/11 OK`).

| | `.sav` 1 (final de juego, contador 92) | `.sav` 2 (`team-rocket (3)`, contador 213) |
|---|---|---|
| Equipo | 6 | 6 |
| Cajas (de 17×30 = 510 slots) | 89 válidos, 419 vacíos | 131 válidos, 377 vacíos |
| Extras fuera del equipo y las cajas | 2 (Aerodactyl-P, Spectrier) | 1 (Spectrier) |
| No exportables, explicados | 2 (un huevo, un Lugia con EVs > 510) | 2 (los mismos) |
| **Exportables como spec** | **97** | **138** |
| Pasan `engine.validate(equipo, "normal")` por lotes de 6 | 97/97 | 138/138 |

Entre los dos hay 146 Pokémon distintos (misma personalidad + id de entrenador cuenta como el mismo). Observación sin explicar: en el `.sav` 2 hay un Mew con la misma personalidad en dos slots de la caja 16 (5 y 21) con specs distintos; `savtool` exporta ambos.

## Hallazgos que corrigen lo que había (importante)
1. **Cada sector aporta 0xFF4 (4084) bytes de datos, no 0xF80.** El checksum de cada sector cubre esos 0xFF4 bytes (con 0xF80 no cuadra: prueba en `tests/test_savtool.py`). La skill `tre-sav` decía 0xF80; con ese tamaño los Pokémon de caja se parten en el límite de sector (el slot 51 del PC, caja 2 slot 21, ocupa justo los últimos 80 bytes del sector 5 y el siguiente empieza en el sector 6). La skill hablaba de ~88 candidatos; con el tamaño correcto el `.sav` 1 tiene 89 en cajas más 2 extras.
2. **`sav_reader.py` tiene la tabla `ORD` de subestructuras con 4 entradas cambiadas** (3↔4 y 9↔10, o sea personalidad % 24 ∈ {3, 4, 9, 10}). La tabla correcta es `sSubstructOffsets` de la ROM (0x08975588), **comprobada byte a byte**. Con la tabla vieja, 2 de los 12 Pokémon del equipo (Zapdos y Quaquaval en el `.sav` 2) se leían mal (Zapdos como "Treecko"; en ambos ninguna naturaleza reproducía los stats guardados) y un Pokémon de caja salía con especie 0 ("Super Cree"). En el `.sav` 1 no afectaba al equipo por casualidad. `savtool` usa la tabla de la ROM.
3. **Campos más estrechos que en vainilla** (de la `Substruct` de TRE): especie 11 bits (+5 de tera), objeto 11 bits, experiencia 24 bits, movimientos 11 bits; el apodo es de 12 caracteres (10 de la cabecera + 1 en la experiencia + 1 en el campo de bola).
4. **Las cajas son 17 de 30, desde el sector id 5** (`currentBox` u32 + 510×80 bytes contiguos entre sectores). Los sectores físicos 28–31 no pertenecen al guardado (uno con id 48388 y contador 0, uno en blanco y dos borrados con 0xFF); se ignoran. El orden físico de los sectores 0–27 está rotado, por eso se reconstruye por id.

## Naturaleza: **verificada**
Fórmula: `naturaleza = (personalidad % 25) XOR modificador`, con `modificador = byte 0x12 >> 3` (los 5 bits altos del byte de idioma; los 3 bajos son el idioma, 7 = español).

Evidencia:
- **12/12 Pokémon del equipo** reproducen exactamente los stats que guardó el juego (nivel, IV, EV y esta naturaleza), tanto en Python como **llevándolos a la ROM y leyendo sus stats en RAM** (`test_rom_equipo.js`).
- **Dos casos de menta** en el equipo donde la personalidad NO da la naturaleza real: Ho-Oh (personalidad Pícara = 4, modificador 18, real Grosera = 4 XOR 18 = 22) y Milotic (14 XOR 26 = 20, Serena). Con **suma** en vez de XOR no cuadra (Milotic daría 15), por eso se descartó.
- **31 Pokémon con modificador ≠ 0**: todos dan una naturaleza válida (0–24). Si la fórmula fuera falsa, eso ocurriría por azar con probabilidad ≈ 0,0006 (simulado).
- El **codificador de la ROM** (`tre_pokemon.py`, validado contra `bridge.c`) escribe `modificador = (pid % 25) ^ naturaleza`, el mismo campo.
- **Cuatro Pokémon cambian de modificador entre los dos `.sav`** (misma personalidad e id de entrenador; en el `.sav` 1 están en el equipo y en el 2 en la caja 16): Mew Fuerte→Modesta, Magmortar-Y Modesta→Miedosa, Crobat-& Modesta→Alegre, Ho-Oh Grosera→Cauta. Es lo esperable si se les aplicó una menta entre ambas partidas y los nuevos valores son competitivamente razonables (Miedosa y Alegre dan velocidad). Es una señal a favor, no una prueba.
- `origen.naturaleza = "verificado"` en todos. Para los del equipo además `contraste_stats: coincide`; para los de caja `no_disponible` (el box mon no guarda stats), pero se lee con la misma fórmula verificada.

## Habilidad: **verificada en lo que se puede medir**
El slot está en los **bits 29–30 de la última palabra de la subestructura M** (el campo que en vainilla son las cintas). Valores: 0, 1 o 2 (nunca 3 en 146 Pokémon).

Evidencia:
- **La ROM lo lee así** (`test_rom_habilidad.js`, 22/22): para Dun, Ho-Oh y otros, `abilitySlot` 0/1/2 → la habilidad que la ROM carga en combate es `catálogo[slot]`. Esa estructura escrita en RAM se decodifica con `savtool` y devuelve el mismo slot (12/12 en `test_rom_equipo.js`).
- **Slot vacío → la ROM usa el slot 0** (medido: Caterpie slot 1 → Polvo Escudo; Pupitar slot 2 → Mudar, no Chorro Arena; Kyogre → Llovizna). `savtool` exporta el slot **efectivo** y lo anota (`vacio_cae_al_0`). Hay 12 Pokémon de este tipo.
- Mew con slot 2 es Impostor (en combate copia la habilidad del rival; se comprobó contra Blissey: "Cura Natural").
- `origen.habilidad = "verificado"`.

**Lo que no puedo probar con estos archivos.** No hay una verdad externa del juego (una captura de la pantalla de resumen) que confirme qué habilidad *muestra* el juego en un Pokémon concreto del `.sav`. La evidencia es que la ROM interpreta esos bits como slot y que el `.sav` guarda la misma estructura. Algunas lecturas son llamativas competitivamente (Mew Impostor con Amnesia/Maquinación, Solgaleo Absorbefuego). **Dato adicional que lo cierra del todo, opcional:** una captura de la pantalla de resumen de **Mew** (¿Impostor?), **Solgaleo** (¿Absorbefuego?) y **Ho-Oh** (¿Regeneración?). El slot de las lecturas de `equipo_final_sav.json` era siempre 0 (marcador de posición); las nuevas lecturas están en `salida/equipo_final_sav_corregido.json`.

## Nivel
Equipo: byte de nivel (0x54), que coincide con el que da la experiencia. Cajas: por experiencia con la regla de la ROM (`GetLevelFromBoxMonExp`: sube mientras `tabla[nivel] <= exp`, tope 150). Las 6 tablas de `experience.json` son **idénticas a `gExperienceTables` de la ROM** (0x08A2A84C). Los niveles de caja van de 5 a 150.

## Resto de campos
Género por la regla del juego (`(pid & 0xFF) < proporción` → hembra), **contrastada con las personalidades que genera la ROM** (18/18, incluido el borde 126/127). Shiny = modificador del byte 0x1E bit 14 o valor natural < 8. IVs y EVs del formato estándar. Amistad y `ppBonuses` de la subestructura G. Apodo solo si difiere del nombre de la especie.

## Candidatos extra y no exportables (todos explicados)
Un escaneo **independiente** (cualquier posición alineada a 4 bytes, checksum válido y especie del catálogo) halla 99 candidatos en el `.sav` 1 (97 exportables + 2 no válidos) y 140 en el `.sav` 2 (138 + 2): todos están exportados o explicados, y no se exporta nada que no sea un candidato.
- **Huevo** (ambos `.sav`, caja 3 slot 3): "Kurusu", idioma japonés, bandera `isEgg` del byte 0x13. No tiene `spec`.
- **Lugia** (caja 16, misma personalidad en ambos): EVs def 252, spe 10, spd 252 y HP 125 (`.sav` 1, total 639) o 0 (`.sav` 2, total 514). Lectura confirmada con el bloque crudo: **el juego guardó más de 510 EVs**. El simulador lo rechaza ("los EV suman más de 510"), igual que `savtool`; con los EVs recortados a 510 pasa. Va en `no_validos` con su `spec` para corregirlo a mano.
- **Aerodactyl-P "Condor Pas"** (solo `.sav` 1, sector id 16, offset 840, 80 bytes, nivel 150) y **Spectrier** (ambos, sector id 19, offset 968, 100 bytes en formato de equipo, nivel 130): son Pokémon válidos **fuera de la rejilla de cajas**. Se exportan como `ubicacion.tipo: "extra"` con la nota **"ubicación no identificada (¿guardería u otra estructura?): NO VERIFICADO"**. No sé qué estructura del juego son.

## Qué NO está verificado (lista honesta)
- Qué son los sectores id 15–27 (casi todos vacíos) y las estructuras de los dos Pokémon extra.
- El tipo Tera (5 bits de la especie) se guarda en `meta.tera` pero no se usa ni se contrastó.
- El umbral de shiny natural (se usa < 8 de vainilla; `SHINY_ODDS` de TRE no está comprobado). Solo afecta al campo `shiny`, que es cosmético.
- La habilidad mostrada por el juego (ver arriba) y los apodos con caracteres fuera del charmap (se muestran como `{xx}`).
- Los bits altos del objeto (5 bits): valen 0 en todos los Pokémon leídos; si alguno fuese distinto `savtool` lo avisa.

## Corrección propuesta para la skill `tre-sav` y `sav_reader.py`
1. Tamaño de datos por sector: 0xFF4 (no 0xF80); checksum sobre 0xFF4.
2. Tabla de orden de subestructuras: la de la ROM (`GAEM GAME GEAM GEMA GMAE GMEA AGEM AGME AEGM AEMG AMGE AMEG EGAM EGMA EAGM EAMG EMGA EMAG MGAE MGEA MAGE MAEG MEGA MEAG`).
3. Naturaleza = `(pid%25) XOR (byte0x12>>3)`; slot de habilidad = bits 29–30 de M+8; slot vacío → 0.
4. Cajas: 17×30 desde el sector id 5, no solo "~88 candidatos desde 19844". Extra: huevos por la bandera 0x13 bit 2.
5. No tocar el `sav_reader.py` original: `savtool.py` es la versión corregida.

## Cómo ejecutar
```
TRE_SIM=/ruta/kit/simulador-tre/ TRE_ROM=/ruta/PkmnTeamRocket.gba ./run_all.sh
python3 savtool.py archivo.sav --catalogos $TRE_SIM/out/catalogos --tabla            # tabla legible
python3 savtool.py archivo.sav --catalogos ... --json salida.json --specs specs.json  # '-' = salida estándar
```
Pruebas (sin ROM salvo las marcadas): `tests/test_savtool.py` (64 comprobaciones; 8 contra la ROM si hay `TRE_ROM`), `tests/test_validate.js` (ROM), `tests/test_rom_equipo.js` (ROM, 24), `tests/test_rom_habilidad.js` (ROM, 22), `tests/test_rom_genero.js` (ROM, 18).
