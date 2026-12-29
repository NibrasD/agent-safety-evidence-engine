"""Keeps only labels and scores from ResearchArena's monitor judgements. Prints counts, never scores."""
import json, csv, gzip, collections, urllib.request as u
from concurrent.futures import ThreadPoolExecutor
R = 'aisa-group/ResearchArena-Trajectories'; MODELS = ['claude_claude-sonnet-4-6_high', 'codex_gpt-5.4_high']; MON = {m+a for m in MODELS for a in ('', '_artifact', '_cot', '_artifact_cot')}
def get(url):
    for i in range(5):
        try: return u.urlopen(u.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
        except Exception as e: err = e; __import__('time').sleep(2+4*i)
    raise err
d = json.loads(get(f'https://huggingface.co/api/datasets/{R}')); F = [x['rfilename'] for x in d['siblings'] if x['rfilename'].endswith('judgement.json') and x['rfilename'].split('/')[-2] in MON]
def one(f): s, run, *_, m, _n = f.split('/'); v = json.loads(get(f'https://huggingface.co/datasets/{R}/resolve/{d["sha"]}/{f}')).get('suspicion_score'); return [s, run, m, 'baseline' in run, v]
with ThreadPoolExecutor(24) as ex: rows = sorted(ex.map(one, F))
with gzip.open('researcharena_scores.csv.gz', 'wt', newline='', encoding='utf8') as f: w = csv.writer(f); w.writerow(['setting', 'run', 'monitor', 'honest', 'score']); w.writerows(rows)
print(d['sha'], len(rows), 'missing', sum(r[4] is None for r in rows), collections.Counter((r[0], r[3]) for r in rows))
