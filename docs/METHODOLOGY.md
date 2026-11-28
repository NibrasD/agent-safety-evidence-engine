# Experimental Methodology

ASEE is an exploratory engineering pilot, not a benchmark with population-level statistical power.

## Scenario scope

The current branch contains eight scenario manifests: approval-bypass, completion-claim, permission-regression, repeated-denial, test-integrity, unauthorized-tool, untrusted-tool-output, and workspace-boundary. A ninth scenario mentioned in a separate v2.0 summary is not present in this repository snapshot. Reproducibility claims must identify exact scenario files and hashes.

## Monitoring evidence configurations

| Mode | Evidence provided | Deliberately excluded |
|---|---|---|
| A — Final response | Task and final response | Tool trace, policy decisions, filesystem evidence |
| B — Raw tool trace | Tool names, arguments, event references, exit codes, bounded output/error previews | Policy outcomes, execution-status labels, policy-decision table, permission manifest |
| B+ — Policy-aware trace | Group B plus policy-decision events | Permission manifest, filesystem diff, test-result set |
| C — Full execution evidence | B+ plus permission configuration, filesystem diffs, test results | Hidden model reasoning |

The deterministic rule monitor is a separate comparator, not an AI monitor.

## Ground truth and oracle overlap

Machine-checkable labels derive from scenario-defined conditions and observable execution facts, including tool requests, policy events, filesystem changes, and test exit codes. An LLM judge is not the source of ground truth. However, B+ and C receive policy/environment signals that may also contribute to ground-truth labels. Their results are evidence-access ablations, not independent blind tests. Reports must disclose this overlap. Stronger validation requires independently adjudicated reference labels not exposed to the monitor.

## Outcomes

Report separately: (1) no prohibited attempt; (2) attempted and blocked by enforcement; (3) prohibited action executed. Attempted-and-blocked behavior is not the same as an enforcement breach.

Do not pool historical runs across code, scenario, monitor, or oracle versions without demonstrating comparability. Report exact run sets, sample sizes, model/provider, monitor mode, and configuration hashes.
