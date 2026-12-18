"""Serwer MCP anonimizatora dla aplikacji AI na komputer.

Działa w Claude Desktop, aplikacji ChatGPT na komputer, Codex, Gemini CLI, Cursorze i innych
aplikacjach, które uruchamiają lokalne serwery MCP. Model widzi tylko tekst z tokenami
(<OSOBA_1>, <PESEL_1>...). Oryginały, klucz i gotowe pliki z prawdziwymi danymi zostają
w folderze ~/Anonimizator na tym komputerze, a narzędzia nigdy nie zwracają ich treści.
"""

from __future__ import annotations

import datetime
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Literal

sys.path.insert(0, str(Path(__file__).resolve().parent))

import anonimizator as a  # noqa: E402
from mcp.server.fastmcp import FastMCP  # noqa: E402

INSTRUKCJA = f"""\
Anonimizator chroni dane osobowe w dokumentach użytkownika. Działa lokalnie, na jego komputerze.

Gdy użytkownik chce pracować na dokumencie z danymi osobowymi (klientki, pacjenci, umowy,
faktury, maile), nie proś o wklejenie ani załączenie dokumentu. Zamiast tego:
1. Wywołaj otworz_folder_na_dokumenty i poproś, żeby wrzucił tam pliki.
2. Gdy potwierdzi, wywołaj anonimizuj_dokumenty. Dostaniesz treść z tokenami zamiast danych.
3. Wykonaj zadanie na tokenach.
4. Gotowy tekst przekaż do zapisz_z_prawdziwymi_danymi. Program podstawi dane i zapisze plik
   u użytkownika. W czacie pokaż wersję z tokenami; prawdziwe dane zobaczy tylko w pliku.
Jeśli użytkownik mimo to wkleił dane do rozmowy, zwróć mu uwagę, że te już zostały wysłane.

{a.polanon.token_instructions("pl")}
"""

mcp = FastMCP("anonimizator", instructions=INSTRUKCJA)


def _otworz(p: Path, zaznacz: bool = False) -> None:
    if os.environ.get("ANONIMIZATOR_NIE_OTWIERAJ"):
        return
    if zaznacz:
        a.pokaz_w_menedzerze_plikow(p)
    elif sys.platform == "darwin":
        subprocess.run(["open", str(p)], check=False)
    elif os.name == "nt":
        os.startfile(str(p))  # type: ignore[attr-defined]
    else:
        subprocess.run(["xdg-open", str(p)], check=False)


@mcp.tool()
def otworz_folder_na_dokumenty() -> str:
    """Otwiera użytkownikowi (w Finderze albo Eksploratorze) folder, do którego wrzuca dokumenty
    z danymi osobowymi do zanonimizowania. Użyj, zanim poprosisz o wrzucenie plików."""
    f = a.foldery()
    _otworz(f["wejscie"])
    return (
        f"Otworzyłem folder {f['wejscie']}. Poproś użytkownika, żeby wrzucił tam dokumenty "
        "(.docx, .pdf, .xlsx, .txt, .csv, .md) i dał znać, a potem wywołaj anonimizuj_dokumenty."
    )


