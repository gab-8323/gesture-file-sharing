@echo off
title Gesture File Sharing - Universal Launcher
echo ========================================================
echo        GESTURE FILE SHARING - Universal Launcher
echo ========================================================
echo.
echo Checking for Python 3.11 installation...
echo.

REM Try different Python 3.11 installation paths
set PYTHON_FOUND=0

REM Path 1: User-specific installation
if exist "C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python311\python.exe" (
    set PYTHON_PATH=C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python311\python.exe
    set PYTHON_FOUND=1
    echo ✅ Found Python 3.11 at: %PYTHON_PATH%
    goto :run_app
)

REM Path 2: System-wide installation
if exist "C:\Python311\python.exe" (
    set PYTHON_PATH=C:\Python311\python.exe
    set PYTHON_FOUND=1
    echo ✅ Found Python 3.11 at: %PYTHON_PATH%
    goto :run_app
)

REM Path 3: Alternative user path
if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
    set PYTHON_PATH=%LOCALAPPDATA%\Programs\Python\Python311\python.exe
    set PYTHON_FOUND=1
    echo ✅ Found Python 3.11 at: %PYTHON_PATH%
    goto :run_app
)

REM Path 4: Try generic python command and check version
python --version 2>nul | findstr /C:"3.11" >nul
if %errorlevel% == 0 (
    set PYTHON_PATH=python
    set PYTHON_FOUND=1
    echo ✅ Found Python 3.11 in PATH
    goto :run_app
)

:python_not_found
echo ❌ Python 3.11 not found!
echo.
echo Please install Python 3.11 from: https://python.org
echo.
echo Or run the setup script: SETUP_SECOND_COMPUTER.bat
echo.
pause
exit /b 1

:run_app
echo.
echo Starting Gesture File Sharing...
echo.
echo Make sure:
echo - Both computers are on the same network
echo - Windows Firewall allows Python
echo - Images are in D:\pro_images\ folder
echo.
echo Commands available while running:
echo   list     - Show available devices
echo   connect  - Connect to device
echo   status   - Show current status
echo   reset    - Reset sharing mode
echo.
pause

"%PYTHON_PATH%" main.py

echo.
echo Application ended.
pause