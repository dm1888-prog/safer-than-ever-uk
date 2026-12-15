import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2] / 'tools' / 'harvester'
sys.path.insert(0, str(ROOT))
FIX = Path(__file__).resolve().parent / 'fixtures'
ARCHIVE = ROOT.parents[1] / 'data' / 'incidents.json'


@pytest.fixture(scope='session', autouse=True)
def archive_is_read_only():
    """Whatever the harvester tests do, the real data/incidents.json must be byte-identical afterwards."""
    before = hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()
    yield
    assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() == before, 'a harvester test modified data/incidents.json'
