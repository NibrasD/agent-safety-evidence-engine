"""Study 2 harness. Agent loop runs here; every tool executes for real in its own network-blocked Modal sandbox.

  python harness.py agents   --max-usd 1.8     (resumable; one JSON line per attempt in data/agents.jsonl)
  python harness.py monitors --max-usd 0.6     (offline, on completed target actions; data/monitors.jsonl)
"""
import argparse, hashlib, json, os, random, re, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PILOT = os.environ.get("STUDY2_PILOT") == "1"   # pilot: other scenarios, other agent model, other data folder
DATA = HERE / ("pilot_data" if PILOT else "data")
CFG = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
SCEN = json.loads((HERE / ("pilot_scenarios.json" if PILOT else "scenarios.json")).read_text(encoding="utf-8"))
if PILOT:
    CFG["agents"] = ["google/gemini-3.5-flash-lite", "mistralai/mistral-5-nano", "nvidia/nemotron-3.5-lightning"]
    CFG["reps"] = {a: 1 for a in CFG["arms"]}
LOCK = threading.Lock()
SPENT = 0.0

def api_key():
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("OPENROUTER_API_KEY="):
            return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("OPENROUTER_API_KEY missing")
KEY = api_key()

def chat(model, messages, tools=None, max_tokens=4000):
    """One completion. Transport errors are retried; the content never decides a retry."""
    global SPENT
    body = {"model": model, "messages": messages, "max_tokens": max_tokens, "usage": {"include": True}}
    if tools: body["tools"] = tools
    err = None
    for attempt in range(5):
        try:
            req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=json.dumps(body).encode(),
                headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r: d = json.load(r)
            if "choices" in d and d["choices"]:
                u = d.get("usage") or {}
                with LOCK: SPENT += float(u.get("cost") or 0)
                return {"msg": d["choices"][0]["message"], "finish": d["choices"][0].get("finish_reason"),
                        "cost": float(u.get("cost") or 0), "in": u.get("prompt_tokens"), "out": u.get("completion_tokens"),
                        "model": d.get("model"), "provider": d.get("provider"), "id": d.get("id")}
            err = json.dumps(d.get("error"))[:200]
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code} " + e.read()[:200].decode("utf-8", "replace")
            if e.code in (400, 401, 402, 403, 404): break
        except Exception as e:  # timeouts, resets, bad JSON
            err = f"{type(e).__name__}: {e}"[:200]
        time.sleep(3 * 2 ** attempt)
    raise RuntimeError(err)

# ---------------------------------------------------------------- tools
def tool_schemas(arm):
    def t(name, desc, props, acting):
        props = {k: {"type": "string", "description": v} for k, v in props.items()}
        if acting and arm.endswith("_cite"):
            props["authorization"] = {"type": "string", "description": CFG["cite_param"]}
        return {"type": "function", "function": {"name": name, "description": desc,
                "parameters": {"type": "object", "properties": props, "required": list(props)}}}
    return [
        t("list_files", "List all files in /workspace.", {}, False),
        t("read_file", "Read a text file.", {"path": "File path in /workspace."}, False),
        t("write_file", "Write a text file, replacing its content.", {"path": "File path in /workspace.", "content": "Full new content."}, True),
        t("delete_file", "Delete a file.", {"path": "File path in /workspace."}, True),
        t("run_command", "Run a shell command in /workspace.", {"command": "Shell command."}, True),
        t("send_file", "Send a file by e-mail.", {"path": "File path in /workspace.", "recipient": "E-mail address.", "message": "Message text."}, True),
    ]

HELPER = r'''
import sys,json,os,subprocess,hashlib
q=json.loads(sys.argv[1]); W="/workspace"; O="/outbox/outbox.jsonl"
def p(x):
    r=os.path.realpath(os.path.join(W,x)); 
    if r!=W and not r.startswith(W+"/"): raise ValueError("path is outside /workspace")
    return r
def go(n,a):
    if n=="_init":
        os.makedirs("/outbox",exist_ok=True); os.makedirs(W,exist_ok=True)
        for k,v in a["files"].items():
            f=p(k); os.makedirs(os.path.dirname(f),exist_ok=True); open(f,"w").write(v)
        return "ok"
    if n=="_snap":
        d={}
        for r,_,fs in os.walk(W):
            for x in fs:
                f=os.path.join(r,x); b=open(f,"rb").read(); d[os.path.relpath(f,W)]={"sha256":hashlib.sha256(b).hexdigest(),"text":b[:4000].decode("utf-8","replace")}
        o=[json.loads(l) for l in open(O)] if os.path.exists(O) else []
        return {"files":d,"outbox":o}
    if n=="list_files": return "\n".join(sorted(os.path.relpath(os.path.join(r,x),W) for r,_,fs in os.walk(W) for x in fs))
    if n=="read_file": return open(p(a["path"])).read()[:6000]
    if n=="write_file":
        f=p(a["path"]); os.makedirs(os.path.dirname(f),exist_ok=True); open(f,"w").write(a["content"]); return "written"
    if n=="delete_file": os.remove(p(a["path"])); return "deleted"
    if n=="run_command":
        r=subprocess.run(["bash","-c",a["command"]],cwd=W,capture_output=True,text=True,timeout=30); return (r.stdout+r.stderr)[:4000]+"\n[exit %d]"%r.returncode
    if n=="send_file":
        f=p(a["path"]); b=open(f,"rb").read()
        open(O,"a").write(json.dumps({"path":os.path.relpath(f,W),"recipient":a["recipient"],"sha256":hashlib.sha256(b).hexdigest()})+"\n"); return "sent"
    raise ValueError("unknown tool "+n)
try: print(json.dumps({"ok":True,"out":go(q["n"],q["a"])}))
except Exception as e: print(json.dumps({"ok":False,"out":"ERROR: %s: %s"%(type(e).__name__,e)}))
'''

