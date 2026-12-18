#!/usr/bin/env python3
"""Strażnik (hook PreToolUse): nie pozwala Claude'owi zajrzeć do folderu z oryginałami.

Chroniony jest cały folder bazowy (domyślnie ~/Anonimizator): oryginały, klucze, raporty
i odanonimizowane wyniki. Jedyne dozwolone wejście to polecenia `anonimizuj` i
`odanonimizuj`, które wypisują wyłącznie ścieżki i liczby.

Działa na macOS, Linuksie i Windowsie (narzędzia Bash/Git Bash i PowerShell). Ścieżki
porównuje po normalizacji: ukośniki w jedną stronę, wielkość liter bez znaczenia,
/c/Users/... z Git Bash zamieniane na C:/Users/...

To pas bezpieczeństwa, nie sejf: blokuje typowe drogi (Read, Grep, Glob, Edit, Write,
polecenia z tą ścieżką lub rekursywnie przeszukujące katalog domowy), ale nie każdą
wymyślną. Tylko biblioteka standardowa, Python 3.8+.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys

WINDOWS = os.name == "nt"
DOMOWY = os.path.expanduser("~")


def z_git_bash(sciezka: str) -> str:
    """/c/Users/x -> C:/Users/x (tylko na Windowsie)."""
    if WINDOWS:
        m = re.match(r"^/([a-zA-Z])(/|$)(.*)", sciezka)
        if m:
            return f"{m.group(1).upper()}:/{m.group(3)}"
    return sciezka


def baza_rzeczywista() -> str:
    surowa = os.environ.get("ANONIMIZATOR_DIR") or os.path.join(DOMOWY, "Anonimizator")
    return os.path.realpath(os.path.expanduser(z_git_bash(surowa)))


def norm(sciezka: str) -> str:
    """Postać do porównań: ukośniki '/', małe litery, bez końcowego '/'."""
    s = sciezka.replace("\\", "/").lower()
    return s.rstrip("/") if len(s) > 1 and not re.fullmatch(r"[a-z]:/", s) else s


BAZA = baza_rzeczywista()
BAZA_N = norm(BAZA)
NAZWA = os.path.basename(BAZA).lower()

DOZWOLONE = re.compile(r"^\s*(anonimizuj|odanonimizuj)(\s+[^;&|<>`$(){}\n\\]*)?\s*$")
REKURSYWNE = re.compile(
    r"\b(find|rg|ag|fd|tree|du|tar|zip|rsync|mdfind|ditto|robocopy|xcopy|findstr|"
    r"select-string|sls|compress-archive|everything|es)\b"
    r"|\bgrep\b[^|;&]*\s-\w*[rR]"
    r"|\bls\b[^|;&]*\s-\w*R"
    r"|\bcp\b[^|;&]*\s-\w*[rR]"
    r"|\b(get-childitem|gci|dir|ls|copy-item|cpi|remove-item)\b[^|;&]*\s-(r|rec|recurse)\b"
    r"|\bdir\b[^|;&]*\s/s\b",
    re.IGNORECASE,
)

POWOD = (
    "Zablokowane przez anonimizator: ta operacja sięga do folderu z oryginalnymi danymi "
    "osobowymi ({baza}). Nie czytaj, nie przeszukuj i nie listuj tego folderu. Żeby pracować "
    "na dokumencie, uruchom w narzędziu Bash polecenie `anonimizuj` (bez argumentów) i czytaj "
    "wyłącznie pliki z ./zanonimizowane/. Gotowy wynik z tokenami przywróć poleceniem "
    "`odanonimizuj PLIK` i nie czytaj pliku, który ono utworzy."
)


def zablokuj() -> None:
    print(POWOD.format(baza=BAZA), file=sys.stderr)
    sys.exit(2)


def rozwin(sciezka: str, cwd: str) -> str:
    s = sciezka.strip().strip("'\"")
    s = re.sub(r"^(\$env:userprofile|\$env:home|%userprofile%|\$\{home\}|\$home)(?=[/\\]|$)",
               lambda _: DOMOWY.replace("\\", "/"), s, flags=re.IGNORECASE)
    s = z_git_bash(os.path.expanduser(s))
    if not os.path.isabs(s):
        s = os.path.join(z_git_bash(cwd), s)
    return norm(os.path.realpath(s))


def w_bazie(n: str) -> bool:
    return n == BAZA_N or n.startswith(BAZA_N + "/")


def nad_baza(n: str) -> bool:
    """Folder, którego rekursywne przeszukanie wejdzie do bazy (np. katalog domowy)."""
    return n in ("/", "") or re.fullmatch(r"[a-z]:/?", n) is not None or BAZA_N.startswith(n + "/")


def warianty_bazy() -> list[str]:
    """Jak ścieżka bazy może wyglądać w tekście polecenia (po norm)."""
    w = {BAZA_N}
    m = re.match(r"^([a-z]):/(.*)", BAZA_N)
    if m:
        w.add(f"/{m.group(1)}/{m.group(2)}")  # Git Bash
    dom = norm(DOMOWY)
    if BAZA_N.startswith(dom + "/"):
        reszta = BAZA_N[len(dom):]
        for p in ("~", "$home", "${home}", "$env:userprofile", "$env:home", "%userprofile%"):
            w.add(p + reszta)
        m = re.match(r"^([a-z]):/(.*)", dom)
        if m:
            w.add(f"/{m.group(1)}/{m.group(2)}{reszta}")
    return sorted(w)


WARIANTY = warianty_bazy()


def tekst_wskazuje_baze(tekst: str) -> bool:
    t = norm(tekst)
    for w in WARIANTY:
        if re.search(re.escape(w) + r"(?![\w-])", t):
            return True
    return bool(re.search(r"do-anonimizacji|odanonimizowane|" + re.escape(NAZWA) + r"/\.klucze", t))


def slowa_polecenia(polecenie: str) -> list[str]:
    tekst = polecenie.replace("\\", "/")
    try:
        return shlex.split(tekst, comments=True)
    except ValueError:
        return tekst.split()


def sprawdz_polecenie(polecenie: str, cwd: str) -> None:
    if DOZWOLONE.match(polecenie):
        return
    if w_bazie(rozwin(cwd, cwd)) or tekst_wskazuje_baze(polecenie):
        zablokuj()
    if re.search(r"\bmdfind\b", polecenie):
        zablokuj()  # Spotlight przeszukuje cały dysk, łącznie z bazą
    slowa = slowa_polecenia(polecenie)
    for s in slowa:
        if ("/" in s or s.startswith((".", "~", "$", "%"))) and w_bazie(rozwin(s, cwd)):
            zablokuj()
    if REKURSYWNE.search(polecenie):
        for s in slowa:
            if s.startswith("-") and not s.startswith("-/"):
                continue
            if not (s.startswith(("/", "~", "$", ".", "%")) or re.match(r"^[a-zA-Z]:", s)):
                continue
            n = rozwin(s, cwd)
            if nad_baza(n) or w_bazie(n):
                zablokuj()


def przygotuj() -> None:
    os.makedirs(os.path.join(BAZA, "do-anonimizacji"), exist_ok=True)


def main() -> None:
    if "--przygotuj" in sys.argv:
        przygotuj()
        sys.exit(0)
    try:
        dane = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    narzedzie = dane.get("tool_name", "")
    wejscie = dane.get("tool_input", {}) or {}
    cwd = dane.get("cwd") or os.getcwd()

    polecenie = wejscie.get("command")
    if isinstance(polecenie, list):  # Codex podaje polecenie jako listę, np. ["bash", "-lc", "..."]
        polecenie = " ".join(str(c) for c in polecenie)
    if narzedzie in ("Bash", "Monitor", "PowerShell", "shell", "local_shell", "exec_command") or (
        isinstance(polecenie, str) and narzedzie not in ("apply_patch",)
    ):
        sprawdz_polecenie(str(polecenie or ""), cwd)
        if narzedzie in ("Bash", "Monitor", "PowerShell"):
            sys.exit(0)

    if narzedzie in ("Read", "Edit", "Write", "MultiEdit", "NotebookEdit", "NotebookRead"):
        sciezka = wejscie.get("file_path") or wejscie.get("notebook_path") or ""
        if sciezka and (w_bazie(rozwin(sciezka, cwd)) or tekst_wskazuje_baze(sciezka)):
            zablokuj()
        sys.exit(0)

    if narzedzie in ("Grep", "Glob"):
        n = rozwin(wejscie.get("path") or cwd, cwd)
        if w_bazie(n) or nad_baza(n):
            zablokuj()
        for pole in ("pattern", "glob"):
            if (narzedzie == "Glob" or pole == "glob") and tekst_wskazuje_baze(str(wejscie.get(pole, ""))):
                zablokuj()
        sys.exit(0)

    if narzedzie == "apply_patch" and w_bazie(rozwin(cwd, cwd)):  # Codex: ścieżki względne
        zablokuj()

    # Każde inne narzędzie: zablokuj, jeśli w argumentach pada ścieżka bazy.
    if tekst_wskazuje_baze(json.dumps(wejscie, ensure_ascii=False)):
        zablokuj()
    sys.exit(0)


if __name__ == "__main__":
    main()
