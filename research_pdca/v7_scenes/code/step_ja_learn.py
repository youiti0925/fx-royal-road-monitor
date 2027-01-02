"""実験。観測専用 / READY通知不可 / 売買未使用。手順JA(PREREG_ROYAL1.md 追記 38 の 38A):入る前の値動き全部から「先に得」の確率を出し、上位を選ぶ。数字は全部 AI の仮。
材料 ア = tables/step_ja_features.csv.gz(64 列)、イ = ア + 45 項目(step_ck_items3)+ ヒント 24 列(oudo1/hint24_by_designer.py と同じ表)。
計算 式 = L2 ロジスティック(C 0.01)、木 = 浅い木の集まり(深さ 2・葉 60 以上・150 本)。合わせて 4 つ。
当てる物は「先に得」(tables/step_fq_first_real.csv)。一番良い 1 つは、主の損得(ROYAL1_RECORD の post_R)の、上位 3 分の 1 の平均で選ぶ(AI の仮)。
前の年 = 入る時刻 2022-02-11〜2023-01-31。出た時刻・着いた時刻が後の年の回は学びから外す。時間順の 5 つに分け、試す組の前後 10 日は学ばない。
境目 = 前の年の分けた試しの確率の上から 3 分の 1 の値。合格 = 後の年の選んだ側の平均 > 0、選ばなかった側より上、週の並べ替え(片側)5% 以下、100 回以上。
使い方
  python3 -B step_ja_learn.py --段 学ぶ          -> tables/step_ja_model.pkl・step_ja_fixed.json(1 回だけ)
  python3 -B step_ja_learn.py --段 答え合わせ    -> tables/step_ja_answer.json・step_ja_picks.csv(1 回だけ。2 回目は止まる)
  同じ 2 つに --作り物 DIR を付けると、門を通さず DIR の作り物の答え(record.csv.gz・first.csv)だけを読み、DIR に書く
  python3 -B step_ja_learn.py --試し a|b --始め n --回 m   作り物の答えで確かめる(本物の答えは読まない)
本物は study_gate が、この道具の名前が oudo1/PREREG.md に無いと止める。"""
import argparse
import hashlib
import importlib.util
import json
import os
import pickle
import warnings
import sys
from pathlib import Path
sys.dont_write_bytecode = True
warnings.filterwarnings("ignore", category=FutureWarning)
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression

CODE = Path(__file__).resolve().parent; FOLDER = CODE.parent; ROOT = FOLDER.parents[1]; TAB = FOLDER / "tables"
sys.path.insert(0, str(CODE)); sys.path.insert(0, str(ROOT / "scripts"))
import step_fq_hint_join as f  # noqa: E402
import step_ja_features as F  # noqa: E402

SPLIT, DAY10 = pd.Timestamp("2023-02-01"), pd.Timedelta(days=10)
HB_SHA = "1d2f8fa0efd4644ac4e27e161ac9d2204e08f86eb118703079efaaecf1b4689f"
CANDS = [(m, c) for m in ("ア", "イ") for c in ("式", "木")]
MIN_N, PERMS, LEVEL = 100, 10000, 0.05
WORK = F.WORK
INPUTS = [F.OUT, TAB / "step_ck_items3.csv.gz", TAB / "step_dw7_main.csv.gz", TAB / "step_hn_ways.csv.gz", TAB / "step_hj_ways2.csv.gz",
          TAB / "step_hb_ways3.csv.gz", Path(__file__).resolve(), CODE / "step_ja_features.py"]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def stop_if(bad, why):
    if bad: raise SystemExit("止まる: " + why)


