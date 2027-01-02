"""後の足を消して作り直す確かめ。3件それぞれ、判断の時で1分足を切り、空のキャッシュで入り・損切り・2本の線を
研究のコードから作り直して、同じ値かを比べ、その値で絵を描き直して、出した絵と画素が同じかを比べる。勝ち負けは見ない。
    python check.py <作業用フォルダ>"""
import json, os, subprocess, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPO = HERE.parents[2]

def rebuild(k):
    import pandas as pd
    p = json.load(open(HERE / "picks.json"))[k]
    t = pd.Timestamp(p["time"])
    if p["kind"] == "small":
        os.environ["SW_CUT"] = str(t)
        sys.path.insert(0, str(ROOT / "small_wave/code"))
        import candidates as C, data, rules, run
        bars = data.load_bars()
        assert bars["M1"].t.max() < t
        pairs = {}
        out, _ = run.evaluate(bars, rules.Ctx(bars), p["ladder"], pairs)
        r = [r for r in out["far"] if (r["time"], r["side"], r["etype"]) == (p["time"], p["side"], p["etype"])]
        assert len(r) == 1, "切ったデータで同じ入りが出ない"
        r, P = r[0], pairs[p["ladder"]]
        got = dict(entry=r["entry"], stop=r["stop"], near=C.near_line(P, r)[0], far=r["wave_end"],
                   start_time=str(pd.Timestamp(P.D[r["s"]].times[r["start_i"]])))
        last = str(bars["M1"].t.max())
    else:
        sys.path.insert(0, str(ROOT / "big_wave/code"))
        import rules as Q, targets as G
        J = Q.load(end=str(t))
        assert J.book.bars["M1"].t.max() < t
        r = [r for r in J.choose(False).itertuples() if (r.time, r.side, r.kind) == (p["time"], p["side"], p["etype"])]
        assert len(r) == 1, "切ったデータで同じ入りが出ない"
        r = r[0]
        got = dict(entry=r.entry, stop=r.stop, near=G.find(J.book, r, "h4last")[0], far=r.wave_end,
                   start_time=str(J.book.bars["H4"].t.iat[int(r.wave_start_h4)]))
        last = str(J.book.bars["M1"].t.max())
    diff = {a: (p[a], b) for a, b in got.items() if (p[a] != b if isinstance(b, str) else abs(p[a] - b) > 1e-9)}
    return p, got, last, diff

if __name__ == "__main__":
    work = Path(sys.argv[1])
    if len(sys.argv) > 2:                       # 子: 1件を作り直して JSON を書く
        k = int(sys.argv[2])
        p, got, last, diff = rebuild(k)
        json.dump(dict(pick=dict(p, **got), last=last, diff=diff), open(work / f"cut{k}.json", "w"), default=float)
        sys.exit(0)
    from PIL import Image, ImageChops
    bad, files = 0, []
    for k in range(3):
        d = Path(tempfile.mkdtemp(dir=work, prefix="cut_"))
        env = dict(os.environ, SW_CACHE=str(d / "sw"), TRIPLE2_CACHE=str(d / "bw"), PYTHONDONTWRITEBYTECODE="1")
        env.pop("SW_CUT", None)
        subprocess.run([sys.executable, __file__, str(d), str(k)], check=True, env=env, stdout=subprocess.DEVNULL)
        c = json.load(open(d / f"cut{k}.json"))
        picks = [None] * 3
        picks[k] = c["pick"]
        json.dump(picks, open(d / "picks.json", "w"))
        subprocess.run([sys.executable, str(HERE / "draw.py"), "panel", str(d / "picks.json"), str(k), str(d / "a.png")], check=True, env=env)
        files.append(str(d / "a.png"))
        print(f"{k + 1}件目 判断 {c['pick']['time']} 読んだ最後の1分足 {c['last']} 値の違い {c['diff'] or 'なし'}")
        bad += bool(c["diff"])
    joined = work / "cut_joined.png"
    subprocess.run([sys.executable, str(HERE / "draw.py"), "join", str(joined), *files], check=True)
    a = Image.open(joined).convert("RGB")
    b = Image.open(REPO / "docs/research/round50/q_target.png").convert("RGB")
    same = a.size == b.size and ImageChops.difference(a, b).getbbox() is None
    print("絵の画素", "同じ" if same else "違う")
    sys.exit(1 if bad or not same else 0)
