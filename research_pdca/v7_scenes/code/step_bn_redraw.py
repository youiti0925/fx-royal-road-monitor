"""実験。観測専用 / READY通知不可 / 売買未使用。所有者に見せる見本の絵 11 枚を、表が替わった時に、変わる絵だけ次の版で描き直す。勝ち負けは読まない。
絵を作る 4 つのプログラム(step_bn_owner6・step_sp_shapes・step_sp_swings・step_la_pics)をそのまま呼び、置き場の外に描いて、今の一番新しい版と画素で比べる。
  python3 -B step_bn_redraw.py check                      どの絵が変わるか(何も置かない)
  python3 -B step_bn_redraw.py draw                       変わる絵だけ _v次 で置く(前の版は消さない・上書きしない)
  python3 -B step_bn_redraw.py list 出す.csv              絵に出ている場面と ○×・数字の一覧(同じ名前があれば止まる)
  足す言葉: --表 名前=道(その表の代わりに読む。何回でも)  --出す先 DIR(draw の置き先。稽古用)  --絵 名前(その絵だけ)
場面は今の絵と同じ物に固定する(表が替わって条件から外れたら、別の場面にすり替えずに「描けない」と言う)。取ってある 20 場面が載る絵は描かない(番号は出さない)。"""
import contextlib
import csv
import importlib.util
import io
import re
import subprocess
import sys
import tempfile
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(HERE / "code"))
import numpy as np
import pandas as pd
from PIL import Image, ImageChops, ImageDraw, ImageFont
import picture_gate

PICS = ROOT / "docs/research/v7_scenes"
OWN = ["X1569", "X6400", "X4057", "X3654", "X3928", "BL0222_cf"]          # step_bn_owner6.csv の順(下で照らす)
SHAPE = dict(SHAPE_01={"二つの山": "X6607", "二つの底": "X0775", "三尊": "X6516"}, SHAPE_02={"逆三尊": "R1945", "三角": "R0689", "くさび": "X4756"})
SWING = dict(SWING_01=("H4", ["X3936", "BL0184_cf", "R1584"]), SWING_02=("M15", ["R1584", "R1751", "X5453"]))          # 上げ・下げ・行ったり来たり の順
HABA = "X2429"
NAMES = {f"OWN_0{n}": ("step_bn_owner", [i]) for n, i in enumerate(OWN, 1)} \
    | {k: ("step_sp", list(v.values())) for k, v in SHAPE.items()} | {k: ("step_sp", v[1]) for k, v in SWING.items()} | {"HABA_01": ("step_la", [HABA])}
BAND = 40


def held_now():
    """今の取ってある 20 場面。"""
    m = re.search(r"^- 20 場面:(.+)$", (HERE / "FINAL20B.md").read_text(encoding="utf-8"), re.M)
    ids = {x.replace("_cf", "") for x in re.findall(r"\b(?:BL|X|R)\d{4}(?:_cf)?\b", m[1])}
    assert len(ids) == 20, "取ってある場面が 20 でない"
    return ids


def mixed(name, held=None):
    return bool({i.replace("_cf", "") for i in NAMES[name][1]} & (held_now() if held is None else held))


def versions(folder, name):
    got = {}
    for p in folder.glob(f"{name}*.png"):
        m = re.fullmatch(re.escape(name) + r"(?:_v(\d+))?\.png", p.name)
        if m: got[int(m[1] or 1)] = p
    return got


def latest(name):
    v = versions(PICS / NAMES[name][0], name)
    return max(v), v[max(v)]


def same(new, old):
    """old が上に「機械が見つけた場面」の帯を足した版なら、帯を外して比べる。"""
    a, b = new.convert("RGB"), old.convert("RGB")
    if b.size == (a.width, a.height + BAND): b = b.crop((0, BAND, b.width, b.height))
    return a.size == b.size and ImageChops.difference(a, b).getbbox() is None


def banner(im):
    from matplotlib import font_manager
    f = next(f for f in sorted(font_manager.findSystemFonts()) if "ipag" in f.lower())
    out = Image.new("RGB", (im.width, im.height + BAND), "white"); out.paste(im.convert("RGB"), (0, BAND))
    ImageDraw.Draw(out).text((12, 10), picture_gate.NOTICE, font=ImageFont.truetype(f, 20), fill=(20, 20, 20))
    return out


def load(f):
    sp = importlib.util.spec_from_file_location("rd_" + f[:-3], HERE / "code" / f); m = importlib.util.module_from_spec(sp)
    argv, sys.argv = sys.argv, [f]
    try: sp.loader.exec_module(m)
    finally: sys.argv = argv
    return m


