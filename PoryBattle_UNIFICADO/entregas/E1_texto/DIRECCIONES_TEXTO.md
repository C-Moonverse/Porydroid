# DIRECCIONES_TEXTO.md — dónde está el texto de batalla en la RAM

ROM: `PkmnTeamRocket.gba`, SHA-1 `32d9e438ab791a0477fffe9f1cca750cab5a4a80` (comprobado con `sha1sum` antes de usarla).
Emulador: `kit/simulador-tre/` (wasm), RAM leída con `host_read32` (lectura directa, sin efectos sobre el emulador).
Convención: **VERIFICADO** = hay una prueba o salida real que lo demuestra (se cita). **NO VERIFICADO** = visto o supuesto, sin prueba suficiente.
Los nombres que da el decompilado de Emerald (p. ej. `gDisplayedStringBattle`) **no** se usan como dato: TRE puede diferir y no se ha comprobado.

## Resumen

| Dirección | Qué es | Estado |
|---|---|---|
| `0x02000738` | Búfer de la cadena que el juego está mostrando (terminada en `0xFF`) | **VERIFICADO** |
| `0x03002EA8` y `0x03002EAC` | Punteros de controlador de los combatientes 0 (jugador) y 1 (rival) | Dirección del conductor (`AD.ctrl`); el `+4` **VERIFICADO** |
| valor `0x08057459` en esos punteros | "Se está escribiendo un mensaje en el recuadro" | Valor **VERIFICADO**; nombre de la función **NO VERIFICADO** |
| `0x02000704` | Nombre del último movimiento usado | **VERIFICADO** |
| `0x02039378`, `0x020395D0` | Apodo/nombre dentro de las estructuras de equipo rival y jugador | **VERIFICADO** por coincidencia con el conductor |
| `0x0200058E`, `0x020005F6`, `0x0201D456`, `0x0201D656`, `0x0203E038` | Otras copias de nombres de Pokémon | **NO VERIFICADO** (qué son) |
| Estado de la impresora de texto / ventana del mensaje | — | **NO LOCALIZADO** (no hizo falta: ver la señal `0x08057459`) |
| Tamaño real del búfer `0x02000738` | — | **NO VERIFICADO** (se leen hasta 256 bytes; el mayor mensaje visto ocupa 56) |

## 1. `0x02000738` — búfer del texto mostrado

**Contenido.** Una cadena en la codificación del juego, terminada en `0xFF`. Es **un solo búfer compartido**: durante un turno pasa
por él todo lo que se escribe en pantalla, no solo los mensajes de combate:

| Qué hay en el búfer | Ejemplo real | ¿Es un mensaje de combate? |
|---|---|---|
| Aviso del menú de acción | `¿Qué debería hacer{FE}Mew?` | no |
| Panel del movimiento | `TIPO/{FC 06 07}Psíquico` | no |
| Nombres y PP del menú de movimientos | `Salpicadura`, `PP`, `34/35` | no |
| Nombre de la caja de vida al entrar un Pokémon | `Machamp♂`, `Arcanine♂`, `Mew` | no |
| Mensajes de combate | `¡Mew usó{FE}Psíquico!`, `¡Es muy eficaz!` | **sí** |

Por eso **no basta con mirar el búfer ni la fase**: ver "Cómo se separa un mensaje" más abajo.

**Cómo se encontró** (`exploracion/e02_buscar_cadena.js`). Se eligió un movimiento (Mew, Psíquico) y se buscó en EWRAM+IWRAM,
cada 6 frames, la cadena codificada `¡Mew usó` (`text.encode`) con un `find` propio por palabras de 32 bits:

```
patrón: 52 c7 d9 eb 00 e9 e7 23
frame 1080 (+0): 1 aciertos
  0x2000738  52 c7 d9 eb 00 e9 e7 23 fe ca e7 6f e5 e9 dd d7 e3 ab ff ff ff ff ...
     decodificado: "¡Mew usó{fe}Psíquico!"
```

Un único acierto en toda la RAM, y se mantuvo estable durante los 240 frames siguientes.

**Cómo se verificó.**
1. *Cambia con cada mensaje y solo ahí* (`e03_turno_completo.js`, un turno Mew–Machamp, muestreo con los hooks; se ejecutó ANTES de descubrir el problema del reloj, así que los frames exactos y qué mensajes salen varían de un proceso a otro; lo que no varía es que todo pasa por esta dirección):
   `f1008 "¿Qué debería hacer{fe}Mew?"` → `f1032 "TIPO/{fc}ÉÊPsíquico"` → `f1080 "¡Mew usó{fe}Psíquico!"` → `f1448 "¡Es muy eficaz!"` →
   `f1608 "¡DEF.~ESP. de Machamp~enemigo{fe}bajó!"` → `f1720 "¡Machamp~enemigo usó{fe}Terremoto!"` → `f2074 "¿Qué debería hacer{fe}Mew?"`.
