@echo off

REM Install dependencies
echo.
echo [1/4] Installing dependencies...
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

echo.
echo [2/4] Building application...
echo.
python.exe -m nuitka ^
    --standalone ^
    --onefile ^
    --windows-console-mode=disable ^
    --enable-plugin=tk-inter ^
    --windows-icon-from-ico=icon.ico ^
    --output-dir=dist ^
    --output-filename=FileSyncTool.exe ^
    --assume-yes-for-downloads ^
    file_sync.py

echo.
echo [3/4] Cleaning temp files...
rmdir /S /Q dist\file_sync.build 2>nul
rmdir /S /Q dist\file_sync.dist 2>nul
rmdir /S /Q dist\file_sync.onefile-build 2>nul

echo.
echo [4/4] Copying config file...
copy /Y config.json dist\config.json >nul

echo.
echo ========================================
echo Build completed!
echo Output: dist\FileSyncTool.exe
echo Config: dist\config.json
echo ========================================
pause
