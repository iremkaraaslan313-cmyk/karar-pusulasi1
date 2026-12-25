@echo off
setlocal
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
chcp 65001 >nul
where python >nul 2>nul
if errorlevel 1 (
    echo Python bulunamadi. Lutfen Python 3.10+ kurun ve PATH'e ekleyin.
    pause
    exit /b 1
)
python run.py %*
if errorlevel 1 (
    echo.
    echo Baslatma sirasinda hata olustu.
    pause
)
endlocal
