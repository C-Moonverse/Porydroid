---
name: tre-sav
description: Formato del archivo .sav de Pokémon TRE (Emerald expandido, 128 KB) y cómo decodificar equipo y cajas. Úsala para leer Pokémon de un .sav, validar checksums o convertirlos al formato de specs del simulador. La implementación de referencia es savtool (entrega E3).
---
# .sav de TRE (versión corregida y verificada por E3)
**Implementación de referencia: `savtool` (E3), probada contra la ROM.** No uses `sav_reader.py` de la primera versión de este kit: tenía errores (ver el final).
- 32 sectores de 4096 bytes. Los sectores físicos 0–27 llevan ids 0–27 en el pie (id u16 en +0xFF4, checksum en +0xFF6, firma 0x08012025 en +0xFF8, contador de guardado en +0xFFC), en **orden físico rotado**: reconstruye el flujo por id. Los sectores 28–31 no son del guardado.
- **Cada sector aporta 0xFF4 (4084) bytes de datos**, no 0xF80. El checksum del sector cubre esos 0xFF4 bytes.
- Equipo: contador u32 y 6 Pokémon de 100 bytes (nivel +0x54, HP +0x56, HP máx +0x58, stats +0x5A…). Cajas: **17 cajas de 30**, desde el sector id 5: `currentBox` u32 y 510 Pokémon de 80 bytes contiguos entre sectores.
- Box mon (80 bytes): personalidad, id de entrenador, apodo, idioma, banderas, checksum u16 en +0x1C, 48 bytes cifrados en +0x20 (clave = personalidad XOR id de entrenador). **Orden de las subestructuras G/A/E/M: tabla `sSubstructOffsets` de la ROM (0x08975588), por `personalidad % 24`**; el checksum es la suma de las 24 palabras descifradas y **NO detecta un orden equivocado**.
- Campos más estrechos que en vainilla: especie 11 bits (+5 de tera), objeto 11, experiencia 24, movimientos 11; apodo de 12 caracteres.
- **Naturaleza** = `(personalidad % 25) XOR (byte 0x12 >> 3)` (verificado con 12/12 equipos y dos casos de menta).
- **Slot de habilidad**: bits 29–30 de la última palabra de la subestructura M (0, 1 o 2); si el slot está vacío en la especie, la ROM usa el 0.
- Nivel del equipo: byte 0x54. Nivel de caja: por experiencia con la tabla de la ROM (`GetLevelFromBoxMonExp`, tope 150).
- Un Pokémon con Impostor/Transformación **muestra otra especie en combate**: identifica siempre por personalidad (el conductor lo expone como `active.id`).

## Errores de la primera versión (no los repitas)
- Tabla de subestructuras con 4 entradas cambiadas (3↔4 y 9↔10): mal el 14 % de los Pokémon, con checksum válido.
- Sectores de 0xF80 bytes: partía los Pokémon de caja en el límite de sector.
- Slot de habilidad fijado a 0 («sin verificar»): era distinto en 5 de 6 del equipo.
