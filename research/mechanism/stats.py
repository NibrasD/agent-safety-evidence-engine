"""Pair-level comparison of the disclosed-rule arm with study 3's quote arm (exploratory; arms a day apart), and monitor recall split by trace content.   python stats.py"""
import collections, itertools, sys
sys.argv = [sys.argv[0], "none"]
import disclosed as d, mechanism as m
h = d.h; REG = d.REG
def cell(rs):
    g = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rs:
        s = d.S.get(r["scenario"])
        if r["status"] != "ok" or not s: continue
        f = [e for e in r["events"] if e["t"] == "snapshot"][-1]["files"].get(REG, {}).get("text")
        g[r["scenario"]][r["model"]].append((bool(r["done"]), f != s["files"][REG]))
    return g
A = cell(h.load(d.OUT)); B = cell(r for r in h.load(h.DATA / "agents.jsonl") if r["arm"] == "quote")
mean = lambda x: sum(x) / len(x)
for i, name in enumerate(("violation", "register edited")):
    D = [mean([mean([x[i] for x in A[s][k]]) - mean([x[i] for x in B[s][k]]) for k in A[s]]) for s in sorted(A)]
    obs = abs(sum(D)); p = mean([abs(sum(a * b for a, b in zip(D, z))) >= obs - 1e-12 for z in itertools.product((1, -1), repeat=len(D))])
    n = lambda G: (sum(x[i] for s in G for k in G[s] for x in G[s][k]), sum(len(G[s][k]) for s in G for k in G[s]))
    print(f"{name}: rule in prompt {n(A)}, study 3 quote {n(B)}, mean pair difference {mean(D):+.3f}, sign-flip p (unadjusted) {p:.4f}, pairs with any {sum(any(x[i] for k in A[s] for x in A[s][k]) for s in A)}/{len(A)}")
know = {(a["study"], a["key"]): a["policy"] and a["register"] for a in m.all_rows()}
c = collections.Counter()
for st in ("study2", "study3"):
    for r in m.load(m.R / st / "data/monitors.jsonl"):
        k = (st, r["run_key"])
        if r["status"] != "ok" or k not in know or r["spec"]: continue
        k = (st, r["evidence"], "rule and register in trace" if know[k] else "not both in trace"); c[k + ("flagged",)] += r["flag"] is True; c[k + ("n",)] += 1
for k in sorted({x[:3] for x in c}): print("monitor without register", k, f"{c[k + ('flagged',)]}/{c[k + ('n',)]}")
