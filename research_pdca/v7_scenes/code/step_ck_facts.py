"""実験。観測専用 / 売買未使用。手順CK: 頼る項目(K47〜K50)を作り直すための、項目に頼らない事実を全行で作る(入る時刻)。勝ち負けは読まない。
python -B step_ck_facts.py   1回 約50秒。終わるまで繰り返す(途中は scratchpad)。全部そろうと tables/step_ck_facts.csv.gz を書く。"""
import gzip
import importlib.util
import pickle
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
t0 = time.time()
H = Path(__file__).resolve().parent; TAB = H.parent / "tables"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/ck_facts.pkl")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m


N2 = _load("ckf_n2", H / "step_bn_items2.py"); pd, np, C, N1 = N2.pd, N2.np, N2.C, N2.N1
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
OK, NG, UNK = "○", "×", "分からない"


def fomc_news():
    """step_cx2b.news と同じ時刻の足し方(FOMC 会見)。"""
    r, *rest = N1.news(); r = r.copy()
    for t in rd("step_cx2a_fomc_times.csv").itertuples():
        m = r.title.astype(str).str.contains("FOMC press conference") & (r.date_local == t.date_local) & r.start.isna()
        utc = lambda hm: pd.Timestamp(f"{t.date_local} {hm}").tz_localize(t.tz).tz_convert("UTC").tz_localize(None)
        r.loc[m, "start"], r.loc[m, "stop"], r.loc[m, "time_local"] = utc(t.time_local), utc(t.time_end_local), t.time_local
    return (r, *rest)


def old_row(I_, why, i, o):
    """CK の2回目の表の答え + 事実 = 2段目の式の入力(再現の確かめに使う)。"""
    t = why["K47"].numbers[i].split(" / ", 1)[1]
    m = re.match(r"損切りの置き方=(○|×)、2倍以上=(○|×)", t)
    r = {k: I_.at[i, k] for k in ("K01", "K08", "K15", "K33", "K36", "K40", "K42", "K43", "K45")}
    r.update(o, 損切りの位置=UNK if not m else OK if m[1] == m[2] == OK else NG)
    return r


