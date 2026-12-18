---
name: anonimizacja
description: Anonimizuje lokalnie dokumenty z danymi osobowymi (klientki, klienci, umowy, faktury, notatki, listy kontaktów, arkusze) zanim Claude je przeczyta, i przywraca dane w gotowym wyniku. Używaj zawsze, gdy użytkownik chce pracować na pliku z danymi osobowymi lub firmowymi, mówi o anonimizacji, pseudonimizacji, RODO, danych klientów, PESEL, NIP, albo wspomina folder Anonimizator / do-anonimizacji.
allowed-tools:
  - Bash(anonimizuj)
  - Bash(anonimizuj *)
  - Bash(odanonimizuj *)
---

# Anonimizacja dokumentów przed pracą z Claude

Twoim zadaniem jest pracować na dokumentach z danymi osobowymi **bez oglądania tych danych**. Oryginały leżą w folderze bazowym `~/Anonimizator`, do którego nie masz dostępu (strażnik blokuje Read, Grep, Glob i polecenia powłoki z tą ścieżką). Widzisz tylko wersje z tokenami, np. `<OSOBA_1>`, `<PESEL_1>`.

## Zanim zaczniesz

- Jeśli użytkownik **wkleił albo załączył** dokument z danymi bezpośrednio w czacie, te dane już do Ciebie dotarły. Powiedz to wprost i spokojnie, nie powtarzaj ich, i wyjaśnij, jak następnym razem zrobić to bezpiecznie (krok 1).
- Nigdy nie czytaj, nie listuj i nie przeszukuj `~/Anonimizator` ani pliku wskazanego przez użytkownika, zanim go zanonimizujesz. Nie próbuj obchodzić strażnika.

## Krok 1: dokument trafia do folderu wejściowego

Poproś użytkownika, żeby wrzucił plik (przez Findera albo Eksplorator plików) do:

`~/Anonimizator/do-anonimizacji/` (na Windowsie `C:\Users\<użytkownik>\Anonimizator\do-anonimizacji\`)

Obsługiwane: .docx, .xlsx, .pdf (z warstwą tekstową), .txt, .md, .csv, .tsv, .json, .html. Pliki .doc, .pages i .odt trzeba najpierw zapisać jako .docx. Skan bez tekstu nie zadziała.

Jeśli plik z danymi leży już w folderze projektu, możesz uruchomić `anonimizuj ŚCIEŻKA` bez czytania go wcześniej.

## Krok 2: anonimizacja

Uruchom w narzędziu **Bash** (na Windowsie to Git Bash, nie PowerShell), bez argumentów, bez `cd` i bez łączenia z innymi poleceniami:

```bash
anonimizuj
```

Polecenie przetworzy wszystkie pliki z folderu wejściowego, przeniesie oryginały do archiwum w folderze bazowym i zapisze wyniki w `./zanonimizowane/<sesja>/` jako `dokument-1…`. Wypisze tylko liczby i ścieżki, nie dane. Pierwsze uruchomienie instaluje silnik polanon (ok. 50 MB), więc może potrwać minutę.

- Jeśli wynik zawiera **„UWAGA: w wynikach nadal widać oryginalne wartości”**, nie czytaj plików i poproś użytkownika o ręczne sprawdzenie.
- Czytaj pliki oznaczone `<- czytaj ten` (dla .docx i .xlsx to wersja `.txt` obok).
- Przekaż użytkownikowi krótko, co zostało podmienione (typy i liczby z podsumowania), i przypomnij, że automat może przeoczyć np. samo nazwisko bez imienia albo pseudonim. Jeśli w tekście zauważysz coś, co wygląda na niezamaskowaną daną osobową, powiedz o tym **bez cytowania** tej wartości.

## Krok 3: praca na tokenach

Zasady pisania z tokenami (z dokumentacji polanon):

- Przepisuj token dokładnie: `<OSOBA_1>`, bez odmiany, bez zmiany liter, bez spacji w środku. Nie wymyślaj nowych tokenów i nie zgaduj, kto się pod nimi kryje.
- Osobę w innym przypadku oznacz dopiskiem: `Szanowna Pani <OSOBA_1:wołacz>`, `wizyta <OSOBA_1:dopełniacz>`, `rozmawiałam z <OSOBA_1:narzędnik>`, `dziękuję <OSOBA_1:celownik>`. Same nazwisko: `<OSOBA_1:nazwisko>`, `<OSOBA_1:nazwisko:celownik>`.
- `<OSOBA_1:celownik>` to ta sama osoba co `<OSOBA_1>`.

Gotowy wynik zapisz do pliku w projekcie (np. `odpowiedz.md` albo `.docx`), z tokenami.

## Krok 4: przywrócenie danych

```bash
odanonimizuj odpowiedz.md --otworz
```

Polecenie samo dobierze klucz z ostatniej sesji (albo z folderu `zanonimizowane/<sesja>/`, jeśli plik tam leży). Inną sesję wskażesz przez `--sesja RRRRMMDD-GGMMSS`. Wynik z prawdziwymi danymi trafia do `~/Anonimizator/odanonimizowane/<sesja>/`, a `--otworz` pokazuje go w Finderze (macOS) albo w Eksploratorze plików (Windows).

**Nie czytaj pliku z przywróconymi danymi.** Podaj użytkownikowi ścieżkę i powiedz, że może go otworzyć sam.

## Czego to nie załatwia

To pseudonimizacja, nie anonimizacja: dla użytkownika, który ma klucz, to nadal dane osobowe. Po wyroku TSUE C-413/23 P (4.09.2025) dla odbiorcy bez klucza (np. dostawcy modelu) mogą nimi nie być, ale tylko wtedy, gdy nic nie zostało przeoczone i kontekst nie wskazuje osoby. Jeśli użytkownik pyta o RODO, przedstaw obie strony, poleć plan z umową powierzenia (DPA) jako bezpieczniejszy wariant i zaznacz, że to nie porada prawna. Treść dokumentu (np. opis przeciwwskazań zdrowotnych) zostaje bez zmian. Jeśli dokument zawiera dane o zdrowiu, zwróć na to uwagę użytkownika.
