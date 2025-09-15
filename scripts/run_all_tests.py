#!/usr/bin/env python3
"""Run all tests and record results to `logs/`.
This stub will run pytest and capture output to a log file.
"""
import subprocess
from pathlib import Path

LOGS = Path(__file__).parent.parent / 'logs'
LOGS.mkdir(parents=True, exist_ok=True)

def run_tests():
    out = subprocess.run(['pytest', '-q'], capture_output=True, text=True)
    (LOGS / 'tests_output.log').write_text(out.stdout + '\n' + out.stderr)
    print('Tests complete. See logs/tests_output.log')

if __name__ == '__main__':
    run_tests()
