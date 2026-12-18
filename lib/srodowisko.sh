# Wspólne dla bin/anonimizuj i bin/odanonimizuj: znajdź lub przygotuj Pythona z polanon.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BASE="${ANONIMIZATOR_DIR:-$HOME/Anonimizator}"
PY="${ANONIMIZATOR_PYTHON:-$BASE/.venv/bin/python}"
POLANON_WERSJA="0.5.1"

if [ ! -x "$PY" ]; then
  echo "Pierwsze uruchomienie: instaluję silnik polanon $POLANON_WERSJA (ok. 50 MB) w $BASE/.venv ..."
  mkdir -p "$BASE" || exit 1
  python3 -m venv "$BASE/.venv" >/dev/null 2>&1 \
    && "$BASE/.venv/bin/pip" install -q --disable-pip-version-check "polanon[docs]==$POLANON_WERSJA" >/dev/null 2>&1 \
    || { echo "BŁĄD: instalacja polanon nie powiodła się. Sprawdź internet i python3 (3.10+)."; rm -rf "$BASE/.venv"; exit 1; }
  echo "Gotowe."
fi
