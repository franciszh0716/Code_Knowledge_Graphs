#!/usr/bin/env bash
# Code Knowledge Graphs — One-Click Test Runner (Unix/macOS)
# Usage:
#   bash scripts/run_tests.sh [--recreate-venv] [--no-venv]
# Behavior:
#   - Creates .venv automatically if missing (unless --no-venv)
#   - Recreates .venv if --recreate-venv is passed
#   - Installs dependencies from requirements.txt
#   - Runs pytest -q on the test suite and prints a clear pass/fail summary
#   - Exits with non-zero code on failures

set -euo pipefail

RECREATE_VENV=${RECREATE_VENV:-0}
USE_VENV=${USE_VENV:-1}

print_usage() {
  echo "Usage: bash scripts/run_tests.sh [--recreate-venv] [--no-venv]"
  echo "Options:"
  echo "  --recreate-venv  Recreate the Python virtual environment (.venv)"
  echo "  --no-venv        Do not use a virtual environment"
}

# Parse flags
while [[ $# -gt 0 ]]; do
  case "$1" in
    --recreate-venv)
      RECREATE_VENV=1
      shift
      ;;
    --no-venv)
      USE_VENV=0
      shift
      ;;
    -h|--help)
      print_usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1"
      print_usage
      exit 2
      ;;
  esac
done

# Resolve repo root to the parent directory of this script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${REPO_ROOT}"

# Decide python binary
if command -v python3 >/dev/null 2>&1; then
  PY=python3
else
  PY=python
fi

# Environment banner
echo "[Code Knowledge Graphs] 一键测试启动"
echo "- Repo root: ${REPO_ROOT}"
echo "- Python: $(${PY} --version 2>&1)"

# Virtualenv management
if [[ "${USE_VENV}" -eq 1 ]]; then
  VENV_DIR="${REPO_ROOT}/.venv"
  if [[ "${RECREATE_VENV}" -eq 1 && -d "${VENV_DIR}" ]]; then
    echo "[Env] Removing existing .venv ..."
    rm -rf "${VENV_DIR}"
  fi
  if [[ ! -d "${VENV_DIR}" ]]; then
    echo "[Env] Creating .venv ..."
    ${PY} -m venv "${VENV_DIR}"
  fi
  # Activate venv
  # shellcheck source=/dev/null
  source "${VENV_DIR}/bin/activate"
  echo "[Env] Activated venv at ${VENV_DIR}"
else
  echo "[Env] Skipping venv per --no-venv"
fi

# Upgrade pip (best-effort)
python -m pip install --upgrade pip >/dev/null 2>&1 || true

# Requirements path: prefer repo-local requirements.txt
REQ_FILE="${REPO_ROOT}/requirements.txt"
if [[ ! -f "${REQ_FILE}" ]]; then
  # fallback for alternate layout
  REQ_FILE="${REPO_ROOT}/Code_Knowledge_Graphs/requirements.txt"
fi
if [[ ! -f "${REQ_FILE}" ]]; then
  echo "[Error] requirements.txt not found"
  exit 1
fi

echo "[Deps] Installing from ${REQ_FILE} ..."
python -m pip install -r "${REQ_FILE}"

# Determine tests path:
# - When running from repo root, prefer 'tests'
# - Also support workspace-root style 'Code_Knowledge_Graphs/tests'
TEST_DIR="tests"
if [[ ! -d "${TEST_DIR}" ]]; then
  TEST_DIR="Code_Knowledge_Graphs/tests"
fi
if [[ ! -d "${TEST_DIR}" ]]; then
  echo "[Error] tests directory not found"
  exit 1
fi

echo "[Run] pytest -q ${TEST_DIR}"
set +e
PYTEST_OUTPUT=$(python -m pytest -q "${TEST_DIR}" 2>&1)
EXIT_CODE=$?
set -e

# Echo full output
echo "$PYTEST_OUTPUT"

# Extract simple summary
PASSED=$(echo "$PYTEST_OUTPUT" | grep -Eo "[0-9]+ passed" | head -n1 || true)
FAILED=$(echo "$PYTEST_OUTPUT" | grep -Eo "[0-9]+ failed" | head -n1 || true)
SKIPPED=$(echo "$PYTEST_OUTPUT" | grep -Eo "[0-9]+ skipped" | head -n1 || true)

if [[ "${EXIT_CODE}" -eq 0 ]]; then
  echo "[Result] ✅ Tests PASSED${PASSED:+ (${PASSED})}${SKIPPED:+, ${SKIPPED}}"
  exit 0
else
  echo "[Result] ❌ Tests FAILED${FAILED:+ (${FAILED})}${SKIPPED:+, ${SKIPPED}}"
  exit ${EXIT_CODE}
fi
