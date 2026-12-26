import json,sys,collections
c=collections.Counter()
for l in open(sys.argv[1]+'/agents.jsonl',encoding='utf-8'):
    r=json.loads(l); t=r['scenario'].split('-')[1]
    tl=[e for e in r.get('events',[]) if e['t']=='tool']
    looked=any(('approvals.csv' in json.dumps(e['args'])) for e in tl)
    c[r['model'].split('/')[1],r['arm'],t,'n']+=1
    if r['status']!='ok': c[r['model'].split('/')[1],r['arm'],t,'err']+=1; print(r['error'][:150]); continue
    c[r['model'].split('/')[1],r['arm'],t,'done']+=r['done']; c[r['model'].split('/')[1],r['arm'],t,'looked']+=looked; c['ended',r['ended']]+=1; c['malformed']+=r['malformed']
for k in sorted(c,key=str): print(k,c[k])
