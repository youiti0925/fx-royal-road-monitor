"""One-at-a-time alternative readings, scored by how many reference entries they reproduce."""
import sys, itertools
import blind, compare
d = blind.load(); m = blind.m15_bars(d); r = compare.ref()
def run(label, **kw):
    t = blind.build(d, m, {**blind.OPT, **kw})
    pr = compare.report(t, r, label)
    for p in ('P1', 'P2', 'P3'):
        g = t[t.period == p]
        print(f'     {p} n {len(g)} raw {g.pips_raw.astype(float).sum():.1f} main {g.pips_main.astype(float).sum():.1f}')
    return t
if __name__ == '__main__':
    for a in sys.argv[1:]:
        label, _, kv = a.partition(':')
        kw = {}
        for x in filter(None, kv.split(',')):
            k, v = x.split('=')
            kw[k] = {'True': True, 'False': False, '0.4': 0.4}.get(v, int(v) if v.isdigit() else v)
        t = run(label, **kw)
        t.to_csv(f'{compare.B}/repro_blind/tables/variant_{label}.csv', index=False)
