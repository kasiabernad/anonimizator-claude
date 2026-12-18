@echo off
rem Windows: kliknij dwukrotnie albo przeciagnij na ten plik dokumenty.
rem Tryb dla czatow (ChatGPT, Gemini i inne).
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set KOD=1
for %%P in ("py -3.13" "py -3.12" "py -3.11" "python") do (
  %%~P -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1 && (
    %%~P lib\uruchom.py odanonimizuj %*
    goto wynik
  )
)
echo Anonimizator potrzebuje Pythona 3.11 lub nowszego.
echo Zainstaluj go poleceniem:  winget install Python.Python.3.12
echo albo instalatorem z https://www.python.org/downloads/ i uruchom ten plik ponownie.
goto koniec
:wynik
set KOD=%ERRORLEVEL%
:koniec
if not defined ANONIMIZATOR_BEZ_PAUZY pause
exit /b %KOD%
