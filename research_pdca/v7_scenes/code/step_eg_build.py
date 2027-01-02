"""実験。観測専用 / READY通知不可 / 売買未使用。手順EG: 絵を見た記録(LOOK_*_BY_DESIGNER.csv)で答えがはっきり書いてある物を一覧にする。
下の一覧は記録の文を私(作業役)が1行ずつ読んで写した物。yes の行で文に答えの字が無い物は、その回の表の値(K39・K34・K36 DV3・損切り)。答えが文から決まらない物は入れない。勝ち負けは読まない。
python -B step_eg_build.py"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import pandas as pd

CODE = Path(__file__).resolve().parent; HERE = CODE.parent; TAB = HERE / "tables"
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
N, U = "いいえ", "はい:分からない"
# 記録の名前, 節, 項目, 決まりが後で変わったか, "絵の名前=答え ..."(同じ id・項目は後に書いた方が勝つ。答え ? = 後の見直しで分からなくなったので消す)
SPEC = [
 ("CZ", "240-251", "K23", N, "K23_X3088=○ K23_X2742=×"),
 ("CZ", "241(K24_sign の版。主は後で K24_sign2)", "K24", U, "K24S_X0995=× K24S_X5044=×"),
 ("CZ", "241-251", "K24", N, "K24_X3056=○ K24_R0220=○ K24_R2021=○ K24_X3231=○ K24T_R0220=○ K24T_X4767=○ K24T_R2513=× K24T_R0414=× K24T_R1659=×"),
 ("CZ", "251・287", "K24", U, "K24TRI_BL0010_v2=○ K24TRI_BL0072_v2=× K24TRI_BL0267_v2=× K24TRI_BL0394=○ K24TRI_BL0407_v2=まだ K24TRI_BL0080=○ K24TRI_BL0011=○"),
 ("CZ", "255", "K24", N, "K24EP_X2231=○ K24EP_X3762=○でない K24EP_X4469=○ K24EP_X6610=○"),
 ("DV", "268", "K03", N, "DV_K03_X2764=× DV_K03_X0844=×"), ("DV", "268", "K08", N, "DV_K08_X0969=×"), ("DV", "268", "K15", N, "DV_K15_X1387=○"),
 ("DV", "268", "K17", N, "DV_K17_X5428=○"), ("DV", "268", "K18", N, "DV_K18_X1628=× DV_K18_X5051=○"),
 ("DV", "268", "K28", N, "DV_K28_BL0277=まだ DV_K28_BL0222=まだ DV_K28_BL0425=まだ"), ("DV", "268", "K31", N, "DV_K31_X3228=× DV_K31_R0867=×"),
 ("DV", "268", "K41", N, "DV_K41_R1945=○ DV_K41_X1292=× DV_K41_X4040=○"), ("DV", "268", "K54", N, "DV_K54_R1662=○"),
 ("DV", "273・278(K36_turn の前)", "K36", U, "DV_K36_X6158=まだ DV_K36_X1799=まだ DV_K36_X4212=○ DV_K36_X4144=× DV_K36_X1782=まだ DV2_K36_R2390=○ DV2_K36_X5015=× DV2_K36_X4057=× DV2_K36_X3900=×"),
 ("DV", "278", "K36", N, "DV3_K36_R0389=@ DV3_K36_R2390=@ DV3_K36_X0986=@ DV3_K36_X1275=× DV3_K36_X2358=× DV3_K36_X3900=× DV3_K36_X4057=? DV3_K36_X4144=× DV3_K36_X5015=×"),
 ("DP", "260・262(根拠の作り直し 281 の前)", "K30", U, "DP_K30_R1235_v2=○ DP_K30_X2340_v2=× DP_K30_X5863_v2=○ DP_K30_R1361_v2=×"),
 ("DP", "262・266", "K33", N, "DP_K33_X5587=○でない DP_K33_X0882=○でない DP_K33_X4802=○ DP_K33_R1428=× DP_K33_X2594=× DP_K33_X0705=×"),
 ("DP", "262", "K34", N, "DP_K34_X4126=○ DP_K34_X3557=○ DP_K34_R1187=○ DP_K34_R0267=× DP_K34_R2124=× DP_K34_R0772=×"),
 ("DT", "266", "K33", N, "DT_K33_R0585=まだ DT_K33_X1746=まだ DT_K33_X5012_v2=まだ DT_K33_X6026=○"),
 ("DN", "257", "K25", N, "DN_K25_X3116=× DN_K25_X1842=○ DN_K25_X1884=×"),
 ("DS", "265(±0.5 本分 267 の前)", "K38", U, "DS_K38_X0875=× DS_K38_X1965=× DS_K38_X4448=× DS_K38_X1822=× DS_K38_X1824=×"),
 ("DR", "259(K39 の決め直し 267 の前)", "K39", U, "DR_K39_X3537=@ DR_K39_X3790=@ DR_K39_X0769=× DR_K39_R1710=○ DR2_K39_X0868=× DR2_K39_X0200=× DR2_K39_BL0121=×"),
 ("DQ", "256(K20_need の前)", "K20", U, "DQ_K20_BL0427=○ DQ_K20_X0067=○ DQ_K20_X1665=○"),
 ("DQ", "264(K20_need の前)", "K20", U, "DQ2_K20_BL0309=× DQ2_K20_X0977=× DQ2_K20_X3982=×"),
 ("BY", "186", "K09", N, "BY_01_X1049=○ BY_03_R0249=×"), ("BY", "186(広い方の直し)", "K09", "はい:○", "BY_06_X5951=○"),
 ("BF5", "BF 5 回目", "K34", U, "@BF5"),
 ("DC", "DC(利確の直し 276・280 の前)", "K57", U, "DC_K57_01:X2083=○ DC_K57_02:X6729=○ DC_K57_03:R0094=× DC_K57_04:BL0428=×"),
 ("DW", "276", "利確", N, "DW4_R0921:R0921==148.000 DW4_R1957:R1957=≠132.000 DW4_X1508:X1508=≠134.000 DW4_X3634:X3634=≠134.000 DW4_X4037:X4037==140.000"),
 ("DW", "280", "利確", N, "DW5_R0755==149.000 DW5_R0954==147.000 DW5_X1528==134.000 DW5_X1983==138.000"),
 ("CY", "220(1 円の節目の直し 276 の前)", "利確", U, "CY_01:X4290==139.388 CY_02:X4469==140.931 CY_03:X2855==131.734 CY_04:X6034==147.872 CY_05:R0636==145.900 CY_06:R0974==146.786 CY_08:BL0218==131.734 CY_09:BL0349==147.016 CY_10:X6804==147.476 CY_11:R0992==147.567 CY_12:R1163==139.388 CY_13:X0322==118.612"),
 ("CV", "210-211", "損切り", N, "@CV"),
]
ID = re.compile(r"(BL\d{4}|[RX]\d{4})")


def main():
    looks, tabs = {}, {}
    def look(name):
        if name not in looks:
            X = rd(f"LOOK_STEP_{name}_BY_DESIGNER.csv"); X["key"] = X.picture.str.split("/").str[-1].str.replace(r"\.png.*$", "", regex=True); looks[name] = X
        return looks[name]
    main_ids = set(rd("step_dw5_main.csv.gz").id); tri = set()
    val = dict(K39=("step_dr_cols.csv.gz", "K39"), K36=("step_dv_k36turn.csv.gz", "K36_turn"))
    got = {}; gone = []
    for step, sec, item, changed, spec in SPEC:
        X = look(step)
        if spec == "@BF5":
            t = rd("step_bf5_table.csv.gz").set_index("id"); pairs = [(k, ID.search(k).group(1), t.at[ID.search(k).group(1), "K34_body05"]) for k, m in zip(X.key, X.program_matches_eye) if m == "yes"]
        elif spec == "@CV":
            t = rd("step_cv_stops.csv.gz").set_index("id"); col = "reason" if "reason" in X.columns else "note"
            pairs = [(k, ID.search(w).group(1), "=" + t.at[ID.search(w).group(1), "stop_s6"]) for k, w in zip(X.key, X[col]) if ID.search(w)]
        else:
            pairs = []
            for tok in spec.split():
                key, ans = tok.split("=", 1)
                key, _, i = key.partition(":"); i = i or ID.search(key).group(1)
                if ans == "@": f, c = val[item]; ans = rd(f).set_index("id").at[i, c]
                pairs.append((key, i, ans))
        for key, i, ans in pairs:
            row = X[X.key == key]; assert len(row), (step, key)
            row = row.iloc[-1]
            if "TRI" in key and i + "_cf" in main_ids: i = i + "_cf"
            if i not in main_ids and i + "_cf" in main_ids: i = i + "_cf"
            if ans == "?": got.pop((i, item), None); continue
            why = row["note"] if "note" in X.columns else row["reason"]
            got[i, item] = dict(id=i, 項目=item, 正しい答え=ans, なぜ=why[:90], 絵の道=row.picture.split("(")[0], 節か記録の名前=f"LOOK_STEP_{step}・FIX_HISTORY {sec}", 決まりが後で変わったか=changed, 絵の時の入る時刻="")
    for r in rd("LOOK_TRI36_BY_DESIGNER.csv").to_dict("records"):
        if r["eye"] == "三角でない":
            got[r["id"], "K38"] = dict(id=r["id"], 項目="K38", 正しい答え="×", なぜ="三角でない: " + r["note"][:80], 絵の道="docs/research/v7_scenes/step_ds/(DS2_TRI_01〜06)", 節か記録の名前="LOOK_TRI36・FIX_HISTORY 267", 決まりが後で変わったか=U, 絵の時の入る時刻="")
    got["BL0011_cf", "組"] = dict(id="BL0011_cf", 項目="組", 正しい答え="重ならない:BL0010_cf", なぜ="BL0010 と同じ時刻・同じ値段の取引。数える時に 2 度数えてはいけない", 絵の道="docs/research/v7_scenes/step_cz/K24TRI_BL0011.png", 節か記録の名前="LOOK_STEP_CZ・FIX_HISTORY 253", 決まりが後で変わったか=N, 絵の時の入る時刻="")
    # 入る時刻が変わった印: 絵の時の表に時刻がある物だけ比べる。三角の _cf は入る形が後で変わった(242)
    M = rd("step_dw5_main.csv.gz").set_index("id"); P = rd("step_ck_plan3.csv")
    sp = importlib.util.spec_from_file_location("egc", CODE / "step_eg_check.py"); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
    old = {}
    for f in ("step_dr_cols.csv.gz", "step_dv_k36turn.csv.gz", "step_cv_stops.csv.gz", "step_bf5_table.csv.gz", "step_cy_trades.csv.gz"):
        t = rd(f); c = next((c for c in ("入る時刻_utc", "e2_t", "time_utc") if c in t.columns), None)
        if c and f != "step_bf5_table.csv.gz": old[f] = t.set_index("id")[c]
    rows, gone = [], []
    for (i, item), o in got.items():
        src = "step_cv_stops.csv.gz" if item == "損切り" else "step_cy_trades.csv.gz"
        if i in M.index:
            t0 = old[src].get(i, ""); o["絵の時の入る時刻"] = "" if not t0 else ("同じ" if t0[:16] == M.at[i, "入る時刻_utc"][:16] else "変わった")
            if i.endswith("_cf") and "TRI" not in o["絵の道"]: o["絵の時の入る時刻"] = "変わった"
            o["今の正しい列の名前"] = C.from_plan(i, item, M.at[i, "形"])[1]; rows.append(o)
        else:
            o["今の正しい列の名前"] = ""; gone.append(o)
    for name, data in (("step_eg_known.csv", rows), ("step_eg_gone.csv", gone)):
        cols = "id 項目 正しい答え なぜ 絵の道 節か記録の名前 決まりが後で変わったか 今の正しい列の名前 絵の時の入る時刻".split()
        pd.DataFrame(data, columns=cols).sort_values(["項目", "id"]).to_csv(TAB / name, index=False)
    K = pd.DataFrame(rows)
    print("known", len(K), "gone", len(gone), [(o["id"], o["項目"]) for o in gone][:10])
    print(K.項目.value_counts().sort_index().to_dict()); print("時刻", K.絵の時の入る時刻.value_counts().to_dict(), "決まり変わった", int(K.決まりが後で変わったか.str.startswith("はい").sum()))
    tot = half = 0
    for f in TAB.glob("LOOK_*BY_DESIGNER.csv"):
        t = pd.read_csv(f, comment="#", dtype=str, keep_default_na=False, on_bad_lines="skip")
        c = next((c for c in ("program_matches_eye", "match", "answer_matches_eye", "matches_eye", "eye") if c in t.columns), None)
        tot += len(t); half += int(t[c].isin(["half", "part", "weak", "迷う", "三角に近い"]).sum()) if c else 0
    used = len({o["絵の道"] for o in rows + gone})
    print("絵の記録", tot, "行。half 類", half, "。一覧に使った絵", used)


if __name__ == "__main__":
    main()
