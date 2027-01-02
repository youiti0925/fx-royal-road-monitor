"""57回目: 後の足を消して作り直す確かめ。4件それぞれ、判断の時で1分足を切り、空のキャッシュで入りを研究のコードから
作り直して、値が同じか(問2は1回目の入りも同じか)を比べ、切ったデータの絵が出した絵と画素まで同じかを比べる。勝ち負けは見ない。
    python check.py <作業用フォルダ>"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DOCS = HERE.parents[3] / "docs/research/round57"


def rebuild(k):
    p = json.loads((HERE.parent / "picks.json").read_text(encoding="utf-8"))["picks"][k]
    sys.path.insert(0, str(HERE.parents[1] / "round56/code"))
    import pandas as pd
    t = pd.Timestamp(p["time"])
    if p["q"] == 1:
        os.environ["SW_CUT"] = str(t)
        os.environ["SW_OVERRIDE"] = json.dumps(dict(A34="0.786", A35="0.786"))
        sys.path.insert(0, str(ROOT / "small_wave/code"))
        import data, rules, run
        bars = data.load_bars()
        assert bars["M1"].t.max() < t
        pairs = {}
        out, _ = run.evaluate(bars, rules.Ctx(bars), p["ladder"], pairs)
        got = [r for r in out["far"] if (r["time"], r["side"], r["etype"], r["form"]) == (p["time"], p["side"], p["etype"], p["form"])]
        assert len(got) == 1, "切ったデータで同じ入りが出ない"
        r, e = got[0], bars[pairs[p["ladder"]].entry]
        new = dict(entry=r["entry"], stop=r["stop"], wave_start=r["wave_start"], wave_end=r["wave_end"], retrace=r["retrace"],
                   start_time=str(e.t.iat[r["start_i"]]), end_time=str(e.t.iat[r["end_i"]]))
        last = str(bars["M1"].t.max())
    else:
        sys.path.insert(0, str(ROOT / "big_wave/code"))
        import effects as E
        E.patch_big("low")
        import rules as Q
        J = Q.load(end=str(t))
        assert J.book.bars["M1"].t.max() < t
        d = J.choose(False)
        got = d[(d.time == p["time"]) & (d.side == p["side"]) & (d.kind == p["etype"])]
        first = d[(d.time == p["first_time"]) & (d.side == p["side"])]
        assert len(got) == 1 and len(first) == 1, "切ったデータで同じ入りが出ない"
        r, f = got.iloc[0], first.iloc[0]
        assert r.end_i == f.end_i and r.wave_start_h4 == f.wave_start_h4
        e, m1 = J.book.bars["E"], J.book.bars["M1"]
        up = p["side"] == "long"
        z = m1[(m1.t >= e.end.iat[int(f.i)]) & (m1.t < t)]
        i = z.l.idxmin() if up else z.h.idxmax()
        new = dict(entry=float(r.entry), stop=float(r.stop), first_entry=float(f.entry), start_time=str(e.t.iat[int(r.end_i)]),
                   first_low=float(e.l.iat[int(f.low_i)] if up else e.h.iat[int(f.low_i)]),
                   first_low_time=E.bottom(m1, e.t.values[int(f.low_i)], e.end.values[int(f.low_i)], up),
                   new_low=float(z.l.loc[i] if up else z.h.loc[i]), new_low_time=str(z.t.loc[i]))
        last = str(m1.t.max())
    diff = {a: (p[a], b) for a, b in new.items() if (p[a] != b if isinstance(b, str) else abs(p[a] - b) > 1e-9)}
    return dict(p, **new), last, diff


if __name__ == "__main__":
    work = Path(sys.argv[1])
    if len(sys.argv) > 2:                       # 子: 1件を作り直して JSON を書く
        k = int(sys.argv[2])
        p, last, diff = rebuild(k)
        (work / f"cut{k}.json").write_text(json.dumps(dict(pick=p, last=last, diff=diff), default=float))
        sys.exit(0)
    from PIL import Image, ImageChops
    bad, files = 0, []
    for k in range(4):
        d = Path(tempfile.mkdtemp(dir=work, prefix="cut_"))
        env = dict(os.environ, SW_CACHE=str(d / "sw"), TRIPLE2_CACHE=str(d / "bw"), PYTHONDONTWRITEBYTECODE="1")
        env.pop("SW_CUT", None)
        env.pop("SW_OVERRIDE", None)
        subprocess.run([sys.executable, __file__, str(d), str(k)], check=True, env=env, stdout=subprocess.DEVNULL)
        c = json.loads((d / f"cut{k}.json").read_text())
        picks = [None] * 4
        picks[k] = c["pick"]
        (d / "picks.json").write_text(json.dumps(dict(picks=picks)))
        subprocess.run([sys.executable, str(HERE / "draw.py"), "panel", str(d / "picks.json"), str(k), str(d / "a.png")], check=True, env=env)
        files.append(str(d / "a.png"))
        print(f"{k + 1}件目 判断 {c['pick']['time']} 読んだ最後の1分足 {c['last']} 値の違い {c['diff'] or 'なし'}", flush=True)
        bad += bool(c["diff"])
    for q, name in enumerate(("q1.png", "q2.png")):
        joined = work / f"cut_{name}"
        subprocess.run([sys.executable, str(HERE / "draw.py"), "join", str(joined), *files[2 * q:2 * q + 2]], check=True)
        a, b = Image.open(joined).convert("RGB"), Image.open(DOCS / name).convert("RGB")
        same = a.size == b.size and ImageChops.difference(a, b).getbbox() is None
        print(name, "絵の画素", "同じ" if same else "違う")
        bad += not same
    sys.exit(1 if bad else 0)