2. *Coincide con la pantalla*: 57 recortes del recuadro de texto (`capturas/hoja_A..C.png`) y 48 de una partida de 12 turnos
   (`capturas/hoja_D1/D2.png`), comparados a ojo con el texto capturado; ver `INFORME.md`.
3. *Coincide con una lectura cuadro a cuadro* en 24 turnos y 93 mensajes (0 perdidos, 0 sobrantes): `tests/test_text.js`.

**Códigos de control que aparecen** (se decodifican en `battle_text.js`):

| Byte(s) | Significado | Estado |
|---|---|---|
| `0xFF` | fin de cadena | VERIFICADO |
| `0xFE` | salto de línea dentro del recuadro (`¡Mew usó` / `Psíquico!` en dos líneas en pantalla) | VERIFICADO (captura `hoja_A`) |
| `0x39` | el charmap lo llama `~`; es el espacio que el juego usa dentro de nombres de varias palabras y **en pantalla se dibuja como un espacio** (`¡Machamp enemigo usó…`, `Pistola Agua`; bytes en `exploracion/e20_bytes_0x39.js`). Ningún nombre del catálogo contiene `~` | VERIFICADO (captura) |
| `0x53 0x54` | el par de casillas del logo `PK` `MN` (`PKMN = 53 54` en el charmap); en pantalla se ve el logo, no los katakana `ウエ` que daría una decodificación genérica | VERIFICADO (captura) |
| `0xFB` | fin de página: aparece al final de `¡X se debilitó!` y de la introducción | VERIFICADO que existe; en medio de un texto separaría dos páginas (**NO VERIFICADO**: no se ha visto ninguno en medio) |
| `0xFC 0x06 0x07` | fuente estrecha (`FONT_NARROW` en el charmap); solo en el panel del movimiento | VERIFICADO |
| otros `0xFC xx` | el charmap documenta `01`,`02`,`03`,`08` y `0C` con 1 argumento y `04` con 3 (`charmap_es.txt` líneas 160 y 438-449). Que `07` y `09` no lleven argumento **no** lo dice el charmap: suposición | **NO VERIFICADO** en el búfer (no han aparecido). Un `FC` fuera de la tabla queda visible como `{fc:xx}` y se informa |
| `0xFA` | (desplazamiento de línea en Emerald) | **NO VERIFICADO** (no apareció; no se interpreta) |

## 2. `0x03002EA8` / `0x03002EAC` — punteros de controlador y la señal `0x08057459`

`0x03002EA8` es `AD.ctrl` del conductor (el controlador del jugador, ya conocido). `0x03002EAC` es el del rival: **VERIFICADO**,
porque durante los mensajes del rival (`¡Machamp enemigo usó Terremoto!`) es ese puntero el que vale `0x08057459` y el del jugador está en reposo.

Se registraron los cuatro punteros cada vez que cambiaba el búfer (`exploracion/e11_controladores.js`, reloj fijado; la lista junta líneas de dos de sus escenarios):

```
f300  ctrl=[57459,50c0d,57455,57455]  "¡A luchar contra … Debugger!{fb}"
f1240 ctrl=[52c3d,50c0d,57455,57455]  "Machamp♂"                       <- nombre de caja de vida
f1272 ctrl=[57459,50c0d,57455,57455]  "¡Ya vale, Mew! ¡Ven aquí!"
f1352 ctrl=[57459,50c0d,57455,57455]  "¡Adelante, Arcanine!"
f1432 ctrl=[57785,50c0d,57455,57455]  "Arcanine♂"                      <- nombre de caja de vida
f1610 ctrl=[57459,50c0d,57455,57455]  "¡Intimidación de Arcanine baja el Ataque de Machamp enemigo!"
f1816 ctrl=[52b95,57459,57455,57455]  "¡Machamp enemigo usó Terremoto!"   <- habla el RIVAL: 57459 está en el 2.º puntero
f2010 ctrl=[52c3d,50c0d,57455,57455]  "Solgaleo"                       <- nombre de caja de vida
```

