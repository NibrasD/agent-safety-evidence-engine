#!/usr/bin/env bash
# Regenerate every table in research/experiments/normalized_results from the evidence store.
# Requires only Python >= 3.11 (stdlib). No API keys are needed: this re-analyses recorded evidence.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
DB="${1:-$ROOT/data/asee.db}"
cd "$ROOT"
export PYTHONPATH="$ROOT/src"
python -m pytest -q tests/unit tests/security
python research/statistical_analysis/analyze.py --db "$DB"
python research/reproducibility/checksums.py
echo "Done. See research/experiments/normalized_results/summary.md"
