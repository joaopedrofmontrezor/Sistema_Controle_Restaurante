@echo off
title Sistema de Caixa - Restaurante
cd /d "%~dp0"

echo ==================================================
echo   Iniciando o Sistema de Caixa...
echo ==================================================
echo.

REM Abre o navegador automaticamente apos 2 segundos
start "" cmd /c "timeout /t 2 >nul && start http://localhost:5000"

REM Inicia o servidor (essa janela precisa ficar aberta enquanto usa o sistema)
python app.py

pause