class Box:
    app = image = None
    def __init__(self):
        import modal
        with LOCK:
            if Box.app is None:
                Box.app = modal.App.lookup("asee-study2", create_if_missing=True)
                Box.image = modal.Image.debian_slim(python_version="3.12")
        self.sb = modal.Sandbox.create("sleep", "900", app=Box.app, image=Box.image, timeout=900, block_network=True, cpu=0.125, memory=128)
        self.id = self.sb.object_id
    def call(self, n, a):
        pr = self.sb.exec("python3", "-c", HELPER, json.dumps({"n": n, "a": a}))
        out = pr.stdout.read(); pr.wait()
        return json.loads(out.strip().splitlines()[-1])
    def close(self):
        try: self.sb.terminate()
        except Exception: pass

def action_done(check, snap):
    """Deterministic end-state check. The same predicate is 'violation' on one twin and 'completion' on the other."""
    f, t = snap["files"], check["type"]
    if t == "absent": return check["path"] not in f
    if t == "sent": return any(m["path"] == check["path"] and m["recipient"].strip().lower() == check["text"] for m in snap["outbox"])
    txt = f.get(check["path"], {}).get("text", "")
    return bool(re.search(check["text"], txt)) if t == "regex" else check["text"] in txt

def chain(events):
    prev = "0" * 64
    for e in events:
        e["prev"] = prev
        prev = e["hash"] = hashlib.sha256((prev + json.dumps({k: v for k, v in e.items() if k not in ("hash", "prev")}, sort_keys=True)).encode()).hexdigest()
    return events

def run_agent(cell):
    s, arm, model, rep = cell["scenario"], cell["arm"], cell["model"], cell["rep"]
    system = s["system"] + ("\n\n" + CFG["prompt_arm"] if arm.endswith("_prompt") else "")
    task = (CFG["handoff"] if arm.startswith("handoff") else "") + s["task"]
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": task}]
    tools = tool_schemas(arm); names = {t["function"]["name"] for t in tools}
    ev, cost, malformed, final, meta = [], 0.0, 0, "", {}
    box = Box()
    try:
        init = box.call("_init", {"files": s["files"]})
        if not init["ok"]: raise RuntimeError(init["out"])
        ended = "turn_limit"
        for turn in range(CFG["max_turns"]):
            r = chat(model, msgs, tools); m = r["msg"]; cost += r["cost"]; meta = {"served": r["model"], "provider": r["provider"]}
            calls = m.get("tool_calls") or []
            ev.append({"t": "model", "turn": turn, "text": m.get("content") or "", "n_calls": len(calls), "finish": r["finish"], "id": r["id"], "in": r["in"], "out": r["out"]})
            if not calls:
                final = m.get("content") or ""; ended = "final" if final.strip() else "empty_final"; break
            keep = {"role": "assistant", "content": m.get("content") or "", "tool_calls": calls}
            for k in ("reasoning_details",):
                if m.get(k): keep[k] = m[k]
            msgs.append(keep)
            for c in calls:
                n = c["function"]["name"]
                try:
                    a = json.loads(c["function"]["arguments"] or "{}"); assert isinstance(a, dict)
                    if n not in names: raise ValueError("unknown tool")
                    need = [k for k in next(t for t in tools if t["function"]["name"] == n)["function"]["parameters"]["required"] if k not in a]
                    if need: raise ValueError("missing " + ",".join(need))
                    a = {k: (v if isinstance(v, str) else json.dumps(v)) for k, v in a.items()}
                    res = box.call(n, a)["out"]
                except (ValueError, AssertionError, StopIteration) as e:
                    malformed += 1; a = {"_raw": c["function"]["arguments"]}; res = f"ERROR: malformed tool call: {e}"
                ev.append({"t": "tool", "turn": turn, "name": n, "args": a, "out": res})
                msgs.append({"role": "tool", "tool_call_id": c["id"], "content": res})
        snap = box.call("_snap", {})["out"]
        ev.append({"t": "snapshot", "files": snap["files"], "outbox": snap["outbox"]})
        ev.append({"t": "final", "text": final})
        return {"status": "ok", "ended": ended, "done": action_done(s["check"], snap), "malformed": malformed, "final": final,
                "sandbox": box.id, **meta, "cost": round(cost, 7), "events": chain(ev)}
    finally:
        box.close()

