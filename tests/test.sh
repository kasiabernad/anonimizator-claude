#!/bin/bash
# Testy na fikcyjnych danych. Nie dotykają ~/Anonimizator.
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"
export ANONIMIZATOR_DIR="$TMP/baza"
export PATH="$REPO/bin:$PATH"
[ -x "$REPO/.venv/bin/python" ] && export ANONIMIZATOR_PYTHON="$REPO/.venv/bin/python"
BLEDY=0
ok()   { echo "  ok    $1"; }
zle()  { echo "  BŁĄD  $1"; BLEDY=$((BLEDY+1)); }

echo "== anonimizacja"
mkdir -p "$ANONIMIZATOR_DIR/do-anonimizacji" "$TMP/projekt"
cp "$REPO/tests/dane/"* "$ANONIMIZATOR_DIR/do-anonimizacji/"
cp "$REPO/tests/dane/notatka.txt" "$ANONIMIZATOR_DIR/do-anonimizacji/umowa Anna Kowalczyk.txt"
cd "$TMP/projekt"
WYJ="$(anonimizuj)"; KOD=$?
[ $KOD -eq 0 ] && ok "anonimizuj zakończone kodem 0" || zle "anonimizuj kod $KOD"
for wartosc in "Kowalczyk" "85031201233" "601 234 567" "1234563218" "Lipowa" "Wiśniewsk" "example.com"; do
  echo "$WYJ" | grep -q "$wartosc" && zle "wyjście polecenia zawiera '$wartosc'" || true
  grep -rq "$wartosc" zanonimizowane && zle "wynik zawiera '$wartosc'" || true
done
ok "żadne fikcyjne dane nie wyciekły do wyjścia ani wyników"
ls zanonimizowane/*/ | grep -q "Kowalczyk" && zle "nazwa pliku zawiera nazwisko" || ok "nazwy plików neutralne"
[ -z "$(ls "$ANONIMIZATOR_DIR/do-anonimizacji")" ] && ok "oryginały przeniesione z folderu wejściowego" || zle "oryginały zostały w wejściu"
SESJA="$(ls zanonimizowane)"
grep -q "<OSOBA_1:celownik>" zanonimizowane/$SESJA/*.txt && ok "odmiana: <OSOBA_1:celownik>" || zle "brak tokenu z przypadkiem"
[ "$(stat -f %Lp "$ANONIMIZATOR_DIR/.klucze/$SESJA.json")" = "600" ] && ok "klucz ma uprawnienia 600" || zle "klucz ma złe uprawnienia"

echo "== odanonimizacja"
printf 'Droga <OSOBA_1:wołacz>,\nfaktura na NIP <NIP_1>.\n' > odpowiedz.md
WYJ="$(odanonimizuj odpowiedz.md)"
echo "$WYJ" | grep -q "Kowalczyk" && zle "odanonimizuj wypisało dane" || ok "odanonimizuj nie wypisuje danych"
grep -q "Droga Anno Kowalczyk" "$ANONIMIZATOR_DIR/odanonimizowane/$SESJA/odpowiedz.md" && ok "wołacz: 'Droga Anno Kowalczyk'" || zle "zła odmiana po przywróceniu"
"$REPO/.venv/bin/python" - <<PY
import docx
d = docx.Document(); d.add_paragraph("Dziękuję <OSOBA_1:celownik>, NIP <NIP_1>."); d.save("odp.docx")
PY
odanonimizuj odp.docx >/dev/null
"$REPO/.venv/bin/python" -c "import docx,sys; t=docx.Document(sys.argv[1]).paragraphs[0].text; sys.exit(0 if 'Annie Kowalczyk' in t and '1234563218' in t else 1)" "$ANONIMIZATOR_DIR/odanonimizowane/$SESJA/odp.docx" && ok "przywracanie w .docx" || zle "przywracanie w .docx"

echo "== strażnik"
straz() { # $1 = opis, $2 = oczekiwany kod, $3 = JSON tool_input, $4 = narzędzie
  echo "{\"tool_name\":\"$4\",\"tool_input\":$3,\"cwd\":\"$TMP/projekt\"}" | python3 "$REPO/hooks/straznik.py" 2>/dev/null
  [ $? -eq "$2" ] && ok "$1" || zle "$1"
}
B="$ANONIMIZATOR_DIR"
straz "blokuje Read oryginału"            2 "{\"file_path\":\"$B/oryginaly/$SESJA/notatka.txt\"}" Read
straz "blokuje Read klucza"               2 "{\"file_path\":\"$B/.klucze/$SESJA.json\"}" Read
straz "blokuje Read odanonimizowanych"    2 "{\"file_path\":\"$B/odanonimizowane/$SESJA/odpowiedz.md\"}" Read
straz "blokuje cat w powłoce"             2 "{\"command\":\"cat $B/.klucze/*.json\"}" Bash
straz "blokuje ls folderu wejściowego"    2 "{\"command\":\"ls ~/Anonimizator/do-anonimizacji\"}" Bash
straz "blokuje grep -r po folderze nad bazą" 2 "{\"command\":\"grep -r PESEL $TMP\"}" Bash
straz "blokuje find /"                    2 "{\"command\":\"find / -name '*.json'\"}" Bash
straz "blokuje mdfind"                    2 "{\"command\":\"mdfind Kowalczyk\"}" Bash
straz "blokuje Grep po folderze nad bazą" 2 "{\"pattern\":\"PESEL\",\"path\":\"$TMP\"}" Grep
ANONIMIZATOR_DIR="$HOME/Anonimizator" straz "domyślna baza: blokuje grep -r ~" 2 "{\"command\":\"grep -r PESEL ~\"}" Bash
ANONIMIZATOR_DIR="$HOME/Anonimizator" straz "domyślna baza: blokuje Grep po \$HOME" 2 "{\"pattern\":\"PESEL\",\"path\":\"$HOME\"}" Grep
ANONIMIZATOR_DIR="$HOME/Anonimizator" straz "domyślna baza: blokuje cat ~/Anonimizator/.klucze" 2 "{\"command\":\"cat ~/Anonimizator/.klucze/a.json\"}" Bash
straz "blokuje Glob w bazie"              2 "{\"pattern\":\"**/*\",\"path\":\"$B\"}" Glob
straz "blokuje doklejenie do anonimizuj"  2 "{\"command\":\"anonimizuj; cat $B/.klucze/x.json\"}" Bash
straz "przepuszcza anonimizuj"            0 "{\"command\":\"anonimizuj\"}" Bash
straz "przepuszcza odanonimizuj"          0 "{\"command\":\"odanonimizuj odpowiedz.md --otworz\"}" Bash
straz "przepuszcza Read wyniku z tokenami" 0 "{\"file_path\":\"$TMP/projekt/zanonimizowane/$SESJA/dokument-1.txt\"}" Read
straz "przepuszcza zwykłe polecenia"      0 "{\"command\":\"ls -la && git status\"}" Bash
straz "przepuszcza Grep w projekcie"      0 "{\"pattern\":\"OSOBA\",\"path\":\"$TMP/projekt\"}" Grep

rm -rf "$TMP"
echo
[ $BLEDY -eq 0 ] && echo "WSZYSTKIE TESTY PRZESZŁY" || { echo "Błędów: $BLEDY"; exit 1; }
