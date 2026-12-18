# Szuka Pythona w wersji co najmniej $1.$2 (macOS, Linux, Windows z Git Bash).
# Wynik: tablica PYTHON_CMD, np. (python3) albo (py -3). Zwraca 1, jeśli nie znalazł.
znajdz_pythona() {
  local min_major="$1" min_minor="$2" kandydat
  local test="import sys; sys.exit(0 if sys.version_info >= ($min_major, $min_minor) else 1)"
  for kandydat in "python3.13" "python3.12" "python3.11" "python3" "python" "py -3" \
      "/opt/homebrew/bin/python3" "/usr/local/bin/python3"; do
    # shellcheck disable=SC2086
    if command -v ${kandydat%% *} >/dev/null 2>&1 && $kandydat -c "$test" >/dev/null 2>&1; then
      read -r -a PYTHON_CMD <<< "$kandydat"
      return 0
    fi
  done
  return 1
}
