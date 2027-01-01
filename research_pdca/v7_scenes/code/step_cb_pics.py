"""実験。観測専用 / READY通知不可 / 売買未使用。手順CB 3: 数える前に AI が見る絵の見本(1枚に4場面)。入る足より前の分だけを描く。入った後・結果は描かない。
描く部品は step_bp_cards.py の panel()。倍率は scripts/picture_gate.py。python -B step_cb_pics.py"""
import hashlib
import importlib.util
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"; OUT = ROOT / "docs/research/v7_scenes/step_cb"
_sp = importlib.util.spec_from_file_location("v7cbbp", HERE / "code/step_bp_cards.py")
C = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(C)
np, pd, Image, ImageDraw, ImageFont, picture_gate = C.np, C.pd, C.Image, C.ImageDraw, C.ImageFont, C.picture_gate
C.F.update({s: ImageFont.truetype(C.FONT, n) for s, n in ((11, 13), (12, 14), (13, 15))})   # 4場面並べても読める大きさ
CW, CH = 800, 600
BOXES = ((3, 78, 399, 334), (402, 78, 798, 334), (3, 337, 399, 597), (402, 337, 798, 597))


def scenes_1563():
    P = pd.read_csv(TAB / "step_bp_main.csv", comment="#", dtype=str, keep_default_na=False)
    E = pd.read_csv(TAB / "step_bn_events.csv.gz", comment="#", dtype=str, keep_default_na=False)[["id", "held_same_side_with_tri"]]
    q = P.merge(E, on="id", how="left"); q = q[q.held_same_side_with_tri == "×"]
    assert len(q) == 1563
    return q


def sample(seed=20270104):
    """見本 8 場面: 水平3・斜め2・首1・型の線1・三角1。FINAL32.md の番号は使わない。結果の列は読まない。"""
    used = set(re.findall(r"\b(?:X|R|BL)\d{4}\b", (HERE / "FINAL32.md").read_text()))
    q = scenes_1563(); q = q[~q.id.isin(used)]; rs = np.random.RandomState(seed); got = []
    for word, form, n in (("水平の線", "e2", 3), ("斜めの線", "e2", 2), ("首", "e2", 1), ("型の線", "e2", 1), ("三角", "c", 1)):
        z = q[(q["形"] == form) & (q["線"].str.contains(word) if form == "e2" else True)]
        got += [z.iloc[k].to_dict() for k in rs.choice(len(z), n, replace=False)]
    rs.shuffle(got)
    return got


def ticks(g, D, sc, tf, n, box):
    """時刻の字が重ならないように、下の1列を3つだけにして書き直す(日本時間)。"""
    x0, y0, x1, y1 = box; st = C.bars(D, tf, n, sc["Te"], False)[4]; px0, px1 = x0 + 3, x1 - (88 if tf == "M1" else 94); slot = (px1 - px0) / (n + 4)
    for k in range(3):
        i = int((k + .3) * len(st) / 3); x = px0 + (i + .5) * slot
        g.text((max(x, x0 + 36), y1 - 1), C.jst(st[i], "%d日%H:%M" if tf in ("H1", "M15") else "%H:%M"), font=C.F[11], fill=C.GREY, anchor="ms")


