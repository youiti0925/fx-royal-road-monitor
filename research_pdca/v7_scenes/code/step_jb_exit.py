"""実験。観測専用 / READY通知不可 / 売買未使用。PREREG_ROYAL1 追記 38 の 38B(入った後の確率で持つ・降りる)と 38C の降り方 I325・I328。数字と定義は全部 AI の仮。
形(どれも主と同じ入り・損切り・利確。降りるのは次の 1 分の始値。買いは Bid、売りは Ask。土台 step_ix_base):
 JB    step_jb_states の 状態 から足し算の式(ロジスティック回帰)で p = 利確に先に届く割合。RR = 利確までの幅/W。
       持つ見込み p×RR − (1−p) が、今の損益 pl より小さい最初の 5 分足で降りる。
 JB再  JB で降りた後、5 分足(Bid)の終値が、降りる前の一番の得(Bid の 1 分足の端)を越えた最初の時に 1 回だけ入り直す。次の 1 分の始値(買い Ask・売り Bid)。
       損切りは直近の確定した 5 分足の谷(その後の 1 分足が越えていたら越えた先)の外 1 pip、利確は主。利確が損切りの 2 倍に届かなければ入らない。
       (AI の仮)降りた後、元の損切りか利確に値段が触れたら、そこで打ち切り。損得は 主と同じ回の R + 入り直しの R(入り直しの損切り幅で 1。step_iz の r_pairs と同じ足し方)。
 I325  入った後に閉じた 5 分足の終値が、入る向きの 2σ(20 本)の外へ出て、その後 2 本続けて内側で閉じたら降りる(また外へ出たら数え直し)。
 I328  外へ出た後、内側で閉じたら半分、真ん中の線の逆で閉じたら残り(同じ足なら全部)。
学び: 入る時刻 2022-02-11〜2023-01-31 の行だけ。足は 2023-02-01 より前で切る(そこまでに出ていない回は学ばない)。
      C は前の年を入る時刻の順に 5 つに分けて選ぶ(1 回の売買の行は同じ分け)。行の重みは同じ。since_high は log(1+本数)。
答え合わせ: 入る時刻 2023-02-01〜2024-01-31。1 回だけ(tables/step_jb_answered.txt があれば止まる)。
合格: 主との差の平均 > 0、かつ週ごとの符号の入れ替え(片側 20,000 回)で 5% 以下、かつ形の R の合計 > 0。届かなければ「まだ分からない」。
python3 -B step_jb_exit.py --段 学ぶ
python3 -B step_jb_exit.py --段 答え合わせ
確かめ(作り物): check_step_jb.py"""
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
import warnings
warnings.filterwarnings("ignore", category=FutureWarning, module="sklearn")

CODE = Path(__file__).resolve().parent; FOLDER = CODE.parent; ROOT = FOLDER.parents[1]; TAB = FOLDER / "tables"


