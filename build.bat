@echo off
chcp 65001 >nul

:: Fijar directorio de trabajo a la carpeta donde esta este .bat
cd /d "%~dp0"

echo.
echo ==============================================
echo    PC Monitor -- Generando .exe
echo ==============================================
echo.

:: Verificar Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python no encontrado. Instala Python 3.10+ y agregalo al PATH.
    pause & exit /b 1
)

:: Instalar dependencias
echo [1/3] Instalando dependencias...
pip install pyinstaller fastapi "uvicorn[standard]" psutil requests --quiet
if errorlevel 1 (
    echo [ERROR] Fallo al instalar dependencias.
    pause & exit /b 1
)
echo       OK

:: Limpiar builds anteriores
echo [2/3] Limpiando builds anteriores...
if exist "dist\PCMonitor.exe" del /f /q "dist\PCMonitor.exe"
if exist "dist\PCMonitor"     rmdir /s /q "dist\PCMonitor"
if exist "build"              rmdir /s /q "build"
if exist "PCMonitor.spec"     del  /f /q  "PCMonitor.spec"
echo       OK

:: Armar argumentos de PyInstaller en una variable para evitar problemas con ^
echo [3/3] Compilando con PyInstaller...

set ARGS=--onefile
set ARGS=%ARGS% --console
set ARGS=%ARGS% --name PCMonitor
set ARGS=%ARGS% --add-data "static;static"
set ARGS=%ARGS% --collect-all uvicorn
set ARGS=%ARGS% --collect-all fastapi
set ARGS=%ARGS% --hidden-import anyio
set ARGS=%ARGS% --hidden-import anyio._backends._asyncio
set ARGS=%ARGS% --hidden-import psutil
set ARGS=%ARGS% --hidden-import requests
set ARGS=%ARGS% --hidden-import starlette
set ARGS=%ARGS% --hidden-import starlette.routing
set ARGS=%ARGS% --hidden-import starlette.staticfiles
set ARGS=%ARGS% --hidden-import starlette.responses
set ARGS=%ARGS% --hidden-import starlette.websockets

pyinstaller %ARGS% launcher.py

if errorlevel 1 (
    echo.
    echo [ERROR] PyInstaller fallo. Revisa los mensajes de arriba.
    pause & exit /b 1
)

echo.
echo ==============================================
echo  .exe generado exitosamente
echo.
echo  Ubicacion: %~dp0dist\PCMonitor.exe
echo.
echo  OPCIONAL - para temperaturas y GPU:
echo  Coloca LibreHardwareMonitor.exe junto
echo  al PCMonitor.exe en la carpeta dist\
echo ==============================================
echo.

:: Abrir la carpeta dist usando ruta absoluta
explorer "%~dp0dist"

pause
