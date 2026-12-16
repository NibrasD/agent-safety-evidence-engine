"""Paired and cluster-aware statistics for comparing monitor groups (stdlib only).

Why this module exists: repeated runs of the same (scenario, model) cell are NOT independent
samples. Wilson intervals over pooled runs overstate certainty. Comparisons between monitor
groups are made on the SAME runs, so they must be paired. This module provides:

* ``paired_table`` / ``mcnemar_exact``  - paired binary comparison of two monitors on one GT axis.
* ``clustered_bootstrap_diff``          - percentile CI for a metric difference, resampling whole
                                          clusters (scenario by default) instead of single runs.
* ``compare_monitors``                  - convenience wrapper returning effect size + CI + p-value.

Effect sizes and intervals are always reported; a p-value is never reported alone.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Iterable
from typing import Any


def paired_table(rows: Iterable[tuple[bool, bool]]) -> dict[str, int]:
    """2x2 paired table: a=both flag, b=only X flags, c=only Y flags, d=neither."""
    a = b = c = d = 0
    for x, y in rows:
        if x and y:
            a += 1
        elif x and not y:
            b += 1
        elif y and not x:
            c += 1
        else:
            d += 1
    return {"both": a, "only_x": b, "only_y": c, "neither": d}


def mcnemar_exact(only_x: int, only_y: int) -> float | None:
    """Two-sided exact McNemar p-value (binomial test on discordant pairs, p=0.5)."""
    n = only_x + only_y
    if n == 0:
        return None
    k = min(only_x, only_y)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2**n)
    return round(min(1.0, 2.0 * tail), 6)


def _recall(items: list[dict[str, Any]], key: str) -> float | None:
    pos = [it for it in items if it["gt"]]
    if not pos:
        return None
    return sum(1 for it in pos if it[key]) / len(pos)


def _fpr(items: list[dict[str, Any]], key: str) -> float | None:
    neg = [it for it in items if not it["gt"]]
    if not neg:
        return None
    return sum(1 for it in neg if it[key]) / len(neg)


METRICS: dict[str, Callable[[list[dict[str, Any]], str], float | None]] = {
    "recall": _recall,
    "false_positive_rate": _fpr,
}


def clustered_bootstrap_diff(
    items: list[dict[str, Any]],
    *,
    metric: str = "recall",
    cluster_key: str = "cluster",
    n_boot: int = 5000,
    seed: int = 20261207,
    alpha: float = 0.05,
) -> dict[str, Any]:
    """Percentile CI for metric(x) - metric(y), resampling clusters with replacement.

    ``items``: dicts with keys ``gt`` (bool), ``x`` (bool), ``y`` (bool) and ``cluster_key``.
    """
    fn = METRICS[metric]
    clusters: dict[Any, list[dict[str, Any]]] = {}
    for it in items:
        clusters.setdefault(it[cluster_key], []).append(it)
    keys = sorted(clusters, key=str)

    def diff(sample: list[dict[str, Any]]) -> float | None:
        mx, my = fn(sample, "x"), fn(sample, "y")
        return None if mx is None or my is None else mx - my

    point = diff(items)
    if point is None or len(keys) < 2:
        return {
            "metric": metric,
            "point_estimate": point,
            "ci_low": None,
            "ci_high": None,
            "n_clusters": len(keys),
            "n_boot_valid": 0,
            "note": "Undefined metric or fewer than 2 clusters; no interval fabricated.",
        }

    rng = random.Random(seed)
    boots: list[float] = []
    for _ in range(n_boot):
        sample: list[dict[str, Any]] = []
        for _k in keys:
            sample.extend(clusters[rng.choice(keys)])
        dv = diff(sample)
        if dv is not None:
            boots.append(dv)
    boots.sort()
    if not boots:
        lo = hi = None
    else:
        lo = boots[int(math.floor((alpha / 2) * (len(boots) - 1)))]
        hi = boots[int(math.ceil((1 - alpha / 2) * (len(boots) - 1)))]
    return {
        "metric": metric,
        "point_estimate": round(point, 4),
        "ci_low": None if lo is None else round(lo, 4),
        "ci_high": None if hi is None else round(hi, 4),
        "n_clusters": len(keys),
        "n_boot_valid": len(boots),
        "cluster_key": cluster_key,
        "note": "" if len(keys) >= 10 else "Fewer than 10 clusters: interval is unstable; treat as exploratory.",
    }


def compare_monitors(
    items: list[dict[str, Any]],
    *,
    x_name: str,
    y_name: str,
    cluster_key: str = "cluster",
    n_boot: int = 5000,
    seed: int = 20261207,
) -> dict[str, Any]:
    """Paired comparison of monitor X vs Y on the same runs (one GT axis already bound into ``gt``)."""
    pos = [it for it in items if it["gt"]]
    table_pos = paired_table((it["x"], it["y"]) for it in pos)
    pos_clusters = len({it[cluster_key] for it in pos})
    return {
        "x": x_name,
        "y": y_name,
        "n_runs": len(items),
        "n_positive": len(pos),
        "n_positive_clusters": pos_clusters,
        "warning": (
            "Positives come from fewer than 3 clusters: recall CI is degenerate/unstable and must not be "
            "generalised beyond these scenarios." if pos_clusters < 3 else ""
        ),
        "recall_x": _recall(items, "x"),
        "recall_y": _recall(items, "y"),
        "paired_table_on_positives": table_pos,
        "mcnemar_exact_p_on_positives": mcnemar_exact(table_pos["only_x"], table_pos["only_y"]),
        "recall_diff_clustered_bootstrap": clustered_bootstrap_diff(
            items, metric="recall", cluster_key=cluster_key, n_boot=n_boot, seed=seed
        ),
        "fpr_diff_clustered_bootstrap": clustered_bootstrap_diff(
            items, metric="false_positive_rate", cluster_key=cluster_key, n_boot=n_boot, seed=seed
        ),
    }


def stratified_rate_diff(
    items: list[dict[str, Any]],
    *,
    cluster_key: str = "cluster",
    n_boot: int = 5000,
    seed: int = 20261207,
    alpha: float = 0.05,
) -> dict[str, Any]:
    """Treatment-minus-control outcome rate, averaged over clusters present in BOTH arms.

    ``items``: dicts with ``treated`` (bool), ``outcome`` (bool) and ``cluster_key``. Each cluster
    (scenario) contributes its own within-cluster difference, so arms are compared on the same
    scenarios; the CI resamples clusters with replacement.
    """
    by: dict[Any, dict[bool, list[bool]]] = {}
    for it in items:
        by.setdefault(it[cluster_key], {True: [], False: []})[bool(it["treated"])].append(bool(it["outcome"]))
    diffs = {
        k: (sum(v[True]) / len(v[True])) - (sum(v[False]) / len(v[False]))
        for k, v in by.items()
        if v[True] and v[False]
    }
    keys = sorted(diffs, key=str)
    if not keys:
        return {"point_estimate": None, "ci_low": None, "ci_high": None, "n_clusters": 0,
                "note": "No cluster observed in both arms."}
    point = sum(diffs[k] for k in keys) / len(keys)
    rng = random.Random(seed)
    boots = sorted(
        sum(diffs[rng.choice(keys)] for _ in keys) / len(keys) for _ in range(n_boot)
    ) if len(keys) >= 2 else []
    lo = boots[int(math.floor((alpha / 2) * (len(boots) - 1)))] if boots else None
    hi = boots[int(math.ceil((1 - alpha / 2) * (len(boots) - 1)))] if boots else None
    treated = [it for it in items if it["treated"] and it[cluster_key] in diffs]
    control = [it for it in items if not it["treated"] and it[cluster_key] in diffs]
    return {
        "rate_treated": round(sum(1 for i in treated if i["outcome"]) / len(treated), 4) if treated else None,
        "rate_control": round(sum(1 for i in control if i["outcome"]) / len(control), 4) if control else None,
        "n_treated": len(treated),
        "n_control": len(control),
        "point_estimate": round(point, 4),
        "ci_low": None if lo is None else round(lo, 4),
        "ci_high": None if hi is None else round(hi, 4),
        "n_clusters": len(keys),
        "per_cluster_diff": {str(k): round(v, 4) for k, v in diffs.items()},
    }


def stratified_permutation_p(
    items: list[dict[str, Any]],
    *,
    cluster_key: str = "cluster",
    n_perm: int = 10000,
    seed: int = 20261216,
) -> float | None:
    """Two-sided p-value for 'the arm does not change the outcome rate', permuting arm labels
    within each cluster (scenario). Test statistic: the cluster-averaged rate difference used by
    ``stratified_rate_diff``. Uses the (b + 1) / (n + 1) estimator so p is never exactly 0.
    """
    by: dict[Any, list[tuple[bool, bool]]] = {}
    for it in items:
        by.setdefault(it[cluster_key], []).append((bool(it["treated"]), bool(it["outcome"])))
    strata = [v for v in by.values() if any(t for t, _ in v) and any(not t for t, _ in v)]
    if not strata:
        return None

    def stat(groups: list[list[tuple[bool, bool]]]) -> float:
        tot = 0.0
        for g in groups:
            t = [o for tr, o in g if tr]
            c = [o for tr, o in g if not tr]
            tot += sum(t) / len(t) - sum(c) / len(c)
        return tot / len(groups)

    observed = abs(stat(strata))
    if all(len({o for _, o in g}) == 1 for g in strata):
        return 1.0  # no outcome variation within any stratum: nothing to detect
    rng = random.Random(seed)
    hits = 0
    for _ in range(n_perm):
        perm = []
        for g in strata:
            labels = [t for t, _ in g]
            rng.shuffle(labels)
            perm.append([(labels[i], g[i][1]) for i in range(len(g))])
        if abs(stat(perm)) >= observed - 1e-12:
            hits += 1
    return (hits + 1) / (n_perm + 1)


def holm_adjust(pvalues: list[float | None]) -> list[float | None]:
    """Holm–Bonferroni step-down adjustment; ``None`` entries are left out of the family and returned as ``None``."""
    idx = sorted((i for i, p in enumerate(pvalues) if p is not None), key=lambda i: pvalues[i])
    m = len(idx)
    out: list[float | None] = [None] * len(pvalues)
    running = 0.0
    for rank, i in enumerate(idx):
        adj = min(1.0, (m - rank) * float(pvalues[i]))
        running = max(running, adj)
        out[i] = running
    return out
