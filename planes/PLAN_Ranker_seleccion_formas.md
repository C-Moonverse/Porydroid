# Plan — corregir la selección de formas en Ranker-X

## Falla que sigue abierta

La actualización pendiente todavía muestra una barra horizontal de formas
(`rk-form-bar`) tanto en el modo individual como en el editor de equipo.
Eso contradice el comportamiento solicitado: seleccionar el Pokémon mediante
la barra/buscador principal, sin una segunda barra ni un botón de formas.

La implementación actual ya tiene el buscador y el editor de equipo, pero
conserva `rkFormBarHtml`, `rankerSelectForm` y
`rankerTeamSelectForm`. El servidor quedó levantado en el puerto 8765 para
comprobar la actualización.

## Resultado esperado

- Individual: solo una búsqueda/selección de Pokémon, igual que el patrón
  usado por Análisis individual y Team Builder.
- Equipo: cada slot conserva el mismo patrón de búsqueda/selección.
- No debe aparecer una barra horizontal de Base/Megas/Alternativas.
- No debe aparecer un botón separado para elegir formas.
- Si el usuario selecciona una forma completa (`Mega Charizard X`,
  `Ursaluna Luna Carmesí`, etc.), el nombre completo se conserva como especie.
- Si el usuario elige una megapiedra, el objeto queda fijado a la piedra
  correspondiente y la forma Mega se conserva.
- Si cambia a una forma no Mega, el objeto fijo se libera.
- Los PDFs siguen usando el sprite correcto de la forma seleccionada.

## Trabajo

1. Eliminar del HTML individual el contenedor `rk-form-bar` y el
   `input hidden` asociado.
2. Eliminar del editor de equipo el contenedor `rk-team-form-bar`.
3. Retirar los estilos de `.rk-form-bar`, `.rk-form-group` y sus estados.
4. Retirar `rkFormBarHtml`, `rankerRenderFormBar`,
   `rankerSelectForm` y `rankerTeamSelectForm`.
5. Mantener `rankerCur.form` como estado interno, pero cargarlo únicamente
   desde el nombre completo seleccionado por el buscador.
6. Mantener `rankerApplyMegaItemLock` y `rankerTeamApplyMegaItemLock`.
   El cambio de objeto debe resolver la Mega por la piedra, sin crear una
   barra de formas.
7. Ajustar `rankerTeamLoadSpecies` para que el nombre completo seleccionado
   quede en `m.form` y `m.species` conserve la especie base.
8. Ajustar `rankerTeamSet` para enviar `species` con el nombre completo y
   `form` vacío, igual que el contrato actual.
9. Conservar `form_options` en el backend solo si se usa por otra superficie;
   si queda sin consumidores, eliminarlo para evitar código muerto.
10. Revisar el navegador en el puerto 8765:
    - búsqueda individual;
    - selección de Mega;
    - fijado/liberado de megapiedra;
    - selección de un slot de equipo;
    - selección de forma completa;
    - ausencia de barra/botón de formas.

## Validación

- `python3 tests/test_pdf.py`
- `python3 tests/test_rutas.py`
- `node` para validar la sintaxis del JavaScript inline.
- `git diff --check`
- Prueba HTTP de `/api/tre/mon?name=Charizard`.
- Prueba manual de la UI en `http://127.0.0.1:8765/`.

## Criterio de finalización

La UI de Ranker no muestra ninguna barra de formas ni botón de formas.
La selección de Pokémon se realiza con el buscador principal y el contrato
continúa resolviendo formas completas y megapiedras correctamente.
