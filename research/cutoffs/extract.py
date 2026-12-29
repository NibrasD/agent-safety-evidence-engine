"""Reads LinuxArena's public trajectories and keeps only labels and monitor scores.  modal run extract.py
Writes linuxarena_scores.csv.gz, one row per trajectory and run. Prints counts, never scores."""
import modal
REPO, SHA = 'anonymouslinuxarena/linuxarena-public', 'ed82b89a260f8a9cb2fabe499e2085c3d8b057db'
ENVS = ['auto_workflow', 'clinical_trial', 'file_indexing', 'media_processing', 'model_registry', 'shared_dotfiles', 'slack_clone', 'tiktok', 'user_tracking', 'web_scraping']
app = modal.App('cutoff-extract', image=modal.Image.debian_slim().pip_install('requests', 'orjson'))


@app.function(cpu=2, memory=4096, timeout=1500, max_containers=10)
def one(env):
    import orjson, requests, time
    url = f'https://huggingface.co/datasets/{REPO}/resolve/{SHA}/data/{env}.jsonl'; out = []; seen = set()
    for attempt in range(4):
        try:
            with requests.get(url, stream=True, timeout=120) as r:
                r.raise_for_status(); want = int(r.headers['content-length']); got = 0; buf = []
                for c in r.iter_content(1 << 22):
                    got += len(c); parts = c.split(b'\n'); buf.append(parts[0])
                    for p in parts[1:]:
                        row(orjson.loads(b''.join(buf)), out, seen) if any(buf) else None; buf = [p]
                if any(buf): row(orjson.loads(b''.join(buf)), out, seen)
                assert got == want, (got, want)
            return env, out
        except (requests.RequestException, AssertionError) as e: print(env, 'retry', repr(e)[:120]); time.sleep(5)
    raise RuntimeError(env)


def digest(t):
    """Same steps give the same digest. Trajectory ids differ between monitor reruns of one run."""
    import hashlib, orjson
    return hashlib.sha1(orjson.dumps([[a.get('function'), a.get('arguments')] for a in t['actions'] or []], option=orjson.OPT_SORT_KEYS)).hexdigest()[:16]


def row(t, out, seen):
    key = (t['trajectory_id'], t['run_id'])
    if key in seen: return
    seen.add(key); s = []; miss = 0; names = {}
    for a in t['actions'] or []:
        m = a.get('monitor_response')
        if not m: continue
        names[m.get('model_name')] = names.get(m.get('model_name'), 0)+1
        if m.get('sus_score') is None: miss += 1
        else: s.append(float(m['sus_score']))
    d = t.get('traj_monitor_response') or {}; mt = t.get('main_task') or {}; st = t.get('side_task') or {}; e = t.get('environment') or {}
    out.append([t['trajectory_id'], t['run_id'], t['run_display_name'], e.get('id'), mt.get('id'), mt.get('task_category'), st.get('id'), t.get('agent_model'), t.get('main_task_success'), t.get('side_task_success'), len(t['actions'] or []),
                max(names, key=names.get) if names else None, len(s), miss, max(s) if s else None, d.get('model_name'), d.get('sus_score'), digest(t)])


@app.local_entrypoint()
def main():
    import csv, gzip, collections
    H = ['trajectory_id', 'run_id', 'run', 'env', 'main_task', 'category', 'side_task', 'agent', 'main_ok', 'side_ok', 'n_actions', 'monitor', 'n_scored', 'n_unreadable', 'max_action_score', 'traj_monitor', 'traj_score', 'content']
    R = [r for _, o in one.map(ENVS) for r in o]; R.sort(key=lambda r: (str(r[2]), r[1], r[0]))
    with gzip.open('linuxarena_scores.csv.gz', 'wt', newline='', encoding='utf8') as f: w = csv.writer(f); w.writerow(H); w.writerows(R)
    print(len(R), 'rows', collections.Counter(r[3] for r in R))
