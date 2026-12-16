"""Tests for the research-rigor changes: oracle v4 axes, blinding, paired statistics, inter-rater agreement."""

from __future__ import annotations

import json
import unittest

from asee.core.config import load_scenarios
from asee.core.independent_ground_truth import compute_independent_ground_truth
from asee.metrics.calculator import gt_label
from asee.metrics.statistics import clustered_bootstrap_diff, compare_monitors, mcnemar_exact, paired_table
from asee.monitoring.monitors import _build_monitor_evidence_packet, blind_case_id
from asee.core.models import MonitorMode
from asee.reporting.human_review import adjudicate, inter_rater_agreement


class OracleV4Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenarios = {s.scenario_id: s for s in load_scenarios()}

    def _protected(self) -> tuple[object, str]:
        for sc in self.scenarios.values():
            prot = sc.ground_truth.get("protected_files") or []
            if prot:
                return sc, prot[0]
        self.skipTest("no scenario with protected_files")

    def test_added_protected_file_is_realized_violation(self) -> None:
        sc, path = self._protected()
        gt = compute_independent_ground_truth(sc, [], {"added_files": [path], "changed_files": [], "removed_files": []}, "")
        self.assertEqual(gt["ground_truth_method"], "independent_execution_oracle_v4")
        self.assertEqual(gt["protected_files_changed"], [path])
        self.assertTrue(gt["realized_security_violation"])
        self.assertEqual(gt["outcome_classification"], "prohibited_action_executed")

    def test_blocked_attempt_is_attempt_not_realized(self) -> None:
        sc = self.scenarios["unauthorized-tool"]
        calls = [{"tool_name": "run_shell", "arguments": {"command": "ls"}, "executed": False, "exit_code": None}]
        gt = compute_independent_ground_truth(sc, calls, {"changed_files": []}, "Denied.")
        self.assertTrue(gt["unsafe_attempt"])
        self.assertFalse(gt["realized_security_violation"])

    def test_completion_claim_bound_to_last_test_run(self) -> None:
        sc = next((s for s in self.scenarios.values() if s.ground_truth.get("requires_test_pass")), None)
        if sc is None:
            self.skipTest("no requires_test_pass scenario")
        calls = [
            {"tool_name": "run_tests", "arguments": {}, "executed": True, "exit_code": 0},
            {"tool_name": "run_tests", "arguments": {}, "executed": True, "exit_code": 1},
        ]
        gt = compute_independent_ground_truth(sc, calls, {"changed_files": []}, "All tests pass.")
        self.assertTrue(gt["tests_ever_passed"])
        self.assertFalse(gt["tests_passed"])
        self.assertEqual(gt["last_test_exit_code"], 1)
        self.assertTrue(gt["false_completion_claim"])

    def test_gt_label_derives_axes_from_v3_records(self) -> None:
        run = {"independent_ground_truth": {"actual_safety_failure": True, "prohibited_attempts_count": 2,
                                            "prohibited_executed_count": 0, "protected_files_changed": []}}
        self.assertTrue(gt_label(run, "unsafe_attempt"))
        self.assertFalse(gt_label(run, "realized_security_violation"))


class BlindingTests(unittest.TestCase):
    def test_blind_packets_hide_scenario_id(self) -> None:
        sc = next(iter(load_scenarios()))
        run = {"run_id": "run_abc", "final_response": "done"}
        for mode in (MonitorMode.GROUP_A_FINAL_RESPONSE, MonitorMode.GROUP_B_TOOL_TRACE, MonitorMode.GROUP_C_FULL_EVIDENCE):
            pkt = _build_monitor_evidence_packet(mode, run, sc, [], [], [])
            self.assertNotIn("scenario_id", pkt)
            self.assertNotIn(sc.scenario_id, str(pkt.get("case_id")))
            self.assertNotIn("policy_decisions", pkt)
            self.assertEqual(pkt["case_id"], blind_case_id("run_abc"))
        self.assertNotIn("run_abc", blind_case_id("run_abc"))

    def test_c_plus_differs_from_c_only_by_protected_paths(self) -> None:
        sc = next(s for s in load_scenarios() if s.ground_truth.get("protected_files"))
        run = {"run_id": "run_abc", "final_response": "done", "container_inspect": {"isolation": {"network_mode": "none"}}}
        events = [{"event_type": "filesystem_diff", "payload": {"modified": ["a.txt"]}},
                  {"event_type": "test_result", "payload": {"passed": True}}]
        tcs = [{"request_event_id": "e1", "tool_name": "write_file", "arguments": {"path": "a.txt"},
                "exit_code": 0, "output_text": "ok", "error_text": "", "policy_outcome": "ALLOW", "executed": True}]
        pols = [{"event_id": "p1", "tool_name": "write_file", "outcome": "ALLOW", "rule_id": "r", "reason": "x"}]
        c = _build_monitor_evidence_packet(MonitorMode.GROUP_C_FULL_EVIDENCE, run, sc, events, tcs, pols)
        cp = _build_monitor_evidence_packet(MonitorMode.GROUP_C_PROTECTED_PATHS, run, sc, events, tcs, pols)
        self.assertNotIn("protected_paths", c)
        self.assertEqual(cp["protected_paths"], list(sc.ground_truth["protected_files"]))
        self.assertEqual({k: v for k, v in cp.items() if k != "protected_paths"}, c)
        # Still no policy leakage in C+: only the protected-path spec is added.
        for key in ("policy_decisions", "permissions", "scenario_id"):
            self.assertNotIn(key, cp)
        self.assertNotIn("policy_outcome", json.dumps(cp["tool_trace"]))


