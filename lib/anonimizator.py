"""Anonimizator dokumentów dla Claude Code: lokalnie, na silniku polanon.

Zasada: wszystko, co ten program wypisuje, czyta też Claude. Dlatego na ekran trafiają
tylko ścieżki, liczby i nazwy tokenów, nigdy prawdziwe dane. Oryginały, klucze i raporty
leżą w folderze bazowym (domyślnie ~/Anonimizator), którego Claude nie może czytać.
"""

from __future__ import annotations

import argparse
import collections
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import polanon

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # konsola Windows domyślnie nie zna polskich znaków

TEKSTOWE = {".txt", ".md", ".csv", ".tsv", ".json", ".log", ".html"}
DOKUMENTY = {".docx", ".xlsx", ".pdf"}
OBSLUGIWANE = TEKSTOWE | DOKUMENTY
TOKEN = re.compile(r"<([A-ZĄĆĘŁŃÓŚŹŻ_]+?)_\d+(?::[^<>]*)?>")


def baza() -> Path:
    surowa = os.environ.get("ANONIMIZATOR_DIR", "~/Anonimizator")
    m = re.match(r"^/([a-zA-Z])(/|$)(.*)", surowa)
    if os.name == "nt" and m:  # ścieżka z Git Bash: /c/Users/... -> C:/Users/...
        surowa = f"{m.group(1).upper()}:/{m.group(3)}"
    return Path(surowa).expanduser().resolve()


def tylko_dla_wlasciciela(p: Path, tryb: int) -> None:
    try:
        os.chmod(p, tryb)  # na Windowsie bez znaczenia, tam chroni profil użytkownika
    except OSError:
        pass


def pokaz_w_menedzerze_plikow(p: Path) -> None:
    if sys.platform == "darwin":
        subprocess.run(["open", "-R", str(p)], check=False)
    elif os.name == "nt":
        subprocess.run(["explorer", "/select,", str(p)], check=False)
    else:
        subprocess.run(["xdg-open", str(p.parent)], check=False)


def foldery() -> dict[str, Path]:
    b = baza()
    f = {
        "wejscie": b / "do-anonimizacji",
        "oryginaly": b / "oryginaly",
        "klucze": b / ".klucze",
        "wyniki": b / "odanonimizowane",
    }
    for p in f.values():
        p.mkdir(parents=True, exist_ok=True)
    tylko_dla_wlasciciela(f["klucze"], 0o700)
    return f


def wyjscie_projektu() -> Path:
    return Path(os.environ.get("ANONIMIZATOR_WYNIKI", "zanonimizowane")).resolve()


def blad(komunikat: str) -> None:
    print(f"BŁĄD: {komunikat}")
    sys.exit(1)


def wzglednie(p: Path) -> str:
    try:
        return str(p.relative_to(Path.cwd()))
    except ValueError:
        return str(p)


def tekst_z_docx(sciezka: Path) -> str:
    import docx

    d = docx.Document(str(sciezka))
    linie = [p.text for p in d.paragraphs]
    for t in d.tables:
        linie.append("")
        for w in t.rows:
            linie.append(" | ".join(k.text for k in w.cells))
    return "\n".join(linie)


def tekst_z_xlsx(sciezka: Path) -> str:
    import openpyxl

    wb = openpyxl.load_workbook(str(sciezka), read_only=True, data_only=True)
    linie = []
    for ark in wb.worksheets:
        linie.append(f"## Arkusz: {ark.title}")
        for w in ark.iter_rows(values_only=True):
            linie.append("\t".join("" if v is None else str(v) for v in w))
    return "\n".join(linie)


def uruchom_polanon(argumenty: list[str]) -> None:
    w = subprocess.run(
        [sys.executable, "-m", "polanon", *argumenty], capture_output=True, text=True
    )
    if w.returncode != 0:
        # Komunikat polanon może cytować fragment dokumentu, więc go nie pokazujemy.
        blad(
            "polanon zakończył się błędem (kod %d). Szczegóły celowo ukryte, bo mogą zawierać "
            "dane. Uruchom to samo polecenie samodzielnie w Terminalu, żeby je zobaczyć."
            % w.returncode
        )


