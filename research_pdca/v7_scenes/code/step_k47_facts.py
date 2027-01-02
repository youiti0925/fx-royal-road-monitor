"""実験。観測専用 / 売買未使用。手順K47F: 8項目の直し(RULES_STAGE2_BY_DESIGNER.md 2027-01-01)に使う事実の列と、入る時刻の Ask−Bid の差の列。
勝ち負けは読まない。入った後の足は読まない(入る時刻の分は始値だけ)。差は記録で、止める条件ではない。
python -B step_k47_facts.py flows 控え置き場 [秒]   4つの足の向き(足から。途中から続く)
python -B step_k47_facts.py facts 控え置き場 答えの控え   -> tables/step_k47_facts.csv.gz と違いの数
python -B step_k47_facts.py spread              -> tables/step_k47_spread.csv.gz と分かれ"""
import collections
import gzip
import importlib.util
import pickle
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H / "code"))
import numpy as np
import pandas as pd

TAB = H / "tables"
FEET = (("週", "w"), ("日", "d"), ("4時間", "h4"), ("1時間", "h1"))
MATS = (("金利", "金利"), ("中銀", "中銀の姿勢"), ("通貨の強さ", "通貨の強さ"), ("リスク", "リスクの向き"))


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m


def base():
    M = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    assert M["入る時刻_utc"].max() < "2024-02-01"; return M


def save(name, X, note):
    head = f"# 実験。観測専用 / 売買未使用。手順K47F。{note} 作り方 code/step_k47_facts.py。勝ち負けは無い。\n"
    (TAB / name).write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))


def flows(work, sec):
    t0 = time.time(); p = work / "k47_flows.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    M = base(); todo = [i for i in M.index if i not in done]
    if todo:
        BH = load("k47_bh", H / "code/step_bh_table.py"); C = load("k47_c", H / "code/step_fb_common.py"); d = C.DN.load()[0]
        for i in todo:
            if time.time() - t0 > sec: break
            done[i] = BH.bar_cols(d, np.datetime64(M.at[i, "入る時刻_utc"][:16], "ns"), 1 if M.at[i, "向き"] == "買い" else -1)
        work.mkdir(parents=True, exist_ok=True); p.write_bytes(pickle.dumps(done))
    print("向き: 残り", sum(i not in done for i in M.index), f"{time.time() - t0:.0f}秒")


def text_mats(t):
    """文の側の読み方: -> 4材料の 味方/逆/どちらでもない/集めていない"""
    out = {}
    for seg in re.split(r" / (?=中銀の姿勢:|通貨の強さ:|リスクの向き:)", t.split("。集めていない: ")[0]):
        m = re.search(r"(金利|中銀の姿勢|通貨の強さ|リスクの向き): ", seg)
        if not m: continue
        d = re.search(r"→ 入る向きに(逆|味方|どちらでもない)", seg); out[m[1]] = d[1] if d else "集めていない"
    return out if len(out) == 4 else None


