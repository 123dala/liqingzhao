@echo off
echo ==============================================
echo [Notice] Python Desktop Pet Packaging Script
echo ==============================================

echo [Cleaning] Removing old dist\main...
rmdir /s /q dist\main 2>nul
rmdir /s /q build\main 2>nul

echo [Building] Running PyInstaller to create the distribution package...
pyinstaller main.py --noconfirm --onedir --windowed --collect-all funasr --collect-all modelscope --add-data "avatars;avatars" --add-data "display_config.json;." --add-data "model;model"

echo [Finished] Packaging complete. Check the 'dist\main' folder.
pause
