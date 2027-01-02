"""big_wave/code/report.py の成績の部分を、作り物の足と入りだけで動かして確かめる。本物の値段は読まない(読もうとしたら止まる)。 python test_big_report.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'big_wave/code'))
import numpy as np, pandas as pd, arith, report
def stop(*a,**k): raise AssertionError("本物を読もうとした")
pd.read_csv = stop
rng = np.random.default_rng(3)
n = 60000
t=np.datetime64("2023-01-02T00:00","ns")+np.arange(n)*np.timedelta64(60,"s")
def world(drift):
    rng=np.random.default_rng(3)
    at=np.sort(rng.choice(np.arange(50,n//60-60),40,replace=False))*60; side=rng.choice((-1,1),40); push=np.zeros(n)
    for a,s in zip(at,side): push[a:a+60]+=s*drift
    c=100+np.cumsum(rng.normal(0,.02,n)+push); o=np.r_[100,c[:-1]]
    q=dict(t=t,bo=o,bh=np.maximum(o,c)+.005,bl=np.minimum(o,c)-.005,bc=c); q.update({"a"+k[1]:q[k]+.01 for k in("bo","bh","bl","bc")})
    k=np.arange(0,n,5)
    E=pd.DataFrame(dict(t=t[k],o=o[k],h=np.maximum.reduceat(q["bh"],k),l=np.minimum.reduceat(q["bl"],k),c=c[k+4],atr=.11,end=t[k]+np.timedelta64(300,"s")))
    rows=[]
    for w,(a,s) in enumerate(zip(at,side)):
        for j in range(3):
            i=(a+5*j)//5-1; e=float(E.c[i]); 
            rows.append({"side":"long" if s>0 else "short","time":str(pd.Timestamp(E.end[i])),"kind":"ABST"[w%4],"entry":e,"stop":e-s*.2,"g1":e+s*.6,"wave_start":100.+w,"wave_end":200.+w,"end_i":w,"neck":e-s*.02,"根拠の数":2,"5軸の数":3})
    return q,E,pd.DataFrame(rows)
def test_run():
    for drift in (0, .012):
        q, E, table = world(drift)
        market = report.Market(q, E, lambda x: False, (t[::240], rng.choice((-1, 1), len(t[::240]))))
        got = report.analyse(np.random.default_rng(1), market, table, 5, dict(report.params(), boot=1000))
        text, trades = report.show_all(got)
        assert len(trades) == 120 and len(got) == 4 and "損益がゼロになる勝率" in "".join(text)
        for name, (d, c) in got.items():
            assert set(d.kind) == {name[0]}                     # 抜け・戻りを混ぜない
            for s in c["tables"].values():
                assert set(s["compare"]) == set(arith.CONTROLS)
        mean = [c["tables"][0, "全部"]["mean"] for _, c in got.values()]
        print("  力", drift, "1回の平均", [round(x, 2) for x in mean])
        assert drift == 0 or min(mean) > 1


def test_table():
    """比2(5勝5敗)と比18(0勝10敗)を混ぜる: 勝率25%、損益がゼロになる勝率 33.3%(前は 19.3% と出ていた)。"""
    w = report.win_table(pd.DataFrame(dict(全部="全部", r0=[2.] * 5 + [-1.] * 15, r1=[2.] * 5 + [-1.] * 15)), "全部")
    assert w["勝率%"].iat[0] == 25 and w["損益がゼロになる勝率%"].iat[0] == 33.3


def test_stops():
    try:
        report.results()
    except BaseException as e:
        assert "study gate FAIL" in str(e), e
    else:
        raise AssertionError("results が動いた")


if __name__ == "__main__":
    for f in (test_run, test_table, test_stops):
        f()
        print("OK", f.__name__)