def facts(work, cache):
    M = base(); done = pickle.loads((work / "k47_flows.pkl").read_bytes()); assert all(i in done for i in M.index), "先に flows"
    ids, got, bad = pickle.loads(Path(cache).read_bytes())
    CK = load("k47_checks", H.parent / "v7_checks/code/checks.py"); daily = CK.load_daily()
    out, diff = [], collections.Counter()
    for i in M.index:
        b = done[i]; sg = 1 if M.at[i, "向き"] == "買い" else -1; opp = "下" if sg > 0 else "上"
        T = pd.Timestamp(M.at[i, "入る時刻_utc"][:16])
        o = dict(id=i, 形=M.at[i, "形"])
        bad_feet = {j: "・".join(n for n, c in (("流れ", "flow"), ("形", "shape")) if b[f"k08_{k}_{c}"] == opp) for j, k in FEET}
        o["K47_上の逆"] = "有" if bad_feet["日"] or bad_feet["4時間"] else "無"          # K08 と同じ2つの足(日・4時間)。流れか形
        o["逆の足"] = "、".join(f"{j}({w})" for j, w in bad_feet.items() if w)
        o["K47_上の逆_4つの足"] = "有" if any(bad_feet.values()) else "無"               # 比べる列
        for j, k in FEET: o[f"{j}_流れ"], o[f"{j}_形"] = b[f"k08_{k}_flow"], b[f"k08_{k}_shape"]
        parts = CK.k01(T, sg, daily)[1]
        a = {long: "集めていない" if v is None else CK.side_word(sg, v) for long, (v, _) in parts.items()}
        for short, long in MATS: o[f"K01_{short}"] = a[long]
        o["K01_味方の数"], o["K01_逆の数"] = sum(v == "味方" for v in a.values()), sum(v == "逆" for v in a.values())
        # 食い違い
        k08 = got["K08"][i]
        diff["K08=○ なのに 上の逆=有"] += k08 == "○" and o["K47_上の逆"] == "有"
        diff["K08=× で 逆も様子見も無い"] += k08 == "×" and o["K47_上の逆"] == "無" and not any(b[f"k08_{k}_flow"] == "様子見" or b[f"k08_{k}_shape"] == "レンジ・崩れ" for k in ("d", "h4"))
        diff["K08=× で 上の逆=無"] += k08 == "×" and o["K47_上の逆"] == "無"
        diff["今の K08 と、足から作り直した K08 が違う"] += b["K08_strict_fs"] != k08
        t = text_mats(got["K01_理由"][i])
        if t is None: diff["K01: 文から4材料が読めない行"] += 1
        else:
            diff["K01: 2つの作り方で比べた行"] += 1
            diff["K01: 4材料の答えが違う行"] += t != a
            diff["K01: 味方・逆の数が違う行"] += (sum(v == "味方" for v in t.values()), sum(v == "逆" for v in t.values())) != (o["K01_味方の数"], o["K01_逆の数"])
        s = sg > 0
        f = dict(re.findall(r"(週|日|4時間|1時間) ?(?:流れ)?(上|下|様子見)(?:・)?\(?形(?:上|下|レンジ・崩れ)", got["K08_理由"][i]))
        if len(f) == 4:
            diff["流れ: 2つの作り方で比べた行"] += 1
            diff["流れ: 4つの足の流れが違う行"] += any(f[j] != o[f"{j}_流れ"] for j, _ in FEET)
        out.append(o)
    X = pd.DataFrame(out)
    save("step_k47_facts.csv.gz", X, "8項目の直しに使う事実(入る時刻)。K47_上の逆 = 日か4時間の流れか形が入る向きと逆。")
    for k, v in diff.items(): print(k, int(v))
    main = X[X.id.isin(M.index[M["組_合わせ"] == "主"])]
    k08 = main.id.map(got["K08"]); fa = main.id.map(got["K47_ファンダ"]); up = main.id.map(got["K47_上の足の向き"])
    print("行", len(X), "主", len(main))
    print("主: 上の足の向き × -> 分からない", int(((up == "×") & (main["K47_上の逆"] == "無")).sum()), " 4つの足で数えるなら", int(((up == "×") & (main["K47_上の逆_4つの足"] == "無")).sum()))
    new = np.where(main["K01_味方の数"] > main["K01_逆の数"], "○", np.where(main["K01_味方の数"] < main["K01_逆の数"], "×", "分からない"))
    print("主: ファンダ 今→直し後", dict(collections.Counter(zip(fa, new))))