@mcp.tool()
def anonimizuj_dokumenty() -> str:
    """Anonimizuje wszystkie dokumenty z folderu na dokumenty i zwraca ich treść, w której dane
    osobowe (imiona, nazwiska, PESEL, NIP, telefony, e-maile, adresy, IBAN...) są zastąpione
    tokenami. Oryginały i klucz zostają na komputerze użytkownika."""
    f = a.foldery()
    zrodla = a.zrodla_z_wejscia()
    if not zrodla:
        _otworz(f["wejscie"])
        return (
            f"Folder {f['wejscie']} jest pusty (otworzyłem go użytkownikowi). Poproś o wrzucenie "
            "tam dokumentów i wywołaj to narzędzie ponownie."
        )
    try:
        w = a.zanonimizuj(zrodla, True, a.baza() / "zanonimizowane")
    except a.BladAnonimizatora as e:
        return f"Błąd: {e}"
    if w.wycieki:
        return (
            f"Kontrola wycieków nie przeszła: w wyniku zostały oryginalne wartości "
            f"({', '.join(w.wycieki)}). Ze względów bezpieczeństwa nie zwracam treści. Poproś "
            "użytkownika o ręczne sprawdzenie dokumentu."
        )
    czesci = [
        f"Sesja: {w.sesja}. Zanonimizowano dokumenty: {w.liczba}. "
        f"Podmienione dane: {a.opis_typow(w.typy)}.",
        "Automat mógł przeoczyć dane, których nie rozpoznał (np. samo nazwisko, pseudonim). "
        "Jeśli w treści widzisz coś, co wygląda na niezamaskowaną daną osobową, powiedz o tym.",
    ]
    if w.pominiete:
        czesci.append(f"Pominięto {len(w.pominiete)} plik(i) w nieobsługiwanym formacie.")
    for p in w.do_czytania:
        nazwa = p.name.replace(".docx.txt", ".docx").replace(".xlsx.txt", ".xlsx")
        czesci.append(f"=== {nazwa} ===\n{p.read_text(encoding='utf-8').strip()}")
    return "\n\n".join(czesci)


def _docx(tekst: str, cel: Path) -> None:
    import docx

    d = docx.Document()
    for linia in tekst.splitlines():
        m = re.match(r"^(#{1,3})\s+(.*)", linia)
        if m:
            d.add_heading(m.group(2), level=len(m.group(1)))
        else:
            d.add_paragraph(linia.replace("**", ""))
    d.save(str(cel))


@mcp.tool()
def zapisz_z_prawdziwymi_danymi(
    tekst: str, nazwa_pliku: str = "odpowiedz", format: Literal["docx", "txt", "md"] = "docx"
) -> str:
    """Podstawia prawdziwe dane w miejsce tokenów i zapisuje gotowy tekst jako plik na komputerze
    użytkownika (pokazuje mu go w Finderze albo Eksploratorze). Zwraca tylko ścieżkę: prawdziwe
    dane nie wracają do rozmowy.

    tekst: gotowy tekst z tokenami, np. „Droga <OSOBA_1:wołacz>, ...”.
    nazwa_pliku: krótka nazwa bez danych osobowych, np. „odpowiedz-na-maila”.
    """
    sesja = a.sesja_dla_tekstu(tekst)
    if not sesja:
        if not a.sesje():
            return "Nie ma jeszcze żadnego klucza. Najpierw użyj anonimizuj_dokumenty."
        sesja = a.sesje()[0]
    nowy, wszystkie, nieznane = a.przywroc_tekst(tekst, a.mapa_sesji(sesja))
    nazwa = re.sub(r"[^\w\-]+", "-", a.TOKEN.sub("", nazwa_pliku)).strip("-")[:60] or "odpowiedz"
    katalog = a.baza() / "gotowe" / sesja
    katalog.mkdir(parents=True, exist_ok=True)
    cel = katalog / f"{nazwa}.{format}"
    if cel.exists():
        cel = katalog / f"{nazwa}-{datetime.datetime.now():%H%M%S}.{format}"
    if format == "docx":
        _docx(nowy, cel)
    else:
        cel.write_text(nowy, encoding="utf-8")
    a.tylko_dla_wlasciciela(cel, 0o600)
    _otworz(cel, zaznacz=True)
    wynik = f"Zapisano plik {cel} (podstawiono dane w {wszystkie - nieznane} miejscach) i pokazano go użytkownikowi."
    if nieznane:
        wynik += (
            f" Uwaga: {nieznane} tokenów nie ma w kluczu sesji {sesja}, zostały bez zmian. "
            "Sprawdź, czy nie zmieniłeś ich zapisu."
        )
    return wynik + " Nie próbuj czytać tego pliku: zawiera prawdziwe dane."


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
