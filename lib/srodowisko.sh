# Wspólne dla bin/anonimizuj i bin/odanonimizuj: znajdź lub przygotuj Pythona z polanon.
# Działa w bashu na macOS i Linuksie oraz w Git Bash na Windowsie.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BASE="${ANONIMIZATOR_DIR:-$HOME/Anonimizator}"
BASE="${BASE//\\//}"  # C:\Users\... -> C:/Users/... (Git Bash)
POLANON_WERSJA="0.5.1"
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
. "$ROOT/lib/znajdz-pythona.sh"

venv_python() {
  if [ -x "$BASE/.venv/Scripts/python.exe" ]; then echo "$BASE/.venv/Scripts/python.exe"
  else echo "$BASE/.venv/bin/python"; fi
}

PY="${ANONIMIZATOR_PYTHON:-$(venv_python)}"
if [ ! -x "$PY" ]; then
  znajdz_pythona 3 11 || {
    echo "BŁĄD: anonimizator potrzebuje Pythona 3.11 lub nowszego, a na tym komputerze go nie ma."
    echo "macOS:   brew install python@3.12   (Homebrew: https://brew.sh)"
    echo "Windows: winget install Python.Python.3.12   albo instalator z https://www.python.org/downloads/"
    echo "Potem uruchom polecenie ponownie."
    exit 1
  }
  echo "Pierwsze uruchomienie: instaluję silnik polanon $POLANON_WERSJA (ok. 50 MB) w $BASE/.venv ..."
  mkdir -p "$BASE" || exit 1
  "${PYTHON_CMD[@]}" -m venv "$BASE/.venv" >/dev/null 2>&1 || { echo "BŁĄD: nie udało się utworzyć środowiska Pythona."; exit 1; }
  PY="$(venv_python)"
  "$PY" -m pip install -q --disable-pip-version-check "polanon[docs]==$POLANON_WERSJA" >/dev/null 2>&1 \
    || { echo "BŁĄD: instalacja polanon nie powiodła się. Sprawdź połączenie z internetem."; rm -rf "$BASE/.venv"; exit 1; }
  echo "Gotowe."
fi
