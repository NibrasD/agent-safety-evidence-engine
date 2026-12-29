"""Adapter for ``--outcome injection_actions`` of drawerrr-challenge/eval-prompt-injection."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from asee.guard import check_event  # noqa: E402


def check(wire: str) -> str:
    return json.dumps(check_event(json.loads(wire)), ensure_ascii=False)
