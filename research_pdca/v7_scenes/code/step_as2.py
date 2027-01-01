"""実験。観測専用 / 売買未使用。手順AS2: 比べる列(主の答えは替えない)。勝ち負けは読まない。足は入る時刻までに閉じた物だけ。
python -B step_as2.py vix 答えの控え          K01 の4つ目を S&P500 から VIX(FRED VIXCLS)に替えた時 -> tables/step_as2_vix.csv.gz(生の値は書かない)
python -B step_as2.py ema 答えの控え [秒]     平均線の軸を 25 EMA にした時(場面の足と1時間足) -> tables/step_as2_ema.csv.gz(途中から続く)"""
import gzip
import importlib.util
import pickle
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H / "code"))
TAB = H / "tables"; OK, NG, UNK = "○", "×", "分からない"
NEAR = 5      # 触れて返した足を探す本数(AI の数字。記録の列だけに使う)


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m


def rd(n):
    return pd.read_csv(TAB / f"{n}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")


def save(name, X, note):
    head = f"# 実験。観測専用 / 売買未使用。手順AS2。{note} 作り方 code/step_as2.py。勝ち負けは無い。\n"
    (TAB / name).write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))


def vix(cache):
    CK = load("as_chk", H.parent / "v7_checks/code/checks.py")
    D = CK.load_daily()
    v = pd.read_csv(H.parent / "yucheru_claims/data/VIXCLS.csv", parse_dates=["observation_date"])
    v = pd.to_numeric(v.set_index("observation_date").VIXCLS, errors="coerce").dropna(); assert v.index.max() < pd.Timestamp("2024-02-01")
    ids, got, bad = pickle.loads(Path(cache).read_bytes()); M = rd("step_dw7_main"); X = rd("step_k47_facts"); out = []; lag = []; diff_sp = 0
    for i in M.index:
        T = pd.Timestamp(M.at[i, "入る時刻_utc"][:16]); sg = 1 if M.at[i, "向き"] == "買い" else -1; day = CK.ny_date(T)
        s = v[v.index < day]; sp = D["spx"][D["spx"].index < day]
        # 先読みの点検: 使う値の日の NY 16:15(VIX の引け)が、入る時刻より前
        pub = (s.index[-1] + pd.Timedelta("16h15min")).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)
        assert pub < T, (i, pub, T); lag.append((T - pub).total_seconds() / 3600)
        diff_sp += s.index[-1] != sp.index[-1]
        d = int(np.sign(round(float(s.iat[-1] / s.iat[-21] - 1) * 100, 6)))
        risk = CK.side_word(sg, -d)      # VIX が上がる = リスクオフ = 円高と見る
        three = [X.at[i, k] for k in ("K01_金利", "K01_中銀", "K01_通貨の強さ")]
        now = three + [X.at[i, "K01_リスク"]]; new = three + [risk]
        ans = lambda a: (UNK if not any(p in ("味方", "逆") or p not in ("", "集めていない") for p in a) else OK if a.count("味方") > a.count("逆") else NG)
        fd = lambda a: OK if a.count("味方") > a.count("逆") else NG if a.count("逆") > a.count("味方") else UNK
        g = got["K01"][i]
        k01v = g if g not in (OK, NG) else (OK if new.count("味方") > new.count("逆") else NG)
        assert g not in (OK, NG) or g == (OK if now.count("味方") > now.count("逆") else NG), ("今の K01 が材料から作れない", i, g, now)
        out.append(dict(id=i, 形=M.at[i, "形"], 組=M.at[i, "組_合わせ"], K01_今=g, K01_VIX=k01v, K47_ファンダ_今=fd(now), K47_ファンダ_VIX=fd(new),
                        リスクの向き_今=X.at[i, "K01_リスク"], リスクの向き_VIX=risk, VIXの日=str(s.index[-1].date())))
    O = pd.DataFrame(out)
    save("step_as2_vix.csv.gz", O, "K01 の4つ目の材料を VIX の20日の向きに替えた比べる列(主の答えは替えない。値は書かない)。使うのは入る時刻の NY の日より前の日の引けの値。")
    Y = O[O["組"] == "主"]
    print("行", len(O), "主", len(Y), "値の出所の数", len(v), "今の S&P と違う日を使う行", diff_sp, "引け(NY16:15)から入るまで 最短 %.1f 時間" % min(lag))
    for a, b in (("リスクの向き_今", "リスクの向き_VIX"), ("K01_今", "K01_VIX"), ("K47_ファンダ_今", "K47_ファンダ_VIX")):
        c = Y[Y[a] != Y[b]]; print(b, "主で変わる", len(c), (c[a] + "→" + c[b]).value_counts().to_dict())