def materials():
    """勝ち負けは読まない。-> (meta: id・entry・倍率(時刻順), {"ア": X, "イ": X})"""
    h = f.scenes()                                       # H・J(指紋を照らす)。時刻順
    stop_if(sha(TAB / "step_hb_ways3.csv.gz") != HB_SHA, "ボリンジャーの表が固定した時と違う")
    ids = list(h.id)
    rd = lambda p: pd.read_csv(p, comment="#", dtype=str, keep_default_na=False).set_index("id")
    A = pd.read_csv(F.OUT).set_index("id")
    M, K, B = rd(TAB / "step_dw7_main.csv.gz"), rd(TAB / "step_ck_items3.csv.gz"), rd(TAB / "step_hb_ways3.csv.gz")
    stop_if(set(A.index) != set(ids) or (A.loc[ids, "入る時刻_utc"].values != h["入る時刻_utc"].values).any(), "列の表の場面が主の表と合わない")
    stop_if((B.loc[ids, "入る時刻_utc"].values != h["入る時刻_utc"].values).any(), "ボリンジャーの表の場面が合わない")
    a = A.loc[ids, F.NAMES].astype(float)
    items = [k for k in K.columns if len(k) == 3 and k[0] == "K" and k[1:].isdigit()]
    stop_if(len(items) != 45, f"45 項目でない {len(items)}")
    cat = pd.get_dummies(K.loc[ids, items], prefix_sep="=").astype(float)
    num = lambda s: pd.to_numeric(s, errors="coerce")
    hints = pd.DataFrame({k: num(h[k]).values for k in f.COLS if k != "H1"}, index=ids)
    for v in ("両方", "ドルだけ", "円だけ", "どちらも逆"): hints[f"H1={v}"] = (h["H1"].values == v).astype(float)
    for k in [f"B{i}" for i in range(1, 7)]: hints[k] = num(B.loc[ids, k]).values
    meta = pd.DataFrame({"id": ids, "entry": pd.to_datetime(h["入る時刻_utc"]).values, "倍率": M.loc[ids, "倍率"].astype(float).values})
    return meta, {"ア": a.to_numpy(float), "イ": np.hstack([a.to_numpy(float), cat.to_numpy(float), hints.to_numpy(float)])}


class Formula:
    """空は学ぶ側のまん中の値、平均 0・ばらつき 1 にそろえ、±5 で切る。"""
    def fit(self, X, y):
        with np.errstate(all="ignore"):
            self.med = np.nan_to_num(np.nanmedian(np.where(np.isfinite(X), X, np.nan), axis=0))
        Z = np.where(np.isfinite(X), X, self.med); self.mu, sd = Z.mean(0), Z.std(0); self.sd = np.where(sd > 1e-9, sd, np.inf)
        self.m = LogisticRegression(C=0.01, max_iter=2000).fit(self._z(X), y); return self

    def _z(self, X): return np.clip((np.where(np.isfinite(X), X, self.med) - self.mu) / self.sd, -5, 5)

    def predict(self, X): return self.m.predict_proba(self._z(X))[:, 1]


class Trees:
    def fit(self, X, y):
        self.m = HistGradientBoostingClassifier(max_depth=2, min_samples_leaf=60, learning_rate=0.02, max_iter=150, l2_regularization=1.0,
                                                early_stopping=False, random_state=38).fit(X, y); return self

    def predict(self, X): return self.m.predict_proba(X)[:, 1]


MODEL = {"式": Formula, "木": Trees}


def learn(meta, X, Y):
    """Y = id を索引に first(1/0/nan)・R・done(出た時と着いた時の遅い方)。前の年の行だけを渡す。-> 固定する物"""
    use = ((meta.entry < SPLIT) & meta.id.isin(Y.index)).to_numpy()
    y = Y.reindex(meta.id[use]); keep = (y.R.notna() & (y.done < SPLIT)).to_numpy()
    rows = np.flatnonzero(use)[keep]; y = y[keep]
    t = meta.entry.to_numpy()[rows]; first, R = y["first"].to_numpy(float), y.R.to_numpy(float)
    stop_if((np.diff(t) < np.timedelta64(0, "ns")).any(), "時間順でない")
    folds = np.array_split(np.arange(len(rows)), 5); table, best = [], None
    for m, c in CANDS:
        oof = np.full(len(rows), np.nan)
        for te in folds:
            far = (t < t[te[0]] - DAY10.to_numpy()) | (t > t[te[-1]] + DAY10.to_numpy())
            tr = np.flatnonzero(far & ~np.isnan(first))
            oof[te] = MODEL[c]().fit(X[m][rows[tr]], first[tr]).predict(X[m][rows[te]])
        thr = float(np.quantile(oof, 2 / 3)); sel = oof >= thr - 1e-12
        row = dict(材料=m, 計算=c, 境目=thr, 選んだ回=int(sel.sum()), 選んだ平均=float(R[sel].mean()), ほかの平均=float(R[~sel].mean()) if (~sel).any() else None)
        table.append(row)
        if best is None or row["選んだ平均"] > best["選んだ平均"]: best = row
    k = ~np.isnan(first)
    model = MODEL[best["計算"]]().fit(X[best["材料"]][rows[k]], first[k])
    return dict(材料=best["材料"], 計算=best["計算"], 境目=best["境目"], 学んだ回=int(k.sum()), 四つ=table), model


