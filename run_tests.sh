#!/usr/bin/env bash
# Corre todas las pruebas de Ranker-X. Sale con código 1 si alguna falla.
# Requiere python3 y reportlab (pdf.py). Ejecutar desde la raíz del kit.
set -u
cd "$(dirname "$0")"
fallos=0
for t in tests/test_*.py; do
  if python3 "$t" > /tmp/ranker_test.log 2>&1; then
    echo "PASA  $t"
  else
    echo "FALLA $t"; tail -20 /tmp/ranker_test.log; fallos=$((fallos+1))
  fi
done
echo "---"; echo "fallos: $fallos"
exit $((fallos > 0))
