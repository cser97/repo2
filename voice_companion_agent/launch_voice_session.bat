@echo off
title Antigravity Voice Session (Push-to-Talk)
cls
echo ============================================================
echo       ANTIGRAVITY DUPLEX VOICE SESSION (PUSH-TO-TALK)       
echo ============================================================
echo Starting unified interactive voice session...
echo.
powershell.exe -NoExit -ExecutionPolicy Bypass -File "%~dp0voice_session.ps1"
