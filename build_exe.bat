@echo off
REM Build script for creating standalone EXE
REM This will create a single .exe file in the dist folder

echo.
echo ================================================
echo   YouTube Downloader - EXE Builder
echo ================================================
echo.

REM Check if PyInstaller is installed
python -c "import PyInstaller" 2>NUL
if errorlevel 1 (
    echo PyInstaller not found. Installing...
    pip install pyinstaller
)

echo.
echo Building executable...
echo This may take a few minutes...
echo.

REM Build the executable using the spec file
pyinstaller --clean youtube_downloader.spec

if errorlevel 1 (
    echo.
    echo Build failed! Please check the errors above.
    pause
    exit /b 1
)

echo.
echo ================================================
echo   Build Complete!
echo ================================================
echo.
echo Your executable is located at:
echo   %CD%\dist\YouTube_Downloader.exe
echo.
echo You can now:
echo   1. Run the .exe directly
echo   2. Create a shortcut to it on your desktop
echo   3. Pin it to your taskbar
echo.
pause
