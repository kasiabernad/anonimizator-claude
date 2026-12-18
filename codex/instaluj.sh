#!/usr/bin/env bash
# Instalacja anonimizatora dla Codex (aplikacja ChatGPT na komputer, Codex CLI).
# Użycie:  git clone https://github.com/kasiabernad/anonimizator-claude ~/.anonimizator
#          bash ~/.anonimizator/codex/instaluj.sh
# Robi trzy rzeczy: dodaje skill, dodaje hook-strażnika do ~/.codex/hooks.json
# i przygotowuje folder ~/Anonimizator z silnikiem polanon.
set -e
. "$(cd "$(dirname "$0")" && pwd)/../lib/srodowisko.sh"   # ustawia ROOT i PY, instaluje polanon

SKILLE="$HOME/.agents/skills"
mkdir -p "$SKILLE"
rm -rf "$SKILLE/anonimizacja"
ln -s "$ROOT/codex/skills/anonimizacja" "$SKILLE/anonimizacja" 2>/dev/null \
  || cp -R "$ROOT/codex/skills/anonimizacja" "$SKILLE/anonimizacja"
echo "Skill:   $SKILLE/anonimizacja"

HOOKI="${CODEX_HOME:-$HOME/.codex}/hooks.json"
mkdir -p "$(dirname "$HOOKI")"
"$PY" - "$HOOKI" "bash \"$ROOT/hooks/straznik.sh\"" <<'EOF'
import json, sys
from pathlib import Path

plik, polecenie = Path(sys.argv[1]), sys.argv[2]
dane = json.loads(plik.read_text(encoding="utf-8")) if plik.exists() and plik.read_text().strip() else {}
grupy = dane.setdefault("hooks", {}).setdefault("PreToolUse", [])
grupy[:] = [g for g in grupy if not any("straznik.sh" in h.get("command", "") for h in g.get("hooks", []))]
grupy.append({"matcher": "*", "hooks": [{"type": "command", "command": polecenie, "timeout": 15}]})
plik.write_text(json.dumps(dane, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
EOF
echo "Strażnik: $HOOKI"

bash "$ROOT/hooks/straznik.sh" --przygotuj
echo "Folder:  $BASE/do-anonimizacji"
echo
echo "Gotowe. Uruchom Codex ponownie i zatwierdź nowy hook, gdy Codex o to poprosi"
echo "(w Codex CLI: polecenie /hooks). Bez zatwierdzenia strażnik nie działa."
