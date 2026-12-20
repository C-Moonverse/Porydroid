# Decisiones (dueño del proyecto y arquitectura)

## Producto
- PoryBattle será un **plugin instalable de Porydroid** para el servidor oficial de TRE; activa el módulo de Maestro-& y el simulador. Flujo: cargar la última ROM → elegir rival (entrenador del juego o personalizado con equipo y set propios) → configurar el equipo propio → elegir nivel de IA. Borrador completo en `docs/presentacion/` y en `docs/DECISIONES_instancias.md`.
- **4 dificultades**: Fácil, Normal, Difícil y Competitivo. Competitivo es una dificultad con **subcategorías**: AU, Ubers, OU y UU; FFA queda fuera o fusionado con AU (`docs/presentacion/tabla_formatos_competitivo.jpg`).
- **Mochila bloqueada en todas las dificultades.**
- Los **EVs > 510 son válidos por diseño** (Pokémon sacados del modo debug; los rivales difíciles pueden tener 252 en cada stat). El Lugia del `.sav` de ejemplo no es un error.
- **Spoilers**: fuera de toda lista de uso y de acceso. **No obtenibles / Coming Soon**: no se pueden usar en la mayoría de modos y dificultades; solo en FFA/AU (su fusión). El resto de Pokémon se consideran medianamente usables, con la justificación de que es un simulador de combate.
- Se cree que todos los movimientos de KO directo (OHKO) fueron eliminados de TRE.
- **EXP**: el simulador se juega con la ganancia de experiencia bloqueada, como a nivel 100/150.
- Objetos equipados: usables en el simulador mezclando los del modo debug de la ROM, donde eran modificables.
- Velocidad: acelerar lo posible.
- **Esquema de eventos v1: debe ampliarse** (cambio, curación, KO, movimiento del rival, objetivo en dobles).
- Gerente-Z y Maestro-& se ignoran por ahora; después se compila todo y se reparan enlaces y rutas.
- Plataforma sin decidir: portar a APK o usar un Codespace público de GitHub.

## Arquitectura
- **La ROM es el motor** (el juego resuelve daño, IA, habilidades, objetos y clima). El motor Python queda de respaldo.
- Modo por turnos; la velocidad de emulación no es crítica para jugar.
- Reproducibilidad: un log = specs + acciones + semilla (frames de espera iniciales) con el reloj del sistema congelado.
- Todo lo no soportado se **rechaza con error explícito**, no se ignora.
- Cada instancia trabaja en su carpeta; el conductor y el simulador están congelados y se amplían por hooks.
