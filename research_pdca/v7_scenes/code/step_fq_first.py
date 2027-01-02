"""実験。観測専用 / READY通知不可 / 売買未使用。手順 FQ2 の「先に得」の列:入った後、入る値段から損切り幅と同じだけ得の側(○)と損の側(×)の、どちらへ先に着いたか。
入った後の値動きを読むので、本物は王道を 1 回数えた後だけ。
  python3 -B step_fq_first.py --試し                         手で答えを出した作り物の値段 6 例
  python3 -B step_fq_first.py --許し 王道を1回数えた後       本物(王道の結果のファイルが無ければ止まる)
決まり:買いは売り手の値段(Ask)で入り、出る所は買い手の値段(Bid)で見る。売りは逆。入る 1 分も含む。同じ 1 分で両方に触れたら ×。
データの穴(60 分より長い途切れ。金曜から日曜・月曜の週末は除く)をまたぐ・期間の終わりまで着かない = 分からない。期間は 2024-01-31 まで。
出る表:id, 先に得, 差_pips(入る 1 分の始まりの Ask − Bid), 損切り幅(pips), 着いた時刻, 分からない理由。五分の見込み = (損切り幅 − 差) ÷ (2 × 損切り幅)。"""
import argparse
import glob
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
import step_rh_fake as RH

FOLDER = Path(__file__).resolve().parents[1]
ROOT = FOLDER.parents[1]
TAB = FOLDER / "tables"
import importlib.util as _ilu
_sp_bn = _ilu.spec_from_file_location("fq_first_bn", Path(__file__).resolve().parent / "step_bn_common.py"); BN = _ilu.module_from_spec(_sp_bn); _sp_bn.loader.exec_module(BN)
PASSWORD, END, EPS = "王道を1回数えた後", "2024-02-01", 1e-6


def first(m, when, side, entry, width):
    """m = 1 分足(t, BidOpen/High/Low, AskOpen/High/Low)。width = 損切り幅(値段)。-> (○/×/分からない, 差_pips, 着いた時刻, 理由)"""
    t = m["t"].to_numpy("datetime64[ns]"); k0 = int(np.searchsorted(t, np.datetime64(when, "ns")))
    if k0 >= len(t) or t[k0] != np.datetime64(when, "ns"): raise SystemExit(f"止まる: 入る時刻の 1 分足が無い {when}")
    s = {"買い": 1, "売り": -1}[side]; into, out = ("Ask", "Bid") if s > 0 else ("Bid", "Ask")
    if abs(m[into + "Open"].iat[k0] - entry) > 5e-4: raise SystemExit(f"止まる: 入る値段がその時の始値と違う {when}")
    if not width > 0: raise SystemExit(f"止まる: 損切り幅が 0 以下 {when}")
    spread = round(100 * float(m["AskOpen"].iat[k0] - m["BidOpen"].iat[k0]), 3)
    good = m[out + ("High" if s > 0 else "Low")].to_numpy()[k0:]; bad = m[out + ("Low" if s > 0 else "High")].to_numpy()[k0:]
    up = s * (good - entry) >= width - EPS; down = s * (bad - entry) <= -width + EPS
    hit = np.flatnonzero(up | down); last = k0 + int(hit[0]) if len(hit) else len(t) - 1
    d = pd.Series(t[k0:last + 1]); prev = d.shift(1)
    weekend = (prev.dt.weekday == 4) & d.dt.weekday.isin([6, 0]) & (d - prev <= pd.Timedelta(days=3))
    hole = np.flatnonzero(((d - prev > pd.Timedelta(minutes=60)) & ~weekend).to_numpy())
    if len(hole): return "分からない", spread, "", f"データの穴 {str(prev.iat[hole[0]])[:16]} の後"
    if not len(hit): return "分からない", spread, "", "期間の終わりまで着かない"
    return ("×" if down[hit[0]] else "○"), spread, str(t[last])[:16], ""


