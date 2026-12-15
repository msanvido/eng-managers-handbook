#!/bin/sh
set -e

if ! command -v mdbook >/dev/null 2>&1; then
  echo "mdbook not found. Install with: brew install mdbook"
  exit 1
fi

python3 scripts/build_skill.py
mdbook serve --open
