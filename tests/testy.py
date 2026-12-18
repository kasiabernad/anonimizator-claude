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

    print("== serwer MCP (Claude Desktop, ChatGPT, Codex...)")
    if os.environ.get("TEST_MCP_UV"):
        polecenie = ["uv", "run", "--directory", str(REPO), "lib/serwer_mcp.py"]  # jak Claude Desktop
    else:
        polecenie = [py, str(REPO / "lib" / "serwer_mcp.py")]
    em = dict(env, ANONIMIZATOR_NIE_OTWIERAJ="1")
    serwer = subprocess.Popen(polecenie, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, env=em, text=True, encoding="utf-8")
    numer = [0]

    def rpc(metoda: str, parametry: dict | None = None, powiadomienie: bool = False):
        wiad = {"jsonrpc": "2.0", "method": metoda, "params": parametry or {}}
        if not powiadomienie:
            numer[0] += 1
            wiad["id"] = numer[0]
        serwer.stdin.write(json.dumps(wiad) + "\n")
        serwer.stdin.flush()
        if powiadomienie:
            return None
        while True:
            linia = serwer.stdout.readline()
            if not linia:
                raise RuntimeError("serwer MCP się zamknął")
            odp = json.loads(linia)
            if odp.get("id") == numer[0]:
                return odp

    def narzedzie(nazwa: str, argumenty: dict | None = None) -> str:
        odp = rpc("tools/call", {"name": nazwa, "arguments": argumenty or {}})
        return "".join(c.get("text", "") for c in odp["result"]["content"])

    try:
        odp = rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                 "clientInfo": {"name": "testy", "version": "1"}})
        ok("anonimizuj_dokumenty" in odp["result"].get("instructions", ""), "serwer startuje z instrukcją")
        rpc("notifications/initialized", powiadomienie=True)
        nazwy = {t["name"] for t in rpc("tools/list")["result"]["tools"]}
        ok(nazwy == {"otworz_folder_na_dokumenty", "anonimizuj_dokumenty", "zapisz_z_prawdziwymi_danymi"},
           f"trzy narzędzia ({', '.join(sorted(nazwy))})")
        ok("pusty" in narzedzie("anonimizuj_dokumenty"), "pusty folder: prośba o wrzucenie plików")
        ok("Otworzyłem folder" in narzedzie("otworz_folder_na_dokumenty"), "otwieranie folderu")
        for nazwa in ("notatka.txt", "notatka.docx"):
            shutil.copy(REPO / "tests/dane" / nazwa, baza / "do-anonimizacji" / f"Kowalczyk {nazwa}")
        tekst = narzedzie("anonimizuj_dokumenty")
        ok("<OSOBA_1" in tekst and "=== dokument-1.docx ===" in tekst and "=== dokument-2.txt ===" in tekst,
           "zwraca treść obu dokumentów z tokenami")
        ok(not any(d in tekst for d in dane), "model nie dostaje prawdziwych danych")
        ok(not any((baza / "do-anonimizacji").iterdir()), "oryginały przeniesione z folderu")
        for fmt in ("docx", "md"):
            wynik = narzedzie("zapisz_z_prawdziwymi_danymi", {
                "tekst": "# Odpowiedź\nDroga <OSOBA_1:wołacz>,\nfaktura na NIP <NIP_1>.",
                "nazwa_pliku": "odpowiedz <OSOBA_1>", "format": fmt})
            ok("Zapisano" in wynik and not any(d in wynik for d in dane),
               f"zapis {fmt}: zwraca tylko ścieżkę, bez danych")
        gotowe = baza / "gotowe"
        md = next(gotowe.rglob("odpowiedz.md"), None)
        ok(md is not None and "Droga Anno Kowalczyk" in md.read_text(encoding="utf-8"),
           "plik .md z prawdziwymi danymi (nazwa bez tokenu)")
        dx = next(gotowe.rglob("odpowiedz.docx"), None)
        w = subprocess.run([py, "-c", "import docx,sys; print(chr(10).join(p.text for p in docx.Document(sys.argv[1]).paragraphs))",
                            str(dx)], capture_output=True, text=True, encoding="utf-8", env=env) if dx else None
        ok(w is not None and "Droga Anno Kowalczyk" in w.stdout and "1234563218" in w.stdout,
           "plik .docx z prawdziwymi danymi")
    finally:
        serwer.stdin.close()
        try:
            serwer.wait(timeout=10)
        except subprocess.TimeoutExpired:
            serwer.kill()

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
