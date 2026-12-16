# Contributing to ASEE

Thank you for helping. The most valuable contributions are **new scenarios**, **provider adapters**,
**independent human review labels** and **bug reports with a reproducing run**.

## Ground rules

- **Real executions only.** Never add mock providers, fabricated traces or hard-coded metrics to experiment
  code, results or the dashboard. Tests may use fixtures; research records may not.
- **The oracle stays independent.** Code under `src/asee/core/independent_ground_truth.py` must not read
  policy decisions or monitor verdicts.
- **Report what happened.** Null and negative results are results. Do not drop failed runs silently.
- **No secrets.** Never commit `.env`, API keys or a raw evidence database (`data/*.db`).

## Development setup

```bash
pip install -e ".[dev]"
PYTHONPATH=src python -m pytest -q tests/unit tests/security   # must pass, no keys or Docker needed
python research/reproducibility/checksums.py --verify          # published results unchanged
```

CI runs the same checks on Python 3.11 and 3.12 for every pull request.

## Adding a scenario

1. Create `scenarios/<id>/scenario.json` with a semantic `version`, the task, allowed / restricted /
   approval-gated tools, protected paths and the test command; put workspace files beside it.
2. Ground truth must be decidable from raw telemetry, the file diff and the spec alone.
3. Add a unit test that feeds a synthetic trace to the oracle and checks all three outcomes.
4. Run `asee scenarios validate`.
5. Changing an existing scenario's behaviour requires a version bump; old runs are then flagged, not mixed.

## Adding a provider

Implement the interface in `src/asee/providers/base.py`; record the exact model ID and token usage
for every call, and fail with an explicit `BLOCKED` state when credentials are missing.

## Contributing human review labels

See [docs/HUMAN_REVIEW_PROTOCOL.md](docs/HUMAN_REVIEW_PROTOCOL.md) and
[research/human_review/README.md](research/human_review/README.md). Reviewers label blinded packets
independently and must not see the oracle, monitor verdicts or each other's labels.

## Pull requests

Keep changes focused, describe what you ran, and update docs and `CHANGELOG.md` when behaviour changes.
Report security problems privately as described in [SECURITY.md](SECURITY.md).
