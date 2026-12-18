"""Start trybu dla czatów: przygotowuje Pythona z polanon i uruchamia czat.py.

Używają go pliki Anonimizuj/Odanonimizuj (.command na macOS, .bat na Windowsie).
Celowo tylko biblioteka standardowa i składnia starszych Pythonów, żeby przy za starym
Pythonie wypisać zrozumiały komunikat zamiast błędu składni.
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("PYTHONUTF8", "1")
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def baza():
    return Path(os.environ.get("ANONIMIZATOR_DIR", "~/Anonimizator")).expanduser()


def python_venv():
    v = baza() / ".venv"
    return v / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def ma_polanon(py):
    return subprocess.run([str(py), "-c", "import polanon, docx"], capture_output=True).returncode == 0


def przygotuj():
    py = os.environ.get("ANONIMIZATOR_PYTHON")
    if py:
        return py
    py = python_venv()
    if py.exists() and ma_polanon(py):
        return str(py)
    if sys.version_info < (3, 11):
        print("Anonimizator potrzebuje Pythona 3.11 lub nowszego (masz %d.%d)." % sys.version_info[:2])
        print("macOS:   brew install python@3.12   (Homebrew: https://brew.sh)")
        print("Windows: winget install Python.Python.3.12   albo https://www.python.org/downloads/")
        sys.exit(1)
    print("Pierwsze uruchomienie: instaluję silnik polanon (ok. 50 MB), to potrwa minutę...")
    baza().mkdir(parents=True, exist_ok=True)
    if not py.exists():
        if subprocess.run([sys.executable, "-m", "venv", str(baza() / ".venv")]).returncode != 0:
            sys.exit("BŁĄD: nie udało się utworzyć środowiska Pythona.")
    w = subprocess.run(
        [str(py), "-m", "pip", "install", "-q", "--disable-pip-version-check",
         "-r", str(ROOT / "lib" / "wymagania.txt")]
    )
    if w.returncode != 0:
        sys.exit("BŁĄD: instalacja polanon nie powiodła się. Sprawdź połączenie z internetem.")
    print("Gotowe.\n")
    return str(py)


if __name__ == "__main__":
    py = przygotuj()
    sys.exit(subprocess.run([py, str(ROOT / "lib" / "czat.py")] + sys.argv[1:]).returncode)
