---
name: tre-emulador
description: Cómo conducir, inspeccionar y depurar el combate real de Pokémon TRE en el emulador WASM (RomBattle). Úsala cuando haya que leer RAM, buscar texto o direcciones, tomar capturas, trazar fases del combate o probar acciones del jugador.
---
# Depurar el emulador de TRE
1. Define `TRE_ROM` y `TRE_SIM`; crea el combate con `RomBattle.create` y `b.start(...)` (ver `CONTEXTO.md`).
2. **Ver la pantalla**: `require("tools/ram.js").screenshot(b, "x.png")` escribe un PNG (avanza 1 frame; no lo uses en pruebas de replay). Mira la imagen con la herramienta de visión: es la forma más rápida de saber en qué menú estás.
3. **Leer memoria**: `b.r8/r16/r32(addr)`, `dump(b, addr, len)`, `find(b, bytes)` (EWRAM 0x02000000–0x0203FFFF, IWRAM 0x03000000–0x03007FFF). Solo lectura.
4. **Buscar texto**: `text.encode("Blissey")` + `find` localiza cadenas en RAM; `text.decode` las lee (terminador 0xFF).
5. **Encontrar un campo desconocido**: volcar una región antes y después de un evento y `diff(a, b, base)`; repetir con un evento distinto y cruzar.
6. **Trazar fases**: imprime `b.r32(0x03002EA8)` (controlador) y `b.r32(0x03005CCC+4)` (callback2) cada pocos frames y toma una captura en cada cambio.
7. **No toques el calendario de teclas** de `driver.js`; para pruebas propias usa `b.press(K.A, 4, 26)` o los hooks `b.on("tick"|"step"|"applied", fn)`.
8. Marca como NO VERIFICADO todo lo que no hayas confirmado con una captura o un volcado.
9. **Reloj**: el juego lee la hora del sistema; sin congelar `Date.now` mientras corre el emulador, el mismo combate cambia entre procesos. `RomBattle` lo hace solo (`b.frozen(fn)` si necesitas llamar al emulador directamente).
