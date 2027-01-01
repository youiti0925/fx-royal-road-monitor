"""実験。観測専用 / READY通知不可 / 売買未使用。手順CZ の K24_sign(K24_fix は残す)。勝ち負けは計算しない。行は減らさない。
線の帯(0.25ATR と 1pip の広い方)に、抜けた足より後の足が届き、その足か後の入る時刻までに閉じた5分足で反転の兆しが出たら ○:
 (a) ひげで返された足(帯に届き、帯の外=入る側で閉じ、ひげ >= 実体の半分。K24_fix と同じ)
 (b) 入る向きの包み足 (c) 入る向きのパワームーブ(実体 ATR×2 以上) — (b)(c) は K40 の足の名前と同じ関数 missing_items/code/items.py candle()。
帯に届いたのにどれも無い → ×。帯に届いていない → K24_fix のまま。帯の外へ一度出たかは見ない(戻りは K43)。
python -B step_cz_k24s.py -> tables/step_cz_k24s.csv.gz"""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


Z = _load("czs_k24", HERE / "code/step_cz_k24.py"); K, np, pd = Z.K, Z.np, Z.pd
CD = _load("czs_items", HERE.parent / "missing_items/code/items.py")
KIND = dict(a="ひげで返された足", b="包み足", c="パワームーブ")


class Judge:
    def __init__(self):
        self.B = K.bars(K.V.minutes()); self.R = {r["id"]: r for r in K.inputs()}; self.fix = Z.patched(True, True)
        b = self.b5 = self.B["M5"]
        self.df = pd.DataFrame(dict(o=b["o"], h=b["h"], l=b["l"], c=b["c"], t=b["end"])); self.atr = CD.atr(self.df); self.memo = {}

    def candle(self, j):
        if j not in self.memo: self.memo[j] = CD.candle(self.df, j, self.atr)
        return self.memo[j]

    def line(self, y):
        if y["type"] == "4": return lambda j: float(y["line_px"])
        bb = self.B[y["tf"]]; flat = y["type"] in ("2", "3"); end = self.b5["end"]
        ln = K.V.Line(bb, y["a_t"], y["line_px"] if flat else y["a_px"], y["b_t"], y["line_px"] if flat else y["b_px"])
        return lambda j: float(ln.at(K.V.n_at(bb, end[j - 1])))

    def one(self, i, T_s):
        """-> dict(K24_sign, ...)。signs = [(5分足の番号, 種類)]"""
        r = self.R[i]; y = r["ev"]; b = self.b5; sg = 1 if y["side"] == "買い" else -1; T = np.datetime64(T_s, "ns")
        o = self.fix(self.B, dict(r, time=T_s)); line = self.line(y); n = K.V.n_at(b, T)
        atf = "M5" if y["type"] == "4" else y["tf"]
        w = max(0.25 * float(self.B[atf]["w"][K.V.n_at(self.B[atf], T) - 1]), 0.01)
        near = b["l"] if sg > 0 else b["h"]; c, op, end = b["c"], b["o"], b["end"]
        brk = int(np.searchsorted(end, np.datetime64(o["brk_t"][:16], "ns"), "left")) if o["brk_t"] else n
        touch = next((j for j in range(brk + 1, n) if b["l"][j] <= line(j) + w + 1e-9 and b["h"][j] >= line(j) - w - 1e-9), None)
        signs = []
        if touch is not None:
            for j in range(touch, n):
                wick = sg * ((min(op[j], c[j]) if sg > 0 else max(op[j], c[j])) - near[j]); body = abs(c[j] - op[j])
                if sg * (near[j] - line(j)) <= w + 1e-9 and sg * (c[j] - line(j)) > w + 1e-9 and wick > 1e-9 and wick >= 0.5 * body - 1e-9: signs.append((j, "a"))
                k = self.candle(j)
                if k["engulf"] == sg: signs.append((j, "b"))
                if k["colour"] == sg and k["body"] >= 2 - 1e-9: signs.append((j, "c"))
        ans = o["K24"] if touch is None else K.OK if signs else K.NG
        stamp = lambda j: str(end[j])[:16]
        return dict(K24_sign=ans, sign_t=stamp(signs[0][0]) if signs else "", sign_kind="・".join(KIND[x] for j, x in signs if j == signs[0][0]),
                    sign_kinds_all="・".join(sorted({KIND[x] for _j, x in signs})), sign_last_t=stamp(signs[-1][0]) if signs else "", sign_after_break_bars="" if not signs else signs[0][0] - brk, sign_touch_t="" if touch is None else stamp(touch),
                    sign_band_pips=round(100 * w, 2), _o=o, _signs=signs, _touch=touch, _brk=brk, _w=w, _line=line, _n=n)


def main():
    J = Judge()
    F = pd.read_csv(HERE / "tables/step_cz_k24.csv.gz", dtype=str, keep_default_na=False)
    rows = []
    for r in F.itertuples():
        o = J.one(r.id, r.time_used)
        rows.append(dict(id=r.id, K24_old=r.K24_old, K24_fix=r.K24_fix, time_used=r.time_used, time_kind=r.time_kind, **{k: v for k, v in o.items() if not k.startswith("_")}))
    X = pd.DataFrame(rows); X.to_csv(HERE / "tables/step_cz_k24s.csv.gz", index=False, compression=dict(method="gzip", mtime=0))
    m = pd.read_csv(HERE / "tables/step_cm_trades.csv.gz", comment="#", dtype=str, keep_default_na=False)
    m = m[m["形"] != "c"]; add = pd.read_csv(HERE / "tables/step_db_k23_ids.csv", dtype=str)
    for nm, ids in (("全部", set(X.id)), ("表の線の行", set(m.id)), ("主", set(m.id[m["数える組"] == "主"])), ("CYの追加55", set(add.id))):
        z = X[X.id.isin(ids)]; c = z[z.K24_fix != z.K24_sign]
        print(nm, len(z), "fix", z.K24_fix.value_counts().to_dict(), "sign", z.K24_sign.value_counts().to_dict(), "変わる", (c.K24_fix + "→" + c.K24_sign).value_counts().to_dict())
        print("   ○の最初の足の種類", z[z.K24_sign == K.OK].sign_kind.value_counts().to_dict())
    print(X.set_index("id").loc[["R0220", "X3056", "R2021", "X3231"]].T.to_string())


if __name__ == "__main__":
    main()