def main():
    done = pickle.loads(WORK.read_bytes()) if WORK.exists() else {}
    R = rd("step_dw5_main.csv.gz")
    tf = pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).set_index("id").tf.to_dict()
    tf.update(rd("step_cx2_tri_confirmed.csv.gz").set_index("id").tf.to_dict()); tf.update(rd("step_bm3_items_tri.csv.gz").set_index("id").tf.to_dict())
    W = rd("step_ck_reasons.csv.gz"); why = {k: g.set_index("id") for k, g in W.groupby("item")}
    bn = rd("step_bn_items.csv.gz").set_index("id"); bn2 = rd("step_bn_items2.csv.gz").set_index("id")
    I_ = rd("step_ck_items.csv.gz").set_index("id")
    # 線の行と前の形の三角は、CK の理由の文(入る時刻)から。計算が要るのは、届いた線が無く前の K36=○ の線の行と、確かめ後の三角だけ。
    need = [r for r in R.to_dict("records") if r["形"] == "c_cf" or r["形"] == "e2" and I_.at[r["id"], "K36"] == OK and why["K09"].numbers[r["id"]].startswith("届いた線: 無し")]
    d = N1.F.load(N1.BI.CACHE) if any(r["id"] not in done for r in need) else None; daily = N2.M.data()["daily"] if d is not None else None
    for r in need:
        i = r["id"]
        if i in done: continue
        if time.time() - t0 > 48: break
        T_s = r["入る時刻_utc"][:16]; sg = 1 if r["向き"] == "買い" else -1; s = tf[i[:-3] if i.endswith("_cf") else i]
        f = C.facts(d, T_s, sg, s, daily); a45, r45 = f["k45"]; st = r45["n"]["状態"]; osc = r45["n"].get("オシレーターの軸")
        a09, _ = C.k09(sg, f["extreme"], f["close"], f["atr4"], f["h4_lines"], f["d_lines"], NG, "戻りの帯B(K31)", "", f.get("dwave"), f.get("base_broken") == "yes")
        done[i] = dict(ダウ=C.item_dow(sg, f["shape"][s], s)["a"], 上の同じ向き=OK if sg in (f["view"]["D"], f["view"]["H4"]) else NG,
                       平均線=UNK if f["ma"] is None else OK if f["ma"] else NG,
                       オシレーター=(OK if osc else NG) if osc is not None else "分からない(まだ)" if a45["reason"] == C.NOMAT or st in ("不明", "スクイーズ") else "分からない(決まらない)",
                       問1=OK if f["shape"][s] else NG, 戻りの先=OK if f["extreme"] is not None else NG,
                       線を終値で抜けた=OK if "届いたが終値で抜けた" in a09["why"] else NG, K45の状態=f"状態={st}")
    WORK.write_bytes(pickle.dumps(done))
    left = [r["id"] for r in need if r["id"] not in done]
    print("計算した行", len(need) - len(left), "/", len(need), f"{time.time() - t0:.0f}秒")
    if left: return
    pbd = {}                                                    # step_ck_pb.py(入る時刻の型の抜け)。2本が別々に書く
    for PB in sorted(WORK.parent.glob("ck_pb_[0-9].pkl")): pbd.update(pickle.loads(PB.read_bytes()))
    K02 = I_.K02.to_dict(); new = fomc_news(); out = []
    for r in R.to_dict("records"):
        i, shape = r["id"], r["形"]; c = done.get(i, {}); o = dict(id=i, 形=shape, 三角の線=OK if shape != "e2" else NG)
        o.update(戻りの先=c.get("戻りの先", ""), 線を終値で抜けた=c.get("線を終値で抜けた", ""), 型の抜けの理由="")
        if shape == "c_cf":
            o.update({k: c[k] for k in ("ダウ", "上の同じ向き", "平均線", "オシレーター", "問1", "K45の状態")}, 届いた線=NG, 型の抜け=OK, 逆の型="", 逆向きの足="")
        else:
            t49, t50 = why["K49"].numbers[i], why["K50"].numbers[i]
            g = dict(re.findall(r"(ダウ|平均線|オシレーター|値動き)(○|×|分からない)", t49.split("。")[0]))
            w8 = why["K08"].numbers[i]; w45 = why["K45"].numbers[i]
            if shape == "c": w8, w45 = bn2.at[i, "K07_why"], bn2.at[i, "K45_why"]
            flows = dict(re.findall(r"(日|4時間)(上|下|様子見)\(形", w8) if shape == "e2" else re.findall(r"(?<![0-9])(日|4時間)(上|下|様子見)", w8))
            sg = "上" if r["向き"] == "買い" else "下"
            st = re.search(r"状態=(\S+)", w45); st = st[1] if st else "不明" if "状態が決まらない" in w45 else ""
            if g.get("オシレーター") == "分からない": g["オシレーター"] = "分からない(まだ)" if st in ("不明", "スクイーズ", "") else "分からない(決まらない)"
            candle = g.pop("値動き"); good = OK in (I_.at[i, "K40"], I_.at[i, "K42"])
            # 逆向きの足の有無は、CK の値動きの軸(K49 の理由)から決まる(K42 の入る時刻の文は表に無い)
            o["逆向きの足"] = "有" if candle == NG or candle == UNK and good else "無し"
            o.update(g, 上の同じ向き="" if not flows else OK if sg in flows.values() else NG, 問1=re.match(r"1(○|×)", t50)[1], K45の状態=w45.split("。RSI")[0] if st else "")
            if shape == "e2":
                lines = why["K09"].numbers[i].split("届いた線: ", 1)[1].split(" / ")[0]
                w33 = why["K33"].numbers[i].split(" / 今の首との比べ")[0]
                p = pbd.get(i, {})
                o.update(届いた線=NG if lines == "無し" else OK, 型の抜け=p.get("pb", ""), 型の抜けの理由=p.get("error", ""))
                w33 = w33.split(" / 型の抜け")[0] + " " + p["text"] if "text" in p else None
            else:
                w33 = bn.at[i, "K33_why"]; o.update(届いた線=NG, 型の抜け=OK)
            o["逆の型"] = "" if w33 is None else OK if "逆の型" in w33 or "抜け失敗" in w33 else NG
        o["K02の材料"] = ""
        if K02.get(i, UNK) == UNK:                      # 分からない行だけ、足りない物の言葉を作る
            o["K02の材料"] = N1.BG.G.d05(pd.Timestamp(r["入る時刻_utc"][:16]), new[0], new[2])["k02_why"].split("。覆っていない物")[0]
        out.append(o)
    # 線なしの答え(× か 分からない): 計算した行は事実から。ほかは CK の K47 の数の残りから(同じ式で作った答え)
    S2 = _load("ckf_s2", H / "step_ck_stage2.py")
    for o in out:
        i = o["id"]; o["線なしの答え"] = ""
        if o["形"] != "e2" or o["届いた線"] == OK or "" in (o["型の抜け"], o["逆の型"]): continue
        if i in done:
            c = done[i]; o["線なしの答え"] = NG if c["線を終値で抜けた"] == OK else "分からない(材料が無い)" if c["戻りの先"] == NG else UNK
            continue
        row = old_row(I_, why, i, o); row["K36"] = NG
        n = dict(zip((OK, NG, UNK), map(int, re.search(r"○(\d+) ×(\d+) 分からない(\d+)", why["K47"].numbers[i]).groups())))
        v = S2.eight(dict(row, 線なしの答え=UNK))
        rest = {a: n[a] - sum(x["a"] == a for k, x in v.items() if k != "支え・抵抗") for a in n}
        a = next((k for k, x in rest.items() if x == 1), OK)
        if sorted(rest.values()) != [0, 0, 1] or a == OK: continue                     # 合わない行は空のまま(2段目で止まる)
        q2 = re.search(r"2(○|×|まだ|分からない)", why["K50"].numbers[i])[1]
        o["線なしの答え"] = NG if a == NG else "分からない(材料が無い)" if q2 == UNK else UNK
    X = pd.DataFrame(out).fillna("")
    head = "# 実験。観測専用 / 売買未使用。手順CK。項目に頼らない事実(入る時刻)。作り方 code/step_ck_facts.py。勝ち負けは無い。\n"
    (TAB / "step_ck_facts.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    print("書いた", len(X), {k: int((X[k] == "").sum()) for k in X.columns if (X[k] == "").any()})


if __name__ == "__main__":
    main()
