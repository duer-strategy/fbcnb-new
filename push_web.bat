@echo off
REM ============================================================
REM Double-click wrapper for push-to-github.ps1
REM
REM Builds docs/ via deploy.py, then commits and pushes to:
REM   https://github.com/duer-strategy/fbcnb-new.git
REM
REM This .bat sits next to push-to-github.ps1 - both must live
REM in C:\Users\Owner\OneDrive\Desktop\FBCNB\FBCNB.org-website\
REM (NOT the parent FBCNB folder).
REM
REM Replaces an older draft that targeted the wrong directory
REM and the wrong repo URL.
REM ============================================================

REM Switch to this script's directory regardless of launch path
cd /d "%~dp0"

REM Run the PowerShell script with execution policy bypassed.
REM %* forwards arguments (e.g. -Message "your commit message").
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0push-to-github.ps1" %*

echo.
pause
