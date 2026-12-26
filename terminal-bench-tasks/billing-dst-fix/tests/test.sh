#!/bin/bash
# Runs against the agent's /app/meter restored into this separate verifier image.
mkdir -p /logs/verifier
cd /tmp
pytest /tests/test_hidden.py -rA -p no:cacheprovider \
  --junitxml=/logs/verifier/junit.xml --ctrf /logs/verifier/ctrf.json
python3 /tests/score.py /logs/verifier/junit.xml > /logs/verifier/reward.txt
cat /logs/verifier/reward.txt
