"""round31: ほかの版に同じ欠陥(損切りを取る足より後、判断の足までに損切りの値段に触れた)が何件あるか。読むだけ。
25回目の20、28回目で増えた31、MSA 4回目の31。判断の足より後は見ない。python other31.py"""
import io
import subprocess
import sys
import tarfile

import lib31 as B
from lib31 import F, np, pd

TFS = {"L0": "M15", "S1": "M5", "S6": "M15"}
P, bars = B.load()


def show(path):
    raw = subprocess.run(["git", "-C", str(B.REPO), "show", f"HEAD:{path}"], check=True, capture_output=True).stdout
    return pd.read_csv(io.BytesIO(raw), encoding="utf-8-sig")


def touched(x_h, x_l, sb, i, stop, long):
    """sb より後、i まで(閉じた足)。戻り値: 触れたか, 損切りを超えた最大の pips。"""
    if sb >= i:
        return False, 0.0
    over = (stop - x_l[sb + 1:i + 1].min()) if long else (x_h[sb + 1:i + 1].max() - stop)
    return bool(over >= -1e-9), round(float(max(over, 0) * 100), 1)


rows = []


def check(name, d, stop_col):
    for r in d.itertuples():
        x = bars[TFS[r.ladder]]
        i, sb, long = int(r.i), int(getattr(r, stop_col)), r.side == "long"
        assert str(pd.Timestamp(x.end.iloc[i])) == r.time, (name, r.time)
        ext = float(x.l.iloc[sb] if long else x.h.iloc[sb])
        offset = (ext - r.stop) if long else (r.stop - ext)
        assert abs(offset - F.STOP * x.atr.iloc[i]) < 0.01, (name, r.time, offset, F.STOP * x.atr.iloc[i])   # 損切りを取る足の確かめ
        t, over = touched(x.h.values, x.l.values, sb, i, r.stop, long)
        rows.append(dict(version=name, time=r.time, side=r.side, touched=t, over_pips=over))


check("25回目(20)", show("research_pdca/triple2_draft/round25/scenes_BASE25.csv"), "stop_i")
for n, label in (("big", "28回目で増えた分 大きい波"), ("small", "28回目で増えた分 小さい波")):
    d = show(f"research_pdca/triple2_draft/round28/{n}_shape_scenes.csv")
    check(label, d[d.added], "low_bar")

# MSA 4回目: 一覧のファイルは無いので、同じコードで31回を作り直す
tar = subprocess.run(["git", "-C", str(B.REPO), "archive", "HEAD", "research_pdca/cycle_research/msa_build4/code"], check=True, capture_output=True).stdout
tarfile.open(fileobj=io.BytesIO(tar)).extractall(B.SNAP, filter="data")
sys.path.insert(0, str(B.SNAP / "research_pdca/cycle_research/msa_build4/code"))
import core as C

d = C.prepare(C.load_raw())
sc = C.select(C.find(d))[0]
assert len(sc) == 31, len(sc)
x = d["x"]
for r in sc:
    long = r["side"] == 1
    i, sb = int(r["i"]), int(r["low_i"])
    t, over = touched(x.High.values, x.Low.values, sb, i, r["stop"], long)
    rows.append(dict(version="MSA 4回目(31)", time=str(r["time"]), side="long" if long else "short", touched=t, over_pips=over))
o = pd.DataFrame(rows)
o.to_csv(B.OUT / "other_versions_stop.csv", index=False, encoding="utf-8-sig")
print(o.groupby("version").agg(n=("touched", "size"), touched=("touched", "sum"), max_over=("over_pips", "max")))
print(o[o.touched].to_string(index=False))
