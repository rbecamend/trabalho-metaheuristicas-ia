#!/usr/bin/env bash
set -euo pipefail

PROJETO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$PROJETO"
python3 src/metaheuristicas_8_rainhas.py
python3 scripts/gerar_graficos.py

echo "Experimento concluído. Arquivos atualizados em dados/ e figuras/."