def card(D, mark, r):
    sc = C.scene_bl(D, r["id"], "c") if r["形"] == "c" else C.scene_bj(D, r["id"], "e2")
    sc.update(stop2=None, t7=None, other_entry=None)
    E, stop, tp = float(r["入る値段"]), float(r["損切り"]), float(r["利確"])
    assert abs(sc["E"] - E) < 1e-6 and abs(sc["stop"] - stop) < 1e-6 and abs(sc["tp"] - tp) < 1e-6 and str(sc["Te"])[:16] == r["入る時刻_utc"], r["id"]     # 表と同じ値だけを描く
    sg = sc["sg"]; im = Image.new("RGB", (CW, CH), (255, 255, 255)); g = ImageDraw.Draw(im)
    for (tf, ja, n, _), box in zip(C.PANELS, BOXES):
        orig = C.jst; C.jst = lambda *a, **k: ""                    # 部品の時刻の字は重なるので出さず、下で書く
        C.panel(g, D, sc, tf, ja, n, box, False); C.jst = orig; ticks(g, D, sc, tf, n, box)
    f = lambda s: ImageFont.truetype(C.FONT, s)
    g.text((6, 2), mark, font=f(30), fill=C.BLACK)
    side, col = ("▲買い", C.BLUE) if sg > 0 else ("▼売り", C.SELL)
    g.text((44, 4), side, font=f(26), fill=col)
    g.text((136, 11), f"{r['id']}  {C.jst(sc['Te'], '%Y-%m-%d %H:%M')}(日本)  {sc['title']}", font=f(16), fill=C.BLACK)
    g.text((6, 34), picture_gate.headline(sg, E, stop, tp), font=f(20), fill=C.GREEN)
    g.text((6, 59), f"入る {E:.3f}  損切り {stop:.3f}  利確 {tp:.3f}  線から {sc['dist']:+.1f}pips  差 {sc['spread']:.1f}pips", font=f(15), fill=C.BLACK)
    days = C.hole_days(D, sc["Te"])
    if days: g.text((CW - 8, 59), f"データの穴 {days:.1f}日", font=f(15), fill=C.RED, anchor="ra")
    return im


def main():
    t0 = time.time(); got = sample(); D = C.Data([r["id"] for r in got], []); t1 = time.time(); OUT.mkdir(parents=True, exist_ok=True); man = []; times = []
    for s in range(len(got) // 4):
        group = got[4 * s:4 * s + 4]; t = time.time(); W, H = CW * 2, CH * 2 + 26
        im = Image.new("RGB", (W, H), (255, 255, 255)); g = ImageDraw.Draw(im)
        g.text((8, 4), f"実験・観測専用・入ってよいではない  CB 見本{s + 1}  入る足より前の足だけ。結果は描いていない。1場面ずつ「入るか・理由」を書く", font=ImageFont.truetype(C.FONT, 18), fill=C.BLACK)
        for k, r in enumerate(group):
            x, y = (k % 2) * CW, 26 + (k // 2) * CH
            im.paste(card(D, "①②③④"[k], r), (x, y)); g.rectangle([x, y, x + CW - 1, y + CH - 1], outline=C.BLACK, width=3)
        p = OUT / f"CB_sample_{s + 1}.png"
        im.quantize(palette=C.PALIMG, dither=Image.Dither.NONE).save(p, "PNG", compress_level=9)
        times.append(time.time() - t); sha = hashlib.sha256(p.read_bytes()).hexdigest()
        man += [dict(name=r["id"], picture=str(p.relative_to(ROOT)), sha256=sha, pos=k + 1, form=r["形"], line=r["線"]) for k, r in enumerate(group)]
        print(p.name, p.stat().st_size, "bytes", round(times[-1], 2), "秒")
    pd.DataFrame(man).to_csv(TAB / "step_cb_sample.csv", index=False)
    print("読み込み", round(t1 - t0, 1), "秒", pd.DataFrame(man)[["name", "pos", "line"]].to_string(index=False))
    gate_try(man)


def gate_try(man):
    """looked_gate(変えない)が、1枚に4場面の絵を4行で使い回して通るかを、scratchpad の仮の記録で確かめる。本物の LOOKED.csv は作らない。"""
    import tempfile
    sys.path.insert(0, str(ROOT / "scripts"))
    import looked_gate
    d = Path(tempfile.mkdtemp(prefix="cb_gate_", dir="/tmp/claude-0/s/297670254253/scratchpad")); q = man[:4]; names = [m["name"] for m in q]
    def run(enter, reason):
        pd.DataFrame([dict(name=m["name"], picture=m["picture"], sha256=m["sha256"], enter=enter[k], reason=reason[k]) for k, m in enumerate(q)]).to_csv(d / "LOOKED.csv", index=False)
        return looked_gate.check(d, names)[0]
    why = [f"試しの仮の文です。場面 {m['name']} の絵の {m['pos']} 番を指しています" for m in q]
    print("4行・同じ絵・違う理由 → 止まる理由の数", len(run(["yes"] * 4, why)))
    print("理由が同じ文 →", run(["yes"] * 4, [why[0]] * 4)[:1])
    print("no が1つ →", run(["yes", "yes", "yes", "no"], why)[:1])


if __name__ == "__main__":
    main()
