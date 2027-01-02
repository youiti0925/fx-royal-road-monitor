"""実験。観測専用 / READY通知不可 / 売買未使用。手順 RV(1): 王道を数えた後の「1 回ずつの振り返り」(K59・M703)の表。共通の読み込みもここ。
  python3 -B step_rv_tables.py --作り物                      本物の場面の形 40 回 + 作り物の結果(乱歩)。出力は scratchpad だけ
  python3 -B step_rv_tables.py --許し 王道を1回数えた後        本物(ROYAL1_RESULT.json が無ければ止まる)
出す物: TRADES_royal1.csv(review_gate が読む)、REVIEW_royal1_下書き.csv、BUNRUI_royal1.csv(M555 の 4 つの分け。空)。
数える回 = 組が「主」+「三角だけの主」○。重ねは入れない。
機械が埋めるのは、そろっていた条件・足りなかった条件(45 項目の ○×)、上の足の向き(K08)、ファンダ(入る前の 4 つの値が味方か逆か)だけ。
入るべきでなかったか・損切り・入る所・線や根拠・数える前の記録が今も正しいか は空(絵を見て人が書く。空のままでは門が止まる)。"""
import argparse
import importlib.util
import sys
import zlib
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parents[1]
ROOT = FOLDER.parents[1]
TAB = FOLDER / "tables"
import importlib.util as _ilu
_sp_bn = _ilu.spec_from_file_location("rv_tables_bn", Path(__file__).resolve().parent / "step_bn_common.py"); BN = _ilu.module_from_spec(_sp_bn); _sp_bn.loader.exec_module(BN)
SCRATCH = Path("/tmp/claude-0/s/297670254253/scratchpad/rv")
sys.path.insert(0, str(ROOT / "scripts"))
import review_gate  # noqa: E402
import step_rh_fake as RH  # noqa: E402

PLACE = None      # --作り物置き場 の場所

PASSWORD, ROUND, FAKE_N = "王道を1回数えた後", "royal1", 40
MACHINE = ("aligned", "missing", "against_higher_tf", "against_fundamentals")
HUMAN = tuple(c for c in review_gate.COLS if c not in MACHINE)
BUNRUI = ("入る時が悪い", "逃げる所だった", "両方", "価値が無い")


def read(p):
    return pd.read_csv(p, dtype=str, keep_default_na=False, comment="#")


