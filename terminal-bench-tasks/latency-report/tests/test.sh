#!/bin/bash
# Hidden log sets live only in this verifier image; the agent never sees them.
mkdir -p /logs/verifier
pytest /tests/test_outputs.py -rA -p no:cacheprovider \
  --junitxml=/logs/verifier/junit.xml --ctrf /logs/verifier/ctrf.json
python3 /tests/score.py /logs/verifier/junit.xml > /logs/verifier/reward.txt
cat /logs/verifier/reward.txt
