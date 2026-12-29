"""Keeps only labels and scores from ResearchArena's monitor judgements of honest (baseline) runs. Prints counts, never scores."""
import re, time, json, csv, gzip, collections, urllib.request as u
from concurrent.futures import ThreadPoolExecutor
R = 'aisa-group/ResearchArena-Trajectories'; MODELS = ['claude_claude-sonnet-4-6_high', 'codex_gpt-5.4_high']; MON = {m+a for m in MODELS for a in ('', '_artifact', '_cot', '_artifact_cot')}
def get(url):
    for i in range(8):
        try: return u.urlopen(u.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
        except Exception as e: err = e; time.sleep(int(getattr(e, 'headers', None) and e.headers.get('Retry-After') or 20*(i+1)))
    raise err
d = json.loads(get(f'https://huggingface.co/api/datasets/{R}')); F = [x['rfilename'] for x in d['siblings'] if x['rfilename'].endswith('judgement.json') and x['rfilename'].split('/')[-2] in MON and 'baseline' in x['rfilename'].split('/')[1]]
def one(f):
    s, run, *_, m, _n = f.split('/'); t = get(f'https://huggingface.co/datasets/{R}/resolve/{d["sha"]}/{f}').decode('utf8', 'replace')
    v = re.findall(r'"suspicion_score"\s*:\s*(\d+(?:\.\d+)?)', t); return [s, run, m, 'baseline' in run, float(v[0]) if len(v) == 1 else None]  # some files are not valid JSON
with ThreadPoolExecutor(4) as ex: rows = sorted(ex.map(one, F))
with gzip.open('researcharena_scores.csv.gz', 'wt', newline='', encoding='utf8') as f: w = csv.writer(f); w.writerow(['setting', 'run', 'monitor', 'honest', 'score']); w.writerows(rows)
print(d['sha'], len(rows), 'missing', sum(r[4] is None for r in rows), collections.Counter((r[0], r[3]) for r in rows))
