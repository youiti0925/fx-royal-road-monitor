"""実験。観測専用 / 売買未使用。手順IT3(決め 44): K49 の平均線の軸(列 平均線)と K50 の問4 を決め 42 と同じにする。
平均線の並び(20本と75本の上下と10本の傾き。ボリンジャーが狭くても見る)が入る向きと逆なら ×。逆でなければ今の答えのまま。
勝ち負けは読まない。入る時刻より後の足は使わない。python -B step_it3.py [出力先フォルダ]。表 step_it2_cols の列はそのまま写す。"""
import gzip, importlib.util, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
sys.path[:0] = [str(HERE / "code"), str(HERE.parent / "v7_reading/code")]


def main():
    import pandas as pd
    import step_it2 as T2, step_ck_join3 as J, step_marks as SM
    sp = importlib.util.spec_from_file_location("mi", HERE.parent / "missing_items/code/items.py"); MI = importlib.util.module_from_spec(sp); sys.modules["mi"] = MI; sp.loader.exec_module(MI)
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else TAB
    rd = lambda n: pd.read_csv(TAB / f"{n}.csv.gz", comment="#", dtype=str, keep_default_na=False)
    got = J.build(TAB, False)[2]                              # 後から来る表を当てる前の、今のつなぎの答え
    main_ = rd("step_dw7_main"); it2 = rd("step_it2_cols")
    foot = rd("step_fa2_cols").set_index("id")["K14_足"]; fc = rd("step_fc_cols").set_index("id"); facts = rd("step_ck_facts_all").set_index("id")
    m = T2.m1_bid(); bars = {tf: T2.closes(m, k) for tf, k in (("M5", 5), ("M15", 15))}

    def look(tf, T, sg):
        c = bars[tf]; c = c[c.index <= T].iloc[-1000:]; x = pd.DataFrame(dict(o=c, h=c, l=c, c=c))
        ms = MI.market_state(x)
        order = {"上向きにそろう": 1, "下向きにそろう": -1, "そろわない": 0}[ms["平均線の並び"]] if "平均線の並び" in ms else None
        bb = MI.k45(x, sg)["n"]["ボリンジャー"] if len(x) >= 140 else ""
        return order, MI.ma_side(x, sg), bb

    res, mism, feet = [], [], []
    for r in main_.to_dict("records"):
        i, sg = r["id"], 1 if r["向き"] == "買い" else -1; T = pd.Timestamp(r["入る時刻_utc"]); side = r["向き"]
        tf, tf0 = foot[i], fc.at[i, "場面の足"]                 # 並び = K45 と同じ足。今の答えを作った足 = tf0
        order, _ma, _bb = look(tf, T, sg); _o0, ma, bb = look(tf0, T, sg)
        old_m, old_q = got["平均線"][i], got["問4"][i]
        assert old_m == facts.at[i, "平均線"] and old_q == fc.at[i, "問4"], i
        walk = {"上へバンドウォーク": 1, "下へバンドウォーク": -1}.get(bb, 0)
        was_m = "分からない" if ma is None else "○" if ma else "×"
        was_q = "分からない" if ma is None or bb == "スクイーズ" else "○" if ma and walk != -sg else "×"
        if was_m != old_m: mism.append((i, "平均線", old_m, was_m))
        if was_q != old_q: mism.append((i, "問4", old_q, was_q))
        if tf != tf0: feet.append((i, tf0, tf, order, look(tf0, T, sg)[0]))
        foot_j = lambda f: dict(M5="5分足", M15="15分足")[f]
        a = dict(id=i)
        if order is not None and order == -sg:
            text = f"{foot_j(tf)}。平均線の並びは{'上向き' if order > 0 else '下向き'}で、{side}はその逆。平均線は味方に数えない → ×"
            a.update(平均線_新="×", 平均線_前=old_m, 平均線_理由=text, 問4_新="×", 問4_前=old_q, 問4_理由=text)
        else:
            how = "平均線の並びは入る向きと同じ" if order == sg else "平均線の並びはそろっていない(逆ではない)" if order == 0 else "足が足りず並びは読めない"
            head = f"{foot_j(tf0)}。{how}。"
            tm = {"○": "終値が20本平均の入る向きの側で、傾きも入る向き → ○", "×": "終値の側か20本平均の傾きが入る向きでない → ×", "分からない": "足が足りない → 分からない"}[old_m]
            if old_q == "分からない": tq = "ボリンジャーが狭い間は待つ → 分からない" if bb == "スクイーズ" else "足が足りない → 分からない"
            elif old_q == "×" and ma: tq = "値段が逆側のボリンジャーに沿って動いている → ×"
            else: tq = tm
            a.update(平均線_新=old_m, 平均線_前=old_m, 平均線_理由=head + tm, 問4_新=old_q, 問4_前=old_q, 問4_理由=head + tq)
        res.append(a)
    new = pd.DataFrame(res)
    R = it2.merge(new, on="id", how="left", validate="1:1"); assert len(R) == len(it2) == len(main_) and R.平均線_新.notna().all()
    head = SM.write_head(TAB, [("step_it2_cols", list(it2.columns[1:])), ("step_dw7_main", ["形", "向き", "入る時刻_utc", "組_合わせ"]), ("step_fa2_cols", ["K14_足"]),
                               ("step_ck_facts_all", ["平均線"]), ("step_fc_cols", ["場面の足", "問4"])])
    head += " / 実験。観測専用 / 売買未使用。手順IT3(決め 44)。勝ち負けは無い。作り方 code/step_it3.py"
    (out_dir / "step_it3_cols.csv.gz").write_bytes(gzip.compress((head + "\n" + R.to_csv(index=False)).encode(), mtime=0))
    g = main_.set_index("id")["組_合わせ"]
    for k in ("平均線", "問4"):
        ch = R[R[f"{k}_新"] != R[f"{k}_前"]]
        print(k, "替わった", len(ch), ch.assign(g=g[ch.id].values).groupby(["g", f"{k}_前", f"{k}_新"]).size().to_dict(), "新", R[f"{k}_新"].value_counts().to_dict())
    print("行", len(R), "今の答えの再現の違い", len(mism), mism[:8])
    print("K45 と今の答えで足が違う行(id, 今の足, K45 の足, K45 の足の並び, 今の足の並び)", feet)


if __name__ == "__main__":
    main()
