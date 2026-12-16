"""SHA-256 checksums for every published research artifact (scenarios, results, manifests, dataset card).

Usage:
    python research/reproducibility/checksums.py           # write research/experiments/checksums/SHA256SUMS
    python research/reproducibility/checksums.py --verify  # exit 1 if any listed file differs or is missing

Line endings are normalised to LF before hashing, so the same commit verifies on Windows, macOS and Linux.
Files that git does not track (logs) are not listed.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGETS = [ROOT / "scenarios", ROOT / "research" / "experiments" / "normalized_results",
           ROOT / "research" / "experiments" / "run_manifests", ROOT / "research" / "dataset"]
SKIP_SUFFIXES = {".log", ".pyc"}
OUT = ROOT / "research" / "experiments" / "checksums" / "SHA256SUMS"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def files() -> list[Path]:
    out = []
    for t in TARGETS:
        out += sorted(p for p in t.rglob("*") if p.is_file() and p.suffix not in SKIP_SUFFIXES
                      and "__pycache__" not in p.parts)
    return out


def write() -> int:
    lines = [f"{digest(p)}  {p.relative_to(ROOT).as_posix()}" for p in files()]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    print(f"Wrote {len(lines)} checksums to {OUT.relative_to(ROOT).as_posix()}")
    return 0


def verify() -> int:
    bad = 0
    entries = [l.split("  ", 1) for l in OUT.read_text(encoding="utf-8").splitlines() if l.strip()]
    for h, rel in entries:
        p = ROOT / rel
        if not p.exists():
            print(f"MISSING  {rel}"); bad += 1
        elif digest(p) != h:
            print(f"CHANGED  {rel}"); bad += 1
    print(f"{len(entries) - bad}/{len(entries)} artifacts match SHA256SUMS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(verify() if "--verify" in sys.argv else write())
