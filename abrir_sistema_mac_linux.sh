#!/bin/bash
cd "$(dirname "$0")"

echo "=================================================="
echo "  Iniciando o Sistema de Caixa..."
echo "=================================================="
echo ""

# Abre o navegador automaticamente apos 2 segundos
( sleep 2 ; open http://localhost:5000 2>/dev/null || xdg-open http://localhost:5000 2>/dev/null ) &

# Inicia o servidor (esse terminal precisa ficar aberto enquanto usa o sistema)
python3 app.py