def load():
    L = []
    for x in sorted(glob.glob(str(ROOT / "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))):
        m = pd.read_csv(x); m["t"] = pd.to_datetime(m.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); L.append(m[(m.t < END) & (m.t >= "2022-02-11")])
    return pd.concat(L).drop_duplicates("t").sort_values("t").reset_index(drop=True)


def test():
    """手で作った値段。差は 2 pips(Ask = Bid + 0.02)、損切り幅は 10 pips(0.10)。"""
    def bars(rows):
        """rows = (時刻, Bid の始値, 高値, 安値)"""
        return pd.DataFrame([{"t": pd.Timestamp(a), "BidOpen": o, "BidHigh": h, "BidLow": l, "AskOpen": o + .02, "AskHigh": h + .02, "AskLow": l + .02} for a, o, h, l in rows])
    A, B, C = "2023-03-01 10:00", "2023-03-01 10:01", "2023-03-01 10:02"
    cases = [
        ("1 買い:週末をまたいで得の側(穴にしない)", bars([("2023-03-03 21:00", 100, 100.01, 99.99), ("2023-03-05 22:00", 100, 100.12, 99.99)]), "2023-03-03 21:00", "買い", 100.02, "○", "2023-03-05T22:00"),
        ("2 売り:Bid は得の側に触れても Ask が届くまで数えない", bars([(A, 100, 100.01, 99.99), (B, 100, 100, 99.89), (C, 99.9, 99.9, 99.88)]), A, "売り", 100.0, "○", "2023-03-01T10:02"),
        ("3 買い:先に損の側、後で得の側", bars([(A, 100, 100.01, 99.99), (B, 100, 100, 99.92), (C, 100, 100.2, 100)]), A, "買い", 100.02, "×", "2023-03-01T10:01"),
        ("4 買い:同じ 1 分で両方 = 悪い方", bars([(A, 100, 100.01, 99.99), (B, 100, 100.2, 99.8)]), A, "買い", 100.02, "×", "2023-03-01T10:01"),
        ("5 買い:平日の 2 時間の穴の後に得の側", bars([(A, 100, 100.01, 99.99), ("2023-03-01 12:00", 100, 100.2, 99.99)]), A, "買い", 100.02, "分からない", ""),
        ("6 売り:期間の終わりまで着かない(Ask は 9 pips まで)", bars([(A, 100, 100.07, 99.9), (B, 100, 100.07, 99.9)]), A, "売り", 100.0, "分からない", "")]
    ng = 0
    for name, m, when, side, entry, want, at in cases:
        got = first(m, when, side, entry, 0.10); ok = got[0] == want and got[2] == at and got[1] == 2.0; ng += not ok
        print("合" if ok else "違", name, "->", got)
    sys.exit(f"違い {ng}" if ng else 0)


def rows_of(sc, m):
    rows = []
    for r in sc.to_dict("records"):
        w = abs(float(r["入る値段"]) - float(r["損切り"])); res, sp, at, why = first(m, r["入る時刻_utc"], r["向き"], float(r["入る値段"]), w)
        rows.append({"id": r["id"], "組": RH.MAIN_NAME, "先に得": res, "差_pips": sp, "損切り幅": round(100 * w, 3), "着いた時刻": at, "分からない理由": why})
    return pd.DataFrame(rows)


def main():
    d, argv = RH.place(sys.argv[1:])
    if d:      # 場面の表と 1 分足の両方が作り物の時だけ。本物の 1 分足は開かない
        sc = RH.read(d, "fake_main.csv"); m = RH.read(d, "fake_m1.csv.gz"); m["t"] = pd.to_datetime(m["t"])
        for c in m.columns.drop("t"): m[c] = m[c].astype(float)
        o = rows_of(sc, m); p = RH.out(d, "step_fq_first_fake.csv"); p.write_text(RH.MARK + "\n" + o.to_csv(index=False), encoding="utf-8")
        print("組", RH.MAIN_NAME, "の形", len(o), "回", o["先に得"].value_counts().to_dict(), p); return
    ap = argparse.ArgumentParser(); ap.add_argument("--試し", action="store_true", dest="t"); ap.add_argument("--許し", dest="p")
    a = ap.parse_args(argv)
    if a.t: return test()
    if a.p != PASSWORD: sys.exit("止まる: 本物の値動きは、王道を 1 回数えた後だけ。--許し の言葉が要る")
    if not (TAB / "ROYAL1_RESULT.json").exists(): sys.exit("止まる: 王道をまだ 1 回数えていない")
    sys.path.insert(0, str(ROOT / "scripts"))
    import study_gate
    study_gate.require(FOLDER.parent / "oudo1")
    BN.check_counted(TAB)
    out = TAB / "step_fq_first_real.csv"
    if out.exists(): sys.exit(f"止まる: もうある {out}")
    sc = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str); sc = sc[sc["組_合わせ"] == "主"]
    o = rows_of(sc, load()); o.to_csv(out, index=False, encoding="utf-8"); print("組", RH.MAIN_NAME, out, len(o))


if __name__ == "__main__":
    main()
