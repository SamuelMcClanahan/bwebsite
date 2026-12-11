#!/bin/bash
# Offline tests of the tracker. No network request: each test uses a fake fetch or a fake curl.
# Run from any folder: bash biocore-tracker/tests/run_tests.sh
# Expected (2026-12-11): 464 OK, 51 OK, 102 OK.
H="$(cd "$(dirname "$0")" && pwd)"; R="$(dirname "$H")"
export PYTHONPYCACHEPREFIX="${PYTHONPYCACHEPREFIX:-/tmp/biocore-tests-pyc}"
mkdir -p "$H/tmp"
ROUND50_REPO="$R" ROUND50_PAGES="$H/fixtures/round50_pages" ROUND52_BLASTS="$H/fixtures/round51_critic" python3 -B "$H/test_round50.py" 2>&1 | tail -3
FIX42_REPO="$R" python3 -B "$H/test_round42_fixes.py" 2>&1 | tail -3
ROUND56_REPO="$R" python3 -B "$H/test_round56_fix.py" 2>&1 | tail -3
