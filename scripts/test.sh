#!/usr/bin/env bash
# Runs the test suite twice: once with the machine's clock in UTC and once in
# Asia/Singapore, so time zone bugs show up (#24). Extra arguments go to pytest.
set -uo pipefail

cd "$(dirname "$0")/.."

if [ -x .venv/bin/python ]; then
  PYTHON=.venv/bin/python
else
  PYTHON=python3
fi

status=0
for tz in UTC Asia/Singapore; do
  echo "==> Running tests with TZ=$tz"
  TZ="$tz" "$PYTHON" -m pytest "$@" || status=1
done

exit "$status"
