@echo off
chcp 65001 >nul 2>nul

echo ============================================
echo   Bilibili Crawler - Push to GitHub
echo ============================================
echo.

set "BASE=C:\Users\yunmu\WorkBuddy\2026-06-19-13-13-32"
set "REPO=%BASE%\bili-push"
set "GH=%BASE%\gh-cli\bin\gh.exe"

echo [Step 1] Check git repository...
cd /d "%REPO%"
if exist ".git" (
    echo [OK] Git repo found at %REPO%
) else (
    echo [X] Not a git repository! Exiting.
    pause
    exit /b 1
)

echo.
echo [Step 2] Check gh-cli...
if not exist "%GH%" (
    echo [X] gh.exe not found at %GH%
    pause
    exit /b 1
)
"%GH%" --version >nul 2>&1
if %errorlevel%==0 (
    echo [OK] gh-cli ready: %GH%
) else (
    echo [X] gh.exe exists but cannot run
    pause
    exit /b 1
)

echo.
echo [Step 3] Login check...
"%GH%" auth status >nul 2>&1
if %errorlevel% NEQ 0 (
    echo.
    echo   *** NOT LOGGED IN ***
    echo.
    echo   Running: "%GH%" auth login
    echo.
    echo   Please select:
    echo     1. GitHub.com
    echo     2. HTTPS
    echo     3. Login with a web browser
    echo   Then paste the code into browser.
    echo.
    "%GH%" auth login
    if %errorlevel% NEQ 0 (
        echo [X] Login failed!
        pause
        exit /b 1
    )
)

echo [OK] You are logged in to GitHub!

echo.
echo [Step 4] Create repo and push...
echo   Running: "%GH%" repo create bilibili-crawler --public --source=. --remote=origin --push
echo.
"%GH%" repo create bilibili-crawler --public --source=. --remote=origin --push

if %errorlevel%==0 (
    echo.
    echo ============================================
    echo   SUCCESS!
    echo ============================================
    echo   Your code is now on GitHub!
    echo   Visit: https://github.com/YOUR_USERNAME/bilibili-crawler
) else (
    echo.
    echo ============================================
    echo   Auto-create failed, trying manual push...
    echo ============================================
    git remote add origin https://github.com/YOUR_USERNAME/bilibili-crawler.git 2>nul
    git branch -m main
    git push -u origin main
)

echo.
pause
