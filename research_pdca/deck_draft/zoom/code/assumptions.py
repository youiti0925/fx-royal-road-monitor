"""決まりの一覧(根拠つき)と、値を変えた時の回数(tables/sensitivity.csv、主の足の組、①②合わせて)を tables/assumptions.csv に書く。"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import pandas as pd

T = Path(__file__).resolve().parents[1] / "tables"
# (名前, 値, 根拠の種類, 根拠, 感度の列名)
ROWS = [
    ("上の足の山谷(左右の本数)", "5", "所有者", "M166", "kd"),
    ("向き: 押し安値・戻り高値を終値で割るまで同じ", "-", "所有者+スライド6", "M166 / ここを下抜けるまで、上昇トレンドは継続する", ""),
    ("足の組(主)", "H4>M15, H1>M15", "資料", "スライド17(4時間足と15分足)、スライド5(1時間足と15分足)", ""),
    ("足の組(小さい版)", "H1>M5, M15>M1, M15>M5, M5>M1", "AIの仮定", "M171は「足を下げる」まで。組の選びはAI(同じくらいの比)", ""),
    ("型の山谷(左右の本数)", "3", "AIの仮定", "今の作り(small_wave A19)の値。M170の絵の型の探し方と同じかは未確認。スライドに数はない", "kp"),
    ("二番底の2つの底の差(ATR倍)", "0.5", "資料(CORE K34)", "about 0.5 ATR", "tol"),
    ("逆三尊の頭が両肩より低い幅(ATR倍)", "0.5", "AIの仮定", "スライド8の絵は頭が肩よりはっきり高い(売り)。数はない", "head"),
    ("抜け: 線の先ATR倍で終値", "0.3", "資料(CORE K28)", "ATR x0.3 or more", "margin"),
    ("抜け: 次の足が同じ向きに続いてから入る", "1(する)", "資料(CORE K28)", "next candle continuing。スライド8の絵は抜けの所", "nextbar"),
    ("左の底は押しの高値の上の足から何本後", "1", "AIの仮定", "スライド17の絵は上の足で押しが見える。本数はない", "gap"),
    ("型に押しの一番安い所が入る", "1(する)", "AIの仮定", "スライド17「下位足の反転ポイント」の読み", "atlow"),
    ("後の底・右肩も左右3本の谷", "1(する)", "AIの仮定", "型の点を全部同じ山谷の決め方にした。1本の小さな凹みを右肩にしないため", "rswing"),
    ("首の線を伸ばす長さ(型の幅の倍)・戻りを待つ長さ", "1", "AIの仮定", "資料にない。1e9は無制限", "ext"),
    ("押しの始まりの高値", "swing", "AIの仮定", "上の足で最後に決まった山から後の最高値(swing)。trend=上向きになってからの最高値", "top"),
    ("損切り: 型の端の外(ATR倍)", "0.5", "所有者+スライド19", "M164 / 右肩の山の少し上", "buf"),
    ("戻り: 先に首から離れる幅(ATR倍)", "0.3", "AIの仮定", "CORE K43の深さ0.3を使った読み", "away"),
    ("戻り: 首に戻ったとみなす幅(ATR倍)", "0.3", "AIの仮定", "スライド8の②は線の少し手前に描いてある。数はない", "touch"),
    ("近い反対側の山を探す上の足の本数", "100", "AIの仮定", "CORE K57 nearest。本数はない", "near"),
    ("利確A: 首の線(抜けの所)から型の高さ", "-", "スライド8の絵", "頭から首の括弧と、首から利確の括弧が同じくらい(二番底に当てるのはAI)", ""),
    ("利確B: 入る値段より上で一番近い上の足の山(直近の高値を含む)", "-", "資料(CORE K57)", "nearest major opposite support/resistance。所有者M162は「直近の」なので参考列も出す", ""),
    ("1:2以上", "2.0", "スライド8・19 / CORE K56", "必ず1:2以上を目指す", ""),
    ("ATR", "14本 Wilder、入る足", "資料(本数)+AI(ならし方・足)", "CORE K42等の単位", ""),
    ("足の区切り・値段", "H4はニューヨーク17時区切り、bid、FXCM、UTC", "AIの仮定", "-", ""),
    ("旗・三角の形", "山2谷2、平行の幅の比0.7〜1.3、水平はATR0.5以内", "AIの仮定", "スライド7の絵。数はない(感度は未確認)", ""),
    ("同じ足に型が2つ", "逆三尊を先に1件", "AIの仮定", "-", ""),
    ("大きい波の始まり(戻りの記録だけ)", "上の足250本の最安値", "AIの仮定", "今の作りの値。フィボは条件にしない", ""),
    ("数え始め", "2022-01-07", "AIの仮定", "最初の1週は助走", ""),
]


def main():
    s = pd.read_csv(T / "sensitivity.csv")
    out = []
    for name, value, kind, why, key in ROWS:
        row = dict(rule=name, value=value, basis_kind=kind, basis=why, param=key)
        for gate, tag in (("型がそろった全部", "all"), ("1:2以上(AかB)", "rr2")):
            x = s[(s.param == key) & (s.gate == gate)] if key else s.iloc[:0]
            row[f"counts_{tag}"] = " / ".join(f"{r.value:g}→{r.entries}件({r.opportunities}機会)" if isinstance(r.value, float)
                                              else f"{r.value}→{r.entries}件({r.opportunities}機会)" for r in x.itertuples())
            b = s[(s.param == "基準") & (s.gate == gate)].iloc[0]
            row[f"base_{tag}"] = f"{b.entries}件({b.opportunities}機会)"
        out.append(row)
    pd.DataFrame(out).to_csv(T / "assumptions.csv", index=False)


if __name__ == "__main__":
    main()
