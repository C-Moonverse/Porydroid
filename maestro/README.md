# maestro (Maestro-& 0.4.0)
Análisis post-combate de decisiones a partir del log. Paquete independiente; versión en `VERSION`.
Interfaces en `../contratos/INTERFACES.md`. Nunca accede a una batalla en curso.

## Uso
- `evaluate_log(log, budget_nodes=None, perfil="base")` → resultado (lanza `ValueError` si la entrada no vale).
- `evaluate_sandboxed(log, budget_nodes=None, timeout_s=None, perfil="base")` → resultado o `{"error": ...}` (recomendado).
- `esquema.validar_resultado(obj)` → lista de problemas (vacía = cumple el esquema v1).
- `calibrar.medir(logs, perfil)` mide la distribución de precisión con ese perfil. No entrena.

## Contrato del resultado (v1)
Campos y reglas en `esquema.py`; ejemplo congelado en `tests/fixtures/resultado_v1.json`
(generado desde `tests/fixtures/log_ejemplo_v1.json` con `python3 tests/generar_fixtures.py`).

## Perfiles: horizonte y criterios de estrategia (0.4.0)
`perfiles/<nombre>.json` ajusta el análisis sin tocar código:
- `horizonte` (1–4): rondas que se simulan por acción. Con 1 se mira solo la ronda siguiente; con N>1 se juega la
  acción y se continúa con la mejor acción a una ronda ("juego voraz"), y se valora la posición final.
- `pesos`: mezcla de la vida con `vivos`, `matchup`, `velocidad` y `reserva` (ver `valoracion.py`). Suma <= 1; el resto es la vida.

| Perfil | Horizonte | Criterios | Uso |
|---|---|---|---|
| `base` | 1 | solo vida | igual que 0.3.0 |
| `estricto` | 1 | solo vida | umbral de decisión clave en 85 % |
| `profundo` | 3 | solo vida | ve cambios que rinden más tarde |
| `estrategico` | 3 | vida + 4 criterios | pesos sin calibrar (M4) |

Coste: cada ronda simulada es un nodo. A 3 rondas, ≈9× los nodos de `base`.

## Garantías
- Si se agota el presupuesto, `parcial` es `true` y el turno interrumpido se descarta (no se puntúa a medias).
- Si algo falla, el sandbox devuelve `{"error": ...}`; nunca un resultado incompleto sin marcar.
- Entradas no válidas (presupuesto, tiempo, perfil, log) dan un error explícito; nada se sustituye en silencio.
- Alcance: movimientos y cambios. Sin objetos, estados, clima ni terreno (campo `alcance`).

## Windows
El sandbox usa `spawn`. El programa que lo llame debe proteger su punto de entrada con
`if __name__ == "__main__":` (requisito de multiprocessing en Windows).
`MAESTRO_MP_CONTEXT=spawn|fork` fuerza el modo (para pruebas).

## Pruebas
`python3 tests/test_maestro.py` (≈20 s). Instalación en Porydroid: `python3 ../integracion/instalar.py <ruta_porydroid>`
