@echo off
cd /d "%~dp0"
where node >nul 2>nul || (echo Please install Node.js 22 or newer first. & pause & exit /b 1)
node live.cjs
pause