def spread():
    M = base(); use = ["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose", "AskOpen", "AskClose"]
    P = []
    for y in (2022, 2023, 2024):
        x = pd.read_csv(H.parents[1] / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=use)
        x["t"] = pd.to_datetime(x.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f"); P.append(x[x.t < "2024-02-01"])
    m = pd.concat(P).drop_duplicates("t").sort_values("t"); t = m.t.values
    out = []
    for i, r in M.iterrows():
        T = np.datetime64(r["入る時刻_utc"][:16], "ns"); k = int(np.searchsorted(t, T)); q = m.iloc[k]
        buy = r["向き"] == "買い"; E, st = float(r["入る値段"]), float(r["損切り"])
        sp = round(100 * float(q.AskOpen - q.BidOpen), 1); risk = round(100 * abs(E - st), 1)
        jst = str(T.astype("datetime64[m]") + np.timedelta64(9, "h"))[11:16]
        open_ = float(q.AskOpen if buy else q.BidOpen); exit_side = float(q.BidOpen if buy else q.AskOpen)
        out.append(dict(id=i, **{"差_pips": sp, "差_損切り幅の割合": round(sp / risk, 3) if risk else "", "朝5時55分_7時05分": "○" if "05:55" <= jst <= "07:05" else "×",
                                 "損切り幅_pips": risk, "入る足の始まり_一致": "○" if t[k] == T else "×", "入る値段_始値との差_pips": round(100 * (E - open_), 1),
                                 "入る時に損切りの値段に触れている": "○" if (exit_side <= st if buy else exit_side >= st) else "×"}))
    X = pd.DataFrame(out)
    X["差が損切り幅の3割超_印"] = ["○" if float(r) > 0.3 else "×" for r in X["差_損切り幅の割合"]]   # 印だけ。止めない。数える時は除いた数も並べる
    save("step_k47_spread.csv.gz", X, "入る時刻の1分足の始値の Ask−Bid(記録。止める条件ではない)。入る値段 = 買いは Ask・売りは Bid の始値。出る側 = 買いは Bid・売りは Ask。")
    Y = X[X.id.isin(M.index[M["組_合わせ"] == "主"])]
    v = Y["差_pips"]; ratio = Y["差_損切り幅の割合"].astype(float)
    print("行", len(X), "主", len(Y), "差 中央値", v.median(), "上1割", round(v.quantile(.9), 1), "上1%", round(v.quantile(.99), 1), "最大", v.max())
    print("差/損切り幅 中央値", round(ratio.median(), 3), "3割超", int((ratio > .3).sum()), " 朝の時間", int((Y["朝5時55分_7時05分"] == "○").sum()),
          "うち3割超", int(((ratio > .3) & (Y["朝5時55分_7時05分"] == "○")).sum()))
    print("入る足の始まりが無い", int((X["入る足の始まり_一致"] == "×").sum()), "入る値段が始値と 0.15pips 超ちがう", int((X["入る値段_始値との差_pips"].abs() > .15).sum()), "(主", int((Y["入る値段_始値との差_pips"].abs() > .15).sum()), ")")
    hit = Y[Y["入る時に損切りの値段に触れている"] == "○"]
    print("主: 入る時にもう損切りの値段に触れている", len(hit), dict(collections.Counter(M.loc[hit.id, "向き"])), "朝", int((hit["朝5時55分_7時05分"] == "○").sum()), list(hit.id)[:6])
    for i in Y.sort_values(["差_pips", "id"], ascending=[False, True]).head(3).id:
        r = M.loc[i]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); k = int(np.searchsorted(t, T))
        print("==", i, r["形"], r["向き"], str(T)[:16], "入る", r["入る値段"], "損切り", r["損切り"], "利確", r["利確"], X.set_index("id").loc[i, ["差_pips", "差_損切り幅の割合"]].to_dict())
        for q in m.iloc[k - 3:k + 1].itertuples():
            last = q.t == pd.Timestamp(T)
            print("  ", str(q.t)[11:16], f"Bid 始{q.BidOpen:.3f}" + ("" if last else f" 高{q.BidHigh:.3f} 安{q.BidLow:.3f} 終{q.BidClose:.3f}"), f"Ask 始{q.AskOpen:.3f}" + ("" if last else f" 終{q.AskClose:.3f}"))


if __name__ == "__main__":
    cmd, a = sys.argv[1], sys.argv[2:]
    if cmd == "flows": flows(Path(a[0]), float(a[1]) if len(a) > 1 else 55)
    elif cmd == "facts": facts(Path(a[0]), a[1])
    else: spread()
