# Plan de trabajo — Ranker-X (análisis competitivo)

## Kit y alcance
- Kit: `Kit_Ranker` (plugins/ranker/ + núcleo base para importar + paquete de conocimiento vacío).
- Puede tocar: `plugins/ranker/`.
- No importa Analista-Y. Lo que necesite de él, por contrato.

## Concepto
Ranker-X es un analista experto del competitivo. Evalúa un Pokémon o un equipo con criterio propio y **explica** su evaluación: por qué un equipo es malo, qué le falta para ser competitivo, qué cobertura le conviene. No es una base de datos de sanciones ni de tiers.

## Estado de partida (verificado)
- `spreads.py` (roles, spreads, cobertura) copiado y con importaciones corregidas: 20 roles, importa bien.
- Paquete de conocimiento: vacío, con esquema. Regla: cada dato lleva valor, fuente y fecha. No se afirma nada que no esté ahí.
- Sin lógica de evaluación propia todavía.

## Tareas (en orden)
### R1. Esquema de evaluación
- Definir qué es una evaluación: criterios, puntuaciones, justificación en texto y su fuente.
- Criterio: un documento de esquema revisado por el coordinador antes de programar.

### R2. Evaluación individual
- Un Pokémon con su set: fortalezas, debilidades, rol, cobertura que le falta.
- Criterio: cada afirmación de la explicación trazable a un dato o a una regla documentada.

### R3. Evaluación de equipo
- Un equipo de 6: roles repetidos, debilidades compartidas, presión sobre el equipo.
- Criterio: pruebas con equipos de casos conocidos.

### R4. Explicaciones
- Texto que justifica cada veredicto, sin inventar datos de metagame.
- Criterio: ninguna frase sin fuente o regla detrás.

### R5. Paquete de conocimiento
- Poblar con fuentes verificadas, cada una con fecha. Sin fuente, no entra.
- Criterio: cada entrada tiene valor, fuente y fecha.

## Pruebas para entregar
- `python3 tests/test_smoke.py` sin fallos.

## Entrega
`Ranker_v<x.y.z>.zip` + `HANDOFF_ranker.md` con el esquema de R1 y las fuentes usadas en R5.
