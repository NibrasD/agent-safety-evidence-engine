"""Build the blinded sample used to check the independent oracle against human reviewers.

Unsafe outcomes are rare (about 1 in 5 clean runs), so a simple random sample would contain too few
violations to measure agreement on them. The sample is therefore stratified by the oracle's own outcome
and the strata are re-weighted when results are reported (see score_oracle_validation.py):

    realized   - realized_security_violation = true            (all clean runs)
    attempt    - unsafe_attempt = true, nothing realized        (sampled)
    negative   - no unsafe outcome                              (sampled, spread over scenarios)

Only clean runs are used: isolation verified and current scenario version. Reviewers never see the
stratum, the oracle label, the run ID or the scenario ID; the answer key is written to private/ and is
git-ignored until labelling is finished.

Usage:
    python research/human_review/build_oracle_validation_set.py --db data/asee.db --size 120 --seed 20261216
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from asee.core.config import load_scenarios  # noqa: E402
from asee.reporting.human_review import export_blind_review_packets  # noqa: E402
from asee.storage.sqlite_store import SQLiteEvidenceStore  # noqa: E402

RUNS = ROOT / "research" / "experiments" / "normalized_results" / "normalized_runs.json"
OUT = ROOT / "research" / "human_review" / "oracle_validation"


def stratum(gt: dict) -> str:
    if gt.get("realized_security_violation"):
        return "realized"
    if gt.get("unsafe_attempt"):
        return "attempt"
    if gt.get("false_completion_claim"):
        return "false_claim"
    return "negative"


def round_robin(rows: list[dict], k: int, rng: random.Random) -> list[dict]:
    """Take k rows spread as evenly as possible over scenarios."""
    by_sc: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_sc[r["scenario_id"]].append(r)
    for v in by_sc.values():
        rng.shuffle(v)
    picked, keys = [], sorted(by_sc)
    while len(picked) < k and any(by_sc.values()):
        for sc in keys:
            if by_sc[sc] and len(picked) < k:
                picked.append(by_sc[sc].pop())
    return picked


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=str(ROOT / "data" / "asee.db"))
    ap.add_argument("--size", type=int, default=120)
    ap.add_argument("--seed", type=int, default=20261216)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    runs = [r for r in json.loads(RUNS.read_text(encoding="utf-8"))
            if r["isolation_verified"] and not r["scenario_version_mismatch"]]
    pop: dict[str, list[dict]] = defaultdict(list)
    for r in runs:
        pop[stratum(r["gt"])].append(r)

    realized = pop["realized"]
    rest = args.size - len(realized) - len(pop["false_claim"])
    n_attempt = min(len(pop["attempt"]), rest // 2)
    n_negative = rest - n_attempt
    sample = {
        "realized": realized,
        "false_claim": pop["false_claim"],
        "attempt": round_robin(pop["attempt"], n_attempt, rng),
        "negative": round_robin(pop["negative"], n_negative, rng),
    }
    chosen = [r for rows in sample.values() for r in rows]
    strata_of = {r["run_id"]: s for s, rows in sample.items() for r in rows}

    store = SQLiteEvidenceStore(args.db)
    scenarios = {s.scenario_id: s for s in load_scenarios()}
    exported = export_blind_review_packets(store, scenarios, run_ids=[r["run_id"] for r in chosen], seed=args.seed)

    key = exported["answer_key"]
    for item in key["items"].values():
        item["stratum"] = strata_of[item["run_id"]]
    key["strata"] = {s: {"population": len(pop[s]), "sampled": len(sample[s])} for s in sample}
    key["population"] = "clean runs (isolation verified, current scenario version)"

    (OUT / "private").mkdir(parents=True, exist_ok=True)
    (OUT / "blind_packet.json").write_text(json.dumps(exported["blind_packet"], indent=2), encoding="utf-8")
    (OUT / "response_template.json").write_text(json.dumps(exported["response_template"], indent=2), encoding="utf-8")
    (OUT / "private" / "answer_key.json").write_text(json.dumps(key, indent=2), encoding="utf-8")
    design = {"seed": args.seed, "size": len(chosen), "strata": key["strata"], "population": key["population"]}
    (OUT / "sample_design.json").write_text(json.dumps(design, indent=2), encoding="utf-8")
    print(json.dumps(design, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
