# PoryBattle 0.3.0 — interfaces

## Motores registrados
| id | Backend | Requisitos |
|---|---|---|
| `porybattle` | Python (`porybattle_engine`) | ninguno extra |
| `porybattle_rom` | Node + WASM TRE (`RomBattleClient`) | `TRE_ROM`, `TRE_SIM`, Node |

## run(battle_input, publish)
Compatible 0.2. Campo extra en respuesta: `engine`.

ROM `battle_input` (además de equipos):
- `double`, `idle_frames`, `policy`, `actions`, `max_turns`, `rom`, `sim`, `fake`

## Extensiones Node (`node_extensions/`)
Para enganchar en el conductor (Codespace), no vía Python:
- `block_exp.js`, `evs_over_510.js`, `fast_mode.js`, `ai_policy.js`, `snapshot.js`

## Ranker NN
Fuera de alcance de esta beta de integración.
