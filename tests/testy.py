"""Testy na fikcyjnych danych: macOS, Linux i Windows (z Git Bash).

Uruchom:  python tests/testy.py
Nie dotykają ~/Anonimizator: używają tymczasowego folderu bazowego. Za pierwszym razem
instalują polanon do tego folderu, chyba że istnieje .venv w repozytorium (wtedy go używają).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REPO = Path(__file__).resolve().parent.parent
WINDOWS = os.name == "nt"
DOM = Path.home()
BLEDY: list[str] = []


def ok(warunek: bool, opis: str) -> None:
    print(("  ok    " if warunek else "  BŁĄD  ") + opis)
    if not warunek:
        BLEDY.append(opis)


def znajdz_basha() -> str:
    if WINDOWS:
        for p in (r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files\Git\usr\bin\bash.exe"):
            if Path(p).exists():
                return p
    b = shutil.which("bash")
    if not b:
        sys.exit("Nie znaleziono basha (na Windowsie zainstaluj Git for Windows).")
    return b


BASH = znajdz_basha()


def posix(p: Path) -> str:
    return p.as_posix()


def uruchom(skrypt: str, *argumenty: str, cwd: Path, env: dict, wejscie: str | None = None):
    return subprocess.run(
        [BASH, posix(REPO / skrypt), *argumenty],
        cwd=cwd, env=env, input=wejscie if wejscie is not None else "", capture_output=True,
        text=True, encoding="utf-8", timeout=600,
    )


def main() -> None:
    tmp = Path(tempfile.mkdtemp()).resolve()
    baza = tmp / "baza"
    projekt = tmp / "projekt"
    (baza / "do-anonimizacji").mkdir(parents=True)
    projekt.mkdir()
    env = dict(os.environ, ANONIMIZATOR_DIR=posix(baza), PYTHONUTF8="1")
    dev = REPO / ".venv" / ("Scripts/python.exe" if WINDOWS else "bin/python")
    if dev.exists() and not os.environ.get("TEST_SWIEZA_INSTALACJA"):
        env["ANONIMIZATOR_PYTHON"] = posix(dev)

    print("== anonimizacja")
    for p in (REPO / "tests" / "dane").iterdir():
        shutil.copy(p, baza / "do-anonimizacji" / p.name)
    shutil.copy(REPO / "tests/dane/notatka.txt", baza / "do-anonimizacji" / "umowa Anna Kowalczyk.txt")
    w = uruchom("bin/anonimizuj", cwd=projekt, env=env)
    ok(w.returncode == 0, f"anonimizuj zakończone kodem 0 (jest {w.returncode})")
    if w.returncode != 0:
        print(w.stdout, w.stderr)
        raise SystemExit(1)
    wyjscie = w.stdout + w.stderr
    wyniki = projekt / "zanonimizowane"
    tresc = "".join(
        p.read_text(encoding="utf-8", errors="ignore") for p in wyniki.rglob("*") if p.suffix == ".txt"
    )
    dane = ["Kowalczyk", "85031201233", "601 234 567", "1234563218", "Lipowa", "Wiśniewsk", "example.com"]
    ok(not any(d in wyjscie for d in dane), "wyjście polecenia nie zawiera danych")
    ok(not any(d in tresc for d in dane), "zanonimizowane pliki nie zawierają danych")
    ok(not any("Kowalczyk" in p.name for p in wyniki.rglob("*")), "nazwy plików neutralne")
    ok(not any((baza / "do-anonimizacji").iterdir()), "oryginały przeniesione z folderu wejściowego")
    ok("<OSOBA_1:celownik>" in tresc, "odmiana: <OSOBA_1:celownik>")
    ok("Podmienione dane:" in wyjscie and "OSOBA" in wyjscie, "polskie znaki i podsumowanie w wyjściu")
    sesja = next(wyniki.iterdir()).name
    if not WINDOWS:
        tryb = oct((baza / ".klucze" / f"{sesja}.json").stat().st_mode & 0o777)
        ok(tryb == "0o600", f"klucz ma uprawnienia 600 (jest {tryb})")

    print("== odanonimizacja")
    (projekt / "odpowiedz.md").write_text("Droga <OSOBA_1:wołacz>,\nfaktura na NIP <NIP_1>.\n", encoding="utf-8")
    w = uruchom("bin/odanonimizuj", "odpowiedz.md", cwd=projekt, env=env)
    ok(w.returncode == 0 and "Kowalczyk" not in w.stdout, "odanonimizuj działa i nie wypisuje danych")
    wynik = (baza / "odanonimizowane" / sesja / "odpowiedz.md").read_text(encoding="utf-8")
    ok("Droga Anno Kowalczyk" in wynik and "1234563218" in wynik, "wołacz: 'Droga Anno Kowalczyk'")

    py = env.get("ANONIMIZATOR_PYTHON") or posix(
        baza / ".venv" / ("Scripts/python.exe" if WINDOWS else "bin/python"))
    subprocess.run([py, "-c", "import docx; d=docx.Document(); "
                    "d.add_paragraph('Dziękuję <OSOBA_1:celownik>, NIP <NIP_1>.'); d.save('odp.docx')"],
                   cwd=projekt, env=env, check=True)
    w = uruchom("bin/odanonimizuj", "odp.docx", cwd=projekt, env=env)
    ok(w.returncode == 0, f"odanonimizuj .docx kod {w.returncode}")
    w = subprocess.run([py, "-c", "import docx,sys; print(docx.Document(sys.argv[1]).paragraphs[0].text)",
                        str(baza / "odanonimizowane" / sesja / "odp.docx")],
                       capture_output=True, text=True, encoding="utf-8", env=env)
    ok("Annie Kowalczyk" in w.stdout and "1234563218" in w.stdout, "przywracanie w .docx")

    print("== strażnik")

    def straz(opis: str, kod: int, narzedzie: str, wejscie: dict, baza_env: str | None = None) -> None:
        e = dict(env)
        if baza_env is not None:
            e["ANONIMIZATOR_DIR"] = baza_env
        dane = json.dumps({"tool_name": narzedzie, "tool_input": wejscie, "cwd": str(projekt)})
        w = uruchom("hooks/straznik.sh", cwd=projekt, env=e, wejscie=dane)
        ok(w.returncode == kod, f"{opis} (kod {w.returncode})")

    b = str(baza)
    straz("blokuje Read oryginału", 2, "Read", {"file_path": str(baza / "oryginaly" / sesja / "notatka.txt")})
    straz("blokuje Read klucza", 2, "Read", {"file_path": str(baza / ".klucze" / f"{sesja}.json")})
    straz("blokuje Read odanonimizowanych", 2, "Read", {"file_path": str(baza / "odanonimizowane" / sesja / "odpowiedz.md")})
    straz("blokuje cat w powłoce", 2, "Bash", {"command": f"cat '{posix(baza)}/.klucze/x.json'"})
    straz("blokuje ls folderu wejściowego", 2, "Bash", {"command": "ls ~/Anonimizator/do-anonimizacji"})
    straz("blokuje grep -r po folderze nad bazą", 2, "Bash", {"command": f"grep -r PESEL '{posix(tmp)}'"})
    straz("blokuje find /", 2, "Bash", {"command": "find / -name '*.json'"})
    straz("blokuje mdfind", 2, "Bash", {"command": "mdfind Kowalczyk"})
    straz("blokuje Grep po folderze nad bazą", 2, "Grep", {"pattern": "PESEL", "path": str(tmp)})
    straz("blokuje Glob w bazie", 2, "Glob", {"pattern": "**/*", "path": b})
    straz("blokuje doklejenie do anonimizuj", 2, "Bash", {"command": f"anonimizuj; cat {posix(baza)}/.klucze/x.json"})
    straz("blokuje PowerShell Get-Content", 2, "PowerShell", {"command": f"Get-Content '{b}\\.klucze\\x.json'"})
    straz("przepuszcza anonimizuj", 0, "Bash", {"command": "anonimizuj"})
    straz("przepuszcza odanonimizuj", 0, "Bash", {"command": "odanonimizuj odpowiedz.md --otworz"})
    straz("przepuszcza Read wyniku z tokenami", 0, "Read", {"file_path": str(projekt / "zanonimizowane" / sesja / "dokument-1.txt")})
    straz("przepuszcza zwykłe polecenia", 0, "Bash", {"command": "ls -la && git status"})
    straz("przepuszcza Grep w projekcie", 0, "Grep", {"pattern": "OSOBA", "path": str(projekt)})
    straz("przepuszcza PowerShell w projekcie", 0, "PowerShell", {"command": "Get-ChildItem -Recurse ."})

    domyslna = str(DOM / "Anonimizator")
    straz("domyślna baza: blokuje grep -r ~", 2, "Bash", {"command": "grep -r PESEL ~"}, domyslna)
    straz("domyślna baza: blokuje Grep po katalogu domowym", 2, "Grep", {"pattern": "x", "path": str(DOM)}, domyslna)
    straz("domyślna baza: blokuje cat ~/Anonimizator/.klucze", 2, "Bash", {"command": "cat ~/Anonimizator/.klucze/a.json"}, domyslna)
    straz("domyślna baza: blokuje $HOME/Anonimizator", 2, "Bash", {"command": "cat $HOME/Anonimizator/oryginaly/x.txt"}, domyslna)
    straz("domyślna baza: blokuje PowerShell $env:USERPROFILE", 2, "PowerShell",
          {"command": "Get-Content $env:USERPROFILE\\Anonimizator\\oryginaly\\x.txt"}, domyslna)
    straz("domyślna baza: blokuje Get-ChildItem -Recurse po domu", 2, "PowerShell",
          {"command": "Get-ChildItem -Recurse $env:USERPROFILE -Filter *.json"}, domyslna)
    if WINDOWS:
        dom = str(DOM)
        straz("Windows: blokuje Read z ukośnikami wstecznymi", 2, "Read",
              {"file_path": dom + "\\Anonimizator\\.klucze\\a.json"}, domyslna)
        straz("Windows: blokuje inną wielkość liter", 2, "Read",
              {"file_path": dom.upper() + "\\ANONIMIZATOR\\oryginaly\\a.txt"}, domyslna)
        git_bash = "/" + dom[0].lower() + dom[2:].replace("\\", "/")
        straz("Windows: blokuje ścieżkę Git Bash /c/Users/...", 2, "Bash",
              {"command": f"cat {git_bash}/Anonimizator/.klucze/a.json"}, domyslna)
        straz("Windows: blokuje dir /s po dysku C:", 2, "PowerShell", {"command": "cmd /c dir /s C:\\"}, domyslna)

    print("== Codex")
    straz("Codex: blokuje cat podane jako lista", 2, "Bash",
          {"command": ["bash", "-lc", f"cat '{posix(baza)}/.klucze/a.json'"]})
    straz("Codex: blokuje narzędzie shell", 2, "shell", {"command": ["ls", posix(baza / "oryginaly")]})
    straz("Codex: blokuje łatkę pliku w bazie", 2, "apply_patch",
          {"command": f"*** Begin Patch\n*** Update File: {posix(baza)}/oryginaly/x.txt\n*** End Patch"})
    straz("Codex: przepuszcza łatkę w projekcie", 0, "apply_patch",
          {"command": "*** Begin Patch\n*** Add File: odpowiedz.md\n+Droga <OSOBA_1:wołacz>\n*** End Patch"})
    straz("Codex: przepuszcza anonimizuj z pełną ścieżką", 0, "Bash",
          {"command": ["bash", "-lc", 'bash "$HOME/.anonimizator/bin/anonimizuj"']})
    straz("Codex: przepuszcza odanonimizuj z pełną ścieżką", 0, "Bash",
          {"command": 'bash "$HOME/.anonimizator/bin/odanonimizuj" odpowiedz.md --otworz'})

    dom_codex = tmp / "dom"
    dom_codex.mkdir()
    (dom_codex / ".codex").mkdir()
    (dom_codex / ".codex" / "hooks.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": []}]}}), encoding="utf-8")
    ei = dict(env, HOME=posix(dom_codex), ANONIMIZATOR_DIR=posix(tmp / "baza-codex"))
    ei.pop("CODEX_HOME", None)
    if "ANONIMIZATOR_PYTHON" not in ei:
        ei["ANONIMIZATOR_PYTHON"] = py
    for _ in range(2):  # dwa razy: instalacja ma się dać powtórzyć bez dublowania hooka
        w = subprocess.run([BASH, posix(REPO / "codex/instaluj.sh")], env=ei, input="",
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    ok(w.returncode == 0, f"instalator Codexa kończy się kodem 0 (jest {w.returncode})")
    if w.returncode != 0:
        print(w.stdout, w.stderr)
    hooki = json.loads((dom_codex / ".codex" / "hooks.json").read_text(encoding="utf-8"))
    pre = hooki["hooks"].get("PreToolUse", [])
    ok(len(pre) == 1 and "straznik.sh" in pre[0]["hooks"][0]["command"] and "Stop" in hooki["hooks"],
       "hooks.json: jeden strażnik, istniejące hooki zachowane")
    ok((dom_codex / ".agents/skills/anonimizacja/SKILL.md").exists(), "skill w ~/.agents/skills")
    ok((tmp / "baza-codex" / "do-anonimizacji").is_dir(), "folder do-anonimizacji utworzony")

    print("== tryb dla czatów (ChatGPT, Gemini...)")
    schowek = tmp / "schowek.txt"
    ec = dict(env, ANONIMIZATOR_SCHOWEK_PLIK=str(schowek), ANONIMIZATOR_NIE_OTWIERAJ="1",
              ANONIMIZATOR_BEZ_PAUZY="1")

    def czat(*argumenty: str):
        if WINDOWS:
            bat = REPO / ("Anonimizuj.bat" if argumenty[0] == "anonimizuj" else "Odanonimizuj.bat")
            polecenie = ["cmd", "/c", str(bat), *argumenty[1:]]
        else:
            nazwa = "Anonimizuj.command" if argumenty[0] == "anonimizuj" else "Odanonimizuj.command"
            polecenie = [BASH, str(REPO / nazwa), *argumenty[1:]]
        return subprocess.run(polecenie, cwd=tmp, env=ec, input="", capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=600)

    w = czat("anonimizuj")
    ok(w.returncode == 0 and "pusty" in w.stdout, f"pusty folder: podpowiedź (kod {w.returncode})")
    for nazwa in ("notatka.txt", "notatka.docx"):
        shutil.copy(REPO / "tests/dane" / nazwa, baza / "do-anonimizacji" / nazwa)
    w = czat("anonimizuj")
    ok(w.returncode == 0, f"Anonimizuj zakończone kodem 0 (jest {w.returncode})")
    if w.returncode != 0:
        print(w.stdout, w.stderr)
    wklejka = schowek.read_text(encoding="utf-8") if schowek.exists() else ""
    ok("<OSOBA_1" in wklejka and "tokenami" in wklejka, "w schowku tekst z tokenami i instrukcją dla czatu")
    ok("[dokument-1.docx]" in wklejka and "[dokument-2.txt]" in wklejka, "w schowku oba dokumenty")
    ok(not any(d in wklejka for d in dane), "w schowku nie ma prawdziwych danych")
    ok(any((baza / "zanonimizowane").rglob("DO-WKLEJENIA.txt")), "plik DO-WKLEJENIA.txt zapisany")
    ok(not any((baza / "do-anonimizacji").iterdir()), "czat: oryginały przeniesione")

    schowek.write_text("Szanowna Pani <OSOBA_1:wołacz>,\nfaktura na NIP <NIP_1>.", encoding="utf-8")
    w = czat("odanonimizuj")
    przywrocone = schowek.read_text(encoding="utf-8")
    ok(w.returncode == 0 and "Szanowna Pani Anno Kowalczyk" in przywrocone and "1234563218" in przywrocone,
       f"Odanonimizuj przywraca odpowiedź ze schowka (kod {w.returncode})")
    ok(any((baza / "odanonimizowane").rglob("odpowiedz-*.txt")), "przywrócona odpowiedź zapisana w pliku")

    subprocess.run([py, "-c", "import docx; d=docx.Document(); "
                    "d.add_paragraph('Dziękuję <OSOBA_1:celownik>.'); d.save('pismo.docx')"],
                   cwd=baza / "do-odanonimizowania", env=env, check=True)
    w = czat("odanonimizuj")
    ok(w.returncode == 0 and not (baza / "do-odanonimizowania" / "pismo.docx").exists(),
       f"Odanonimizuj bierze .docx z do-odanonimizowania (kod {w.returncode})")
    ok(any((baza / "odanonimizowane").rglob("pismo.docx")), "przywrócony .docx zapisany")

    schowek.write_text("zwykły tekst bez tokenów", encoding="utf-8")
    w = czat("odanonimizuj")
    ok(w.returncode == 1 and "nie ma tokenów" in w.stdout, "schowek bez tokenów: podpowiedź")

    if WINDOWS and not os.environ.get("TEST_BEZ_SCHOWKA"):
        w = subprocess.run([py, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import czat; "
                            "czat.do_schowka('Zażółć <OSOBA_1>'); print(czat.ze_schowka())",
                            str(REPO / "lib")], capture_output=True, text=True, encoding="utf-8",
                           env=dict(env, ANONIMIZATOR_DIR=posix(baza)))
        ok("Zażółć <OSOBA_1>" in w.stdout, "Windows: prawdziwy schowek z polskimi znakami")

    print("== przygotowanie folderów")
    nowa = tmp / "nowa-baza"
    w = subprocess.run([BASH, posix(REPO / "hooks/straznik.sh"), "--przygotuj"],
                       env=dict(env, ANONIMIZATOR_DIR=posix(nowa)), capture_output=True, text=True)
    ok(w.returncode == 0 and (nowa / "do-anonimizacji").is_dir(), "SessionStart tworzy folder wejściowy")

    shutil.rmtree(tmp, ignore_errors=True)
    print()
    if BLEDY:
        print(f"Błędów: {len(BLEDY)}")
        raise SystemExit(1)
    print("WSZYSTKIE TESTY PRZESZŁY")


if __name__ == "__main__":
    main()
