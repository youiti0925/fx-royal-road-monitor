"""実験。観測専用 / READY通知不可 / 売買未使用。手順 RV: 場面の線と「入る前の札」(code/step_bp_cards.py)を、今の主の表(step_dw7_main)の損切り・利確・入る時刻で作る。
札は入る時刻より前の 1 分足だけで描く(step_bp_cards の決まり)。"""
import sys
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
import step_rv_tables as R

P = R.load_module("rv_cards", R.FOLDER / "code/step_bp_cards.py")


class Scenes:
    def __init__(self, ids, fake):
        self.main = R.main_rows(); base = [i.removesuffix("_cf") for i in ids]
        self.D = P.Data(base, [R.items_path(fake)])
        assert str(self.D.m["t"].max()) < "2024-02-01"
        for i in ids:
            if i.endswith("_cf"): self.D.items[i.removesuffix("_cf")] = self.D.items.get(i, self.D.items.get(i.removesuffix("_cf"), {}))

    def scene(self, i):
        r = self.main.loc[i]; base = i.removesuffix("_cf"); bl = base.startswith("BL")
        sc = (P.scene_bl(self.D, base, "c") if bl else P.scene_bj(self.D, base, "e2"))
        Te, E = P.NS(r["入る時刻_utc"]), float(r["入る値段"])
        assert bl or sc["Te"] == Te, (i, "札の入る時刻が主の表と違う", sc["Te"], Te)
        sg = 1 if r["向き"] == "買い" else -1; assert bl or sg == sc["sg"], (i, "向きが違う")      # 三角は、確かめで向きが逆になる回がある(今の向きは主の表)
        sc["sg"] = sg
        sc.update(Te=Te, E=E, stop=float(r["損切り"]), tp=float(r["利確"]), t7=None, stop2=None, other_entry=None)
        ln = sc["lines"][(0 if sg > 0 else 1) if bl else 0]; sc["main_line"] = ln
        if bl: sc["dist"] = round(100 * sg * (E - ln["at"](Te, Te)), 1)
        return sc

    def line(self, i):
        ln = self.scene(i)["main_line"]
        return lambda t: ln["at"](P.NS(t), P.NS(t))

    def card(self, no, i):
        """入る前の札(1000×760)。step_bp_cards.card と同じ描き方で、場面の中身だけ差し替える。"""
        base = i.removesuffix("_cf"); sc = self.scene(i)
        keep = (P.scene_bl, P.scene_bj)
        P.scene_bl = P.scene_bj = lambda D, sid, entry: sc
        try:
            im = P.card(self.D, no, base, "c" if base.startswith("BL") else "e2")
        finally:
            P.scene_bl, P.scene_bj = keep
        if i.endswith("_cf"):      # 三角の今の入り方は「確かめの足の後」。札の見出しの「入り方」を書き直す
            g = P.ImageDraw.Draw(im); g.rectangle([0, 0, P.W - 1, 31], fill=(255, 255, 255))
            g.text((6, 3), str(no), font=P.F[26], fill=P.BLACK)
            side, col = ("▲買い", P.BLUE) if sc["sg"] > 0 else ("▼売り", P.SELL)
            g.text((40, 3), side, font=P.F[26], fill=col)
            g.text((140, 8), f"{sc['title']}  入り方 抜けた後、確かめの足の次  {P.jst(sc['Te'], '%Y-%m-%d %H:%M')}(日本時間) {i}", font=P.F[16], fill=P.BLACK)
        return im
