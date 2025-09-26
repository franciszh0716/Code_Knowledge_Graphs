@echo off
REM Code Knowledge Graphs — One-Click Test Runner (Windows)
REM Usage:
REM   scripts\run_tests.bat [--recreate-venv] [--no-venv]
REM Behavior:
REM   - Creates .venv automatically if missing (unless --no-venv)
REM   - Recreates .venv if --recreate-venv is passed
REM   - Installs dependencies from requirements.txt
REM   - Runs pytest -q on the test suite and prints a clear pass/fail summary
REM   - Exits with non-zero code on failures

setlocal enabledelayedexpansion

set RECREATE_VENV=0
set USE_VENV=1

:parse
if "%~1"=="" goto after_parse
if "%~1"=="--recreate-venv" set RECREATE_VENV=1
if "%~1"=="--no-venv" set USE_VENV=0
shift
goto parse

after_parse:
echo [Code Knowledge Graphs] 一键测试启动 (Windows)

REM Resolve repo root to parent of this script directory
set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..") do set "REPO_ROOT=%%~fI"
pushd "%REPO_ROOT%"

echo - Repo root: %REPO_ROOT%

where python >nul 2>&1
if errorlevel 1 (
  echo [Error] Python not found in PATH
  popd
  exit /b 1
)

if %USE_VENV%==1 (
  if %RECREATE_VENV%==1 (
    if exist ".venv" (
      echo [Env] Removing existing .venv ...
      rmdir /s /q ".venv"
    )
  )
  if not exist ".venv" (
    echo [Env] Creating .venv ...
    python -m venv .venv
    if errorlevel 1 (
      echo [Error] Failed to create venv
      popd
      exit /b 1
    )
  )
  call ".venv\Scripts\activate"
  echo [Env] Activated venv at %REPO_ROOT%\.venv
) else (
  echo [Env] Skipping venv per --no-venv
)

REM Requirements path: prefer repo-local requirements.txt
set "REQ_FILE=requirements.txt"
if not exist "%REQ_FILE%" set "REQ_FILE=Code_Knowledge_Graphs\requirements.txt"
if not exist "%REQ_FILE%" (
  echo [Error] requirements.txt not found
  popd
  exit /b 1
)

echo [Deps] Installing from %REQ_FILE% ...
python -m pip install --upgrade pip >nul 2>&1
python -m pip install -r "%REQ_FILE%"
if errorlevel 1 (
  echo [FAIL] pip install failed
  popd
  exit /b 1
)

REM Determine tests path
set "TEST_DIR=tests"
if not exist "%TEST_DIR%" set "TEST_DIR=Code_Knowledge_Graphs\tests"
if not exist "%TEST_DIR%" (
  echo [Error] tests directory not found
  popd
  exit /b 1
)

echo [Run] python -m pytest -q %TEST_DIR%
python -m pytest -q "%TEST_DIR%"
if errorlevel 1 (
  echo [Result] ❌ Tests FAILED (see above)
  popd
  exit /b 1
) else (
  echo [Result] ✅ All tests PASSED
  popd
  exit /b 0
)