def judge(meta, X, Y, fixed, model, perms=PERMS):
    """後の年だけ。週のかたまりの順を並べ替えて、選んだ側 − 選ばなかった側 の片側の確率を出す。"""
    use = ((meta.entry >= SPLIT) & meta.id.isin(Y.index)).to_numpy()
    R = Y.reindex(meta.id[use]).R.to_numpy(float); keep = ~np.isnan(R); rows = np.flatnonzero(use)[keep]; R = R[keep]
    p = model.predict(X[fixed["材料"]][rows]); sel = p >= fixed["境目"] - 1e-12
    n = int(sel.sum()); out = dict(後の年の回=len(R), 選んだ回=n, 選ばなかった回=len(R) - n)
    if not 0 < n < len(R): return out | dict(合格=False, 理由="片側が 0 回"), rows, p, sel
    diff = R[sel].mean() - R[~sel].mean()
    week = pd.to_datetime(meta.entry.to_numpy()[rows]).strftime("%G-%V").to_numpy()
    P = f.perm_index(week, "日の並び", perms, 20270138)
    S = R[P] @ sel.astype(float); null = S / n - (R.sum() - S) / (len(R) - n)
    pv = float((1 + (null >= diff - 1e-12).sum()) / (1 + perms))
    out |= dict(選んだ平均=float(R[sel].mean()), ほかの平均=float(R[~sel].mean()), 差=float(diff), 週の並べ替えp=pv,
                合格=bool(n >= MIN_N and R[sel].mean() > 0 and diff > 0 and pv <= LEVEL))
    return out, rows, p, sel


# ---------------- 本物・作り物の答えを読む ----------------
def gates():
    """step_iz_compare.gates_real と同じ順。1 つでも通らなければ、答えを読む前に止まる。"""
    sp = importlib.util.spec_from_file_location("ja_iz", CODE / "step_iz_compare.py"); IZ = importlib.util.module_from_spec(sp); sys.modules["ja_iz"] = IZ; sp.loader.exec_module(IZ)
    IZ.gate_counted()
    os.chdir(ROOT)
    import study_gate
    study_gate.require(FOLDER.parent / "oudo1")
    import conditions_gate, looked_gate, table_gate
    conditions_gate.require(FOLDER)
    RC = IZ._load("ja_rc", "royal_count.py"); table_gate.require(FOLDER, RC.TABLE, RC.must())
    D7 = IZ.rd(TAB / "step_dw7_main.csv.gz")
    looked_gate.require(FOLDER, list(D7.id[D7["形"].isin(["e2", "c_cf"]) & D7["組_合わせ"].isin(["主", "重ね"])]))
    IZ.same_as_counted()


def answers(meta, later, fake):
    """later=False は前の年の id の答えだけ、True は後の年の id の答えだけを残す。"""
    rec, first = (fake / "record.csv.gz", fake / "first.csv") if fake else (TAB / "ROYAL1_RECORD.csv.gz", TAB / "step_fq_first_real.csv")
    ids = set(meta.id[(meta.entry >= SPLIT) == later])
    def rd(p):
        x = pd.read_csv(p, comment="#", dtype=str, keep_default_na=False); return x[x.id.isin(ids)].set_index("id")
    r, a = rd(rec), rd(first)
    stop_if(set(r.index) != ids or set(a.index) != ids, f"答えの無い場面がある {len(ids - set(r.index))}・{len(ids - set(a.index))}")
    stop_if(set(a["先に得"]) - {"○", "×", "分からない", ""}, "先に得に知らない値")
    t = lambda s: pd.to_datetime(s.where(s.str.match(r"20\d\d-")), errors="coerce", format="mixed")
    out = pd.to_datetime(meta.set_index("id").entry)
    done = pd.concat([t(r["結果_出た時刻"]), t(a["着いた時刻"]).reindex(r.index)], axis=1).max(axis=1)
    stop_if((done.dropna() < out.loc[done.dropna().index].dt.floor("D")).any(), "出た時刻が入る日より前")
    return pd.DataFrame({"first": a["先に得"].map({"○": 1.0, "×": 0.0}).reindex(r.index), "R": pd.to_numeric(r["post_R"], errors="coerce"), "done": done})


