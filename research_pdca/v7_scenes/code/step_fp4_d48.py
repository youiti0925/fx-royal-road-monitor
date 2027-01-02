"""実験。観測専用 / READY通知不可 / 売買未使用。手順FP4(D48):K24○・K40○ で反転の足が違う行に、2 つの項目の本当の選び方(決め 71)から理由を書く。
K24 = 帯に戻ってから一番初めに返した 5 分足。K40 = 根拠の帯に触れた、今も生きている一番新しい足(5 分足か 15 分足)。
読むのは SW.WK(K24)・SW.GB(K40)・SW.FR(戻りの始まり)と、K24 の足を K40 の部品に通した step_fp4_k40part(先に python3 -B code/step_fp4_k40part.py)。step_fp2 の D48 の列は使わない。勝ち負けは読まない。
どの種類にも入らない行・元の表の文と時刻が合わない行があれば、id を出して止まる(表は書かない)。python3 -B code/step_fp4_d48.py"""
import gzip, importlib.util, re, sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"; OUT = TAB / "step_fp4_d48.csv.gz"


def L(n):
    s = importlib.util.spec_from_file_location("fp4_" + n, H / "code" / f"{n}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


SW, MK = L("step_ck_swap"), L("step_marks")
rd = lambda n: pd.read_csv(TAB / f"{n}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
WK_C = ["K24", "K24_時刻", "K24_足", "K24_理由"]
GB_C = ["K40_新", "K40_足の時刻", "K40_足の分足", "K40_足の種類", "K40_帯の名前", "K40_帯_下", "K40_帯_上"]
FR_C = ["戻りの始まり"]
utc = lambda t: pd.Timestamp(t[:16])
jst = lambda t: (utc(t) + pd.Timedelta(hours=9)).strftime("%m-%d %H:%M")
WHY = {
    "K40が後・5分足": "K24 は最初の足で決まるので、後から出た足には替えない。K40 の足はそれより後に出た足",
    "K40が後・15分足がK24の足を含む": "K24 は 5 分足だけを見る。K40 は 15 分足も見る。K40 の 15 分足は K24 の 5 分足を中に含み、後で閉じた(同じ動きを 2 つの足の長さで読んでいる)",
    "K40が後・後の15分足": "K24 は 5 分足だけを見て、最初の足で決まる。K40 は 15 分足も見る。K40 の足は K24 の足より後の別の 15 分足",
    "K40が前": "K24 の足の方が新しいが、K40 の条件に入らないので K40 は取らない。K24 は帯へ戻った後の足を見るので、その足が根拠の帯に触れていなくてもよい",
}


def kind(k24, k40, tf):
    """-> 種類の名前。当てはまらなければ None。時刻は足が閉じた時(UTC)。"""
    a, b = utc(k24), utc(k40)
    if a == b or tf not in ("5分足", "15分足"): return None
    if b < a: return "K40が前"
    if tf == "5分足": return "K40が後・5分足"
    return "K40が後・15分足がK24の足を含む" if a > b - pd.Timedelta(minutes=15) else "K40が後・後の15分足"


def row(w, g, f):
    """-> (種類, K24 の文, K40 の文) または (None, 困った事, '')"""
    t24, t40, st = w["K24_時刻"], g["K40_足の時刻"], f["戻りの始まり"]
    if not (t24 and t40 and st): return None, "時刻が空", ""
    if utc(t24) < utc(st): return None, "K24 の足が戻りの始まりより前", ""
    said = re.search(r"(\d\d:\d\d) の[^。]*?で返した", w["K24_理由"]); band = re.search(r"帯\(±([\d.]+) pips\)", w["K24_理由"])
    if not said or said[1] != jst(t24)[6:] or not band: return None, "K24 の理由の文と時刻が合わない", ""
    k = kind(t24, t40, g["K40_足の分足"])
    if k is None: return None, "どの種類にも入らない", ""
    a = f"5分足 {jst(t24)} の{w['K24_足']}。戻りの始まり {jst(st)} から後で、場面の線の帯(±{band[1]} pips)へ戻ってから一番初めに返した足だから"
    b = (f"{g['K40_足の分足']} {jst(t40)} の{g['K40_足の種類']}。{g['K40_帯の名前']}({float(g['K40_帯_下']):.3f}〜{float(g['K40_帯_上']):.3f})に触れた、"
         "今も生きている一番新しい反転の足だから")
    return k, a, b


def said40(k, part):
    """K24 の足を K40 の部品に通した結果の 1 文。"""
    if part["K40_に合う"] == "○":
        if k == "K40が前": raise SystemExit("K24 の足の方が新しく K40 の条件にも合うのに K40 が取っていない(調べる)")
        return "K24 の足も K40 の条件に合っていたので、K40 は新しい方を取った"
    return f"K24 の足は K40 の条件に合わない:{part['文']}"


def build(W, G, F, Q):
    m = (W.K24 == "○") & (G.K40_新.reindex(W.index) == "○") & (W.K24_時刻.str[:16] != G.K40_足の時刻.reindex(W.index).str[:16])
    out, bad = [], []
    for i in W.index[m]:
        k, a, b = row(W.loc[i], G.loc[i], F.loc[i])
        if k is None: bad.append((i, a)); continue
        if i not in Q.index or Q.at[i, "K24_時刻"] != W.at[i, "K24_時刻"][:16]: bad.append((i, "K40 の部品に通した表が古い")); continue
        q = said40(k, Q.loc[i])
        out.append(dict(id=i, D48_型=k, D48_K24=a, D48_K40=b, D48_なぜ別=WHY[k], D48_K24の足はK40に合う=Q.at[i, "K40_に合う"], D48_K24の足とK40の条件=q,
                        D48_理由=f"K24 は{a}。K40 は{b}。別の足になるのは、選び方も違うから:{WHY[k]}。{q}(時刻は日本時間、足が閉じた時)"))
    return pd.DataFrame(out), bad


def main():
    X, bad = build(rd(SW.WK), rd(SW.GB), rd(SW.FR), rd("step_fp4_k40part"))
    if bad: raise SystemExit("理由を書けない行(表は書かない): " + " ".join(f"{i}({w})" for i, w in bad))
    head = MK.write_head(TAB, [(SW.WK, WK_C), (SW.GB, GB_C), (SW.FR, FR_C), ("step_fp4_k40part", ["K24_時刻", "K40_に合う", "文"])]) + "\n# 実験・観測専用。勝ち負けは読んでいない。手順FP4(D48)。作り方 code/step_fp4_d48.py\n"
    OUT.write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    print(len(X), "行"); print(X.D48_型.value_counts().to_dict()); print("K24 の足が K40 に合わない", X.D48_型[X.D48_K24の足はK40に合う == "×"].value_counts().to_dict())
    M = rd("step_dw7_main"); print("主", X.D48_型[M.組_合わせ.reindex(X.id).values == "主"].value_counts().to_dict())


if __name__ == "__main__":
    main()
