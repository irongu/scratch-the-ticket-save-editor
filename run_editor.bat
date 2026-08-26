@echo off
chcp 65001 >nul 2>&1
title Scratch the Ticket Save Editor
echo Starting Scratch the Ticket Save Editor...
py -3 "%~dp0save_editor_gui.py"
if errorlevel 1 (
    echo.
    echo Error: Failed to start. Make sure Python 3 and tkinter are installed.
    pause
)
