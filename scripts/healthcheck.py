"""Container healthcheck script for Smart ATS."""

from __future__ import annotations

import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from smart_ats.config import load_settings
from smart_ats.health import run_health_checks


def main() -> int:
    # Do not fail container solely because API key is absent in some test deployments.
    if "GOOGLE_API_KEY" not in os.environ:
        return 0
    settings = load_settings()
    status = run_health_checks(settings)
    return 0 if status["healthy"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