def stage(name, fake):
    if fake:
        fake = Path(fake).resolve(); stop_if(fake.is_relative_to(ROOT), "作り物の置き場は repo の外")
        stop_if(not (fake / "record.csv.gz").is_file() or "作り物" not in pd.read_csv(fake / "record.csv.gz", nrows=0).columns, "作り物の印が無い")
    out = fake or TAB
    model_f, fixed_f, ans_f, pick_f = (out / n for n in ("step_ja_model.pkl", "step_ja_fixed.json", "step_ja_answer.json", "step_ja_picks.csv"))
    stop_if(ans_f.exists(), "答え合わせはもうやってある(1 回だけ)")
    if name == "学ぶ":
        stop_if(fixed_f.exists() or model_f.exists(), "もう固定してある")
    else:
        stop_if(not fixed_f.exists() or not model_f.exists(), "先に --段 学ぶ")
    if not fake: gates()
    meta, X = materials()
    if name == "学ぶ":
        fixed, model = learn(meta, X, answers(meta, False, fake))
        model_f.write_bytes(pickle.dumps(model))
        fixed["指紋"] = {p.name: sha(p) for p in INPUTS} | {model_f.name: sha(model_f)}
        fixed_f.write_text(json.dumps(fixed, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(fixed, ensure_ascii=False, indent=1)); print("固定の指紋", sha(fixed_f))
        return
    fixed = json.loads(fixed_f.read_text(encoding="utf-8"))
    now = {p.name: sha(p) for p in INPUTS} | {model_f.name: sha(model_f)}
    stop_if(now != fixed["指紋"], f"固定した後に中身が替わった {[k for k in now if now[k] != fixed['指紋'].get(k)]}")
    model = pickle.loads(model_f.read_bytes())
    with open(ans_f, "x", encoding="utf-8") as h:        # 先に場所を取る。途中で落ちても 2 回目は開けない
        res, rows, p, sel = judge(meta, X, answers(meta, True, fake), fixed, model)
        h.write(json.dumps(res, ensure_ascii=False, indent=1))
    pd.DataFrame({"id": meta.id.to_numpy()[rows], "確率": p.round(4), "選んだ": np.where(sel, "○", "×")}).to_csv(pick_f, index=False)
    print(json.dumps(res, ensure_ascii=False, indent=1))


# ---------------- 作り物の答えで確かめる(本物の答えは読まない)----------------
def fake_answers(rng, meta, p):
    """p = 場面ごとの「先に得」の確率。先に損切り幅だけ得へ行った回は 2/(k+1) で利確(k 倍)まで行く。-> 確率 0.5 なら平均 0。"""
    k = meta["倍率"].to_numpy(); first = rng.random(len(meta)) < p; win = first & (rng.random(len(meta)) < 2 / (k + 1))
    return pd.DataFrame({"first": first.astype(float), "R": np.where(win, k, -1.0), "done": meta.entry + pd.Timedelta(hours=6)}).set_index(meta.id)


def trial(kind, start, n):
    meta, X = materials()
    na = len(F.NAMES); out = WORK / f"fake_{kind}_{start}.jsonl"
    hint_cols = list(range(X["イ"].shape[1] - 6, X["イ"].shape[1]))                 # イにしか無い列(B1〜B6)
    with open(out, "w") as h:
        for i in range(start, start + n):
            for delta in ([0] if kind == "a" else [10, 20]):
                rng = np.random.default_rng([38, i, delta]); p = np.full(len(meta), 0.5); where = None
                if kind == "a" and i % 2:                                           # 半分は週ごとにまとまって勝つ形
                    _, w = np.unique(meta.entry.dt.strftime("%G-%V"), return_inverse=True); p = 0.5 + rng.choice([-0.3, 0.3], w.max() + 1)[w]
                if delta:
                    where = "ア" if i % 2 == 0 else "イだけ"
                    m, col = ("ア", int(rng.integers(na))) if where == "ア" else ("イ", int(rng.choice(hint_cols)))
                    v = X[m][:, col]; v = np.where(np.isfinite(v), v, np.nanmedian(v)) + 1e-9 * rng.random(len(v))
                    top = v > np.quantile(v, 2 / 3); p = p + np.where(top, delta / 100, -delta / 200)
                Y = fake_answers(rng, meta, p)
                fixed, model = learn(meta, X, Y[(meta.entry < SPLIT).to_numpy()])
                res = judge(meta, X, Y, fixed, model, 2000)[0]
                h.write(json.dumps(dict(i=i, 点=delta, 所=where, まとまり=bool(kind == "a" and i % 2), 材料=fixed["材料"], 計算=fixed["計算"],
                                        合格=res["合格"], p=res.get("週の並べ替えp"), 回=res["選んだ回"]), ensure_ascii=False) + "\n"); h.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--段", choices=["学ぶ", "答え合わせ"]); ap.add_argument("--作り物"); ap.add_argument("--試し", choices=["a", "b"])
    ap.add_argument("--始め", type=int, default=0); ap.add_argument("--回", type=int, default=10)
    a = vars(ap.parse_args())
    if a["試し"]: return trial(a["試し"], a["始め"], a["回"])
    if not a["段"]: ap.error("--段 か --試し")
    stage(a["段"], a["作り物"])


if __name__ == "__main__":
    main()
