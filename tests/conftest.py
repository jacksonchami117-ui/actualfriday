import sys
from pathlib import Path

# allow `import carradar` when running pytest from repo root
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from carradar.config import Config


@pytest.fixture
def cfg():
    return Config(Path(__file__).resolve().parents[1] / "config.yaml")
