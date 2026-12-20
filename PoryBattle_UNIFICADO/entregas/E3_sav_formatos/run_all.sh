#!/usr/bin/env bash
# Ejecuta todas las pruebas de E3. Requiere: Python 3, Node 18+, la ROM y el kit del simulador.
#   TRE_SIM=/ruta/kit/simulador-tre/  TRE_ROM=/ruta/PkmnTeamRocket.gba  ./run_all.sh
set -u
cd "$(dirname "$0")"
: "${TRE_SIM:?falta TRE_SIM (carpeta kit/simulador-tre/)}"; : "${TRE_ROM:?falta TRE_ROM (PkmnTeamRocket.gba)}"
export TRE_SIM TRE_ROM
esperado="32d9e438ab791a0477fffe9f1cca750cab5a4a80"; real=$(sha1sum "$TRE_ROM" | cut -d' ' -f1)
[ "$real" = "$esperado" ] || { echo "SHA-1 de la ROM incorrecto: $real (esperado $esperado)"; exit 2; }
fallos=0
correr() { echo; echo "=== $*"; "$@" | tail -4 | sed 's/^/    /'; [ "${PIPESTATUS[0]}" -eq 0 ] || fallos=$((fallos+1)); }
correr python3 savtool/tests/test_savtool.py
correr node savtool/tests/test_validate.js
correr node savtool/tests/test_rom_equipo.js
correr node savtool/tests/test_rom_habilidad.js
correr node savtool/tests/test_rom_genero.js
correr node formatos/tests/test_formatos.js
echo; [ $fallos -eq 0 ] && echo "TODO OK" || { echo "$fallos conjunto(s) con fallos"; exit 1; }