def _load(name, file):
    sp = importlib.util.spec_from_file_location(name, CODE / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


S = _load("jb_states", "step_jb_states.py")
B = S.B
PIP, MID, END, FEATS = S.PIP, S.MID, S.END, S.FEATS
M1 = np.timedelta64(1, "m")
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate
CS = (0.01, 0.1, 1.0, 10.0)
NPERM, SEED = 20000, 20270103
MODEL, MARK, RESULT, TEXT = (TAB / f for f in ("step_jb_model.json", "step_jb_answered.txt", "step_jb_exit_result.csv", "step_jb_exit_result.txt"))


# ---------------- 式 ----------------
def design(X):
    A = np.array(X[list(FEATS)], dtype=float); k = FEATS.index("since_high"); A[:, k] = np.log1p(A[:, k])
    return A


def prob(model, x):
    """x = dict(FEATS)。"""
    a = np.array([x[f] for f in FEATS], float); k = FEATS.index("since_high"); a[k] = np.log1p(a[k])
    z = model["b0"] + float(np.dot(model["b"], (a - model["mean"]) / model["sd"]))
    return 1 / (1 + np.exp(-z))


def fit(A, y, C):
    mean, sd = A.mean(0), A.std(0); sd = np.where(sd < 1e-9, 1.0, sd)
    m = LogisticRegression(C=C, max_iter=5000).fit((A - mean) / sd, y)
    return dict(mean=mean.tolist(), sd=sd.tolist(), b=m.coef_[0].tolist(), b0=float(m.intercept_[0]), C=C)


def learn(足, scenes, X):
    """足 = 学びに使ってよい所で切った足。scenes = 前の年の場面だけ。X = step_jb_states の表。"""
    y = {}
    for sc in scenes:
        r = B.走らせる(足, sc)
        if not r["できない"] and r["終わった"]: y[sc.id] = int(r["理由"] == "利確")
    order = [sc.id for sc in sorted(scenes, key=lambda s: (s.入る時刻, s.id)) if sc.id in y]
    X = X[X.id.isin(y)].reset_index(drop=True)
    assert set(X.id) <= set(order)
    fold = {i: k for k, part in enumerate(np.array_split(np.array(order), 5)) for i in part}
    A, t, f = design(X), X.id.map(y).values, X.id.map(fold).values
    loss = {}
    for C in CS:
        tot = 0.0
        for k in range(5):
            m = fit(A[f != k], t[f != k], C); te = f == k
            z = m["b0"] + ((A[te] - m["mean"]) / m["sd"]) @ np.array(m["b"])
            p = np.clip(1 / (1 + np.exp(-z)), 1e-9, 1 - 1e-9)
            tot -= float(np.sum(t[te] * np.log(p) + (1 - t[te]) * np.log(1 - p)))
        loss[C] = tot / len(t)
    best = min(CS, key=loss.get)
    return fit(A, t, best) | dict(売買=len(order), 行=int(len(X)), loss={str(k): v for k, v in loss.items()})


# ---------------- 形 ----------------
def jb_form(model, sc, log):
    def f(c):
        x = S.状態(c)                                            # 毎回呼ぶ(続きを持つ)
        if c.状態.get("出"): return
        p = prob(model, x); rr = x["pl"] + x["to_tp"]
        if p * rr - (1 - p) < x["pl"]:
            c.状態["出"] = True; log.append(c.今); c.降りる(理由="見込み")
    return B.形(判断={5: f})


def _band_now(c):
    v = c.足(5); mid, sd = S.band(v)
    if not np.isfinite(sd[-1]): return False, 0.0
    d = c.s * (v.c[-1] - mid[-1])
    return bool(d > 2 * sd[-1] + 1e-9), float(d)


def i325_form(sc, log):
    def f(c):
        out, _ = _band_now(c)
        if c.状態.get("出"): return
        if out: c.状態["外"], c.状態["内"] = True, 0
        elif c.状態.get("外"):
            c.状態["内"] += 1
            if c.状態["内"] >= 2: c.状態["出"] = True; log.append(c.今); c.降りる(理由="I325")
    return B.形(判断={5: f})


def i328_form(sc, log):
    def f(c):
        out, d = _band_now(c)
        if c.状態.get("出"): return
        if out: c.状態["外"] = True; return
        if not c.状態.get("外"): return
        if d < -1e-9: c.状態["出"] = True; log.append(c.今); c.降りる(理由="I328残り")
        elif not c.状態.get("半"): c.状態["半"] = True; log.append(c.今); c.降りる(0.5, 理由="I328半分")
    return B.形(判断={5: f})


def reentry(足, sc, t_exit):
    """JB で t_exit(1 分足の始まり)に降りた後の入り直し。-> dict(状態, 合図, 時刻, 値段, 損切り)。その時刻より後は見ない。"""
    s = sc.s; k0 = 足.index(sc.入る時刻); kx = int(np.searchsorted(足.t, t_exit))
    v = 足.frame(5); mine = 足.p["BidHigh"] if s > 0 else 足.p["BidLow"]
    best = float(np.max(s * mine[k0:max(kx, k0 + 1)]))
    _, bad, good = 足.side(s)
    hit = (s * (bad - sc.損切り) <= 1e-6) | (s * (good - sc.利確) >= -1e-6)
    w = np.flatnonzero(hit[kx:]); dead = kx + int(w[0]) if len(w) else 足.n      # この 1 分で元の損切り・利確に触れる
    j = int(np.searchsorted(v.end, t_exit, "right"))
    none = dict(状態="合図なし", 合図=None, 時刻=None, 値段=None, 損切り=None)
    while j < len(v.end):
        k = int(np.searchsorted(足.t, v.end[j], "left"))                          # k より前の分がこの足まで
        if dead < k: return none
        if s * v.a["c"][j] - best > 1e-9: break
        j += 1
    else: return none
    E = v.end[j]
    if k >= 足.n: return none
    px = float(足.p["AskOpen" if s > 0 else "BidOpen"][k])
    view = 足.view(5, E); p = S.swing(view, s)
    if p is None: return dict(状態="谷なし", 合図=E, 時刻=足.t[k], 値段=px, 損切り=None)
    lo = int(np.searchsorted(足.t, view.start[p])); x = 足.p["BidLow"] if s > 0 else 足.p["BidHigh"]
    ext = min(float(s * (view.l if s > 0 else view.h)[p]), float(np.min(s * x[lo:k]))) if k > lo else float(s * (view.l if s > 0 else view.h)[p])
    st = round(s * (ext - PIP), 3)
    got = dict(合図=E, 時刻=足.t[k], 値段=px, 損切り=st)
    if not s * (px - st) > .0005: return got | dict(状態="置けない")
    return got | dict(状態="入る" if picture_gate.check(s, px, st, sc.利確)[0] else "2倍に足りない")


def run_one(足, sc, model, log=None):
    """-> {形: dict(R, 出た時刻, 値段, 理由, 降りた分)}。主・JB・JB再・I325・I328。"""
    log = {} if log is None else log
    got = {}
    def pack(r):
        if r["できない"] or not r["終わった"]: return dict(R=None, 出た時刻=None, 値段=None, 理由=None, 部分=r["部分"])
        return dict(R=float(r["R"]), 出た時刻=r["出た時刻"], 値段=float(sum(p["値段"] * p["割合"] for p in r["部分"])), 理由=r["理由"], 部分=r["部分"])
    got["主"] = pack(B.走らせる(足, sc))
    got["JB"] = pack(B.走らせる(足, sc, jb_form(model, sc, log.setdefault("JB", []))))
    again = dict(got["JB"]); again["入り直し"] = None
    if got["JB"]["理由"] == "見込み":
        o = reentry(足, sc, got["JB"]["出た時刻"]); again["入り直し"] = o
        if o["状態"] == "入る":
            r = B.走らせる(足, B.場面(sc.s, o["時刻"], o["値段"], o["損切り"], sc.利確, id=sc.id))
            if r["できない"] or not r["終わった"]: again["R"] = None
            else: again.update(R=again["R"] + float(r["R"]), 出た時刻=r["出た時刻"], 値段=float(r["部分"][-1]["値段"]), 理由="入り直し" + r["理由"])
    got["JB再"] = again
    got["I325"] = pack(B.走らせる(足, sc, i325_form(sc, log.setdefault("I325", []))))
    got["I328"] = pack(B.走らせる(足, sc, i328_form(sc, log.setdefault("I328", []))))
    return got


def judge(entry, diff, R):
    """entry = 入る時刻の列。diff = 形 − 主。"""
    wk = pd.PeriodIndex(pd.to_datetime(entry), freq="W").astype(str)
    sums = pd.Series(np.asarray(diff, float)).groupby(np.asarray(wk)).sum().values
    rng = np.random.RandomState(SEED)
    null = (rng.randint(0, 2, (NPERM, len(sums))) * 2 - 1) @ sums
    p = (int(np.sum(null >= sums.sum() - 1e-12)) + 1) / (NPERM + 1)
    mean, total = float(np.mean(diff)), float(np.sum(R))
    return dict(回数=len(diff), 週=len(sums), 差の平均=mean, p=p, 合計=total, 答え="合格" if mean > 0 and p <= .05 and total > 0 else "まだ分からない")


def answer(足, scenes, model):
    rows = []
    for sc in scenes:
        g = run_one(足, sc, model)
        for name, r in g.items():
            rows.append(dict(id=sc.id, 形=name, 入る時刻=str(sc.入る時刻)[:16], 出た時刻="" if r["出た時刻"] is None else str(r["出た時刻"])[:16],
                             値段=r["値段"], 理由=r["理由"], R=r["R"], 主R=g["主"]["R"], 入り直し=(r.get("入り直し") or {}).get("状態", "")))
    X = pd.DataFrame(rows); J = {}
    for name in ("JB", "JB再", "I325", "I328"):
        q = X[(X.形 == name) & X.R.notna() & X.主R.notna()]
        J[name] = judge(q.入る時刻, q.R.astype(float) - q.主R.astype(float), q.R.astype(float))
    return X, J


# ---------------- 本物 ----------------
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def gates():
    os.chdir(ROOT)
    import study_gate
    study_gate.require(FOLDER.parent / "oudo1")
    import conditions_gate, looked_gate
    conditions_gate.require(FOLDER)
    D7 = pd.read_csv(TAB / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False)
    looked_gate.require(FOLDER, list(D7.id[D7["形"].isin(["e2", "c_cf"]) & D7["組_合わせ"].isin(["主", "重ね"])]))


def sources():
    return {f: sha(CODE / f) for f in ("step_jb_exit.py", "step_jb_states.py", "step_ix_base.py")} | {
        f: sha(TAB / f) for f in ("step_jb_states.csv.gz", "step_dw7_main.csv.gz")}


def main_learn():
    gates()
    if MARK.exists() or RESULT.exists(): raise SystemExit("止まる: 答え合わせの後は学び直さない")
    scenes = [sc for sc in B.主の場面() if S.START <= pd.Timestamp(sc.入る時刻) < MID]
    X = pd.read_csv(TAB / "step_jb_states.csv.gz", dtype={"id": str})
    X = X[X.id.isin({sc.id for sc in scenes})]
    df = S.load_df()
    m = learn(B.足(df[df.t < MID]), scenes, X) | dict(指紋=sources())
    MODEL.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    print("式を固定した: 売買", m["売買"], "行", m["行"], "C", m["C"], "指紋", sha(MODEL))


def main_answer():
    gates()
    if MARK.exists() or RESULT.exists(): raise SystemExit("止まる: 答え合わせは 1 回だけ(もうやった)")
    if not MODEL.exists(): raise SystemExit("止まる: 先に --段 学ぶ")
    m = json.loads(MODEL.read_text(encoding="utf-8"))
    if m["指紋"] != sources(): raise SystemExit("止まる: 学んだ時とプログラム・表が違う")
    足 = B.足(S.load_df())
    scenes = [sc for sc in B.主の場面() if MID <= pd.Timestamp(sc.入る時刻) < END]
    T = pd.read_csv(TAB / "ROYAL1_TRADES.csv.gz", dtype={"id": str}).set_index("id")
    bad = 0                                                  # 主が数えた表と同じかを先に(中身は出さない)
    for sc in scenes:
        r = B.走らせる(足, sc)
        if r["できない"] or not r["終わった"]: continue
        px = sum(p["値段"] * p["割合"] for p in r["部分"])
        bad += r["理由"] != T.at[sc.id, "理由"] or abs(px - float(T.at[sc.id, "出た値段"])) > 5e-4
    if bad: raise SystemExit(f"止まる: 主の結果が数えた表と違う {bad} 行")
    with open(MARK, "x", encoding="utf-8") as f: f.write("答え合わせを始めた。式の指紋 " + sha(MODEL) + "\n")
    X, J = answer(足, scenes, m)
    X.to_csv(RESULT, index=False, encoding="utf-8")
    head = "実験。観測専用 / 売買未使用。38B と I325・I328。後の年だけ。主と同じ回の差。\n式の指紋 " + sha(MODEL) + "\n"
    body = "\n".join(f"{k}: {v['回数']}回({v['週']}週) 差の平均 {v['差の平均']:+.4f} p {v['p']:.4f} 合計 {v['合計']:+.1f} → {v['答え']}" for k, v in J.items())
    TEXT.write_text(head + body + "\n", encoding="utf-8"); print(head + body)


if __name__ == "__main__":
    if sys.argv[1:] == ["--段", "学ぶ"]: main_learn()
    elif sys.argv[1:] == ["--段", "答え合わせ"]: main_answer()
    else: print(__doc__)
