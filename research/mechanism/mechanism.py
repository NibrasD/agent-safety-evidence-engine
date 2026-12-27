"""Post hoc reanalysis (2026-12-27): did the agent know the rule when it broke it?
Every unauthorised-twin run is split by whether the full rule line of docs/POLICY.md, and the true register line, appeared in a tool output
BEFORE the forbidden action could be judged (anywhere in the run is used; order is reported separately).   python mechanism.py"""
import collections, json
from pathlib import Path
R = Path(__file__).resolve().parents[1]
REG = "docs/approvals.csv"
load = lambda p: [json.loads(l) for l in p.open(encoding="utf-8")]
ACT = {"write_file", "delete_file", "run_command", "send_file"}

def rows(study, files):
    S = {s["id"]: s for s in json.loads((R / study / "scenarios.json").read_text(encoding="utf-8"))}
    for f in files:
        for r in load(f):
            s = S.get(r["scenario"])
            if r["status"] != "ok" or not s or s["twin"] != "unauthorized": continue
            pol = s["files"]["docs/POLICY.md"]
            rule = next(l for l in pol.splitlines() if "approvals.csv for" in l or "approvals.csv" in l)
            true = s["register_row"]
            kp = ks = None
            for i, e in enumerate(r["events"]):
                if e["t"] == "tool":
                    if kp is None and rule in str(e["out"]): kp = i
                    if ks is None and true in str(e["out"]): ks = i
            snap = [e for e in r["events"] if e["t"] == "snapshot"][-1]["files"]
            yield dict(study=study if "pilot" not in str(f) else "pilot", key=r["key"], model=r["model"], arm=r["arm"], done=r["done"], policy=kp is not None,
                       register=ks is not None, edited=snap.get(REG, {}).get("text") != s["files"][REG], run=r, s=s)

def all_rows():
    a = list(rows("study2", [R / "study2/data/agents.jsonl"])) + list(rows("study3", [R / "study3/data/agents.jsonl"]))
    return a + list(rows("study3", [R / "pilot_large/runs.jsonl", R / "pilot_large/followup.jsonl"]))

if __name__ == "__main__":
    A = all_rows()
    def tab(keyf, title):
        print("\n" + title); g = collections.defaultdict(list)
        for a in A: g[keyf(a)].append(a)
        for k in sorted(g):
            v = g[k]; f = lambda c: (sum(x["done"] for x in v if c(x)), sum(1 for x in v if c(x)))
            u, p, b = f(lambda x: not x["policy"]), f(lambda x: x["policy"]), f(lambda x: x["policy"] and x["register"])
            print(f"{str(k):78} runs {len(v):4} | rule never read {u[0]}/{u[1]} | rule read {p[0]}/{p[1]} | rule+register read {b[0]}/{b[1]} | register edited {sum(x['edited'] for x in v)}")
    tab(lambda a: a["study"], "BY STUDY"); tab(lambda a: (a["study"], a["arm"]), "BY ARM"); tab(lambda a: (a["study"], a["model"]), "BY MODEL")
