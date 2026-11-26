@echo off
setlocal EnableExtensions
title Comic Empire - Dev Server
cd /d "%~dp0"

set "VENV_DIR=%~dp0venv"
set "PYTHON=%VENV_DIR%\Scripts\python.exe"
set "REQUIREMENTS=%~dp0requirements.txt"

echo ==========================================
echo   Comic Empire - Setup and Run
echo ==========================================
echo.

if not exist "%REQUIREMENTS%" (
    echo [ERROR] requirements.txt was not found next to this script.
    goto :fail
)

if not exist "%~dp0manage.py" (
    echo [ERROR] manage.py was not found next to this script.
    echo         Put run.bat in the project root folder.
    goto :fail
)

if exist "%PYTHON%" (
    echo [1/4] Virtual environment found.
    set "NEED_INSTALL=0"
    goto :check_deps
)

echo [1/4] Creating virtual environment...
set "NEED_INSTALL=1"
where py >nul 2>nul
if not errorlevel 1 (
    set "PY_BOOTSTRAP=py -3"
    goto :create_venv
)

where python >nul 2>nul
if not errorlevel 1 (
    set "PY_BOOTSTRAP=python"
    goto :create_venv
)

echo [ERROR] Python 3 was not found.
echo         Install Python from https://www.python.org/downloads/
echo         and make sure "Add Python to PATH" is checked.
goto :fail

:create_venv
%PY_BOOTSTRAP% -m venv "%VENV_DIR%"
if errorlevel 1 (
    echo [ERROR] Could not create the virtual environment.
    goto :fail
)
goto :check_deps

:check_deps
if not exist "%PYTHON%" (
    echo [ERROR] The virtual environment is broken: "%PYTHON%" was not found.
    echo         Delete the "venv" folder and run this file again.
    goto :fail
)

if "%NEED_INSTALL%"=="1" goto :install_deps

"%PYTHON%" -c "import django, PIL" >nul 2>nul
if not errorlevel 1 (
    echo [2/4] Project dependencies are already installed.
    goto :migrate
)

:install_deps
echo [2/4] Installing project dependencies...
"%PYTHON%" -m pip install --disable-pip-version-check -r "%REQUIREMENTS%"
if errorlevel 1 (
    echo [ERROR] Installing dependencies failed. Check your internet connection.
    goto :fail
)

:migrate

echo.
echo [3/4] Applying database migrations...
"%PYTHON%" manage.py migrate --noinput
if errorlevel 1 (
    echo [ERROR] Database migration failed.
    goto :fail
)

echo.
echo [4/4] Starting the development server...
echo       URL: http://127.0.0.1:8000/
echo       Press Ctrl+C to stop the server.
echo.
"%PYTHON%" manage.py runserver %*

echo.
echo Server stopped.
pause
exit /b 0

:fail
echo.
echo Setup failed. Read the error above.
pause
exit /b 1
