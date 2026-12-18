---
name: anonimizacja
description: Anonimizuje lokalnie dokumenty z danymi osobowymi (klientki, klienci, umowy, faktury, notatki, listy kontaktów, arkusze), zanim je przeczytasz, i przywraca dane w gotowym wyniku. Używaj zawsze, gdy użytkownik chce pracować na pliku z danymi osobowymi lub firmowymi, mówi o anonimizacji, pseudonimizacji, RODO, danych klientów, PESEL, NIP, albo wspomina folder Anonimizator / do-anonimizacji.
---

# Anonimizacja dokumentów (Codex)

Pracujesz na dokumentach z danymi osobowymi **bez oglądania tych danych**. Oryginały leżą w `~/Anonimizator`, do którego nie masz dostępu: hook-strażnik blokuje każde polecenie i każdą łatkę z tą ścieżką. Widzisz tylko wersje z tokenami, np. `<OSOBA_1>`, `<PESEL_1>`.

Program jest zainstalowany w `~/.anonimizator`. Oba polecenia zapisują pliki w `~/Anonimizator`, poza folderem roboczym, więc w sandboxie dostaną odmowę zapisu. Uruchamiaj je od razu z prośbą o zgodę na wykonanie poza sandboxem i wyjaśnij użytkownikowi, że to anonimizator.

## Zanim zaczniesz

- Jeśli użytkownik **wkleił albo załączył** dokument z danymi w czacie, te dane już do Ciebie dotarły. Powiedz to spokojnie, nie powtarzaj ich i wyjaśnij, jak następnym razem zrobić to bezpiecznie (krok 1).
- Nigdy nie czytaj, nie listuj i nie przeszukuj `~/Anonimizator`. Nie próbuj obchodzić strażnika.

## Krok 1: dokument trafia do folderu

Poproś użytkownika, żeby wrzucił plik (przez Findera albo Eksplorator plików) do `~/Anonimizator/do-anonimizacji/` (na Windowsie `C:\Users\<użytkownik>\Anonimizator\do-anonimizacji\`). Obsługiwane: .docx, .xlsx, .pdf z warstwą tekstową, .txt, .md, .csv, .tsv, .json, .html.

## Krok 2: anonimizacja

Uruchom dokładnie to polecenie, bez `cd` i bez łączenia z innymi:

```bash
bash "$HOME/.anonimizator/bin/anonimizuj"
```

Wyniki trafią do `./zanonimizowane/<sesja>/` w folderze roboczym. Polecenie wypisze tylko liczby i ścieżki.

- Jeśli wynik zawiera **„UWAGA: w wynikach nadal widać oryginalne wartości”**, nie czytaj plików i poproś użytkownika o ręczne sprawdzenie.
- Czytaj pliki oznaczone `<- czytaj ten` (dla .docx i .xlsx to wersja `.txt` obok).
- Powiedz krótko, co zostało podmienione, i przypomnij, że automat może przeoczyć np. samo nazwisko albo pseudonim. Jeśli coś wygląda na niezamaskowaną daną, powiedz o tym **bez cytowania**.

## Krok 3: praca na tokenach

- Przepisuj token dokładnie: `<OSOBA_1>`, bez odmiany i bez spacji w środku. Nie wymyślaj nowych tokenów.
- Osobę w innym przypadku oznacz dopiskiem: `Szanowna Pani <OSOBA_1:wołacz>`, `wizyta <OSOBA_1:dopełniacz>`, `dziękuję <OSOBA_1:celownik>`. Samo nazwisko: `<OSOBA_1:nazwisko>`.

Gotowy wynik zapisz w folderze roboczym (np. `odpowiedz.md`), z tokenami.

## Krok 4: przywrócenie danych

```bash
bash "$HOME/.anonimizator/bin/odanonimizuj" odpowiedz.md --otworz
```

Plik z prawdziwymi danymi trafi do `~/Anonimizator/odanonimizowane/<sesja>/` i pokaże się w Finderze albo Eksploratorze. **Nie czytaj go.** Podaj użytkownikowi ścieżkę.

## Czego to nie załatwia

To pseudonimizacja, nie anonimizacja: dla użytkownika z kluczem to nadal dane osobowe. Dla dostawcy modelu, który klucza nie ma, mogą nimi nie być (wyrok TSUE C-413/23 P), ale tylko gdy nic nie zostało przeoczone. Jeśli pytają o RODO, poleć plan z umową powierzenia (DPA) jako bezpieczniejszy i zaznacz, że to nie porada prawna. Dane o zdrowiu w treści nie są maskowane: zwróć na nie uwagę.
