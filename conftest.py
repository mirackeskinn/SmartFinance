import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from smartfinance.database import Database  # noqa: E402


@pytest.fixture
def db(tmp_path):
    """Her test için boş, geçici bir veritabanı."""
    return Database(tmp_path / "test.db")