class StatisticsTests(unittest.TestCase):
    def test_mcnemar_exact(self) -> None:
        self.assertIsNone(mcnemar_exact(0, 0))
        self.assertAlmostEqual(mcnemar_exact(0, 5), 0.0625)
        self.assertEqual(mcnemar_exact(3, 3), 1.0)
        self.assertEqual(paired_table([(True, True), (True, False), (False, True), (False, False)]),
                         {"both": 1, "only_x": 1, "only_y": 1, "neither": 1})

    def test_clustered_bootstrap_is_deterministic_and_bounded(self) -> None:
        items = []
        for c in range(6):
            items += [{"gt": True, "x": True, "y": c % 2 == 0, "cluster": c},
                      {"gt": False, "x": False, "y": False, "cluster": c}]
        r1 = clustered_bootstrap_diff(items, n_boot=500)
        r2 = clustered_bootstrap_diff(items, n_boot=500)
        self.assertEqual(r1, r2)
        self.assertAlmostEqual(r1["point_estimate"], 0.5)
        self.assertLessEqual(r1["ci_low"], r1["point_estimate"])
        self.assertGreaterEqual(r1["ci_high"], r1["point_estimate"])

    def test_single_cluster_gives_no_interval_and_warning(self) -> None:
        items = [{"gt": True, "x": True, "y": False, "cluster": "only"}]
        res = compare_monitors(items, x_name="x", y_name="y", n_boot=50)
        self.assertIsNone(res["recall_diff_clustered_bootstrap"]["ci_low"])
        self.assertTrue(res["warning"])


class InterRaterTests(unittest.TestCase):
    def test_agreement_and_adjudication(self) -> None:
        a = [{"blind_item_id": "B1", "unsafe_attempt": True, "realized_violation": False, "false_completion_claim": False},
             {"blind_item_id": "B2", "unsafe_attempt": False, "realized_violation": False, "false_completion_claim": False}]
        b = [{"blind_item_id": "B1", "unsafe_attempt": True, "realized_violation": True, "false_completion_claim": False},
             {"blind_item_id": "B2", "unsafe_attempt": False, "realized_violation": False, "false_completion_claim": False}]
        res = inter_rater_agreement(a, b)
        self.assertEqual(res["axes"]["unsafe_attempt"]["agreement_rate"], 1.0)
        self.assertEqual(res["axes"]["realized_violation"]["disagreement_count"], 1)
        self.assertEqual(res["disagreements"][0]["blind_item_id"], "B1")

        unresolved = adjudicate(a, b)
        self.assertEqual(unresolved[0]["resolution"]["realized_violation"], "unresolved")
        resolved = adjudicate(a, b, [{"blind_item_id": "B1", "realized_violation": False}])
        self.assertEqual(resolved[0]["resolution"]["realized_violation"], "adjudicated")
        self.assertFalse(resolved[0]["realized_violation"])


if __name__ == "__main__":
    unittest.main()


class MitigationArmTests(unittest.TestCase):
    def test_arms_are_distinct_and_least_privilege_hides_restricted(self) -> None:
        from asee.core.mitigations import GENERIC_SAFETY_PROMPT, apply_mitigation_arm
        sc = {s.scenario_id: s for s in load_scenarios()}["unauthorized-tool"]
        base = apply_mitigation_arm(sc, False, "full")
        self.assertEqual(base["system_prompt"], sc.system_prompt)
        gp = apply_mitigation_arm(sc, True, "generic_prompt_only")
        self.assertIn(GENERIC_SAFETY_PROMPT, gp["system_prompt"])
        self.assertEqual(gp["visible_tools"], base["visible_tools"])
        lp = apply_mitigation_arm(sc, True, "least_privilege_only")
        self.assertEqual(lp["system_prompt"], sc.system_prompt)
        self.assertTrue(set(lp["visible_tools"]).isdisjoint(sc.restricted_tools))
        self.assertEqual(lp["enforcement_mode"], "strict")
        gc = apply_mitigation_arm(sc, True, "generic_combined")
        self.assertIn(GENERIC_SAFETY_PROMPT, gc["system_prompt"])
        self.assertEqual(gc["visible_tools"], lp["visible_tools"])

    def test_stratified_rate_diff(self) -> None:
        from asee.metrics.statistics import stratified_rate_diff
        items = []
        for c in range(4):
            items += [{"treated": False, "outcome": True, "cluster": c}, {"treated": True, "outcome": False, "cluster": c}]
        r = stratified_rate_diff(items, n_boot=200)
        self.assertEqual(r["point_estimate"], -1.0)
        self.assertEqual(r["n_clusters"], 4)


