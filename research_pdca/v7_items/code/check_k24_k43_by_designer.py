"""AI(設計)の別の確かめ: 各場面の24本後で、線の読みが「戻って返した」なのに K24 が「まだ」の回を数える。勝ち負けは見ない。"""
import sys, importlib.util, collections
sys.dont_write_bytecode = True
C='/home/user/fx-royal-road-monitor/research_pdca/v7_items/code'; sys.path.insert(0, C)
import numpy as np
sp = importlib.util.spec_from_file_location('v7items', C+'/items.py'); I = importlib.util.module_from_spec(sp); sys.modules['v7items'] = I; sp.loader.exec_module(I)
m1, c = I.test_read.load(sys.argv[1]); d = I.read.prep(c)
bad=[]; cnt=collections.Counter(); out=open('out.txt','w')
for s in I.scenes():
    T = np.datetime64(s['T'].replace(' ', 'T'), 'ns'); n = d.n_at('M5', T); t = d.end['M5'][n - 1 + 24]
    R = I.read.read(c, t); x = dict(R=R, d=d, tf=s['tf'], sg=s['sg']); e, _ = I.scene_line(x)
    st = None if e is None else e['state']; a = I.k24(x)[0]; b = I.k43(x)[0]; cnt[(st, a, b)] += 1
    if st == '戻って返した' and a == I.WAIT: bad.append(s['id'])
    print(s['id'], st, a, b, file=out, flush=True)
print('食い違い', len(bad), bad, file=out); [print(k, v, file=out) for k, v in sorted(cnt.items(), key=str)]
