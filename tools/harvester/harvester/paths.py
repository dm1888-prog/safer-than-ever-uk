"""Where things live when the harvester sits inside the site repo (tools/harvester/).

REPO is the site checkout (override with STE_REPO_ROOT). The archive is READ ONLY from here: the harvester only ever reads
data/incidents.json for dedupe. Everything it writes goes under tools/harvester/{runs,staging,state} (git-ignored).
"""
import os
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1]                      # tools/harvester
REPO = Path(os.environ.get('STE_REPO_ROOT') or TOOL.parents[1]).resolve()
ARCHIVE = REPO / 'data' / 'incidents.json'                       # read-only
GAZETTEER = REPO / 'data' / 'gazetteer.json'
FEEDS = REPO / 'data' / 'feeds.json'
RUNS = TOOL / 'runs'
STAGING = TOOL / 'staging'
STATE = TOOL / 'state' / 'bandit.json'
DEFAULT_OUT = STAGING / 'candidates.json'

TIER3_LABEL = 'Tier 3 social video'   # what build.py/app.js show for videos_only rows


def assert_not_archive(path):
    """Refuse any output path that is the archive or lives under data/ (the harvester never writes there)."""
    p = Path(path).resolve()
    data = (REPO / 'data').resolve()
    if p == ARCHIVE.resolve() or data == p or data in p.parents:
        raise SystemExit(f'refusing to write {p}: the harvester stages candidates, it never writes under data/ (use tools/harvester/promote.py)')
    return p
