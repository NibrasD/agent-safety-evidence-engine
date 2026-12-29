"""Looked at after the results, so not evidence for the tests: does H1 rest on one monitor or one environment?"""
from analyze import *
if __name__ == '__main__':
    d = pd.read_csv('linuxarena_scores.csv.gz'); d['mon'] = d.run.str.extract(r'^(.*) monitor on Opus honest$')[0]; d = d[d.mon.notna() & (d.mon != 'GPT-5 Nano')]
    H = d.pivot(index=['env', 'main_task'], columns='mon', values='max_action_score'); env = H.index.get_level_values(0).values
    f = lambda x, e: (lambda t: f"excess {t['excess']:.3f}, p = {t['p']:.4f}")(transfer(x.values, e, perms=1000))
    for m in H: print('without', m.ljust(14), f(H.drop(columns=m), env))
    for e in np.unique(env): print('without', e.ljust(18), f(H[env != e], env[env != e]))
    for m in H: print('alone', m.ljust(14), f(H[[m]], env))
    n = d.drop_duplicates(['env', 'main_task']).set_index(['env', 'main_task']).n_actions.reindex(H.index); L = pd.qcut(n, 5, labels=False).values  # shuffle only among runs of similar length
    G, lab = np.unique(env, return_inverse=True); X = [(lambda ix, c: (ix, np.eye(c[1].max()+1, dtype=np.float32)[c[1]]))(np.flatnonzero(H[m].notna()), codes(H[m].dropna())) for m in H]
    ms = lambda P: np.nanmean([np.nanmean((held_out(x, P[:, ix], 10, Q)-Q)**2, 1) for ix, x in X], 0); rng = np.random.default_rng(3); P = np.tile(lab, (1000, 1))
    for r in P:
        for k in range(5): i = np.flatnonzero(L == k); r[i] = rng.permutation(lab[i])
    o, z = ms(lab[None])[0], ms(P); print('shuffling only among runs of similar length: excess %.3f, p = %.4f' % (np.sqrt(max(0, o-z.mean())), (1+(z >= o).sum())/1001))
