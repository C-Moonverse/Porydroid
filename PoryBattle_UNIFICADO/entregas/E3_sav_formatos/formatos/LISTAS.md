# Cómo rellenar las listas de los formatos

Las listas de `formatos.json` están **vacías a propósito**: este archivo no trae ningún ban inventado. Quien decide qué se prohíbe en AU, Ubers, OU, UU y FFA es la persona dueña del proyecto.

## Qué hay en cada formato

| campo | para qué sirve |
|---|---|
| `especies_prohibidas` | especies que no pueden estar en el equipo |
| `especies_permitidas` | `null` = cualquiera; una lista = **solo** esas |
| `habilidades_prohibidas` | se compara con la habilidad efectiva del Pokémon (la del slot que lleva) |
| `objetos_prohibidos` | objeto que lleva el Pokémon |
| `movimientos_prohibidos` | cualquiera de sus 4 movimientos |
| `usa_clausulas_smogon` / `dificultad_motor` | **no se tocan** (ver más abajo) |

## Cómo escribir una entrada (tres formas)

1. **Id** (lo más seguro): `1659`. Los ids son los internos de la ROM, no el número de Pokédex.
2. **Nombre exacto del catálogo** (sin distinguir mayúsculas ni tildes): `"Solgaleo"`, `"regeneracion"`.
3. **Todas las formas con ese nombre**: `{"nombre": "Charizard", "todos": true}`.

**Cuidado con los nombres repetidos.** 810 de los 1.679 ids de especie comparten nombre con otra forma (megas, Gigantamax, variantes). Por ejemplo `Crobat-&` son dos especies distintas (ids 1659 y 1660) y `Crobat` a secas también (169 y 1671). Si escribes un nombre ambiguo, el validador **no adivina**: lanza un error con los ids, el BST, si es mega y sus habilidades, para que elijas. Para buscar ids:

```
TRE_ROM=/ruta/PkmnTeamRocket.gba TRE_SIM=/ruta/kit/simulador-tre/ node buscar.js especie crobat
TRE_ROM=... TRE_SIM=... node buscar.js movimiento hipnosis      # también: habilidad, objeto
```

Un nombre o id que no existe también es un error (nunca se ignora en silencio).

## Ejemplo (SOLO ILUSTRATIVO: no es un ban real ni una propuesta)

```json
{ "id": "ou", "nombre": "OU", "usa_clausulas_smogon": true,
  "especies_prohibidas": [791, 1659],
  "habilidades_prohibidas": ["Regeneración"],
  "objetos_prohibidos": [],
  "movimientos_prohibidos": ["Maquinación"],
  "...": "el resto igual" }
```

## Qué ya prohíbe el WASM (no hace falta repetirlo)

Con `usa_clausulas_smogon: true` el motor aplica las cláusulas de Smogon Gen 9 OU. Medido con la ROM, prohíben:

- **15 movimientos:** Acupresión, Autonomía, Beso Amoroso, Bostezo, Brecha Negra, Canto, Doble Equipo, Espora, Homenaje Póstumo, Hipnosis, Reducción, Relevo, Silbato, Somnífero, Teraexplosión.
- **5 objetos:** Colm.Agudo, Inc.Suave, Polvo Brillo (dos ids), Roca del Rey.
- **5 habilidades:** Velo Arena, Manto Níveo, Trampa Arena, Sombratrampa, Veleta.
- **Especie repetida** en el equipo (Species Clause).
- No prohíbe **ninguna especie**.

Una prueba (`tests/test_formatos.js`) vuelve a medir esto en cada ejecución: si el WASM cambia, avisa.

## Lo que NO se puede configurar (límites del WASM)

- **Las cláusulas van atadas a la dificultad.** Solo `competitivo` (y `imposible`) las aplican. Por eso AU, Ubers, OU y UU usan `competitivo`, y **FFA usa `dificil`**.
- **FFA con la IA competitiva es imposible**: esa IA exige las cláusulas, así que un equipo con Hipnosis o especies repetidas solo puede jugarse con la IA `dificil`.
- **Cláusulas distintas por formato es imposible**: el WASM solo trae las de OU. AU, Ubers y UU se diferencian de OU únicamente por sus listas.
- El validador comprueba que `usa_clausulas_smogon` y `dificultad_motor` sean coherentes; el WASM aceptaría cualquier dificultad inventada sin avisar.

## Cómo comprobar tus listas

```
TRE_ROM=... TRE_SIM=... node tests/test_formatos.js
```

y, para un equipo concreto:

```js
const { validateFormat } = require("./formatos.js");
validateFormat(engine, team, "ou")
// -> { ok: false, formato: "ou", dificultad_motor: "competitivo", usa_clausulas_smogon: true,
//      errores: [ { pokemon: 5, campo: "moves[3]", mensaje: "Pokémon 5: movimiento 4 prohibido por Smogon", origen: "wasm", especie: "Crobat-&" } ] }
```

`pokemon` empieza en 1 (igual que los mensajes del WASM) y los índices dentro de `campo` empiezan en 0 (`moves[3]` = movimiento 4). `origen` es `wasm` (lo dice el motor), `lista` (lo dice una lista de este formato) o `puente` (excepción del puente JS, p. ej. mote demasiado largo).
