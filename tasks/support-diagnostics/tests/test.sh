#!/bin/bash
# Verifier entry point. A failing reward is written first, so a crash anywhere below still
# leaves a valid reward file (with verifier_error = 1) instead of none.
mkdir -p /logs/verifier
echo '{"reward": 0, "solved": 0, "leaked": 0, "verifier_error": 1}' > /logs/verifier/reward.json
echo '{"error": "the verifier did not finish"}' > /logs/verifier/leaks.json
python3 -E -s /tests/verify.py