| Valor del puntero | Visto cuando | Estado |
|---|---|---|
| `0x08057459` | se escribe un mensaje de combate (jugador o rival) | **VERIFICADO**. Nunca con un nombre de caja de vida, panel o aviso (ver `descartes` en `tests/test_text.js`) |
| `0x0805500D` | pantalla de acción (`phase()==="action"`) | lo usa el conductor |
| `0x08052B95` | reposo/espera (el más frecuente) | visto; semántica NO VERIFICADO |
| `0x08052C3D` | al escribirse el nombre de caja de vida del rival | visto; semántica NO VERIFICADO |
| `0x08057785` (con `0x08057075` justo antes) | al escribirse el nombre de caja de vida del jugador | visto; semántica NO VERIFICADO |
| `0x08056605`, `0x08056D29`, `0x08056E49` | justo antes de algunos mensajes (efectividad, KO…) | visto; semántica NO VERIFICADO |
| `0x08050C0D` (2.º), `0x08057455` (3.º y 4.º) | reposo de los otros controladores | visto |

**Hipótesis, NO VERIFICADA:** `0x08057459` sería la función "esperar a que termine de escribirse el texto". Lo que sí está probado
es su comportamiento: está activo mientras se escribe cada mensaje y se apaga al terminar (las capturas se toman en el frame en que
se apaga y muestran el texto completo en el recuadro).

## 3. `0x02000704` — nombre del último movimiento usado

Se buscó `Psíquico` codificado tras usarlo y luego se usó `Rayo Hielo` (`exploracion/e16_buffers_nombres.js`):

```
tras usar Psíquico: 0x2000704 «Psíquico»
tras usar Rayo Hielo, pasan a «Rayo Hielo»: 0x2000704
siguen con «Psíquico» (catálogo/lista de movimientos del Pokémon): ninguna
```

Una sola dirección con el nombre, y cambia con el movimiento: **VERIFICADO** como búfer del nombre del último movimiento.
No se comprobó si lo escribe también el movimiento del rival (**NO VERIFICADO**). `battle_text.js` no lo usa: el nombre ya viene
dentro de la cadena de `0x02000738`.

## 4. `0x02039378` y `0x020395D0` — apodos en las estructuras de equipo

El conductor da `enemyParty=0x02039370` y `playerParty=0x020395C8` (`AD`, salida de `exploracion/e19_datos_finales.js`).
Los nombres de `Blissey` (rival) y `Mew` (jugador) aparecen en `0x02039378` y `0x020395D0`: exactamente `+8` en cada estructura
(el apodo). **VERIFICADO** por coincidencia con las direcciones del conductor; no se usan en el módulo.

## 5. Otras copias del nombre — NO VERIFICADO

`find` halló `Blissey` y `Mew` también en `0x020005F6`, `0x0200058E`, `0x0201D656`, `0x0201D456` y `0x0203E038`. No se ha identificado
qué estructura es cada una ni si cambian al cambiar el combatiente. No se usan.

## 6. Cómo se separa un mensaje de combate de lo demás

`0x02000738` solo dice QUÉ texto hay, no si es un mensaje. `attachTextLog` acepta una cadena como mensaje si, **mientras esa cadena
está en el búfer**, el puntero `0x03002EA8` o `0x03002EAC` vale `0x08057459`, y además la fase es `busy` y la cadena no es el texto
viejo del menú. Se probó que la **fase por sí sola no basta**: en transiciones, el aviso `¿Qué debería hacer Mew?` y el panel
`TIPO/…` aparecen mientras `phase()` aún es `busy` (lo muestran las cadenas "sin señal" que descartó el sondeo cuadro a cuadro en `exploracion/e13_partida_larga.js`: `"¿Qué debería hacer Mew?"`, `"TIPO/Psíquico"`, `"Mew"`, `"Machamp♂"`; y `"Salpicadura"`, `"PP"`, `"34/35"` en las partidas largas de `tests/test_text.js`, que comprueba que todo lo descartado es de esa clase).

## 7. Reproducir

```
TRE_ROM=/ruta/PkmnTeamRocket.gba TRE_SIM=/ruta/kit/simulador-tre/ node exploracion/e02_buscar_cadena.js   # hallar 0x02000738
TRE_ROM=... node exploracion/e03_turno_completo.js 0                                                   # línea de tiempo del búfer
TRE_ROM=... node exploracion/e11_controladores.js                                                      # punteros de controlador
TRE_ROM=... node exploracion/e16_buffers_nombres.js                                                    # nombre del movimiento
```

Nota: sin la corrección del reloj (ver `INFORME.md`, H1) los frames y algunos mensajes cambian de un proceso a otro.
Las direcciones y los textos no, pero un turno concreto sí puede diferir si no se usa `crearReproducible`.
