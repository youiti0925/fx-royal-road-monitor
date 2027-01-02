"""作った本人の目視の記録(1枚ずつ原寸で開いた)。ついでに、入る値が帯の外にある件数を数える(結果は見ない)。"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "round36"
OK, Q, NG = "まとも", "あやしい", "おかしい"
J = {}
def put(names, v, why):
    for n in names.split():
        assert n not in J, n
        J[n] = (v, why)

put("a001 a004 a005 a006 a007 a028 a032 a035 a036 a040", OK, "波・形・入る所がつながって見える")
put("a002 a011 a015 a016 a017 a023 a038", OK, "波・形・入る所がつながって見える")
put("a003", Q, "損切りが5pipsで近すぎる")
put("a008", Q, "戻りが線の内側まで入っている")
put("a009", Q, "波の端が古く、その後は大きな横ばい")
put("a010", Q, "急落の直後で、今の値は帯の外")
put("a012", Q, "同じ値が続く足があり、損切り6pips")
put("a013 a014", Q, "波の大部分が大きな横ばい")
put("a018 a029 a041", Q, "急な動きの途中や小さい形")
put("a021", Q, "波の途中に大きな下げがある")
put("a024", Q, "戻りが三角の先の狭い所")
put("a025 a026", Q, "今の値が帯より端に近い")
put("a027 a030 a031 a037", Q, "波が横ばいになっている")
put("a039", Q, "線を何度もまたいでいる")
put("a019 a020", NG, "波の始まりが長いヒゲ1本")
put("a022 a034", NG, "値が波の端の近くまで戻りきった後に入っている")
put("b004 b005 b007 b008 b011 b012 b016 b021 b027 b030 b035 b036 b040 b043 b046 b048 b052", OK, "波・形・入る所がつながって見える")
put("b002 b015", Q, "損切りが3〜4pipsで近すぎる")
put("b018 b019 b032", Q, "今の値が帯より端に近い")
put("b023 b024 b025 b037", Q, "波が横ばいになっている")
put("b029 b051", Q, "形が小さく読みにくい")
put("b045", Q, "損切り4pips")
put("b049", Q, "今の値が帯の外で、波も横ばい")

p = pd.read_csv(OUT / "pictures.csv", encoding="utf-8-sig")
names = [f[:-5] for f in p.picture]
assert sorted(names) == sorted(J), (set(names) ^ set(J))
e = pd.DataFrame([dict(picture=n + ".webp", set=n[0], judge=J[n][0], reason=J[n][1]) for n in names])
e.to_csv(OUT / "eye_check.csv", index=False, encoding="utf-8-sig")
print(e.groupby(["set", "judge"]).size())

# 入る値の戻り率(端から何割戻った所か)。帯 38.2〜61.8 の外にある件数
for n in ("main_m5_4hsame", "main_m5_4hnotopp", "main_m1_4hsame", "main_m1_4hnotopp"):
    d = pd.read_csv(OUT / f"scenes_{n}.csv", encoding="utf-8-sig")
    f = (d.wave_end - d.entry) / (d.wave_end - d.wave_start)
    print(n, len(d), "below38", int((f < 0.382).sum()), "below23.6", int((f < 0.236).sum()), "above61.8", int((f > 0.618).sum()), "stop<=5", int((d.stop_pips <= 5).sum()))
