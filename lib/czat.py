"""Tryb dla czatów w przeglądarce i aplikacjach: ChatGPT, Gemini, Copilot, Claude.ai i inne.

Czat nie uruchomi programu na komputerze, więc robi to człowiek, dwoma kliknięciami:
  Anonimizuj   – pliki z ~/Anonimizator/do-anonimizacji -> tekst z tokenami w schowku
  Odanonimizuj – odpowiedź czatu ze schowka (albo pliki z do-odanonimizowania) -> prawdziwe dane

Tu, inaczej niż w trybie Claude Code, wyjście czyta tylko człowiek na własnym komputerze.
"""

from __future__ import annotations

import datetime
import os
import shutil
import subprocess
import sys
from pathlib import Path

import anonimizator as a

PODZIAL = "\n\n" + "=" * 60 + "\n"


def nie_otwieraj() -> bool:
    return bool(os.environ.get("ANONIMIZATOR_NIE_OTWIERAJ"))


def otworz(p: Path) -> None:
    """Otwiera plik albo folder w domyślnym programie."""
    if nie_otwieraj():
        return
    if sys.platform == "darwin":
        subprocess.run(["open", str(p)], check=False)
    elif os.name == "nt":
        os.startfile(str(p))  # type: ignore[attr-defined]
    else:
        subprocess.run(["xdg-open", str(p)], check=False)


def pokaz(p: Path) -> None:
    if not nie_otwieraj():
        a.pokaz_w_menedzerze_plikow(p)


# --- schowek ---------------------------------------------------------------------------

def _plik_schowka() -> Path | None:
    p = os.environ.get("ANONIMIZATOR_SCHOWEK_PLIK")  # dla testów
    return Path(p) if p else None


def _powershell(skrypt: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", skrypt],
        capture_output=True, timeout=30,
    )


def do_schowka(tekst: str) -> bool:
    p = _plik_schowka()
    if p:
        p.write_text(tekst, encoding="utf-8")
        return True
    try:
        if sys.platform == "darwin":
            return subprocess.run(
                ["pbcopy"], input=tekst.encode("utf-8"), env=dict(os.environ, LC_CTYPE="UTF-8"),
            ).returncode == 0
        if os.name == "nt":
            # Przez plik, bo przekazanie polskich znaków potokiem do PowerShella bywa zawodne.
            tmp = a.foldery()["klucze"] / "schowek.tmp"
            tmp.write_text(tekst, encoding="utf-8")
            try:
                sciezka = str(tmp).replace("'", "''")
                w = _powershell(
                    f"Set-Clipboard -Value (Get-Content -Raw -Encoding UTF8 -LiteralPath '{sciezka}')"
                )
            finally:
                tmp.unlink(missing_ok=True)
            return w.returncode == 0
        for polecenie in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "-ib"]):
            if shutil.which(polecenie[0]):
                return subprocess.run(polecenie, input=tekst.encode("utf-8")).returncode == 0
    except (OSError, subprocess.SubprocessError):
        pass
    return False


def ze_schowka() -> str | None:
    p = _plik_schowka()
    if p:
        return p.read_text(encoding="utf-8") if p.exists() else ""
    try:
        if sys.platform == "darwin":
            w = subprocess.run(["pbpaste"], capture_output=True, env=dict(os.environ, LC_CTYPE="UTF-8"))
            return w.stdout.decode("utf-8", "replace") if w.returncode == 0 else None
        if os.name == "nt":
            w = _powershell(
                "[Console]::OutputEncoding = [Text.Encoding]::UTF8; Get-Clipboard -Raw"
            )
            return w.stdout.decode("utf-8", "replace") if w.returncode == 0 else None
        for polecenie in (["wl-paste", "-n"], ["xclip", "-selection", "clipboard", "-o"], ["xsel", "-ob"]):
            if shutil.which(polecenie[0]):
                w = subprocess.run(polecenie, capture_output=True)
                return w.stdout.decode("utf-8", "replace") if w.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        pass
    return None


# --- polecenia -------------------------------------------------------------------------

def folder_wynikow() -> Path:
    return a.baza() / "zanonimizowane"


def folder_odpowiedzi() -> Path:
    p = a.baza() / "do-odanonimizowania"
    p.mkdir(parents=True, exist_ok=True)
    return p


