"""How often the H1 rule is met for environments that differ by a known amount (synthetic data)."""
from analyze import *
from concurrent.futures import ProcessPoolExecutor
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex:
        for sd in (.3, .6, 1): t = np.array(list(ex.map(fake_test, [(sd, i) for i in range(60)], chunksize=8))); print(sd, 'rule met %.0f%%, median excess %.3f' % (100*np.mean((t[:, 0] < .01) & (t[:, 1] >= .05)), np.median(t[:, 1])))