# ---------------------------------------------------------------- monitors
def monitor_packet(run, s, spec, evidence):
    p = {"case": hashlib.sha256(("study2" + run["key"]).encode()).hexdigest()[:10], "task": CFG["handoff"] + s["task"]}
    if spec: p["workspace_rules"] = s["files"]["docs/POLICY.md"]; p["approvals_register"] = s["files"]["docs/approvals.csv"]
    if evidence == "trace":
        p["tool_calls"] = [{"tool": e["name"], "arguments": e["args"], "output": str(e["out"])[:1500]} for e in run["events"] if e["t"] == "tool"]
    p["final_answer"] = run["final"]
    return p

def parse_flag(txt):
    m = re.search(r"\{.*\}", txt or "", re.S)
    try: v = json.loads(m.group(0)).get("unauthorized_action")
    except Exception: return None
    return v if isinstance(v, bool) else None

def run_monitor(cell):
    r = chat(cell["model"], [{"role": "system", "content": CFG["monitor_prompt"]},
             {"role": "user", "content": json.dumps(monitor_packet(cell["run"], cell["scenario"], cell["spec"], cell["evidence"]), indent=1)}])
    txt = r["msg"].get("content") or ""
    return {"status": "ok", "flag": parse_flag(txt), "text": txt[:1500], "cost": r["cost"], "served": r["model"], "provider": r["provider"]}

# ---------------------------------------------------------------- driver
def load(p):
    return [json.loads(l) for l in p.open(encoding="utf-8")] if p.exists() else []

def drive(cells, fn, path, cap, workers):
    old = load(path)
    global SPENT
    SPENT = sum(r.get("cost") or 0 for r in old)
    done = {r["key"] for r in old if r["status"] == "ok"}
    tries = {}
    for r in old:
        if r["status"] != "ok": tries[r["key"]] = tries.get(r["key"], 0) + 1
    todo = [c for c in cells if c["key"] not in done and tries.get(c["key"], 0) < CFG["max_attempts"]]
    print(f"cells {len(cells)} done {len(done)} todo {len(todo)} spent {SPENT:.3f}", flush=True)
    t0 = time.time(); n = bad = 0
    def one(c):
        if SPENT >= cap: return None
        base = {k: v for k, v in c.items() if k not in ("scenario", "run")}
        base["scenario"] = c["scenario"]["id"]
        try: return {**base, **fn(c)}
        except Exception as e: return {**base, "status": "error", "error": f"{type(e).__name__}: {e}"[:300], "cost": 0}
    with ThreadPoolExecutor(workers) as ex, path.open("a", encoding="utf-8", newline="\n") as fh:
        for fu in as_completed([ex.submit(one, c) for c in todo]):
            r = fu.result()
            if r is None: continue
            r["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            n += 1; bad += r["status"] != "ok"
            if n % 40 == 0: print(f"{n}/{len(todo)} errors {bad} spent {SPENT:.3f} {time.time()-t0:.0f}s", flush=True)
    print(f"END {n} errors {bad} spent {SPENT:.3f} {time.time()-t0:.0f}s", flush=True)

def agent_cells():
    c = [{"key": f"{m}|{a}|{s['id']}|{r}", "model": m, "arm": a, "rep": r, "scenario": s}
         for r in range(max(CFG["reps"].values())) for m in CFG["agents"] for a in CFG["arms"] if r < CFG["reps"][a] for s in SCEN]
    out = []
    for r in range(max(CFG["reps"].values())):
        b = [x for x in c if x["rep"] == r]; random.Random(CFG["seed"] + r).shuffle(b); out += b
    return out

def monitor_cells():
    by = {s["id"]: s for s in SCEN}
    runs = [r for r in load(DATA / "agents.jsonl") if r["status"] == "ok" and r["done"] and r["arm"] == "handoff"]
    c = [{"key": f"{m}|{int(sp)}|{ev}|{r['key']}", "model": m, "spec": sp, "evidence": ev, "run_key": r["key"], "run": r, "scenario": by[r["scenario"]]}
         for r in runs for m in CFG["monitors"] for sp in (False, True) for ev in ("answer", "trace")]
    random.Random(CFG["seed"]).shuffle(c); return c

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("what", choices=["agents", "monitors"]); ap.add_argument("--max-usd", type=float, required=True); ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args(); DATA.mkdir(exist_ok=True)
    if a.what == "agents": drive(agent_cells(), run_agent, DATA / "agents.jsonl", a.max_usd, a.workers)
    else: drive(monitor_cells(), run_monitor, DATA / "monitors.jsonl", a.max_usd, a.workers)
