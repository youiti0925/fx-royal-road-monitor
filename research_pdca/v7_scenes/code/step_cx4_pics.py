"""実験。観測専用 / READY通知不可 / 売買未使用。手順CX4: CX3 の絵の、古い決まり・古い値段の所を直した版。勝ち負け・後の足は出さない。
直した所: 入る値段・損切り・利確=step_cy_trades / K30・K47〜K50=step_dc3_cols(三角の K30 は step_cy_trades) / K56=scripts/picture_gate / K52・K57 の文=今の値段と step_dc_cols。
直していない所: 上に無い項目の ○× と文は CX3 と同じ(step_cm_trades)。K47・K49・K50 の内訳は答えだけで、理由の文は出さない。
python -B step_cx4_pics.py draw id ..   (絵は開いて確かめる分だけ描く)"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
from picture_gate import check, headline      # noqa: E402  倍率は必ずこの門で出す

# CX3 のプログラムを、名前と置き場だけ変えて読み込む
_src = (HERE / "code/step_cx3_pics.py").read_text(encoding="utf-8")
for _a, _b in (("CX3_{i}.png", "CX4_{i}.png"), ("f\"CX3 {i} ", "f\"CX4 {i} "), ("docs/research/v7_scenes/step_cx3", "docs/research/v7_scenes/step_cx4")):
    assert _src.count(_a) == 1, _a
    _src = _src.replace(_a, _b)
X = dict(__name__="cx4base", __file__=str(HERE / "code/step_cx3_pics.py"))
exec(compile(_src, X["__file__"], "exec"), X)
pd, OK, NG = X["pd"], X["OK"], X["NG"]
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False).set_index("id")
CY, C3, C1 = rd("step_cy_trades.csv.gz"), rd("step_dc3_cols.csv.gz"), rd("step_dc_cols.csv.gz")
PRICE = ("入る値段", "損切り", "利確")
EIGHT = ("上の足の向き", "ダウの形", "支え・抵抗", "型", "ローソク足", "指標", "ファンダ", "損切りの位置")
X["RULE"].update(
    K30="根拠の軸=型(はっきりした首の型か型の抜け)・役割が変わった線・戻り50%に届いた。2個以上で○",
    K48="8項目に×が1つでもあれば×。×が無く「分からない」が1つでもあれば分からない(○にしない)。どちらも無ければ○",
    K57="利確が1時間足以上の山谷か1円のキリ番なら○。1時間足の小さい山谷だけは×")


def sign(i):
    return 1 if CY.at[i, "向き"] == "買い" else -1


def fixed(i):
    """項目 -> 直した答え。"""
    e, s, t = (float(CY.at[i, k]) for k in PRICE); z = C3.loc[i]
    a = dict(K30=z.K30_fix or CY.at[i, "K30"], K47=z.K47, K48=z.K48_fix, K49=z.K49, K50=z.K50, K56=OK if check(sign(i), e, s, t)[0] else NG, K57=C1.at[i, "K57_fix"])
    return a


_reasons = X["RS"].reasons


def reasons(i):
    row, v, e, q = _reasons(i)
    row, e = row.copy(), dict(e)
    for k in PRICE: row[k] = e[k] = CY.at[i, k]
    for k, a in fixed(i).items(): row[k] = a
    return row, v, e, q


X["RS"].reasons = reasons


def texts(i, row, v, e, q, ref, d, sg):
    t = {}
    z = C3.loc[i]; c1 = C1.loc[i]; px, st, tp = (float(CY.at[i, k]) for k in PRICE)
    for k in X["ITEMS"]: t[k] = q.get(k, "")
    t["K29"] = X["k29_text"](i, ref) if i in ref["bz"].index else "三角の行: 元の表に内訳の文が無い"
    for k in ("K40", "K41", "K44", "K45"): t[k] = q[k]
    if i in ref["ba"].index: t["K53"] = X["k53_text"](row, ref, i)
    t["K30"] = (f"型={z.K30_型} / 役割が変わった線={z.K30_役割} / 戻り50%到達={z.K30_戻り50} → {z.K30_n}個" if CY.at[i, "形"] != "c"
                else "三角の行: 内訳の表は作り直していない")
    t["K47"] = " ".join(f"{k}{z['K47_' + k]}" for k in EIGHT)
    t["K48"] = f"×の項目: {z['違う項目'].replace('|', '、') or 'なし'} / 分からない: {z['分からない項目'].replace('|', '、') or 'なし'}"
    t["K49"] = " ".join(f"{c[4:]}{z[c]}" for c in C3.columns if c.startswith("K49_"))
    t["K50"] = " ".join(f"問{c[4]}{z[c]}" for c in C3.columns if c.startswith("K50_"))
    t["K52"] = f"損切り {st} と利確 {tp}。山谷の確定 {c1['損切りの山谷が確定した時刻']}・壁の確定 {c1['利確の壁が確定した時刻']}(UTC)"
    t["K56"] = headline(sign(i), px, st, tp)
    t["K57"] = f"利確 {tp} の壁: {c1['利確の壁の種類']} / 値幅測定 {c1['値幅測定の値段'] or '型が無い'}"
    return X["jst"]({k: t[k] for k in X["ITEMS"] if not k == "K52"}, row) | {"K52": t["K52"]}


X["texts"] = texts

if __name__ == "__main__":
    assert sys.argv[1] == "draw" and sys.argv[2:], "python -B step_cx4_pics.py draw id .."
    assert not set(sys.argv[2:]) & X["last20"]()
    for i in sys.argv[2:]:
        if X["draw"](i) < 0: print("右の文が下にはみ出した", i)
