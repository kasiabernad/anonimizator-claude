# Wspólne dla bin/anonimizuj i bin/odanonimizuj: znajdź lub przygotuj Pythona z polanon.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BASE="${ANONIMIZATOR_DIR:-$HOME/Anonimizator}"
PY="${ANONIMIZATOR_PYTHON:-$BASE/.venv/bin/python}"
POLANON_WERSJA="0.5.1"

znajdz_pythona() {  # polanon wymaga Pythona 3.11+; systemowy python3 na macOS to 3.9
  for kandydat in python3.13 python3.12 python3.11 python3 \
      /opt/homebrew/bin/python3 /usr/local/bin/python3; do
    if command -v "$kandydat" >/dev/null 2>&1 \
        && "$kandydat" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
      command -v "$kandydat"; return 0
    fi
  done
  return 1
}

if [ ! -x "$PY" ]; then
  SYS_PY="$(znajdz_pythona)" || {
    echo "BŁĄD: anonimizator potrzebuje Pythona 3.11 lub nowszego, a na tym komputerze go nie ma."
    echo "Zainstaluj go poleceniem: brew install python@3.12  (Homebrew: https://brew.sh)"
    echo "albo instalatorem ze strony https://www.python.org/downloads/macos/ i uruchom polecenie ponownie."
    exit 1
  }
  echo "Pierwsze uruchomienie: instaluję silnik polanon $POLANON_WERSJA (ok. 50 MB) w $BASE/.venv ..."
  mkdir -p "$BASE" || exit 1
  "$SYS_PY" -m venv "$BASE/.venv" >/dev/null 2>&1 \
    && "$BASE/.venv/bin/pip" install -q --disable-pip-version-check "polanon[docs]==$POLANON_WERSJA" >/dev/null 2>&1 \
    || { echo "BŁĄD: instalacja polanon nie powiodła się. Sprawdź połączenie z internetem."; rm -rf "$BASE/.venv"; exit 1; }
  echo "Gotowe."
fi
