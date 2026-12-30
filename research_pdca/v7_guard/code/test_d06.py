"""実験。観測専用 / READY通知不可 / 売買未使用。D06(K05)の作り物の試験。python -B test_d06.py"""
import sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import d05_06 as g                                           # noqa: E402

T = pd.Timestamp("2022-11-10 12:00")
IV = pd.DataFrame(dict(date=[]))


def w(*rows):
    """(番号, T の何時間前に終わったか / None=時刻不明, 文)"""
    return pd.DataFrame([dict(event_id=i, speaker="作り物", quote_ja=q, stop=pd.NaT if h is None else T - pd.Timedelta(hours=h),
                              date_local=str((T - pd.Timedelta(hours=h or 3)).date()), time_local=None, title="作り物") for i, h, q in rows])


CASES = [
    ("段階が上がる", w(("a", 48, "注視する"), ("b", 2, "憂慮している")), "買い", 140, dict(stage_change="上がった", k05="○", stage_prev="1 注視", stage_24h="2 憂慮")),
    ("段階が下がる", w(("a", 48, "断固たる措置"), ("b", 2, "注視する")), "買い", 140, dict(stage_change="下がった", k05="○")),
    ("同じ", w(("a", 48, "注視する"), ("b", 2, "注視する")), "買い", 140, dict(stage_change="同じ")),
    ("順の言葉なし", w(("a", 48, "注視する"), ("b", 2, "急速な変動は望ましくない")), "買い", 140, dict(stage_change="比べられない", stage_24h="順の言葉なし")),
    ("3段目", w(("a", 2, "過度な変動は望ましくない")), "買い", 140, dict(stage_24h="3 過度な変動は望ましくない")),
    ("ちょうど24時間は中", w(("a", 24, "断固たる措置")), "買い", 140, dict(k05="×", stage_24h="4 断固たる措置")),
    ("24時間と1分は外", w(("a", 24 + 1 / 60, "断固たる措置")), "買い", 140, dict(k05="○", strong_24h="なし")),
    ("まだ終わっていない会見は使わない", w(("a", -1, "スタンバイ")), "買い", 140, dict(k05="○", latest_id="")),
    ("時刻不明に強い言葉", w(("a", 48, "注視する"), ("u", None, "断固として")), "買い", 140, dict(k05="分からない", stage_change="比べられない")),
    ("時刻不明に強い言葉なし", w(("a", 48, "注視する"), ("u", None, "注視する"), ("b", 2, "憂慮")), "買い", 140, dict(k05="○", stage_change="比べられない")),
    ("158円ちょうど", w(("a", 2, "注視する")), "買い", 158.0, dict(k05="×", band="158円以上")),
    ("158円の手前", w(("a", 2, "注視する")), "買い", 157.999, dict(k05="○")),
    ("最後の退避勧告", w(("a", 2, "最後の退避勧告だ")), "買い", 140, dict(k05="×", stage_24h="7 最後の退避勧告")),
    ("売りは強い言葉でも○", w(("a", 2, "スタンバイ")), "売り", 160, dict(k05="○")),
]


def main():
    res = []
    for name, data, side, price, want in CASES:
        got = g.d06(T, side, price, data, IV)
        ok = all(got[k] == v for k, v in want.items()) and got["k05_why"].endswith(g.TAIL)
        res.append(ok); print("PASS" if ok else "FAIL", name, "" if ok else {k: got[k] for k in want})
    got = g.d06(pd.Timestamp("2022-09-01 07:10"), "買い", 140, w(("a", 2, "注視する")).assign(stop=pd.NaT, date_local=None), IV)
    ok = got["k05"] == "分からない"; res.append(ok); print("PASS" if ok else "FAIL", "記録の期間の外は分からない")
    print(f"{sum(res)}/{len(res)} PASS")
    return all(res)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
