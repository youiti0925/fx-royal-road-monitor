"""実験。観測専用 / 売買未使用。D64 で step_dl2_detail に行が無い場面の 5 要素(K14 の 4 時間・日、K22 の水平・首、K42 の 2 倍)を、
step_dl2_build の line()/feet() と同じ呼び方で作る。元の表は書き替えない。確かめとして、元の表にある 30 行を同じ関数で作り直して違いを数える。
勝ち負けは読まない。入る時刻より後の足は使わない。python3 -B code/step_fx_d64_add.py"""
import hashlib, importlib.util, re
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent; TAB = HERE.parent / "tables"; IDS = ("R0625", "R2444", "X5027")
COLS = ("K14_4時間_崩れていない", "K14_日_崩れていない", "K22_水平の線_近い", "K22_首の線_近い", "K42_ATR2以上")


def load(name, file):
    s = importlib.util.spec_from_file_location(name, HERE / file); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def main():
    B = load("fxd64b", "step_ck_build.py"); F, BI, BI2, BT, read = B.F, B.BI, B.BI2, B.BT, B.read
    d = F.load(BI.CACHE); F.targets_all(); src = dict(zip(F.both().id, F.both().src))
    it = pd.concat([B.rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id")
    M = B.rd("step_dw7_main.csv.gz").set_index("id"); old = B.rd("step_dl2_detail.csv.gz").set_index("id")

    def one(i, T_s, side):
        T = np.datetime64(T_s, "ns"); sg = 1 if side == "買い" else -1
        assert it.at[i, "side"] == side, (i, side, it.at[i, "side"])
        tg = F.context.targets[src[i]]; key = (T_s, side); added = key not in tg          # step_ck_build.keyed と同じ(入る時刻の鍵を一時的に足す)
        if added: tg[key] = tg[(it.at[i, "time_utc"], side)]
        s = BI.setup(d, dict(src=src[i], time_utc=T_s, side=side)); xl, srep, stf = s["xl"], s["rep"], s["tf"]
        if added: del tg[key]
        rec = dict(id=i, time_utc=T_s, side=side, tf=stf)
        for k, f in (("m5", "M5"), ("scene", stf), ("h4", "H4"), ("d", "D")):
            g = BI.pull_tf(d, T, f, sg); rec[f"k14_{k}_px"] = "" if g is None else str(round(g[0], 3)); rec[f"k14_{k}_held"] = B.UNK if g is None else BI.yn(not g[1])
        z = BT.row(d, rec); o = dict(K14_4時間_崩れていない=z["k14_h4_held_fix"], K14_日_崩れていない=z["k14_d_held_fix"])
        q = read.pattern(d, T, stf); L = read.slants(d, T, stf); read.add_pattern_lines(d, T, stf, L, q)
        z = BI2.k22(d, T, stf, L, read.necks(d, T, stf))
        o.update(K22_水平の線_近い=z["k22_horizontal_near_2"], K22_首の線_近い=z["k22_neck_near_2"])
        o["K42_ATR2以上"] = BI.k42_since(xl, srep.time_utc)["k42_from_break_2atr"]
        return {k: str(v) for k, v in o.items()}

    LAST = {x.replace("_cf", "") for x in re.findall(r"\b(?:[RX]\d{4}|BL\d{4})(?:_cf)?\b", (HERE.parent / "FINAL20B.md").read_text())}; assert len(LAST) >= 18
    # 確かめの 30 行: 主の線の形の場面で元の表にある物を、id の sha256 順に取る(選ばない)
    chk = sorted((i for i in M.index if M.at[i, "組_合わせ"] == "主" and M.at[i, "形"] == "e2" and i in old.index and i.replace("_cf", "") not in LAST), key=lambda i: hashlib.sha256(i.encode()).hexdigest())[:30]
    bad = []; n = 0
    for i in chk:
        g = one(i, M.at[i, "入る時刻_utc"][:16], M.at[i, "向き"])
        n += 1; bad += [(i, c, old.at[i, c], g[c]) for c in COLS if str(old.at[i, c]) != g[c]]
    print(f"確かめ {n} 行 × {len(COLS)} 要素: 元の表と違い {len(bad)}", bad[:10])
    rows = []
    for i in IDS:
        assert i not in old.index
        try: rows.append(dict(id=i, **one(i, M.at[i, "入る時刻_utc"][:16], M.at[i, "向き"]), 理由=""))
        except Exception as e: rows.append(dict(id=i, 理由=f"計算できない: {type(e).__name__} {e}"))
    X = pd.DataFrame(rows); print(X.to_string(index=False))
    assert not bad
    X.to_csv(TAB / "step_fx_d64_add.csv", index=False)


if __name__ == "__main__":
    main()