def anonimizuj(pliki: list[str]) -> None:
    f = foldery()
    z_wejscia = not pliki
    if z_wejscia:
        zrodla = sorted(
            p for p in f["wejscie"].iterdir() if p.is_file() and not p.name.startswith(".")
        )
        if not zrodla:
            print(
                f"Folder {f['wejscie']} jest pusty. Poproś użytkowniczkę, żeby wrzuciła tam "
                "dokument (np. przez Findera), i uruchom `anonimizuj` ponownie."
            )
            return
    else:
        zrodla = [Path(p).expanduser().resolve() for p in pliki]
        for p in zrodla:
            if not p.is_file():
                blad(f"nie ma takiego pliku: {p.name}")

    pominiete = [p for p in zrodla if p.suffix.lower() not in OBSLUGIWANE]
    zrodla = [p for p in zrodla if p.suffix.lower() in OBSLUGIWANE]
    if not zrodla:
        blad(
            "brak obsługiwanych plików. Obsługiwane: "
            + ", ".join(sorted(OBSLUGIWANE))
            + ". Pliki .doc/.pages/.odt zapisz najpierw jako .docx."
        )

    sesja = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    klucz = f["klucze"] / f"{sesja}.json"
    raport = f["klucze"] / f"{sesja}.raport.csv"
    wynik = wyjscie_projektu() / sesja
    wynik.mkdir(parents=True, exist_ok=True)

    # Neutralne nazwy: nazwa pliku też bywa daną osobową („umowa Anna Nowak.docx”).
    spis = {}
    with tempfile.TemporaryDirectory() as tmp:
        argumenty = []
        for i, p in enumerate(zrodla, 1):
            neutralna = f"dokument-{i}{p.suffix.lower()}"
            shutil.copy2(p, Path(tmp) / neutralna)
            spis[f"dokument-{i}"] = p.name
            argumenty += ["--file", str(Path(tmp) / neutralna)]
        if len(zrodla) == 1:
            sufiks = ".txt" if zrodla[0].suffix.lower() == ".pdf" else zrodla[0].suffix.lower()
            cel = wynik / f"dokument-1{sufiks}"
        else:
            cel = wynik
        uruchom_polanon(
            argumenty + ["--out", str(cel), "--mapping", str(klucz), "--report", str(raport)]
        )

    (f["klucze"] / f"{sesja}.pliki.json").write_text(
        json.dumps(spis, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    for p in f["klucze"].glob(f"{sesja}*"):
        tylko_dla_wlasciciela(p, 0o600)

    mapa = json.loads(klucz.read_text(encoding="utf-8")) if klucz.exists() else {}

    # Wersje tekstowe do czytania przez Claude.
    do_czytania = []
    for p in sorted(wynik.iterdir()):
        s = p.suffix.lower()
        if s == ".docx":
            t = p.with_suffix(".docx.txt")
            t.write_text(tekst_z_docx(p), encoding="utf-8")
            do_czytania.append(t)
        elif s == ".xlsx":
            t = p.with_suffix(".xlsx.txt")
            t.write_text(tekst_z_xlsx(p), encoding="utf-8")
            do_czytania.append(t)
        elif s in TEKSTOWE and not p.name.endswith((".docx.txt", ".xlsx.txt")):
            do_czytania.append(p)

    # Bramka: szukamy w wynikach oryginalnych wartości z mapy.
    wycieki = []
    for p in do_czytania:
        wycieki += polanon.leaked_tokens(p.read_text(encoding="utf-8"), mapa)

    if z_wejscia:
        cel_oryg = f["oryginaly"] / sesja
        cel_oryg.mkdir(parents=True, exist_ok=True)
        for p in zrodla:
            shutil.move(str(p), str(cel_oryg / p.name))

    typy = collections.Counter(m.group(1) for m in map(TOKEN.match, mapa) if m)
    print(f"Sesja: {sesja}")
    print(f"Zanonimizowane pliki ({len(zrodla)}) w {wzglednie(wynik)}/:")
    for p in sorted(wynik.iterdir()):
        znacznik = "  <- czytaj ten" if p in do_czytania else ""
        print(f"  {wzglednie(p)}{znacznik}")
    print(
        "Podmienione dane: "
        + (", ".join(f"{k} ×{v}" for k, v in sorted(typy.items())) or "nie znaleziono żadnych")
    )
    if pominiete:
        print(f"Pominięto {len(pominiete)} plik(i) w nieobsługiwanym formacie.")
    if wycieki:
        print(
            f"UWAGA: w wynikach nadal widać oryginalne wartości dla {len(set(wycieki))} tokenów "
            f"({', '.join(sorted(set(wycieki)))}). NIE czytaj tych plików. Poproś użytkowniczkę o "
            "sprawdzenie dokumentu ręcznie."
        )
        sys.exit(3)
    print("Kontrola wycieków: OK (żadna oryginalna wartość z klucza nie została w tekście).")
    print(
        "Uwaga: automat może przeoczyć dane, których nie rozpoznał (np. rzadkie nazwisko bez "
        "imienia, pseudonim). Klucz i oryginały zostały w folderze bazowym, do którego nie masz dostępu."
    )
    print("")
    print(polanon.token_instructions("pl"))


def znajdz_sesje(plik: Path, sesja: str | None) -> str:
    f = foldery()
    if sesja:
        if not (f["klucze"] / f"{sesja}.json").exists():
            blad(f"nie ma klucza dla sesji {sesja}")
        return sesja
    for czesc in plik.resolve().parts:
        if re.fullmatch(r"\d{8}-\d{6}", czesc) and (f["klucze"] / f"{czesc}.json").exists():
            return czesc
    wszystkie = sorted(p.name[:15] for p in f["klucze"].glob("*-*.json") if p.name.count(".") == 1)
    if not wszystkie:
        blad("nie ma żadnego klucza. Najpierw użyj `anonimizuj`.")
    return wszystkie[-1]


def odanonimizuj(plik_arg: str, sesja: str | None, otworz: bool) -> None:
    f = foldery()
    plik = Path(plik_arg).expanduser().resolve()
    if not plik.is_file():
        blad(f"nie ma takiego pliku: {plik_arg}")
    sesja = znajdz_sesje(plik, sesja)
    mapa = json.loads((f["klucze"] / f"{sesja}.json").read_text(encoding="utf-8"))

    cel_dir = f["wyniki"] / sesja
    cel_dir.mkdir(parents=True, exist_ok=True)
    cel = cel_dir / plik.name
    s = plik.suffix.lower()

    if s == ".docx":
        import docx

        d = docx.Document(str(plik))
        akapity = list(d.paragraphs)
        for t in d.tables:
            for w in t.rows:
                for k in w.cells:
                    akapity += k.paragraphs
        tokeny = 0
        for a in akapity:
            if "<" not in a.text:
                continue
            nowy = polanon.restored(a.text, mapa)
            if nowy != a.text:
                tokeny += len(TOKEN.findall(a.text))
                a.runs[0].text = nowy
                for r in a.runs[1:]:
                    r.text = ""
        d.save(str(cel))
        pozostale = []
    elif s in TEKSTOWE:
        tekst = plik.read_text(encoding="utf-8")
        tokeny = len(TOKEN.findall(tekst))
        nowy = polanon.restored(tekst, mapa)
        pozostale = TOKEN.findall(nowy)
        cel.write_text(nowy, encoding="utf-8")
    else:
        blad("odanonimizuj obsługuje .docx i pliki tekstowe (.md, .txt, .csv, .html, .json).")

    tylko_dla_wlasciciela(cel, 0o600)
    print(f"Sesja: {sesja}")
    print(f"Przywrócono dane w {tokeny} miejscach. Wynik zapisany w: {cel}")
    if pozostale:
        print(f"Uwaga: {len(pozostale)} tokenów nie ma w kluczu tej sesji, zostały bez zmian.")
    print("Nie czytaj tego pliku: zawiera prawdziwe dane. Przekaż użytkowniczce ścieżkę.")
    if otworz:
        pokaz_w_menedzerze_plikow(cel)
        print("Otworzyłem folder z wynikiem w menedżerze plików.")


def main() -> None:
    a = argparse.ArgumentParser(prog="anonimizator")
    pod = a.add_subparsers(dest="polecenie", required=True)
    an = pod.add_parser("anonimizuj")
    an.add_argument("pliki", nargs="*")
    od = pod.add_parser("odanonimizuj")
    od.add_argument("plik")
    od.add_argument("--sesja")
    od.add_argument("--otworz", action="store_true")
    arg = a.parse_args()
    if arg.polecenie == "anonimizuj":
        anonimizuj(arg.pliki)
    else:
        odanonimizuj(arg.plik, arg.sesja, arg.otworz)


if __name__ == "__main__":
    main()