def load_module(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def mode(argv=None, extra=()):
    global PLACE
    PLACE, argv = RH.place(list(sys.argv[1:] if argv is None else argv))
    ap = argparse.ArgumentParser(); ap.add_argument("--作り物", action="store_true", dest="fake"); ap.add_argument("--許し", dest="p")
    for a in extra: ap.add_argument(a, action="store_true")
    a = ap.parse_args(argv); a.place = PLACE
    if PLACE: a.fake = True
    if a.fake: return a
    if a.p != PASSWORD: sys.exit("止まる: 本物は王道を 1 回数えた後だけ。--許し の言葉が要る(試しは --作り物)")
    if not (TAB / "ROYAL1_RESULT.json").exists(): sys.exit("止まる: 王道をまだ 1 回数えていない")
    import study_gate
    study_gate.require(FOLDER.parent / "oudo1")
    BN.check_counted(TAB)
    return a


def items_path(fake):
    if PLACE and (PLACE / "step_ck_items3.csv.gz").exists(): return PLACE / "step_ck_items3.csv.gz"
    p = TAB / "step_ck_items3.csv.gz"
    if p.exists(): return p
    if not fake: sys.exit(f"止まる: 45 項目の表が無い {p.name}")
    return TAB / "step_ck_items.csv.gz"


def main_rows():
    m = read(TAB / "step_dw7_main.csv.gz"); return m.set_index("id", drop=False)


def walk(r, bars_cap=14400):
    """作り物の 1 分足(乱歩)。入る値段から始め、損切りか利確に着いた後 2 時間まで。-> (足, 結果の行)"""
    s = 1 if r["向き"] == "買い" else -1; E, st, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確")); sp = 0.004
    rng = np.random.default_rng(zlib.crc32(r["id"].encode()))
    path = np.r_[0, np.cumsum(rng.normal(0, 0.008, bars_cap * 4))].reshape(-1)[:bars_cap * 4 + 1]
    bid0 = E - sp if s > 0 else E; q = bid0 + path
    o, c = q[:-1:4], q[4::4]; seg = np.lib.stride_tricks.sliding_window_view(q, 5)[::4]
    h, l = seg.max(1), seg.min(1)
    good, bad = (h, l) if s > 0 else (l + sp, h + sp)
    hit = np.flatnonzero((s * (good - tp) >= -1e-9) | (s * (bad - st) <= 1e-9))
    k = int(hit[0]) if len(hit) else None; end = len(o) if k is None else min(len(o), k + 121)
    t = pd.date_range(r["入る時刻_utc"], periods=end, freq="min")
    m = pd.DataFrame({"t": t, "BidOpen": o[:end], "BidHigh": h[:end], "BidLow": l[:end], "BidClose": c[:end]})
    for a in ("Open", "High", "Low", "Close"): m["Ask" + a] = m["Bid" + a] + sp
    if k is None: why, out_px, out_t = "まだ", "", ""
    else:
        why = "損切り" if s * (bad[k] - st) <= 1e-9 else "利確"; out_px = f"{st if why == '損切り' else tp:.3f}"; out_t = str(t[k])[:16].replace(" ", "T")
    res = {"id": r["id"], "向き": r["向き"], "入る時刻": r["入る時刻_utc"][:16], "出た時刻": out_t, "理由": why, "入る値段": r["入る値段"], "出た値段": out_px, "損切り": r["損切り"], "利確": r["利確"], "組": "主", "三角だけの主": ""}
    return m, res


def group_name(r):
    return RH.BESIDE["三角だけの主"] if r.get("三角だけの主") == "○" and r.get("組") != "主" else RH.MAIN_NAME if r.get("組") == "主" else RH.BESIDE["主+重ね"]


def synth(r):
    """置き場の結果の表の 1 回に合わせた作り物の 1 分足(本物の値動きは読まない)。出る足で初めて損切りか利確に着く。"""
    s = 1 if r["向き"] == "買い" else -1; E, st, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確")); sp = 0.004
    rng = np.random.default_rng(zlib.crc32(r["id"].encode()))
    a = pd.Timestamp(r["入る時刻"]); z = pd.Timestamp(r["出た時刻"]) if r["出た時刻"] else None
    k = 2880 if z is None else int(min(max((z - a) / pd.Timedelta(minutes=1), 0), 20000))
    unit = abs(E - st); lo, hi = min(st, tp) + unit / 10, max(st, tp) - unit / 10
    x = E if z is None else float(r["出た値段"])
    path = np.clip(np.linspace(E, x, k + 1) + np.r_[0, rng.normal(0, unit / 6, k)], lo, hi); path[0] = E
    if z is not None: path = np.r_[path[:k], x, x + np.cumsum(rng.normal(0, unit / 12, 120))]
    o = np.r_[E, path[:-1]]; h = np.maximum(o, path) + .001; l = np.minimum(o, path) - .001
    if z is not None: h[k], l[k] = (x, l[k]) if (x - E) * s > 0 and s > 0 or (x - E) * s < 0 and s < 0 else (h[k], x)
    m = pd.DataFrame({"t": pd.date_range(a, periods=len(path), freq="min"), "BidOpen": o, "BidHigh": h, "BidLow": l, "BidClose": path})
    if s < 0:
        for c in ("BidOpen", "BidHigh", "BidLow", "BidClose"): m[c] -= sp
    for c in ("Open", "High", "Low", "Close"): m["Ask" + c] = m["Bid" + c] + sp
    return m


def fake_scenes():
    """本物の主の場面から 40。時期を離す(同じ絵に前の場面の後が写らないように)。45 項目の表にある id だけ。"""
    m = main_rows(); m = m[m["組_合わせ"] == "主"]; have = set(read(items_path(True)).id)
    m = m[m.id.str.removesuffix("_cf").isin(have)].sort_values("入る時刻_utc"); tri = m[m["形"] == "c_cf"]; rest = m[m["形"] == "e2"]
    pick = rest.iloc[np.linspace(0, len(rest) - 1, FAKE_N - 2).astype(int)]
    return pd.concat([pick, tri.iloc[[len(tri) // 4, 3 * len(tri) // 4]]]).sort_values("入る時刻_utc")


def trades(fake):
    """-> (結果の表(1 回 1 行。pips と勝ち負け付き), {id: 入った後の 1 分足})"""
    paths = {}
    if PLACE:      # 置き場の表(1 行目が「# にせの結果」)。本物の入った後の値動きは読まない
        T = RH.read(PLACE, "ROYAL1_TRADES.csv.gz")
        if T.id.duplicated().any(): sys.exit("止まる: 同じ回が 2 行ある")
        T = T[(T["組"] == "主") | (T["三角だけの主"] == "○")].reset_index(drop=True)
        paths = {r["id"]: synth(r) for r in T.to_dict("records")}
    elif fake:
        rows = []
        for r in fake_scenes().to_dict("records"):
            paths[r["id"]], res = walk(r); rows.append(res)
        T = pd.DataFrame(rows)
    else:
        T = read(TAB / "ROYAL1_TRADES.csv.gz"); T = T[(T["組"] == "主") | (T["三角だけの主"] == "○")].reset_index(drop=True)
        F = load_module("rv_first", FOLDER / "code/step_fq_first.py"); m1 = F.load()
        for r in T.to_dict("records"):
            a = pd.Timestamp(r["入る時刻"]); z = pd.Timestamp(r["出た時刻"]) + pd.Timedelta(hours=2) if r["出た時刻"] else m1.t.iat[-1]
            paths[r["id"]] = m1[(m1.t >= a) & (m1.t <= z)].reset_index(drop=True)
    T = T.assign(数える組の名前=[group_name(r) for r in T.to_dict("records")])
    sg = np.where(T["向き"] == "買い", 1, -1)
    pips = 100 * sg * (pd.to_numeric(T["出た値段"], errors="coerce") - T["入る値段"].astype(float))
    T = T.assign(pips=pips.round(1), 勝ち負け=np.where(pips.isna(), "まだ", np.where(pips > 0, "勝ち", "負け")))
    return T, paths


def tables(fake):
    T, _ = trades(fake); I = read(items_path(fake)).set_index("id"); req = read(FOLDER / "items45.csv"); name = dict(zip(req.id, req["name"]))
    C = load_module("rv_checks", ROOT / "research_pdca/v7_checks/code/checks.py"); daily = C.load_daily()
    look = read(FOLDER / "LOOKED.csv").set_index("name") if (FOLDER / "LOOKED.csv").exists() else None
    draft, wake = [], []
    for r in T.to_dict("records"):
        i = r["id"]; row = {"name": i, "数える組の名前": r["数える組の名前"], "勝ち負け": r["勝ち負け"], "pips": r["pips"], "向き": r["向き"], "入る時刻_utc": r["入る時刻"]}
        key = i.removesuffix("_cf") if fake and i not in I.index else i       # 古い表は三角の id に _cf が無い(作り物の時だけ代える)
        have = key in I.index; v = {k: (I.at[key, k] if have and k in I.columns else "") for k in name if k != "K59"}
        word = lambda mark: " / ".join(f"{k} {name[k]}" for k in v if v[k] == mark) or "なし"
        row["aligned"] = word("○") if have else "45項目の表に無い"; row["missing"] = word("×") if have else "45項目の表に無い"
        row["分からない項目"] = " ".join(k for k in v if v[k] not in ("○", "×", "対象外")); row["対象外の項目"] = " ".join(k for k in v if v[k] == "対象外")
        row["against_higher_tf"] = {"○": "逆らっていない(K08○)", "×": "逆らっている(K08×)"}.get(v.get("K08", ""), "分からない(K08)")
        sg = 1 if r["向き"] == "買い" else -1; parts = C.k01(pd.Timestamp(r["入る時刻"]), sg, daily)[1]
        words = {k: ("集めていない" if p[0] is None else C.side_word(sg, p[0])) for k, p in parts.items()}
        row["against_fundamentals"] = f"逆 {sum(w == '逆' for w in words.values())}/{len(words)}(" + "・".join(f"{k}={w}" for k, w in words.items()) + ")"
        row |= {c: "" for c in HUMAN}
        row["数える前の記録(参考)"] = f"{look.at[i, 'enter']}: {look.at[i, 'reason']}" if look is not None and i in look.index else ""
        draft.append(row); wake.append({"name": i, "数える組の名前": r["数える組の名前"], "勝ち負け": r["勝ち負け"], "pips": r["pips"]} | {c: "" for c in BUNRUI})
    out = PLACE or (SCRATCH if fake else FOLDER); out.mkdir(parents=True, exist_ok=True)
    files = [out / f"TRADES_{ROUND}.csv", out / f"REVIEW_{ROUND}_下書き.csv", out / f"BUNRUI_{ROUND}.csv"]
    if not fake and any(p.exists() for p in files): sys.exit("止まる: もうある(書き込んだ物を消さない)")
    if PLACE: files = [RH.out(PLACE, p.name) for p in files]
    T.rename(columns={"id": "name"}).to_csv(files[0], index=False, encoding="utf-8")
    pd.DataFrame(draft).to_csv(files[1], index=False, encoding="utf-8"); pd.DataFrame(wake).to_csv(files[2], index=False, encoding="utf-8")
    return files, T


def main():
    a = mode()
    files, T = tables(a.fake)
    for n, g in T.groupby("数える組の名前"): print("組", n, "回数", len(g), g["勝ち負け"].value_counts().to_dict())
    print(*files, sep="\n")
    if a.fake and not PLACE:      # 空があれば門が止まる事の確かめ
        check = SCRATCH / "gate"; check.mkdir(exist_ok=True)
        (check / f"TRADES_{ROUND}.csv").write_text(files[0].read_text(encoding="utf-8"), encoding="utf-8")
        print("下書きを置く前:", review_gate.check(check, ROUND)[:1]) if not (check / f"REVIEW_{ROUND}.csv").exists() else None
        d = read(files[1]); d.to_csv(check / f"REVIEW_{ROUND}.csv", index=False, encoding="utf-8")
        bad = review_gate.check(check, ROUND); print("下書きのまま:", len(bad), "件で止まる", bad[:5])
        for c in HUMAN: d[c] = "試し"
        d.to_csv(check / f"REVIEW_{ROUND}.csv", index=False, encoding="utf-8"); print("空を埋めた後:", len(review_gate.check(check, ROUND)), "件")
        (check / f"REVIEW_{ROUND}.csv").unlink()


if __name__ == "__main__":
    main()
