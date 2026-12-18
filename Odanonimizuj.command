#!/bin/bash
# macOS: kliknij dwukrotnie w Finderze. Tryb dla czatów (ChatGPT, Gemini i inne).
cd "$(dirname "$0")" || exit 1
. lib/znajdz-pythona.sh
if ! znajdz_pythona 3 11; then
  echo "Anonimizator potrzebuje Pythona 3.11 lub nowszego."
  echo "Zainstaluj go poleceniem:  brew install python@3.12   (Homebrew: https://brew.sh)"
  echo "albo instalatorem z https://www.python.org/downloads/ i uruchom ten plik ponownie."
  exit 1
fi
"${PYTHON_CMD[@]}" lib/uruchom.py odanonimizuj "$@"
