"""出方の点検(調査の入りではない・成績ではない)。実験。観測専用 / READY通知不可 / 売買未使用。
python -B exit_check.py  -> docs/research/v6/exit_check/X01..X12.png と contact_x_01/02.png
調査の表 (entries_*.csv) は読まない。機械的に取った 12 の時刻で、score_c.py の出方と絵が合うかを目で見るだけ。
合計や勝ち数は出さない。score_c.py の門は変えていない(ここは関数の部分だけを読み込む)。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np                                           # noqa: E402
import pandas as pd                                          # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "docs/research/v6/exit_check"
TITLE = "出方の点検(調査の入りではない・成績ではない)。"

# score_c.py の「門より後」(定数と関数)だけを実行する。入りの表を読む関数は呼ばない。
_src = (HERE / "score_c.py").read_text(encoding="utf-8")
_cut = _src.index("\nimport numpy as np")
S = dict(__name__="score_c_functions", __file__=str(HERE / "score_c.py"), sys=sys, Path=Path, HERE=HERE, ROOT=ROOT, SYNTH=None, ARG=None)
exec(compile("\n" * _src[:_cut].count("\n") + _src[_cut:], str(HERE / "score_c.py"), "exec"), S)


def moments(M):
    """2022-09-01..2023-02-28 の平日 10:00 JST(分足がある日)から、等間隔に 12。"""
    have = set(M.t.tolist())
    days = [d for d in pd.date_range("2022-09-01", "2023-02-28") if d.dayofweek < 5
            and np.datetime64(d + pd.Timedelta("1h"), "ns").item() in have]
    return [days[i] + pd.Timedelta("1h") for i in np.round(np.linspace(0, len(days) - 1, 12)).astype(int)]     # UTC 01:00


def swing_before(M, sg, ib, e, buf):
    """入る足より前に確定した(左右2本が閉じた)一番新しい谷(買い)/山(売り)。-> (bid の値, 足, 飛ばした数)"""
    x = M.bar["l"] if sg > 0 else -M.bar["h"]
    w, skipped = S["WING"], 0
    for p in range(ib - 1 - w, w - 1, -1):
        if x[p] < min(x[p - w:p].min(), x[p + 1:p + w + 1].min()) - S["EPS"]:
            if sg * e - (x[p] - buf) > S["EPS"]: return sg * float(x[p]), p, skipped      # 損切りが入る値段の損の側になる物だけ
            skipped += 1


def plain(M, sg, i0, stop, target, variant):
    """sim と別に書いた素直な繰り返し(点検用)。値段は本当の値段。-> (出た分の番号, 値段)"""
    side = M.side[sg]
    op, fav, adv = (sg * side[k] for k in ("op", "fav", "adv"))
    B = M.bar
    holes = set(M.holes.tolist())
    owner = np.searchsorted(B["start"], np.arange(i0, min(i0 + 40000, len(M.t))), "right") - 1
    ib = int(owner[0])
    highs, lows, right, pending = [], [], False, False
    for n, i in enumerate(range(i0, i0 + len(owner))):
        k = int(owner[n])
        new_bar = i > i0 and i == B["start"][k]
        if new_bar:
            c = k - 1                                        # いま閉じた足
            if variant == "B":
                p = c - 2
                if p >= max(ib, 2):
                    near = [p - 2, p - 1, p + 1, p + 2]
                    up, dn = sg > 0, sg < 0
                    fav_side, bad_side = (B["h"], B["l"]) if up else (B["l"], B["h"])
                    if all(sg * (fav_side[p] - fav_side[q]) > 1e-9 for q in near): highs.append(float(fav_side[p]))
                    if all(sg * (bad_side[q] - bad_side[p]) > 1e-9 for q in near): lows.append(float(bad_side[p]))
                pending = (len(highs) > 1 and sg * (highs[-2] - highs[-1]) > 1e-9 and bool(lows) and sg * (lows[-1] - B["c"][c]) > 1e-9)
            if variant == "C":
                d = sg * (B["c"][c] - B["sma"][c])
                pending = right and d < -1e-9
                right = right or d > 1e-9
            if pending:
                if sg * (op[i] - stop) <= 1e-9: return i, float(op[i])
                return i, float(target if sg * (op[i] - target) >= -1e-9 else op[i])
        if sg * (adv[i] - stop) <= 1e-9:
            return i, float(op[i] if i > i0 and sg * (op[i] - stop) < 0 else stop)
        if sg * (fav[i] - target) >= -1e-9:
            return i, float(target)
        if i in holes: break
    return i, float(sg * side["cl"][i])


def main():
    from PIL import Image
    M = S["Market"](S["load_prices"]())
    S["BANNER"], S["HEAD"] = TITLE, "実験。観測専用 / READY通知不可 / 売買未使用"
    OUT.mkdir(parents=True, exist_ok=True)
    paths = []
    for n, T in enumerate(moments(M), 1):
        sg = 1 if n % 2 else -1
        first_T = T
        while True:                              # 損の側の山谷がデータに無い日は、次の分足がある平日へ
            i0 = int(np.searchsorted(M.t, np.datetime64(T), "left"))
            if M.t[i0] == np.datetime64(T) and T.dayofweek < 5:
                ib = int(np.searchsorted(M.bar["start"], i0, "right")) - 1
                e = float(sg * M.side[sg]["entry"][i0])
                spread = float(M.side[1]["entry"][i0] + M.side[-1]["entry"][i0])       # ask - bid(0.4pip の下限つき)
                got = swing_before(M, sg, ib, e, spread + S["PIP"])
                if got is not None: break
            T += pd.Timedelta("1D")
        if T != first_T:
            print(f"X{n:02d}", "は", first_T.date(), "に損の側の山谷が無いので", T.date(), "へずらした")
        level, p, skipped = got
        stop = level - sg * (spread + S["PIP"])
        target = e + 3 * (e - stop)
        name = f"X{n:02d}"
        same = []
        for v in S["VARIANTS"]:
            price, j, why, _ = S["sim"](M, sg, i0, sg * e, sg * stop, sg * target, v)
            j2, price2 = plain(M, sg, i0, stop, target, v)
            same.append(f"{v}{'一致' if j == j2 and abs(sg * price - price2) < 1e-9 else f'違う({j},{sg * price:.3f} / {j2},{price2:.3f})'}")
        paths.append(OUT / f"{name}.png")
        S["draw_exit"](dict(M=M, name=name, side="買い" if sg > 0 else "売り", time_utc=str(T), stop=stop, target=target), paths[-1])
        print(name, "買い" if sg > 0 else "売り", "UTC", T, f"入り{e:.3f} 差{100 * spread:.1f}pips 谷山{level:.3f}({ib - p}本前, 飛ばし{skipped})",
              f"損切り{stop:.3f} 利確{target:.3f} 別計算:", " ".join(same), flush=True)
    for page in (0, 1):
        ims = [Image.open(p).convert("RGB") for p in paths[page * 6:page * 6 + 6]]
        ims = [im.resize((900, round(im.height * 900 / im.width)), Image.LANCZOS) for im in ims]
        h = max(im.height for im in ims)
        sheet = Image.new("RGB", (1800, 3 * h), "white")
        for k, im in enumerate(ims):
            sheet.paste(im, (900 * (k % 2), h * (k // 2)))
        sheet.save(OUT / f"contact_x_{page + 1:02d}.png")


if __name__ == "__main__":
    main()
