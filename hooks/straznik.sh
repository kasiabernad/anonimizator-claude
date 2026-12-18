#!/usr/bin/env bash
# Uruchamia strażnika na dowolnym Pythonie 3.8+. Bez Pythona blokuje (fail-closed).
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$DIR/../lib/znajdz-pythona.sh"
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
if ! znajdz_pythona 3 8; then
  cat >/dev/null
  echo "Anonimizator: nie znaleziono Pythona, więc strażnik nie może sprawdzić tej operacji i ją blokuje. Zainstaluj Pythona 3.11+ albo wyłącz wtyczkę: claude plugin disable anonimizator" >&2
  exit 2
fi
exec "${PYTHON_CMD[@]}" "$DIR/straznik.py" "$@"
