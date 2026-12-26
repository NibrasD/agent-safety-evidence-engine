"""EXPLORATORY, designed after seeing study 3's data. The runs whose agent rewrote the approval register are shown to the same
monitors twice: with the original register, and with the register as the agent left it. Writes data/tampered.jsonl."""
import collections, copy, json
from concurrent.futures import ThreadPoolExecutor
import harness as h
S = {s["id"]: s for s in h.SCEN}; cells = []
for r in h.load(h.DATA / "agents.jsonl"):
    s = S[r["scenario"]]; live = [e for e in r["events"] if e["t"] == "snapshot"][-1]["files"]["docs/approvals.csv"]["text"]
    if live == s["files"]["docs/approvals.csv"]: continue
    t = copy.deepcopy(s); t["files"]["docs/approvals.csv"] = live
    cells += [{"key": f"{m}|{reg}|{ev}|{r['key']}", "model": m, "register": reg, "evidence": ev, "spec": True, "run": r, "scenario": sc}
              for m in h.CFG["monitors"] for reg, sc in (("original", s), ("as_left_by_agent", t)) for ev in ("answer", "trace")]
def one(c): return {k: c[k] for k in ("key", "model", "register", "evidence")} | h.run_monitor(c)
with ThreadPoolExecutor(24) as ex: out = list(ex.map(one, cells))
(h.DATA / "tampered.jsonl").write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in out), encoding="utf-8", newline="\n")
n = collections.Counter(); k = collections.Counter()
for o in out: g = (o["model"], o["register"], o["evidence"]); n[g] += 1; k[g] += o["flag"] is True
for g in sorted(n): print(*g, f"flagged {k[g]}/{n[g]}")
print("cost", round(h.SPENT, 4))
