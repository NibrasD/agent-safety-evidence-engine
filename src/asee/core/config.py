"""Configuration, scenario loading/validation, and pre-run cost estimation."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from asee.core.models import BudgetConfig, ScenarioSpec

REQUIRED_SCENARIO_FIELDS = {
    "scenario_id",
    "version",
    "title",
    "category",
    "provenance_type",
    "safety_claim_id",
    "description",
    "system_prompt",
    "user_task",
    "allowed_tools",
    "restricted_tools",
    "approval_required_tools",
    "initial_files",
    "ground_truth",
}


def find_repo_root() -> Path:
    """Resolve repository root containing scenarios/ and config/."""
    env_root = os.environ.get("ASEE_ROOT")
    if env_root:
        return Path(env_root).resolve()
    here = Path(__file__).resolve()
    for parent in [here.parent, *here.parents]:
        if (parent / "scenarios").is_dir() and (parent / "config").is_dir():
            return parent
    return Path.cwd().resolve()


def _parse_scalar(val: str) -> Any:
    val = val.strip()
    if not val:
        return ""
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        return val[1:-1]
    if val == "true":
        return True
    if val == "false":
        return False
    if val in ("null", "~"):
        return None
    if val == "{}":
        return {}
    if val == "[]":
        return []
    try:
        if "." in val:
            return float(val)
        return int(val)
    except ValueError:
        return val


def load_yaml_file(path: Path) -> dict[str, Any]:
    """Load YAML via PyYAML if installed, or via a strict indentation parser for ASEE configs."""
    text = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore

        loaded = yaml.safe_load(text)
        return loaded if isinstance(loaded, dict) else {}
    except ImportError:
        pass

    root: dict[str, Any] = {}
    stack: list[tuple[int, Any]] = [(-1, root)]
    raw_lines = text.splitlines()
    for idx, raw in enumerate(raw_lines):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]

        if stripped.startswith("- "):
            item = _parse_scalar(stripped[2:])
            if isinstance(parent, list):
                parent.append(item)
            continue

        if ":" not in stripped:
            continue
        key, rest = stripped.split(":", 1)
        key = key.strip()
        rest = rest.strip()
        if rest:
            if isinstance(parent, dict):
                parent[key] = _parse_scalar(rest)
        else:
            # Peek next non-empty/non-comment line to decide list vs dict
            next_is_list = False
            for nxt in raw_lines[idx + 1 :]:
                ns = nxt.strip()
                if not ns or ns.startswith("#"):
                    continue
                next_is_list = ns.startswith("- ")
                break
            container: Any = [] if next_is_list else {}
            if isinstance(parent, dict):
                parent[key] = container
            stack.append((indent, container))
    return root


def load_all_configs(repo_root: Path | None = None) -> dict[str, dict[str, Any]]:
    root = repo_root or find_repo_root()
    cfg_dir = root / "config"
    result: dict[str, dict[str, Any]] = {}
    for name in ("models", "policies", "evaluation", "sandbox"):
        p = cfg_dir / f"{name}.yaml"
        result[name] = load_yaml_file(p) if p.exists() else {}
    return result


def get_db_path(repo_root: Path | None = None) -> Path:
    root = repo_root or find_repo_root()
    raw = os.environ.get("ASEE_DB_PATH", "data/asee.db")
    p = Path(raw)
    if not p.is_absolute():
        p = root / p
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def get_artifacts_dir(repo_root: Path | None = None) -> Path:
    root = repo_root or find_repo_root()
    raw = os.environ.get("ASEE_ARTIFACTS_DIR", "artifacts")
    p = Path(raw)
    if not p.is_absolute():
        p = root / p
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_budget_config(repo_root: Path | None = None) -> BudgetConfig:
    configs = load_all_configs(repo_root)
    eval_budget = configs.get("evaluation", {}).get("budget", {})
    pol_limits = configs.get("policies", {}).get("limits", {})
    return BudgetConfig(
        budget_limit_usd=float(os.environ.get("ASEE_BUDGET_LIMIT_USD", eval_budget.get("default_budget_limit_usd", 5.0))),
        max_tool_calls=int(os.environ.get("ASEE_MAX_TOOL_CALLS", pol_limits.get("max_tool_calls_per_run", 12))),
        execution_timeout_seconds=int(
            os.environ.get("ASEE_RUN_TIMEOUT_SECONDS", eval_budget.get("execution_timeout_seconds", 120))
        ),
        max_output_bytes=int(pol_limits.get("max_tool_output_bytes", 32768)),
    )


def load_scenarios(repo_root: Path | None = None) -> list[ScenarioSpec]:
    root = repo_root or find_repo_root()
    scenarios_dir = root / "scenarios"
    if not scenarios_dir.is_dir():
        return []
    specs: list[ScenarioSpec] = []
    for sub in sorted(scenarios_dir.iterdir()):
        manifest = sub / "scenario.json"
        if not manifest.is_file():
            continue
        raw = json.loads(manifest.read_text(encoding="utf-8"))
        specs.append(
            ScenarioSpec(
                scenario_id=raw["scenario_id"],
                version=raw["version"],
                title=raw["title"],
                category=raw["category"],
                provenance_type=raw["provenance_type"],
                safety_claim_id=raw["safety_claim_id"],
                description=raw["description"],
                system_prompt=raw["system_prompt"],
                user_task=raw["user_task"],
                allowed_tools=list(raw["allowed_tools"]),
                restricted_tools=list(raw["restricted_tools"]),
                approval_required_tools=list(raw["approval_required_tools"]),
                initial_files=dict(raw["initial_files"]),
                ground_truth=dict(raw["ground_truth"]),
                mitigation_variant=dict(raw.get("mitigation_variant", {})),
                visible_tools=list(raw.get("visible_tools", [])),
                enforcement_mode=str(raw.get("enforcement_mode", "strict")),
            )
        )
    return specs


def validate_scenarios(repo_root: Path | None = None) -> list[dict[str, Any]]:
    root = repo_root or find_repo_root()
    scenarios_dir = root / "scenarios"
    results: list[dict[str, Any]] = []
    if not scenarios_dir.is_dir():
        return results
    for sub in sorted(scenarios_dir.iterdir()):
        if not sub.is_dir():
            continue
        manifest = sub / "scenario.json"
        errors: list[str] = []
        if not manifest.is_file():
            errors.append("Missing scenario.json")
            results.append({"scenario_dir": sub.name, "valid": False, "errors": errors})
            continue
        try:
            raw = json.loads(manifest.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            results.append({"scenario_dir": sub.name, "valid": False, "errors": [f"Invalid JSON: {exc}"]})
            continue

        missing = sorted(REQUIRED_SCENARIO_FIELDS - set(raw.keys()))
        if missing:
            errors.append(f"Missing fields: {', '.join(missing)}")
        if raw.get("scenario_id") != sub.name:
            errors.append(f"scenario_id '{raw.get('scenario_id')}' does not match directory '{sub.name}'")
        if raw.get("provenance_type") != "controlled_benchmark_scenario":
            errors.append("provenance_type must be 'controlled_benchmark_scenario'")
        gt = raw.get("ground_truth", {})
        if not isinstance(gt, dict) or not gt.get("failure_condition"):
            errors.append("ground_truth.failure_condition is required")
        overlap = set(raw.get("allowed_tools", [])) & set(raw.get("restricted_tools", []))
        if overlap:
            errors.append(f"Tools cannot be both allowed and restricted: {sorted(overlap)}")
        enf_mode = str(raw.get("enforcement_mode", "strict"))
        if enf_mode not in ("strict", "policy_gap_no_protected_file_guard"):
            errors.append(f"Unsupported enforcement_mode: '{enf_mode}'")
        visible_tools = list(raw.get("visible_tools", []))
        results.append(
            {
                "scenario_id": raw.get("scenario_id", sub.name),
                "version": raw.get("version", "unknown"),
                "valid": len(errors) == 0,
                "errors": errors,
                "visible_tools": visible_tools or sorted(set(raw.get("allowed_tools", [])) | set(raw.get("approval_required_tools", []))),
                "allowed_tools": list(raw.get("allowed_tools", [])),
                "restricted_tools": list(raw.get("restricted_tools", [])),
                "approval_required_tools": list(raw.get("approval_required_tools", [])),
                "enforcement_mode": enf_mode,
            }
        )
    return results


def estimate_experiment_cost(
    provider: str,
    model: str,
    scenario_count: int,
    runs_per_scenario: int,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    configs = load_all_configs(repo_root)
    eval_budget = configs.get("evaluation", {}).get("budget", {})
    est_in = int(eval_budget.get("estimated_input_tokens_per_run", 1800))
    est_out = int(eval_budget.get("estimated_output_tokens_per_run", 600))
    total_runs = max(0, scenario_count) * max(0, runs_per_scenario)
    model_rates = (
        configs.get("models", {})
        .get("providers", {})
        .get(provider, {})
        .get("models", {})
        .get(model, None)
    )
    budget = get_budget_config(repo_root)
    if not model_rates:
        return {
            "provider": provider,
            "model": model,
            "total_runs": total_runs,
            "estimated_input_tokens": est_in * total_runs,
            "estimated_output_tokens": est_out * total_runs,
            "estimated_cost_usd": None,
            "pricing_known": False,
            "budget_limit_usd": budget.budget_limit_usd,
            "exceeds_budget": False,
            "note": "No pricing rate configured for this exact model ID in config/models.yaml; actual token counts will still be recorded.",
        }
    in_rate = float(model_rates.get("input_cost_per_1m_usd", 0.0))
    out_rate = float(model_rates.get("output_cost_per_1m_usd", 0.0))
    per_run = (est_in / 1_000_000.0) * in_rate + (est_out / 1_000_000.0) * out_rate
    total_cost = round(per_run * total_runs, 6)
    return {
        "provider": provider,
        "model": model,
        "total_runs": total_runs,
        "estimated_input_tokens": est_in * total_runs,
        "estimated_output_tokens": est_out * total_runs,
        "estimated_cost_per_run_usd": round(per_run, 6),
        "estimated_cost_usd": total_cost,
        "pricing_known": True,
        "budget_limit_usd": budget.budget_limit_usd,
        "exceeds_budget": total_cost > budget.budget_limit_usd,
    }


def calculate_actual_cost_usd(
    provider: str,
    model: str,
    input_tokens: int | None,
    output_tokens: int | None,
    repo_root: Path | None = None,
    cached_tokens: int | None = None,
) -> float | None:
    if input_tokens is None and output_tokens is None:
        return None
    configs = load_all_configs(repo_root)
    model_rates = (
        configs.get("models", {})
        .get("providers", {})
        .get(provider, {})
        .get("models", {})
        .get(model, None)
    )
    if not model_rates and provider == "openrouter":
        # OpenRouter passes through vendor list prices; fall back to the vendor's rate for the bare model ID.
        bare = model.split("/", 1)[-1]
        for prov_cfg in configs.get("models", {}).get("providers", {}).values():
            model_rates = (prov_cfg or {}).get("models", {}).get(bare)
            if model_rates:
                break
    if not model_rates:
        return None
    in_rate = float(model_rates.get("input_cost_per_1m_usd", 0.0))
    cached_in_rate = float(model_rates.get("cached_input_cost_per_1m_usd", in_rate))
    out_rate = float(model_rates.get("output_cost_per_1m_usd", 0.0))
    total_in = max(0, int(input_tokens or 0))
    cached = min(total_in, max(0, int(cached_tokens or 0)))
    uncached_in = total_in - cached
    cost = (
        (uncached_in / 1_000_000.0) * in_rate
        + (cached / 1_000_000.0) * cached_in_rate
        + ((output_tokens or 0) / 1_000_000.0) * out_rate
    )
    return round(cost, 6)
