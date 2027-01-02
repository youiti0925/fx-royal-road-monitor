"""実験。観測専用 / READY通知不可 / 売買未使用。v6n の絵(型の入りは5回だけなので全部)。判断の足まで。tri は5分足の図に「抜けの足」と「次の足」の印。
python -B draw_n.py sheets  /  contact"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import draw_m as dm                                          # noqa: E402
import v6n                                                   # noqa: E402

dl, db, dc, pd, v6 = dm.dl, dm.db, dm.dc, dm.pd, dm.v6
CUR = {}
di = dl.di
_left = dc.left_panel


def left_panel(ax, c, m):
    _left(ax, c, m)
    if CUR.get("source") != "tri": return
    a = next(t for t in ax.texts if t.get_text().startswith("合図の足"))
    x, y = a.xy; b = int(CUR["break_bar"]); sg = int(CUR["sg"])
    a.set_text("次の足(合図)")
    ax.axvspan(x - 1.5, x - .5, color="#ff9800", alpha=.35)
    ax.annotate(f"抜けの足\n線の外 {CUR['break_over_atr']}×ATR", (x - 1, float(c.d.c[b])), xytext=(-110, 85 if sg > 0 else -105), textcoords="offset points",
                ha="center", fontsize=14, color="#e65100", arrowprops=dict(arrowstyle="->", color="#e65100"), bbox=dict(fc="white", ec="#e65100", alpha=.9, pad=.3), zorder=13)
    for t in ax.texts:
        if t.get_text().startswith("bar(合図の足の外)"): t.set_text(t.get_text().replace("合図の足", "抜けの足"))
    ax.set_title("5分足(橙=抜けの足、青=次の足。次の足の次の始値で入る)", fontsize=15, loc="left")


dc.left_panel = left_panel
_get, _get2 = di.get, db.get


def passed(f):                                                # v6n の tri は K28 を通った回だけ(元の絵の作りは「？」)
    def get(c, row):
        m = f(c, row)
        return dict(m, ans=dict(m["ans"], K28="○")) if row["source"] == "tri" else m
    return get


di.get, db.get = passed(_get), passed(_get2)

if __name__ == "__main__":
    E = db.csv("entries_n_new").sort_values("time_utc")
    names = list(E.name)
    if sys.argv[1] == "sheets":
        m1, c = v6.load_all()
        for row in E[E.name.isin(sys.argv[2:])].to_dict("records") if len(sys.argv) > 2 else E.to_dict("records"):
            CUR.clear(); CUR.update(row)
            if pd.isna(row.get("bar_vs_swing")): row["bar_vs_swing"] = "記録なし"
            if row["source"] == "tri":                        # 合図の足が後ろへずれたので、表と同じ候補を作って渡す
                x = next(x for x in v6n.v6i.breaks(c, int(row["k0"]), int(row["k0"]) + 1, v6n.v6i.PTF[row["size"]])
                         if x["sg"] == row["sg"] and v6n.v6j.cid_of(dict(x, src="tri", size=row["size"])) == row["cid"])
                got, why = v6n.one(c, dict(x, size=row["size"]), int(row["break_bar"]))
                assert got and abs(got["entry"] - row["entry"]) < 1e-6 and abs(got["stop"] - row["stop"]) < 1e-6, (row["name"], why)
                di.CACHE[("tri", row["size"], int(row["k"]), int(row["sg"]))] = (v6n.LAST["y"], v6n.LAST["g"])
            dm.sheet(c, row); print(row["name"], flush=True)
    else:
        pal = dm.palette()
        from PIL import Image
        for n in range(0, len(names), 2):
            ims = [Image.open(dc.OUT / f"{nm}.png").convert("RGB") for nm in names[n:n + 2]]
            page = Image.new("RGB", (ims[0].width, sum(i.height for i in ims) + 12), "black"); y = 0
            for im in ims: page.paste(im, (0, y)); y += im.height + 12
            out = dc.OUT / f"contact_n_{n // 2 + 1:02d}.png"
            for w in (1600, 1500, 1400, 1300, 1200):
                small = page.resize((w, round(page.height * w / page.width)), Image.LANCZOS).quantize(palette=pal, dither=Image.Dither.NONE)
                small.save(out, optimize=True)
                if out.stat().st_size <= 300_000: break
            print(out.name, small.size, out.stat().st_size)