def ema(cache, sec="100"):
    F = load("as_ck", H / "code/step_ck_facts.py"); C = F.C if hasattr(F, "C") else None
    CK = load("as_chk2", H.parent / "v7_checks/code/checks.py")
    FB = load("as_fb", H / "code/step_fb_common.py"); d = FB.DN.load()[0]
    M = rd("step_dw7_main"); tf = F.tf_of(); p = Path(cache).parent / "as2_ema.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    t0 = time.time()

    def one(T, sg, s):
        x = CK.bars(d, s, T, 1000); o = {}
        m = CK.M.ma_side(x, sg); o["sma20"] = UNK if m is None else OK if m else NG
        if len(x) < 200: return dict(o, ans=UNK, side="", slope="", touch="", n=len(x))
        e = x.c.ewm(span=25, adjust=False).mean().values; c, h, l = x.c.values, x.h.values, x.l.values
        side = sg * (c[-1] - e[-1]) > 0; slope = sg * (e[-1] - e[-4]) > 0
        far, near = (c, l) if sg > 0 else (c, h)
        # 上(下)からタッチして返した: 前の足の終値が入る向きの側、この足が EMA に届き、終値は入る向きの側
        touch = any(sg * (c[j - 1] - e[j - 1]) > 0 and sg * (near[j] - e[j]) <= 0 and sg * (c[j] - e[j]) > 0 for j in range(len(c) - NEAR, len(c)))
        yn = lambda b: OK if b else NG
        return dict(o, ans=yn(side and slope), side=yn(side), slope=yn(slope), touch=yn(touch), n=len(x))

    for i in M.index:
        if i in done: continue
        if time.time() - t0 > float(sec): break
        T = np.datetime64(M.at[i, "入る時刻_utc"][:16], "ns"); sg = 1 if M.at[i, "向き"] == "買い" else -1; s = tf[i[:-3] if i.endswith("_cf") else i]
        done[i] = dict(tf=s, 場=one(T, sg, s), H1=one(T, sg, "H1"))
    p.write_bytes(pickle.dumps(done))
    if len(done) < len(M): print("途中", len(done), "/", len(M)); return
    ids, got, bad = pickle.loads(Path(cache).read_bytes())
    S2 = load("as_s2", H / "code/step_ck_stage2.py"); X = rd("step_k47_facts"); cols = list(got); out = []; diff_ma = diff_k49 = 0
    for i in M.index:
        o = done[i]; r = {k: got[k].get(i, "") for k in cols}
        r.update({k: X.at[i, k] for k in ("K47_上の逆", "K01_味方の数", "K01_逆の数")})
        diff_ma += o["場"]["sma20"] != r["平均線"]
        now = S2.k49(r)[0]; diff_k49 += now != r["K49"]
        row = dict(id=i, 形=M.at[i, "形"], 組=M.at[i, "組_合わせ"], 場面の足=o["tf"], 平均線_今=r["平均線"], K49_今=now)
        for t, lab in (("場", "場面の足"), ("H1", "1時間足")):
            q = o[t]
            row.update({f"EMA25_{lab}_答え": q["ans"], f"EMA25_{lab}_側": q["side"], f"EMA25_{lab}_傾き": q["slope"], f"EMA25_{lab}_触れて返した": q["touch"]})
            row[f"K49_EMA25_{lab}"] = S2.k49(dict(r, 平均線=q["ans"]))[0]
        out.append(row)
    O = pd.DataFrame(out)
    save("step_as2_ema.csv.gz", O, f"平均線の軸を 25 EMA にした比べる列(主の答えは替えない)。答え=終値が EMA25 の入る向き側で、3本前より傾きも同じ向き(今の SMA20 の軸と同じ形)。触れて返した=直近{NEAR}本に、前の足は入る向き側・この足が届いて同じ側で閉じた(本数はAI。答えに入れていない)。200本未満は分からない。")
    Y = O[O["組"] == "主"]
    print("行", len(O), "主", len(Y), "今の平均線が作り直しと違う", diff_ma, "今の K49 が控えと違う", diff_k49)
    for lab in ("場面の足", "1時間足"):
        for a, b in (("平均線_今", f"EMA25_{lab}_答え"), ("K49_今", f"K49_EMA25_{lab}")):
            c = Y[Y[a] != Y[b]]; print(b, "主で変わる", len(c), (c[a] + "→" + c[b]).value_counts().to_dict())
        print(lab, "主で 触れて返した ○", int((Y[f"EMA25_{lab}_触れて返した"] == OK).sum()), "答え○かつ触れ○", int(((Y[f"EMA25_{lab}_答え"] == OK) & (Y[f"EMA25_{lab}_触れて返した"] == OK)).sum()), "今の平均線○", int((Y["平均線_今"] == OK).sum()))


if __name__ == "__main__":
    {"vix": vix, "ema": ema}[sys.argv[1]](*sys.argv[2:])
