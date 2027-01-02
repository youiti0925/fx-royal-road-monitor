"""実験。観測専用 / 売買未使用。理由の文だけを直す(K06・K01・K47 のファンダ)。○×・数の列は 1 行も変えない。勝ち負けは読まない。
読む: tables/step_tr2_k06k01.csv.gz、入る時刻より前の足、日ごとの値 / 書く: tables/step_tr4_k06k01.csv.gz
python -B step_tr4_reason.py 控え置き場"""
import gzip, importlib.util, pickle, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H / "code"))
import numpy as np
import pandas as pd
import step_tr_k06k01 as TR          # 足の切り方・測り方・日ごとの値の読み方は答えを作った物を呼ぶ(run は呼ばない)

TAB = H / "tables"
OLD_F, NEW_F = "金利差・中銀:", "ファンダ 4 つ(金利差・中銀・通貨の強さ・リスク):"
TOO_FAR = "取引のある24本の窓の中に、足のデータが無い長い穴がある"


def window(mm, t, H1, H4, T):
    """TR.traded24 と同じ 24 本と普段の値幅。足の始まりの時刻も返す。"""
    n = TR.n_at(H1, T); hour = T.astype("datetime64[h]").astype("datetime64[ns]")
    i, j = int(np.searchsorted(t, hour)), int(np.searchsorted(t, T)); forming = int(j > i)
    a = n - (24 - forming)
    x = {k: H1[k][a:n] for k in "ohlc"}; start = list(H1["end"][a:n] - np.timedelta64(1, "h"))
    if forming:
        add = dict(o=mm["o"][i], h=mm["h"][i:j].max(), l=mm["l"][i:j].min(), c=mm["c"][j - 1])
        x = {k: np.append(x[k], add[k]) for k in "ohlc"}; start.append(hour)
    assert len(x["h"]) == 24
    return x, start, float(H4["w"][TR.n_at(H4, H1["end"][a - 1]) - 1])


def k06_text(x, start, A, r, buy, ans):
    o, h, l, c = (x[k] for k in "ohlc")
    df = np.maximum.accumulate(h) - l; ri = h - np.minimum.accumulate(l)
    jf, jr = int(df.argmax()), int(ri.argmax()); i_f, i_r = int(h[:jf + 1].argmax()), int(l[:jr + 1].argmin())
    at = lambda k: pd.Timestamp(start[k]).strftime("%m/%d %H:00")

    def move(word, a, b, v, mult):
        where = f"{at(a)} の 1 本の中" if a == b else f"{at(a)} の足→{at(b)} の足"
        return f"いちばん大きい{word} {100 * v:.1f}pips({mult:.2f}本分、{where})"
    up = move("上げ", i_r, jr, ri[jr], r["rise"]); down = move("下げ", i_f, jf, df[jf], r["fall"])
    one = jf == jr == i_f == i_r
    if one: order = f"上げも下げも同じ 1 本({at(jf)} の足)の値幅で、足の中の順は分からない(足は{'陰線' if c[jf] < o[jf] else '陽線か同値'})。{up}。{down}"
    elif jf <= i_r and not (jf == i_r and (i_f == jf or i_r == jr)): order = f"先に下げ、その後に上げ。{down} → {up}"
    elif jr <= i_f and not (jr == i_f and (i_f == jf or i_r == jr)): order = f"先に上げ、その後に下げ。{up} → {down}"
    else: order = f"上げと下げが重なる(または同じ足の中で順が分からない)ので、どちらが先かは言えない。{up}。{down}"
    big_f, big_r = df[jf] >= 3 * A, ri[jr] >= 3 * A
    later = bool(big_f and jf > jr)
    if r["state"] == "急落": end = "急落の印(下げが3本分以上で、上げより大きいか同じ" + (")" if not one else "。同じ 1 本で陰線)") + " → 買いも売りも ×"
    elif r["state"] == "なし": end = "上げも下げも3本分未満で印は無い → ○"
    else:
        tail = ("下げの底が上げの頂より後(上げの後の3本分以上の下げ)" if later else
                "下げは3本分以上だが、底は上げの頂より後ではない" if big_f else "下げは3本分未満")
        end = f"急騰の印。{tail} → " + ("買いは ×" if later and buy else "この×は買いだけの決まりなので売りは ○" if later else "○")
    assert (r["state"] == "なし") == (not big_f and not big_r)
    head = f"取引のある24本の1時間足(閉じた{r['closed']}本+作りかけ{r['forming']}本、時刻は足の始まり UTC、4時間足の普段の値幅{r['pips']}pips、3本分以上で印)。"
    return head + order + "。", end


def check(tab):
    """全行で、理由の文の結びが答えの列と同じか。違えば止まる。"""
    bad = []
    for q in tab.to_dict("records"):
        if not q["K06_理由"].split("→")[-1].strip().endswith(q["K06_新"]): bad.append((q["id"], "K06", q["K06_新"]))
        s, g, b = q["K01_理由"], int(q["K01_味方の数"]), int(q["K01_逆の数"])
        if (s.count("→ 入る向きに味方"), s.count("→ 入る向きに逆")) != (g, b) or f"。味方{g}・逆{b} → {q['K01_新']}(" not in s or q["K01_新"] != TR.k01_answer(g, b):
            bad.append((q["id"], "K01", q["K01_新"]))
    if bad: raise SystemExit(f"理由の文と答えが違う {len(bad)}件 {bad[:5]}")


