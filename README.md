# Anonimizator dokumentów dla czatów AI

Narzędzie, które **lokalnie** pseudonimizuje polskie dokumenty, zanim zobaczy je asystent AI, a potem przywraca prawdziwe dane w gotowym wyniku. Działa na dwa sposoby:

- **[Z dowolnym czatem](#chatgpt-gemini-i-inne-czaty)** (ChatGPT, Gemini, Copilot, Claude.ai, Le Chat…): dwa pliki do dwukliku, Anonimizuj i Odanonimizuj, a tekst przenosisz przez schowek.
- **[Jako wtyczka do Claude Code](#instalacja-w-claude-code)**: Claude sam anonimizuje pliki, a strażnik nie pozwala mu zajrzeć do oryginałów.
- **[W Codexie](#codex-aplikacja-chatgpt-na-komputer)** (aplikacja ChatGPT na komputer i Codex CLI): tak samo jak w Claude Code, ze skillem i strażnikiem.

- **Silnik:** [polanon](https://github.com/boromat/polanon) (MIT). Działa offline i bez dużego modelu AI. Rozpoznaje PESEL, NIP, REGON, IBAN i numer dowodu (ze sprawdzaniem sum kontrolnych), imiona i nazwiska **w każdym przypadku**, adresy, kody pocztowe, telefony, e-maile i firmy.
- **Strażnik (Claude Code i Codex):** hook, który nie pozwala Claude'owi czytać, przeszukiwać ani listować folderu z oryginałami.
- **Formaty:** .docx, .xlsx, .pdf (z warstwą tekstową), .txt, .md, .csv, .tsv, .json, .html.

```
Notatka:  Pani Annie Kowalczyk poleciłam masaż. PESEL 85031201233, tel. 601 234 567.
Claude:   Pani <OSOBA_1:celownik> poleciłam masaż. PESEL <PESEL_1>, tel. <TELEFON_1>.
Odpowiedź Claude'a: „Droga <OSOBA_1:wołacz>, …”  →  po odanonimizowaniu: „Droga Anno Kowalczyk, …”
```

## ChatGPT, Gemini i inne czaty

Czat w przeglądarce nie może uruchomić programu na twoim komputerze, więc anonimizujesz sama, dwoma kliknięciami.

**Raz, na początek:**
1. Zainstaluj Pythona 3.11+ (tabela [Wymagania](#wymagania); Git for Windows do tego trybu nie jest potrzebny).
2. Pobierz [ZIP z tym repozytorium](https://github.com/kasiabernad/anonimizator-claude/archive/refs/heads/main.zip) i rozpakuj go w stałym miejscu, np. w Dokumentach.
3. Kliknij dwukrotnie **Anonimizuj** (`Anonimizuj.command` na macOS, `Anonimizuj.bat` na Windowsie). Za pierwszym razem pobierze silnik polanon (ok. 50 MB) i utworzy folder `Anonimizator` w twoim katalogu domowym.
   - macOS przy pliku z internetu może napisać, że „nie można go otworzyć”: kliknij go prawym przyciskiem → **Otwórz** → **Otwórz**. Tylko za pierwszym razem.
   - Windows może pokazać „System Windows ochronił ten komputer”: **Więcej informacji** → **Uruchom mimo to**.

**Za każdym razem:**
1. Wrzuć dokumenty do `Anonimizator/do-anonimizacji` (na Windowsie możesz też przeciągnąć plik na `Anonimizuj.bat`).
2. Kliknij **Anonimizuj**. Tekst z tokenami trafi do **schowka**, razem z krótką instrukcją dla czatu, a oryginały przeniosą się do `Anonimizator/oryginaly`.
3. Wklej go do czatu (Cmd+V / Ctrl+V) i dopisz, co czat ma zrobić, np. „napisz odpowiedź na tego maila”. Zanim wyślesz, rzuć okiem na tekst.
4. Skopiuj odpowiedź czatu (przycisk kopiowania pod odpowiedzią) i kliknij **Odanonimizuj**. Gotowy tekst z prawdziwymi danymi będzie w schowku i w pliku w `Anonimizator/odanonimizowane`.
   - Jeśli czat dał ci plik (.docx, .txt, .md), wrzuć go do `Anonimizator/do-odanonimizowania` i kliknij **Odanonimizuj**.

Zamiast wklejać tekst, możesz załączyć do czatu pliki `dokument-N` z folderu `Anonimizator/zanonimizowane`. Wtedy wklej mu też pierwszy akapit z `DO-WKLEJENIA.txt`: to instrukcja, żeby nie zmieniał tokenów.

Na Linuksie: `python3 lib/uruchom.py anonimizuj` i `python3 lib/uruchom.py odanonimizuj` (schowek przez `wl-copy` albo `xclip`).

## Codex (aplikacja ChatGPT na komputer)

Codex ma dostęp do terminala i plików, tak jak Claude Code, więc działa tu ta sama wersja: skill mówi Codexowi, jak anonimizować, a strażnik (hook) nie pozwala mu zajrzeć do oryginałów. Wklej Codexowi:

```
Zainstaluj mi anonimizator dokumentów z https://github.com/kasiabernad/anonimizator-claude:
1. Sprawdź, czy mam git i Pythona 3.11 lub nowszego (na macOS systemowy python3 to 3.9 i jest za stary), a na Windowsie także Git for Windows (Git Bash). Jeśli czegoś brakuje, zapytaj mnie, czy to zainstalować: na macOS przez Homebrew (brew install python@3.12), na Windowsie przez winget (winget install Python.Python.3.12, winget install Git.Git). Instaluj dopiero po mojej zgodzie.
2. Pobierz program: git clone https://github.com/kasiabernad/anonimizator-claude ~/.anonimizator (jeśli folder już jest: git -C ~/.anonimizator pull).
3. Uruchom: bash ~/.anonimizator/codex/instaluj.sh
4. Powiedz mi, czy się udało, i przypomnij, że muszę uruchomić Codex ponownie i zatwierdzić nowy hook.
Od teraz, gdy pracuję na plikach z danymi osobowymi, używaj skilla anonimizacja: ja wrzucam pliki do ~/Anonimizator/do-anonimizacji, ty pracujesz tylko na wersji z tokenami. Jeśli wkleję dane do czatu, zwróć mi uwagę.
```

Instalator:
- dodaje skill do `~/.agents/skills/anonimizacja`;
- dopisuje strażnika do `~/.codex/hooks.json` (pozostałe hooki zostają);
- tworzy folder `~/Anonimizator/do-anonimizacji` i instaluje silnik polanon.

Codex wymaga, żeby nowy hook zatwierdzić, zanim zacznie działać (w Codex CLI: polecenie `/hooks`). Polecenia anonimizatora zapisują pliki w `~/Anonimizator`, poza folderem roboczym, więc Codex poprosi o zgodę na ich wykonanie poza sandboxem. Aktualizacja: `git -C ~/.anonimizator pull`. Odinstalowanie: usuń `~/.agents/skills/anonimizacja` i wpis ze `straznik.sh` z `~/.codex/hooks.json`.

Uwaga: wersję dla Codexa sprawdziłam testami strażnika i instalatora, ale nie w działającym Codexie. Format danych, które Codex przekazuje hookom, opisałam na podstawie dokumentacji.

## Instalacja w Claude Code

W Claude Code (w terminalu albo w zakładce Code aplikacji Claude):

```
/plugin marketplace add kasiabernad/anonimizator-claude
/plugin install anonimizator@anonimizator
```

To samo z terminala (Claude może to wykonać za Ciebie):

```bash
claude plugin marketplace add kasiabernad/anonimizator-claude
claude plugin install anonimizator@anonimizator
```

Potem uruchom Claude Code ponownie. Przy pierwszym użyciu wtyczka sama zainstaluje polanon (ok. 50 MB) do `~/Anonimizator/.venv`.

### Wymagania

| | macOS | Windows | Linux |
|---|---|---|---|
| Python 3.11+ | `brew install python@3.12` (systemowy 3.9 jest za stary) | `winget install Python.Python.3.12` albo [python.org](https://www.python.org/downloads/) | z menedżera pakietów |
| Powłoka bash (tylko Claude Code) | wbudowana | **[Git for Windows](https://git-scm.com/downloads/win)** (Git Bash) | wbudowana |

Wtyczka sama znajdzie Pythona (`python3`, `python` albo `py -3`). Na Windowsie **Git for Windows jest wymagany**: przez Git Bash Claude Code uruchamia skrypty wtyczki i strażnika. Bez Git Bash strażnik nie wystartuje i Claude Code będzie blokować operacje. To bezpieczniejsze niż ciche przepuszczanie wszystkiego, ale wtyczka nie będzie wtedy działać. Jeśli Claude Code nie widzi Git Bash, ustaw `CLAUDE_CODE_GIT_BASH_PATH` (zob. [dokumentację](https://code.claude.com/docs/en/setup)).

Na Windowsie folder bazowy to `C:\Users\<Ty>\Anonimizator`. Strażnik rozpoznaje ścieżki zapisane jako `C:\...`, `C:/...`, `/c/...`, `~`, `$HOME`, `$env:USERPROFILE` i `%USERPROFILE%`, bez względu na wielkość liter, a także polecenia PowerShella (np. `Get-ChildItem -Recurse`).

## Jak używać

1. Wrzuć dokument do folderu **`~/Anonimizator/do-anonimizacji/`**. Folder powstaje sam przy starcie sesji.
2. Napisz do Claude'a, np. *„zanonimizuj dokument, który wrzuciłam, i przygotuj na jego podstawie mail do klientki”*.
3. Claude uruchomi `anonimizuj`, przeczyta tylko wersję z tokenami z `./zanonimizowane/` i zapisze wynik z tokenami.
4. Claude uruchomi `odanonimizuj wynik.md --otworz`. Plik z prawdziwymi danymi pojawi się w `~/Anonimizator/odanonimizowane/` i pokaże się w Finderze albo w Eksploratorze plików. Claude go nie czyta.

> **Nie wklejaj i nie załączaj dokumentu w oknie czatu.** To, co wkleisz, trafia do modelu od razu, zanim cokolwiek zdąży to zanonimizować.

## Gdzie co leży

| Folder | Co tam jest | Czy Claude widzi |
|---|---|---|
| `~/Anonimizator/do-anonimizacji/` | Tu wrzucasz dokumenty | Nie |
| `~/Anonimizator/oryginaly/<sesja>/` | Oryginały po przetworzeniu | Nie |
| `~/Anonimizator/.klucze/` | Klucz (token → prawdziwa wartość), raport, spis nazw plików | Nie |
| `~/Anonimizator/odanonimizowane/<sesja>/` | Wyniki z przywróconymi danymi | Nie |
| `./zanonimizowane/<sesja>/` (w projekcie) | Dokumenty z tokenami | **Tak** |
| `~/Anonimizator/zanonimizowane/<sesja>/` | Tryb czatów: dokumenty z tokenami i `DO-WKLEJENIA.txt` | To wysyłasz do czatu |
| `~/Anonimizator/do-odanonimizowania/` | Tryb czatów: pliki od czatu do przywrócenia | Nie dotyczy |

Nazwy plików też są zamieniane (`dokument-1.docx`), bo nazwa typu „umowa Anna Nowak.docx” sama jest daną osobową. Prawdziwe nazwy są w `~/Anonimizator/.klucze/<sesja>.pliki.json`.

Inny folder bazowy ustawisz zmienną `ANONIMIZATOR_DIR`.

## Ograniczenia (przeczytaj)

- **To pseudonimizacja, nie anonimizacja.** Klucz pozwala odtworzyć dane, więc dla Ciebie (administratora) to nadal dane osobowe (art. 4 pkt 5 i motyw 26 RODO; tak też [EROD, wytyczne 01/2025](https://edpb.europa.eu/system/files/2025-02/edpb_summary_202501_pseudonymisation_en.pdf)). Według wyroku TSUE z 4.09.2025 w sprawie [C-413/23 P (EDPS przeciwko SRB)](https://eur-lex.europa.eu/eli/C/2025/5551/oj/eng) dla odbiorcy, który nie ma klucza ani realnych środków, żeby kogoś zidentyfikować, takie dane mogą już nie być danymi osobowymi. To mocny argument, ale trzeba go ocenić dla konkretnego dokumentu: przeoczone dane albo kontekst (data, miejscowość, opis sytuacji) mogą wskazać osobę, a ciężar wykazania spoczywa na Tobie (art. 5 ust. 2). Dlatego **bezpieczniej** korzystać z planu z umową powierzenia (DPA), np. Claude Team albo API, ChatGPT Business/Enterprise, Gemini w Google Workspace, zwłaszcza przy danych o zdrowiu. Darmowe i prywatne plany czatów zwykle mogą używać rozmów do trenowania modeli, chyba że to wyłączysz w ustawieniach. To nie jest porada prawna.
- **Automat może coś przeoczyć,** np. samo nazwisko bez imienia, pseudonim, rzadkie imię albo opis, po którym da się kogoś rozpoznać („właścicielka kwiaciarni na rogu”). Na koniec `anonimizuj` sprawdza, czy w wyniku nie została żadna wartość z klucza, ale nie wykryje czegoś, czego nie rozpoznało wcześniej.
- **Treść zostaje.** Dane o zdrowiu (np. przeciwwskazania do zabiegu) nie są maskowane, bo to nie są identyfikatory. Takie fragmenty usuń samodzielnie, jeśli nie są potrzebne.
- **Strażnik to pas bezpieczeństwa, nie sejf.** Blokuje typowe drogi dostępu (narzędzia plikowe, polecenia ze ścieżką do bazy, rekursywne przeszukiwanie katalogu domowego, Spotlight), ale nie gwarantuje odporności na każde wymyślne polecenie. Możesz dodać własną regułę w `~/.claude/settings.json`:
  ```json
  { "permissions": { "deny": ["Read(~/Anonimizator/**)", "Edit(~/Anonimizator/**)"] } }
  ```
- Strażnik blokuje też Grep i Glob uruchomione na całym katalogu domowym, bo weszłyby do bazy. Pracuj w folderze projektu.
- **W trybie czatów nie ma strażnika.** Chroni cię tylko to, co wkleisz. Nie wklejaj i nie załączaj oryginałów, a w czacie nie dopisuj od siebie imion ani numerów.
- Czat może zmienić token (odmienić go, przetłumaczyć, wymyślić `<OSOBA_7>`). Odanonimizuj zostawi takie miejsca bez zmian i o nich napisze. Sprawdź wynik przed wysłaniem klientce.

## Testy

```bash
python tests/testy.py
```

Testy używają fikcyjnych danych z `tests/dane/` i tymczasowego folderu bazowego, a nie `~/Anonimizator`. Na GitHubie uruchamiają się automatycznie na Windowsie, macOS i Linuksie.

## Licencja

MIT. Silnik polanon ma własną licencję MIT ([boromat/polanon](https://github.com/boromat/polanon)).
