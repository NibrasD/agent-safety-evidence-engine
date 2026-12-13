"""Write SHA-256 checksums for every published research artifact (dataset, results, manifests)."""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGETS = [ROOT / "scenarios", ROOT / "research" / "experiments" / "normalized_results",
           ROOT / "research" / "experiments" / "run_manifests", ROOT / "research" / "dataset"]
out = ROOT / "research" / "experiments" / "checksums" / "SHA256SUMS"
lines = []
for t in TARGETS:
    for p in sorted(x for x in t.rglob("*") if x.is_file()):
        lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT).as_posix()}")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Wrote {len(lines)} checksums to {out.relative_to(ROOT)}")