def swap_tables(swaps):
    real = pd.read_csv
    def read(p, *a, **k):
        if isinstance(p, (str, Path)) and Path(p).name in swaps: p = swaps[Path(p).name]
        return real(p, *a, **k)
    pd.read_csv = read


def render_apart(name, work, swaps):
    """OWN 以外は 1 枚ずつ別の走りで描く(同じ走りだと、前の絵の字の設定が残って、同じ表でも違う絵になる)。"""
    args = [x for k, v in swaps.items() for x in ("--表", f"{k}={v}")]
    got = subprocess.run([sys.executable, "-B", __file__, "one", name, str(work), *args], capture_output=True, text=True)
    if got.returncode: raise ValueError((got.stderr.strip().splitlines() or ["?"])[-1])
    im = Image.open(work / "one.png"); im.load()
    return im, got.stdout, []


def render(name, work, cache):
    """-> (絵, 出た言葉, 値段の照らしの行)。描けない時は AssertionError。"""
    said, check = io.StringIO(), []
    with contextlib.redirect_stdout(said):
        if name.startswith("OWN"):
            if "own" not in cache:
                m = load("step_bn_owner6.py"); D = m.Data()
                assert list(D.O.assign(n=D.O["順番"].astype(int)).sort_values("n").id) == OWN, "見本 6 枚の選びの表が替わった"
                cache["own"] = (m, D)
            m, D = cache["own"]; n = int(name[-1])
            im = m.sheet(D, n, OWN[n - 1], check).convert("P", palette=Image.ADAPTIVE, colors=160)
        elif name.startswith("SHAPE"):
            m = load("step_sp_shapes.py"); d = m.data()
            m.data = lambda: d; m.chosen = lambda: pinned_shapes(m); m.ROOT = work; sys.argv, keep = ["x", name + ".png"], sys.argv
            try: m.main()
            finally: sys.argv = keep
            im = Image.open(max((work / "docs/research/v7_scenes/step_sp").glob(name + "*.png"), key=lambda p: p.stat().st_mtime_ns))
        elif name.startswith("SWING"):
            m = load("step_sp_swings.py")
            m.M1 = m.gen.load_m1(); tf, ids = SWING[name]
            t = pd.read_csv(HERE / "tables/step_dw7_main.csv.gz", comment="#", usecols=["id", "入る時刻_utc", "組_合わせ"], dtype=str)
            t = t[t["組_合わせ"] == "主"].set_index("id")["入る時刻_utc"]
            got = {want: (i, pd.Timestamp(t[i])) for want, i in zip((1, -1, 0), ids)}
            m.answers = lambda *_: got
            p = work / f"{name}.png"; m.main(tf, str(p)); im = Image.open(p)
        else:
            m = load("step_la_pics.py"); m.PICS = work / "haba"; m.haba(HABA); im = Image.open(m.PICS / "HABA_01_v2.png")
        im.load()
    return im, said.getvalue(), check


