#!/usr/bin/env python3
"""Strażnik (hook PreToolUse): nie pozwala Claude'owi zajrzeć do folderu z oryginałami.

Chroniony jest cały folder bazowy (domyślnie ~/Anonimizator): oryginały, klucze, raporty
i odanonimizowane wyniki. Jedyne dozwolone wejście to polecenia `anonimizuj` i
`odanonimizuj`, które wypisują wyłącznie ścieżki i liczby.

To pas bezpieczeństwa, nie sejf: blokuje typowe drogi (Read, Grep, Glob, Edit, Write,
polecenia powłoki z tą ścieżką lub rekursywnie przeszukujące katalog domowy), ale nie
każdą wymyślną. Działa tylko na bibliotece standardowej Pythona.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys

BAZA = os.path.realpath(os.path.expanduser(os.environ.get("ANONIMIZATOR_DIR", "~/Anonimizator")))
NAZWA = os.path.basename(BAZA).lower()

DOZWOLONE = re.compile(r"^\s*(anonimizuj|odanonimizuj)(\s+[^;&|<>`$(){}\n\\]*)?\s*$")
REKURSYWNE = re.compile(
    r"\b(find|rg|ag|fd|tree|du|tar|zip|rsync|mdfind|ditto)\b"
    r"|\bgrep\b[^|;&]*\s-\w*[rR]"
    r"|\bls\b[^|;&]*\s-\w*R"
    r"|\bcp\b[^|;&]*\s-\w*[rR]"
)

POWOD = (
    "Zablokowane przez anonimizator: ta operacja sięga do folderu z oryginalnymi danymi "
    "osobowymi ({baza}). Nie czytaj, nie przeszukuj i nie listuj tego folderu. Żeby pracować "
    "na dokumencie, uruchom polecenie `anonimizuj` (bez argumentów) i czytaj wyłącznie pliki "
    "z ./zanonimizowane/. Gotowy wynik z tokenami przywróć poleceniem `odanonimizuj PLIK` "
    "i nie czytaj pliku, który ono utworzy."
)


def zablokuj() -> None:
    print(POWOD.format(baza=BAZA), file=sys.stderr)
    sys.exit(2)


def rozwin(sciezka: str, cwd: str) -> str:
    s = os.path.expandvars(os.path.expanduser(sciezka.strip().strip("'\"")))
    if not os.path.isabs(s):
        s = os.path.join(cwd, s)
    return os.path.realpath(s)


def w_bazie(sciezka: str) -> bool:
    return sciezka == BAZA or sciezka.startswith(BAZA + os.sep)


def nad_baza(sciezka: str) -> bool:
    """Katalog, którego rekursywne przeszukanie wejdzie do bazy (np. katalog domowy)."""
    return sciezka == os.sep or BAZA.startswith(sciezka.rstrip(os.sep) + os.sep)


def tekst_wskazuje_baze(tekst: str) -> bool:
    t = tekst.lower()
    if BAZA.lower() in t:
        return True
    # ~/Anonimizator, $HOME/Anonimizator, ${HOME}/Anonimizator, także bez ukośnika na końcu
    domowe = r"(~|\$home|\$\{home\}|" + re.escape(os.path.expanduser("~").lower()) + r")"
    if re.search(domowe + r"/+" + re.escape(NAZWA) + r"(?![\w-])", t):
        return True
    return bool(re.search(r"do-anonimizacji|odanonimizowane|" + re.escape(NAZWA) + r"/\.klucze", t))


def sprawdz_bash(polecenie: str, cwd: str) -> None:
    if DOZWOLONE.match(polecenie):
        return
    if w_bazie(cwd) or tekst_wskazuje_baze(polecenie):
        zablokuj()
    if re.search(r"\bmdfind\b", polecenie):
        zablokuj()  # Spotlight przeszukuje cały dysk, łącznie z bazą
    try:
        slowa = shlex.split(polecenie, comments=True)
    except ValueError:
        slowa = polecenie.split()
    for s in slowa:
        if ("/" in s or s.startswith((".", "~"))) and w_bazie(rozwin(s, cwd)):
            zablokuj()
    if REKURSYWNE.search(polecenie):
        for s in slowa:
            if s.startswith("-") or not (s.startswith(("/", "~", "$", ".")) or s in {"*"}):
                continue
            if nad_baza(rozwin(s, cwd)) or w_bazie(rozwin(s, cwd)):
                zablokuj()


def main() -> None:
    try:
        dane = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if os.environ.get("ANONIMIZATOR_STRAZNIK") == "wylaczony":
        sys.exit(0)
    narzedzie = dane.get("tool_name", "")
    wejscie = dane.get("tool_input", {}) or {}
    cwd = dane.get("cwd") or os.getcwd()

    if narzedzie in ("Bash", "Monitor"):
        sprawdz_bash(str(wejscie.get("command", "")), cwd)
        sys.exit(0)

    if narzedzie in ("Read", "Edit", "Write", "MultiEdit", "NotebookEdit", "NotebookRead"):
        sciezka = wejscie.get("file_path") or wejscie.get("notebook_path") or ""
        if sciezka and (w_bazie(rozwin(sciezka, cwd)) or tekst_wskazuje_baze(sciezka)):
            zablokuj()
        sys.exit(0)

    if narzedzie in ("Grep", "Glob"):
        sciezka = rozwin(wejscie.get("path") or cwd, cwd)
        if w_bazie(sciezka) or nad_baza(sciezka):
            zablokuj()
        for pole in ("pattern", "glob"):
            if narzedzie == "Glob" or pole == "glob":
                if tekst_wskazuje_baze(str(wejscie.get(pole, ""))):
                    zablokuj()
        sys.exit(0)

    # Każde inne narzędzie: zablokuj, jeśli w argumentach pada ścieżka bazy.
    if tekst_wskazuje_baze(json.dumps(wejscie, ensure_ascii=False)):
        zablokuj()
    sys.exit(0)


if __name__ == "__main__":
    main()