def k01_text(CK, T, sg, D, limit_cur):
    """答えを作った関数(CK.k01、決め22の絞り)の同じ値から文を作る。S&P500 は向きだけ。"""
    day = CK.ny_date(T)
    parts = CK.k01(T, sg, dict(D, cur=limit_cur[limit_cur.usable_from <= day]))[1]
    lines, g, b = [], 0, 0
    for s, long in TR.SHORT:
        v, text = parts[long]
        if long == "リスクの向き" and v is not None:
            d = D["spx"][D["spx"].index < day].index[-1]
            text = (f"目安 S&P500の20日の向き={'上げ' if v > 0 else '下げ' if v < 0 else '横ばい'}({d:%m/%d}まで)="
                    f"{'リスクオン' if v > 0 else 'リスクオフ' if v < 0 else '中立'}(上げ=円安と見る)")
        w = "" if v is None else CK.side_word(sg, v)
        g += w == "味方"; b += w == "逆"
        lines.append(f"{long}: {text}" + ("" if v is None else f" → 入る向きに{w}"))
    ans = TR.k01_answer(g, b)
    return (" / ".join(lines) + f"。味方{g}・逆{b} → {ans}(味方が逆より多い時だけ ○)。集めていない: ドル指数(DXY)・{CK.NOT_COLLECTED}"), g, b, ans


def main(work):
    work.mkdir(parents=True, exist_ok=True)
    if not (work / "bars.pkl").exists(): TR.bars(work)
    m, H1, H4 = pickle.loads((work / "bars.pkl").read_bytes()); assert m.t.max() < TR.LIMIT
    t = m.t.values.astype("datetime64[ns]"); mm = {k: m[k].values for k in "ohlc"}
    CK = TR.load("tr4_checks", H.parent / "v7_checks/code/checks.py"); D = CK.load_daily()
    cur = D["cur"][D["cur"].date < TR.LIMIT]
    src = gzip.decompress((TAB / "step_tr2_k06k01.csv.gz").read_bytes()).decode("utf-8")
    head = "".join(l + "\n" for l in src.split("\n") if l.startswith("#"))
    old = pd.read_csv(TAB / "step_tr2_k06k01.csv.gz", comment="#", dtype=str, keep_default_na=False)
    new = old.copy()
    for n, q in old.iterrows():
        T = pd.Timestamp(q["入る時刻_utc"]); T64 = np.datetime64(T, "ns"); buy = q["向き"] == "買い"
        # K06
        r = TR.traded24(mm, t, H1, H4, T64)
        x, start, A = window(mm, t, H1, H4, T64)
        for k, col in (("fall", "K06_下げATR"), ("rise", "K06_上げATR"), ("pips", "K06_ATRpips")): assert float(q[col]) == r[k], (q.id, k)
        assert r["state"] == q["K06_印"] and str(r["first"])[:16] == q["K06_窓の始まり"], q.id
        facts, end = k06_text(x, start, A, r, buy, TR.k06_answer(r, buy))
        if q["K06_理由"].startswith(TOO_FAR):
            assert q["K06_新"] == "分からない"
            gap = q["K06_理由"].split("穴をまたいだ数字は ")[0]
            why = f"{gap}参考(答えには使わない。穴をまたいで計算した数字): {facts}→ 測れないので 分からない"
        else:
            assert q["K06_新"] == TR.k06_answer(r, buy), q.id
            why = facts + end
        new.at[n, "K06_理由"] = why
        # K01
        text, g, b, ans = k01_text(CK, T, 1 if buy else -1, D, cur)
        assert (g, b, ans) == (int(q["K01_味方の数"]), int(q["K01_逆の数"]), q["K01_新"]), (q.id, g, b, ans)
        assert (text.count("→ 入る向きに味方"), text.count("→ 入る向きに逆")) == (g, b), q.id
        new.at[n, "K01_理由"] = text
        # K47 のファンダを書いている文
        for c in ("K47_ファンダ_理由", "K47_理由", "K48_理由"):
            new.at[n, c] = q[c].replace(OLD_F, NEW_F)
    assert list(new.columns) == list(old.columns) and len(new) == len(old)
    same = [c for c in old.columns if not c.endswith("理由")]
    assert (new[same] == old[same]).all().all()
    check(new)
    out = head + "# 理由の文だけを直した版(step_tr4_reason.py)。理由でない列は step_tr2_k06k01 と同じ\n" + new.to_csv(index=False)
    (TAB / "step_tr4_k06k01.csv.gz").write_bytes(gzip.compress(out.encode("utf-8"), mtime=0))
    back = pd.read_csv(TAB / "step_tr4_k06k01.csv.gz", comment="#", dtype=str, keep_default_na=False)
    check(back)
    print("行", len(back), "理由でない列", len(same), "違うマス", int((back[same] != old[same]).sum().sum()))
    print("変えた行", {c: int((back[c] != old[c]).sum()) for c in old.columns if c.endswith("理由")})
    print("古い語の残り", sum(int(back[c].str.contains(OLD_F, regex=False).sum() + back[c].str.contains("急落の後ではない", regex=False).sum()) for c in back.columns))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