def pinned_shapes(m):
    """今の絵と同じ場面を、今の表の理由の文で。条件(主・K38○・K39○)から外れた場面があれば止まる。"""
    Z = pd.read_csv(HERE / "tables/step_ck_items3.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id", drop=False)
    F = pd.read_csv(HERE / "tables/step_fs13_cols.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    out = {}
    for g, i in {**SHAPE["SHAPE_01"], **SHAPE["SHAPE_02"]}.items():
        r = Z.loc[i].to_dict(); why = F.at[i, "K38_理由"]
        ok = r["数える組"] == "主" and r["K38"] == "○" and r["K39"] == "○" and m.group(re.search(m.NAMES, why)[0]) == g
        n = int(((Z.数える組 == "主") & (Z.K38 == "○") & (Z.K39 == "○")).sum())
        out[g] = dict(r, why=why, n=n, ok=ok)
    wanted = [x for k, v in SHAPE.items() if k + ".png" in sys.argv for x in v]
    assert all(out[g]["ok"] for g in wanted), f"型の見本の場面が条件(主・K38○・K39○・同じ型)から外れた: {[g for g in wanted if not out[g]['ok']]}"
    return out


def facts(name, said, cache):
    """絵に出ている ○× と数字。-> [(場面, 項目, 値)]"""
    ids = NAMES[name][1]
    if name.startswith("OWN"):
        m, D = cache["own"]; i = ids[0]; r, row = D.M.loc[i], D.T.loc[i]
        out = [(i, k, "まだ" if k == "K59" else row[k]) for k in D.words.index]
        E, S, P = (float(r[k]) for k in ("入る値段", "損切り", "利確"))
        _, risk, gain, _rr = picture_gate.check(1 if r["向き"] == "買い" else -1, E, S, P)
        out += [(i, k, r[k]) for k in ("向き", "入る時刻_utc", "入る値段", "損切り", "利確", "利確の種類")]
        out += [(i, "損切りの幅pips", f"{risk:g}"), (i, "利確の幅pips", f"{gain:g}"), (i, "利確÷損切り", str(m.times_(gain, risk)))]
        out += [(i, "大きい流れの文", m.flow_line(row["K08_理由"], row["K08"], r["向き"])[1]), (i, "入るなに当たる", "、".join(m.stops(row, D.NS(r["入る時刻_utc"]))) or "無し"),
                (i, "AIの感想", D.L.at[i, "enter"]), (i, "AIの感想の理由", D.L.at[i, "reason"])]
        return out
    out = []
    if name.startswith(("SHAPE", "HABA")):          # 絵を選ぶ・描くのに使う項目の ○×
        Z = pd.read_csv(HERE / "tables/step_ck_items3.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
        out = [(i, k, Z.at[i, k]) for i in ids for k in (("K38", "K39") if name.startswith("SHAPE") else ("K30", "K31", "K33", "K36"))]
    return out + [("・".join(ids), "絵を作る時に出た言葉", x.strip()) for x in said.splitlines() if x.strip() and not x.strip().endswith("KB") and ".png" not in x]


def main(argv):
    swaps, dest, only, rest = {}, None, [], []
    it = iter(argv)
    for a in it:
        if a == "--表": k, v = next(it).split("=", 1); assert Path(v).is_file(), v; swaps[k] = v
        elif a == "--出す先": dest = Path(next(it))
        elif a == "--絵": only.append(next(it))
        else: rest.append(a)
    if rest[:1] == ["one"]:
        swap_tables(swaps); name, work = rest[1], Path(rest[2]); im, said, _ = render(name, work, {}); im.save(work / "one.png"); print(said); return 0
    if rest not in (["check"], ["draw"]) and rest[:1] != ["list"]: sys.exit(__doc__)
    if rest[0] == "list" and Path(rest[1]).exists(): sys.exit(f"止まる: もうある {rest[1]}")
    assert all(n in NAMES for n in only), f"知らない絵 {only}"
    swap_tables(swaps); held = held_now(); cache, rows, bad = {}, [], 0
    with tempfile.TemporaryDirectory() as top:
        for name in only or NAMES:
            v, old = latest(name)
            if mixed(name, held): print(f"{name}: 取ってある 20 場面が混じっている。描かない"); bad += 1; continue
            work = Path(top) / name; work.mkdir()
            try: im, said, price = render(name, work, cache) if name.startswith("OWN") else render_apart(name, work, swaps)
            except (AssertionError, KeyError, ValueError) as e: print(f"{name}: 描けない({type(e).__name__}: {str(e)[:150]})"); bad += 1; continue
            off = [c["項目"] for c in price if c["合う"] != "○"]
            if off: print(f"{name}: 値段の照らしが合わない {off}。描かない"); bad += 1; continue
            eq = same(im, Image.open(old))
            if rest[0] == "list": rows += [(old.name, *f, "今の表の絵と同じ" if eq else "今の表では絵が変わる") for f in facts(name, said, cache)]
            if rest[0] == "check" or eq or rest[0] == "list": print(f"{name}: {old.name} {'同じ' if eq else '変わる'}"); continue
            folder = dest or PICS / NAMES[name][0]; folder.mkdir(parents=True, exist_ok=True)
            p = folder / f"{name}_v{v + 1}.png"
            if p.exists(): sys.exit(f"止まる: もうある {p}")
            out = im if name.startswith("OWN") else banner(im)      # 色を減らさない(薄い灰色の帯が消える)
            with p.open("xb") as f: out.save(f, "PNG", optimize=True)
            print(f"{name}: 置いた {p} {p.stat().st_size // 1000}KB(開いて見てから使う。step_ok_pack.py の版の名前も替える)")
    if rest[0] == "list":
        with open(rest[1], "x", encoding="utf-8", newline="") as f:
            w = csv.writer(f); w.writerow(["絵", "場面", "項目", "値", "今の表との照らし"]); w.writerows(rows)
        print("一覧", len(rows), "行")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1:]) else 0)
