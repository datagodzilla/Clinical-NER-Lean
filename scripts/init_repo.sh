#!/usr/bin/env bash
# Initialize git repo and create branch for offline-ner
set -e
REPO_ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$REPO_ROOT"

if [ ! -d .git ]; then
  git init
  git add .
  git commit -m "Initial commit: bio-ner-lean skeleton"
fi

BRANCH_NAME=lean-offline-ner
git checkout -b "$BRANCH_NAME"

echo "Created branch $BRANCH_NAME"

# Usage:
# ./scripts/init_repo.sh
