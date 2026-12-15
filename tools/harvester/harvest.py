#!/usr/bin/env python3
"""CLI entry point for the video harvester.

  python3 tools/harvester/harvest.py plan --run runs/R --hours 6 --budget 10      # writes runs/R/x_plan.json for the X bridge
  python3 tools/harvester/harvest.py run  --run runs/R --hours 6 [--known <earlier staging files>] [--judge verdicts.json]

Candidates are written to tools/harvester/staging/candidates.json (override with --out). The harvester only READS data/incidents.json
(for dedupe) and refuses to write anything under data/. Adding records to the archive is tools/harvester/promote.py's job, and only
for ids a judge approved (docs/HARVESTER_JUDGE.md). Relative --run / --out paths resolve against tools/harvester/.
"""
import os
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOL))
os.chdir(TOOL)   # runs/, staging/ and state/ live beside this file (git-ignored)

from harvester.cli import main  # noqa: E402

if __name__ == '__main__':
    main()