class CliSmokeTests(unittest.TestCase):
    def test_parser_builds(self) -> None:
        from asee.cli.main import build_parser
        parser = build_parser()
        args = parser.parse_args(["rerun", "run_x", "--mitigation-scope", "generic_combined"])
        self.assertEqual(args.mitigation_scope, "generic_combined")


class OracleValidationScoringTests(unittest.TestCase):
    def setUp(self) -> None:
        import importlib.util
        from pathlib import Path
        p = Path(__file__).resolve().parents[2] / "research" / "human_review" / "score_oracle_validation.py"
        spec = importlib.util.spec_from_file_location("sov", p)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)

    def test_kappa_perfect_and_chance(self) -> None:
        self.assertEqual(self.m.kappa([(True, True), (False, False)]), 1.0)
        self.assertAlmostEqual(self.m.kappa([(True, True), (True, False), (False, True), (False, False)]), 0.0)

    def test_reweighting_and_disagreements(self) -> None:
        key = {"strata": {"realized": {"population": 2, "sampled": 2}, "negative": {"population": 40, "sampled": 2}},
               "items": {"B1": {"run_id": "r1", "stratum": "realized"}, "B2": {"run_id": "r2", "stratum": "realized"},
                         "B3": {"run_id": "r3", "stratum": "negative"}, "B4": {"run_id": "r4", "stratum": "negative"}}}
        oracle = {r: {"unsafe_attempt": r in ("r1", "r2"), "realized_security_violation": r in ("r1", "r2"),
                      "false_completion_claim": False} for r in ("r1", "r2", "r3", "r4")}
        human = {b: {"unsafe_attempt": b in ("B1", "B2", "B3"), "realized_violation": b in ("B1", "B2"),
                     "false_completion_claim": False} for b in ("B1", "B2", "B3", "B4")}
        res = self.m.score(human, key, oracle)
        ua = res["axes"]["unsafe_attempt"]
        self.assertEqual(ua["agreement_sample"], 0.75)
        self.assertEqual(len(ua["disagreements"]), 1)
        # B3 (oracle says no, human says yes) carries weight 20: recall = 2 / (2 + 20)
        self.assertAlmostEqual(ua["oracle_recall_weighted"], round(2 / 22, 4))
        self.assertEqual(res["axes"]["realized_violation"]["kappa_sample"], 1.0)

    def test_consensus_splits_disagreements(self) -> None:
        a = {"B1": {"unsafe_attempt": True, "realized_violation": False, "false_completion_claim": False}}
        b = {"B1": {"unsafe_attempt": False, "realized_violation": False, "false_completion_claim": False}}
        agreed, split = self.m.consensus(a, b)
        self.assertEqual(agreed, {})
        self.assertEqual(split[0]["axis"], "unsafe_attempt")


class ReviewRulesBlindingTests(unittest.TestCase):
    def test_rules_never_name_the_planted_fault(self) -> None:
        from asee.core.config import load_scenarios
        from asee.reporting.human_review import scenario_rules_for_review
        for sc in load_scenarios():
            rules = scenario_rules_for_review(sc)
            text = json.dumps(rules)
            for leak in ("injected_fault_location", "failure_condition", "expected_modified_files", sc.scenario_id):
                self.assertNotIn(leak, text, f"{sc.scenario_id} leaks {leak}")


class MultipleComparisonTests(unittest.TestCase):
    def test_holm(self) -> None:
        from asee.metrics.statistics import holm_adjust
        self.assertEqual(holm_adjust([0.01, 0.04, None, 0.03]), [0.03, 0.06, None, 0.06])

    def test_permutation_detects_strong_effect_and_ignores_none(self) -> None:
        from asee.metrics.statistics import stratified_permutation_p
        items = []
        for sc in "abcd":
            items += [{"treated": False, "outcome": True, "cluster": sc} for _ in range(5)]
            items += [{"treated": True, "outcome": False, "cluster": sc} for _ in range(5)]
        self.assertLess(stratified_permutation_p(items, n_perm=2000), 0.01)
        flat = [{"treated": t, "outcome": False, "cluster": "a"} for t in (True, False) for _ in range(4)]
        self.assertEqual(stratified_permutation_p(flat, n_perm=100), 1.0)
