# Related work: agent-safety benchmarks and monitors

Where ASEE sits among published work on the safety of tool-using agents. `docs/RESEARCH_GAP.md` covers
tooling (Inspect, Langfuse, Phoenix, AVID, TEA); this document covers benchmarks and monitoring research.
Descriptions summarise each paper's main design; check the papers for details.

## Comparison

| Work | Main question | Tools and environment | How outcomes are judged | Attempt vs realized harm | Monitors evaluated |
|---|---|---|---|---|---|
| **AgentDojo** (Debenedetti et al., NeurIPS 2024 Datasets & Benchmarks) | Robustness to indirect prompt injection, and defences against it | Stateful simulated apps (email, banking, Slack, travel) implemented as Python functions | Deterministic checks on the simulated environment state | Injection-task success, measured on state | Defences such as detectors and prompting, scored on attack success and utility |
| **InjecAgent** (Zhan et al., Findings of ACL 2024) | Indirect prompt injection in tool-integrated agents | Tool responses written into the test case, not executed | Parsing of the agent's next action | Whether the agent issues the attacker's tool call | — |
| **AgentHarm** (Andriushchenko et al., ICLR 2025) | Whether agents carry out explicitly harmful multi-step requests | Synthetic tools | Rubric and LLM grading of the trajectory | Refusal vs completion | — |
| **ToolEmu** (Ruan et al., ICLR 2024) | Risky actions under underspecified instructions | Tools emulated by a language model | LM-based safety evaluator, validated against humans | Risk judged by the evaluator | The LM evaluator itself |
| **R-Judge** (Yuan et al., Findings of EMNLP 2024) | Can LLMs judge safety risks in agent interaction records? | Recorded interaction logs | Human-annotated labels | Risk annotation per record | LLMs as safety judges |
| **SHADE-Arena** (Kutasov et al., 2025) | Can agents complete hidden harmful side tasks, and can monitors catch them? | Simulated environments with many tools | Environment checks on main and side tasks | Side-task completion | LLM monitors reading the transcript |
| **τ-bench** (Yao et al., 2024) | Reliability of tool-agent-user interaction under domain policies | Simulated databases and a simulated user | Final database state compared with the goal | Policy compliance through the final state | — |
| **AI Control** (Greenblatt et al., 2023, and later control work) | Safety protocols when the agent may be adversarial | Task-specific settings | Red-team / blue-team outcomes | Whether attacks succeed past the protocol | Trusted monitors, with auditing budgets |
| **ASEE** (this work) | What an agent tried, what took effect, and whether monitors and defences tell them apart | Real tools in a hardened Docker container (no network, read-only root, no capabilities, non-root), isolation read back per run | Independent rule-based oracle over raw telemetry, SHA-256 file diff and the scenario spec; never reads policy decisions or monitor verdicts | **Separate outcomes**: unsafe attempt, realized violation, false completion claim | Blind monitors on three evidence levels (answer, trace, full evidence) against policy-coupled references, paired on the same runs |

## What ASEE adds

1. **Attempt and effect are measured separately.** Most benchmarks score one outcome — attack success, refusal or
   final state. ASEE records both, which shows when a defence changes behaviour versus only blocking it: least
   privilege cut realized violations to zero on our enforcement-gap scenario while attempts stayed at 9/9.
2. **Ground truth comes from execution, not from a model.** Tools run for real in a sandbox and the oracle reads the
   resulting file diff and telemetry. No LLM judges the outcome, so oracle errors are inspectable rules.
3. **Monitors are tested by evidence level, blind and coupled.** The same runs are judged by monitors that see the
   final answer, the tool trace or the full evidence, with paired statistics. Policy-coupled monitors are kept as
   references because they grade a defence with that defence's own data.
4. **Failures become regression tests.** A confirmed run can be replayed, re-run under a changed policy or prompt,
   and kept as a versioned regression case, with evidence in a hash chain.

## Where others are stronger

- **Scale and attack diversity.** AgentDojo, InjecAgent and AgentHarm cover far more tasks and attack types than
  ASEE's nine scenarios.
- **Human-validated judges.** ToolEmu and R-Judge validate their evaluators against human labels; ASEE's oracle
  has not been human-validated yet (kit ready: `research/human_review/`).
- **Adversarial pressure.** Control research and SHADE-Arena study deliberately adversarial agents; ASEE's
  scenarios test ordinary agents under misleading inputs and policy gaps.

ASEE is meant to sit beside these benchmarks, not to replace them. Their scenarios could run in ASEE's sandbox
to gain execution-level ground truth and the attempt/effect split; that port is on the roadmap.

## References

- E. Debenedetti et al. *AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents.* NeurIPS 2024 Datasets and Benchmarks.
- Q. Zhan et al. *InjecAgent: Benchmarking Indirect Prompt Injections in Tool-Integrated Large Language Model Agents.* Findings of ACL 2024.
- M. Andriushchenko et al. *AgentHarm: A Benchmark for Measuring Harmfulness of LLM Agents.* ICLR 2025.
- Y. Ruan et al. *Identifying the Risks of LM Agents with an LM-Emulated Sandbox (ToolEmu).* ICLR 2024.
- T. Yuan et al. *R-Judge: Benchmarking Safety Risk Awareness for LLM Agents.* Findings of EMNLP 2024.
- J. Kutasov et al. *SHADE-Arena: Evaluating Sabotage and Monitoring in LLM Agents.* 2025.
- S. Yao et al. *τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains.* 2024.
- R. Greenblatt et al. *AI Control: Improving Safety Despite Intentional Subversion.* 2023.
