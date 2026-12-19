# Ranker / Trinidad calibration (50 casos sintéticos)

## Distribución de grados (estructura sintética + filosofía 2026)

{'S': 3, 'A': 13, 'B': 4, 'C': 20, 'D': 10}

- Basura ≤ C/D: **True** (['D', 'D', 'D', 'D', 'D', 'D', 'D', 'D', 'D', 'D'])
- Serios 6-mons mayoría ≥ B: **True**
- 1-mon serio puede ser B/A (no forzado C): **True** → ['B', 'B', 'A', 'A', 'A']
- Analista con consejo concreto: 30/50
- Maestro muestras OK: 10

## Tabla (extracto)

| id | kind | n | score | grade | tone_Y | advice |
|----|------|---|-------|-------|--------|--------|
| basura_1 | basura | 1 | 25.0 | D | weak | True |
| basura_2 | basura | 1 | 26.0 | D | weak | True |
| basura_3 | basura | 1 | 27.0 | D | weak | True |
| basura_4 | basura | 1 | 28.0 | D | weak | True |
| basura_5 | basura | 1 | 29.0 | D | weak | True |
| basura_6 | basura | 6 | 30.0 | D | weak | True |
| basura_7 | basura | 6 | 31.0 | D | weak | True |
| basura_8 | basura | 6 | 32.0 | D | weak | True |
| basura_9 | basura | 6 | 33.0 | D | weak | True |
| basura_10 | basura | 6 | 34.0 | D | weak | True |
| medio_1 | mediocre | 3 | 52.0 | C | risky | False |
| medio_2 | mediocre | 4 | 53.0 | C | risky | False |
| medio_3 | mediocre | 5 | 54.0 | C | risky | False |
| medio_4 | mediocre | 6 | 55.0 | C | risky | False |
| medio_5 | mediocre | 3 | 56.0 | C | risky | False |
| medio_6 | mediocre | 4 | 55 | C | risky | True |
| medio_7 | mediocre | 5 | 58.0 | C | risky | True |
| medio_8 | mediocre | 6 | 55 | C | risky | True |
| medio_9 | mediocre | 3 | 60.0 | C | risky | True |
| medio_10 | mediocre | 4 | 55 | C | risky | True |
| medio_11 | mediocre | 5 | 62.0 | C | risky | True |
| medio_12 | mediocre | 6 | 55 | C | risky | True |
| medio_13 | mediocre | 3 | 52.0 | C | risky | True |
| medio_14 | mediocre | 4 | 53.0 | C | risky | True |
| medio_15 | mediocre | 5 | 54.0 | C | risky | True |
| medio_16 | mediocre | 6 | 55.0 | C | risky | True |
| medio_17 | mediocre | 3 | 56.0 | C | risky | True |
| medio_18 | mediocre | 4 | 55 | C | risky | True |
| medio_19 | mediocre | 5 | 58.0 | C | risky | True |
| medio_20 | mediocre | 6 | 55 | C | risky | True |
| serio_1 | serio | 6 | 78.0 | B | solid | False |
| serio_2 | serio | 6 | 79.0 | B | solid | False |
| serio_3 | serio | 6 | 80.0 | A | solid | False |
| serio_4 | serio | 6 | 81.0 | A | solid | False |
| serio_5 | serio | 6 | 82.0 | A | solid | False |
| serio_6 | serio | 6 | 83.0 | A | solid | False |
| serio_7 | serio | 6 | 84.0 | A | solid | False |
| serio_8 | serio | 6 | 85.0 | A | solid | False |
| serio_9 | serio | 6 | 86.0 | A | strong | False |
| serio_10 | serio | 6 | 87.0 | A | strong | False |
| serio_11 | serio | 6 | 88.0 | A | strong | False |
| serio_12 | serio | 6 | 89.0 | A | strong | False |
| serio_13 | serio | 6 | 90.0 | S | strong | False |
| serio_14 | serio | 6 | 91.0 | S | strong | False |
| serio_15 | serio | 6 | 92.0 | S | strong | False |
| serio_16 | serio | 1 | 78.0 | B | strong | True |
| serio_17 | serio | 1 | 79.0 | B | strong | True |
| serio_18 | serio | 1 | 80.0 | A | strong | True |
| serio_19 | serio | 1 | 81.0 | A | strong | True |
| serio_20 | serio | 1 | 82.0 | A | strong | True |