def anonimizuj(pliki: list[str]) -> int:
    f = a.foldery()
    folder_odpowiedzi()
    z_wejscia = not pliki
    zrodla = a.zrodla_z_wejscia() if z_wejscia else [Path(p).resolve() for p in pliki]
    if not zrodla:
        print("Folder na dokumenty jest pusty:")
        print(f"  {f['wejscie']}")
        print()
        print("Otwieram go. Wrzuć tam dokumenty z danymi (.docx, .pdf, .xlsx, .txt, .csv, .md)")
        print("i uruchom Anonimizuj jeszcze raz.")
        otworz(f["wejscie"])
        return 0

    print(f"Anonimizuję {len(zrodla)} plik(i), to może potrwać kilkanaście sekund...")
    w = a.zanonimizuj(zrodla, z_wejscia, folder_wynikow())
    print()
    print("Podmienione dane: " + a.opis_typow(w.typy))
    if w.pominiete:
        print("Pominięte (nieobsługiwany format): " + ", ".join(p.name for p in w.pominiete))
    if w.wycieki:
        print()
        print(f"UWAGA: w wyniku nadal są oryginalne wartości ({', '.join(w.wycieki)}).")
        print("Nie wysyłaj go do czatu. Sprawdź dokument ręcznie:")
        print(f"  {w.katalog}")
        pokaz(w.katalog)
        return 3

    czesci = [polanon_instrukcja()]
    for p in w.do_czytania:
        nazwa = p.name.replace(".docx.txt", ".docx").replace(".xlsx.txt", ".xlsx")
        czesci.append(f"[{nazwa}]\n{p.read_text(encoding='utf-8').strip()}")
    do_wklejenia = w.katalog / "DO-WKLEJENIA.txt"
    do_wklejenia.write_text(PODZIAL.join(czesci) + "\n", encoding="utf-8")

    print("Kontrola wycieków: OK.")
    print()
    if do_schowka(do_wklejenia.read_text(encoding="utf-8")):
        print("Tekst z tokenami jest w SCHOWKU. Wklej go do czatu (Cmd+V / Ctrl+V) i dopisz,")
        print("co czat ma z nim zrobić.")
    else:
        print("Nie udało się skopiować do schowka. Otwórz plik DO-WKLEJENIA.txt,")
        print("zaznacz wszystko i skopiuj do czatu.")
    print()
    print("Zamiast wklejać, możesz też załączyć pliki dokument-N z otwartego folderu.")
    print("Wtedy wklej do czatu przynajmniej pierwszy akapit z DO-WKLEJENIA.txt (instrukcję o tokenach).")
    print()
    print("Przed wysłaniem rzuć okiem na tekst: automat może przeoczyć np. samo nazwisko,")
    print("pseudonim albo dane zdrowotne opisane słowami.")
    print(f"Oryginały przeniosłam do: {f['oryginaly'] / w.sesja}")
    pokaz(do_wklejenia)
    return 0


def polanon_instrukcja() -> str:
    return (
        a.polanon.token_instructions("pl")
        + "\nW odpowiedzi używaj tych samych tokenów, żeby dało się je potem zamienić z powrotem."
    )


def odanonimizuj(pliki: list[str]) -> int:
    f = a.foldery()
    if not a.sesje():
        print("Nie ma jeszcze żadnego klucza. Najpierw użyj Anonimizuj.")
        return 1
    stempel = datetime.datetime.now().strftime("%H%M%S")
    odpowiedzi = folder_odpowiedzi()
    zrodla = [Path(p).resolve() for p in pliki] or sorted(
        p for p in odpowiedzi.iterdir() if p.is_file() and not p.name.startswith(".")
    )

    if zrodla:
        ostatni = None
        for p in zrodla:
            if p.suffix.lower() not in a.TEKSTOWE | {".docx"}:
                print(f"Pomijam {p.name}: obsługuję .docx i pliki tekstowe.")
                continue
            tresc = a.tekst_z_docx(p) if p.suffix.lower() == ".docx" else p.read_text(encoding="utf-8")
            sesja = a.sesja_dla_tekstu(tresc) or a.sesje()[0]
            cel, tokeny, nieznane = a.przywroc_plik(p, sesja, f["wyniki"] / sesja)
            print(f"{p.name}: przywrócono {tokeny} miejsc -> {cel}")
            if nieznane:
                print(f"  {nieznane} tokenów nie ma w kluczu, zostały bez zmian.")
            if p.parent == odpowiedzi:
                p.unlink()
            ostatni = cel
        if ostatni:
            pokaz(ostatni)
        return 0

    tekst = ze_schowka()
    if tekst is None:
        print("Nie mam dostępu do schowka. Zapisz odpowiedź czatu jako plik w folderze:")
        print(f"  {odpowiedzi}")
        print("i uruchom Odanonimizuj jeszcze raz.")
        otworz(odpowiedzi)
        return 1
    sesja = a.sesja_dla_tekstu(tekst)
    if not sesja:
        print("W schowku nie ma tokenów takich jak <OSOBA_1>.")
        print("Skopiuj odpowiedź czatu (przycisk kopiowania pod odpowiedzią) i uruchom Odanonimizuj ponownie.")
        print("Plik pobrany z czatu (.docx, .txt, .md) wrzuć do folderu:")
        print(f"  {odpowiedzi}")
        return 1

    nowy, wszystkie, nieznane = a.przywroc_tekst(tekst, a.mapa_sesji(sesja))
    cel_dir = f["wyniki"] / sesja
    cel_dir.mkdir(parents=True, exist_ok=True)
    cel = cel_dir / f"odpowiedz-{stempel}.txt"
    cel.write_text(nowy, encoding="utf-8")
    a.tylko_dla_wlasciciela(cel, 0o600)
    print(f"Przywrócono dane w {wszystkie - nieznane} miejscach.")
    if nieznane:
        print(f"Uwaga: {nieznane} tokenów nie ma w kluczu, zostały bez zmian (czat mógł je wymyślić).")
    if do_schowka(nowy):
        print("Gotowy tekst z prawdziwymi danymi jest w SCHOWKU.")
    print(f"Zapisany też w: {cel}")
    otworz(cel)
    return 0


def main() -> None:
    polecenie, *pliki = sys.argv[1:] or ["anonimizuj"]
    if polecenie == "anonimizuj":
        sys.exit(anonimizuj(pliki))
    if polecenie == "odanonimizuj":
        sys.exit(odanonimizuj(pliki))
    sys.exit(f"Nieznane polecenie: {polecenie}")


if __name__ == "__main__":
    main()
