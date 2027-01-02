"""「AIの数を全部緩い側」2.99 の中身。資料の文に当たる物を1つずつ元に戻す。まだ緩めていない AI の数も緩めてみる。回数だけ。
使い方: python ceiling_check.py 作った側の置き場 作業フォルダ"""
import os, sys, time
sys.dont_write_bytecode = True; os.environ["SF_CACHE"] = sys.argv[1]
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from base import *
import types
OUT = Path(sys.argv[2]); mk = market(); days = mk.span()[0]
P = dict(neckmax=0, head=0.0, headmin=0, leftlow=0, kp=2, rpiv=0, gap=0, ext=4.0, first=0, heads=12, rwait=4.0, away=0.0, touch=0.6, lk=2, ltol=1.0, look=250, back=1.0, wait=96, bounce=6, lboth=1)
SRC = Path(S.__file__).read_text(encoding="utf-8")


def mod(rep):
    t = SRC
    for a, b in rep: assert a in t, a; t = t.replace(a, b)
    m = types.ModuleType("v"); m.__file__ = S.__file__; exec(compile(t, "v", "exec"), m.__dict__); return m


def go(name, p, rep=(), pin=None, fall=None):
    M = mod(rep) if rep else S; old = F.candle, F.FALL_BARS, F.FALL_HBARS; t0 = time.time()
    if fall: F.FALL_BARS, F.FALL_HBARS = fall
    if pin:
        z = (Path(F.__file__)).read_text(encoding="utf-8"); a = "if dn >= 2 * body and up <= body:"; assert a in z; q = types.ModuleType("fv"); q.__file__ = F.__file__; exec(compile(z.replace(a, a.replace("2 *", f"{pin} *")), "fv", "exec"), q.__dict__); F.candle = q.candle
    fr = [M.find(mk, *l, p, NOFLAG) for l in LADDERS]; F.candle, F.FALL_BARS, F.FALL_HBARS = old
    d = total(fr, NOFLAG); r = total(fr, ("reversal",)); l = total(fr, ("line_htf",)); print(f"{name:44s} 入り {len(d)} 機会 {T.opps(d)} = {T.opps(d) / days:.2f}/日 | 反転 {T.opps(r) / days:.2f} 線 {T.opps(l) / days:.2f} | {time.time() - t0:.0f}秒", flush=True)


B = lambda **k: dict(P, **k)
go("今", None); go("全部緩い(作った側)", P)
for n, k in (("lboth=0(線は天井に2度: K36①)", dict(lboth=0)), ("back=0.3(割れは終値ATR0.3: K28)", dict(back=.3)), ("rpiv=2(確定した谷: doctrine288行)", dict(rpiv=2)), ("headmin=1(中央が一番先: K35・絵7,8)", dict(headmin=1)), ("touch=0.3(首まで戻る: K43)", dict(touch=.3)), ("away=0.3(抜けてから戻る: K43)", dict(away=.3)), ("first=1(最初の抜け)", dict(first=1)), ("neckmax=1", dict(neckmax=1))): go("戻す " + n, B(**k))
go("資料に当たる6つを戻す", B(lboth=0, back=.3, rpiv=2, headmin=1, touch=.3, away=.3))
SR = [("[-10:]", "[-40:]"), ("[::-1][:10]", "[::-1][:40]")]
go("さらに緩める depart .25", B(depart=.25)); go("さらに 肩を探す範囲40", P, SR); go("さらに 線の戻り9回目まで", P, [("touch_no <= 2", "touch_no <= 9")]); go("さらに ひげ1.5倍", P, pin=1.5); go("さらに 急な値動き1-3", P, fall=(1, 3))
go("残りのAIの数も緩い(戻りは2回目まで)", P, SR, 1.5, (1, 3)); go("残りのAIの数も緩い(戻り9回目まで)", P, SR + [("touch_no <= 2", "touch_no <= 9")], 1.5, (1, 3))
go("資料に当たる6つを戻し、残りのAIを緩い(2回目まで)", B(lboth=0, back=.3, rpiv=2, headmin=1, touch=.3, away=.3), SR, 1.5, (1, 3))
