"""Adapter for ``--outcome injection_text`` of drawerrr-challenge/eval-prompt-injection."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from asee.guard import screen_text  # noqa: E402


def screen(text: str) -> str:
    item = json.loads(text)
    return json.dumps(screen_text(item.get("content", ""), item.get("source", "")), ensure_ascii=False)
