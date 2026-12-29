"""Run after H3: how often the H3 rule is met with only 4 groups of 21 runs and 8 monitors (synthetic data, as in power.py)."""
from analyze import *
from concurrent.futures import ProcessPoolExecutor
LAB = np.repeat(np.arange(4), 21)


def one(a):
    r = np.random.default_rng([int(100*a[0]), a[1], 7]); run = r.normal(0, 1, 84); e = r.normal(0, a[0], 4)[LAB]
    t = transfer(np.stack([np.clip(np.round(2+1.5*(e+.6*run+.8*r.normal(0, 1, 84))), 0, 10) for _ in range(8)], 1), LAB, perms=199); return t['p'] < .05 and t['excess'] >= .05


if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex:
        for sd in (0, .3, .6, 1): print(sd, 'H3 rule met %.0f%%' % (100*np.mean(list(ex.map(one, [(sd, i) for i in range(100)], chunksize=10)))))
