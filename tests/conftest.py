from __future__ import annotations

import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))


def load_fixture(name: str) -> dict:
    path = PROJECT_ROOT / "tests" / "fixtures" / name
    return json.loads(path.read_text(encoding="utf-8"))

