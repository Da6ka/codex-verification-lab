#!/bin/sh
set -eu
root="$(cd "$(dirname "$0")/.." && pwd)"
scratch="$(mktemp -d)"
cd "$root/comparison"
python3 -B verify.py > "$scratch/score"
cmp "$scratch/score" scores.json
python3 -B test_gate.py > "$scratch/gate"
cmp "$scratch/gate" gate-results.json
cd "$root/archive"
python3 -I -B check_results.py results
python3 -B test_guard.py
cd "$scratch"
python3 -B "$root/archive/test_validate.py" .
python3 -B "$root/archive/stage3/test_evidence.py" "$root/archive/stage3/results/fixture"
python3 -B "$root/archive/checkpoint-race/experiment.py" scenarios.json
echo "Offline checks passed"
