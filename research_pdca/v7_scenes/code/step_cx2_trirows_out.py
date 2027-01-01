"""実験。観測専用 / READY通知不可 / 売買未使用。step_cx2_trirows.py の段の結果を表にまとめ、数え、絵 6 枚を描く。勝ち負けは計算しない。
python -B code/step_cx2_trirows_out.py table / pics / k24(K24 だけ取り直す)"""
import gzip
import importlib.util
import pickle
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import picture_gate as PG                                        # 見出しと入る所の文字は必ずここから
T = _load("tro", "step_cx2_trirows.py")
np, pd, rd, OK, NG = T.np, T.pd, T.rd, T.OK, T.NG
ITEMS = [l for l in pd.read_csv(HERE / "items45.csv", comment="#", dtype=str).id]
OUTTAB = TAB / "step_cx2_trirows.csv.gz"


def ban():
    got = set(re.findall(r"\b(?:R\d{4}|X\d{4}|BL\d{4})\b", next(l for l in (HERE / "FINAL32.md").read_text(encoding="utf-8").splitlines() if "最後の 20(" in l))); assert len(got) == 20
    return got


def k24_col(confirmed=True):
    """-> 元の id ごとの K24 の主(step_cz_k24_tri)。組=確かめ後 / 今の形。"""
    K = rd("step_cz_k24_tri.csv.gz"); K = K[K.組 == ("確かめ後" if confirmed else "今の形")]
    K = K.assign(id=K.id.str.replace("_cf", "", regex=False)).set_index("id")["K24_tri_main" if "K24_tri_main" in K.columns else "K24_tri"]
    assert K.index.is_unique
    return K


def k24():
    """K24 だけ取り直して trirows と数の表を書き直す(1 つの命令)。"""
    head = gzip.decompress(OUTTAB.read_bytes()).decode().split("\n", 1)[0] + "\n"
    R = rd(OUTTAB.name); K = k24_col(); assert set(R.元のid) <= set(K.index)
    old = R.K24.copy(); R["K24"] = [K[i] for i in R.元のid]
    OUTTAB.write_bytes(gzip.compress((head + R.to_csv(index=False)).encode(), mtime=0))
    C = pd.read_csv(TAB / "step_cx2_trirows_counts.csv"); j = C.index[C["item"] == "K24"][0]
    for w, a in (("○", OK), ("×", NG), ("まだ", "まだ")): C.loc[j, f"確かめ89_{w}"] = int((R.K24 == a).sum())
    C.loc[j, "確かめ89_ほか"] = int((~R.K24.isin([OK, NG, "まだ"])).sum())
    C.to_csv(TAB / "step_cx2_trirows_counts.csv", index=False)
    print("K24", R.K24.value_counts().to_dict(), "変わった行", int((old != R.K24).sum()))


def merged(s):
    """主に使う答え = 三角の行の作り方(s5)+ 後の列(s7)+ K09・K47〜K50(s6)。"""
    R = T.rows_frame(s).set_index("id", drop=False); o7, o6 = T.load("s7", s), T.load("s6", s); o5 = T.load("s5", s)
    rows = []
    for i in R.id:
        r = R.loc[i].to_dict(); raw = {k: r[k] for k in ITEMS}
        for k, v in o7[i].items():
            if k in ITEMS: r[k] = v
        r.update({k: v for k, v in o6[i].items() if k in ITEMS}); r.update({f"{k}_chain": v for k, v in raw.items()})
        r["K41_name"] = o5[i]["K41_name"]; r["K33_step"] = o7[i]["K33_step"]; r["brk_t"] = o7[i]["brk_t"]
        r["K42_body"] = o7[i]["K42_body"]; r["K42_lastbar"] = raw["K42"]
        for k in T.load("s5", s)[i]["o"]:
            r.setdefault(k, o5[i]["o"][k])
        rows.append(r)
    X = pd.DataFrame(rows).astype(str)
    K = k24_col(T.base_set(s) == "cf")
    assert set(X.id) <= set(K.index), "K24 の表に無い行"
    X["K24"] = [K[i] for i in X.id]
    if T.base_set(s) == "cf": X["K44"] = [T.load("k44", "cf")[i] for i in X.id]
    else: X["K44"] = [rd("step_bn_items2.csv.gz").set_index("id").K44[i] for i in X.id]
    return X


def table():
    CF = _load("trcf", "step_cf_held.py"); N = CF.N; A = _load("trau", "step_au_table.py"); m1, _c = A.S.load(A.CACHE); d = A.read.prep(_c)
    cy = rd("step_cy_trades.csv.gz"); conf = rd("step_cx2_tri_confirmed.csv.gz").set_index("id"); Y = T.ids_of("cf")[1]; ev = rd("step_bn_events.csv.gz").set_index("id")
    X = merged("cf"); W = _load("trcy", "step_cy_build.py"); mt = m1.t.values.astype("datetime64[ns]")
    line = cy[(cy.形 == "e2") & (cy.CY != "落ちた")]
    q = line.merge(ev[["brk_t", "line_tf", "line_key"]], left_on="id", right_index=True, how="left", validate="1:1")
    U = pd.DataFrame(dict(id=q.id, side=q["向き"], t=q.入る時刻_utc, brk_t=q.brk_t, tf_rank=q.line_tf.map(N.TFRANK), line_key=q.line_key, e2_px=q.入る値段, stop=q.損切り, tp=q.利確))
    V = pd.DataFrame([dict(id=r.id + "_cf", side=r.向き, t=r.入る時刻_utc, brk_t=conf.at[r.id, "次の足_終わり"], tf_rank=N.TFRANK[Y.at[r.id, "tf"]],
                           line_key=ev.line_key[r.id] if r.id in ev.index and ev.side[r.id] == r.向き else "TC" + r.id, e2_px=r.入る値段, stop=r.損切り, tp=r.利確) for r in X.itertuples()])
    U = pd.concat([U, V], ignore_index=True).assign(e2_t="", src="行", e2_status="入る")
    mm = dict(t=mt, bl=m1.BidLow.values.astype(float), bh=m1.BidHigh.values.astype(float), ah=m1.AskHigh.values.astype(float), al=m1.AskLow.values.astype(float))
    H = N.holding(mm, U); assert ((H.held_same_side == "○") | (H.opens == "○")).all(); held = dict(zip(U.id, H.held_same_side))  # 主・重ねの決まりは step_cy_build.py「持っているか」と同じ(step_bn_events.holding: 同じ向きを持っていれば重ね)
    print("線の行で、確かめ後の三角を混ぜると主・重ねが変わる行", sum(("主" if held[r.id] == NG else "重ね") != r.数える組 for r in line.itertuples()), "/", len(line), "混ぜる前の主", int((line.数える組 == "主").sum()), "混ぜた後", sum(held[r.id] == NG for r in line.itertuples()))
    rows = []; seen = {}; BAN = ban()
    order = X.assign(_t=X.入る時刻_utc).sort_values(["_t", "id"])
    dup = {}
    for r in order.itertuples():
        k = (r.入る時刻_utc, r.向き); dup[r.id] = OK if k in seen else NG; seen.setdefault(k, r.id)
    lt = pd.to_datetime(line.入る時刻_utc)
    for x in X.to_dict("records"):
        i = x["id"]; c_ = conf.loc[i]; y = Y.loc[i]; o = {k: "" for k in cy.columns}
        o.update({k: v for k, v in x.items() if k in cy.columns})
        E, S, G = float(x["入る値段"]), float(x["損切り"]), float(x["利確"]); sg = 1 if x["向き"] == "買い" else -1; Te = np.datetime64(x["入る時刻_utc"], "ns")
        k = int(np.searchsorted(mt, Te, "left")); sp = round(100 * float(m1.AskOpen.iat[k] - m1.BidOpen.iat[k]), 1)
        _ok, risk, gain, rr = PG.check(sg, E, S, G)
        o.update(id=i + "_cf", 形="c", スプレッド=str(sp), 線の種類="三角", held_main=held[i + "_cf"], 数える組="主" if held[i + "_cf"] == NG else "重ね", rr=str(round(rr, 2)), 利確_pips=str(gain),
                 利確100pips超=OK if gain > 100 else NG, 利確の種類=c_.確かめ_利確の壁, 利確_またぎ回数24h=str(W.A.crossings(d, Te, G)), 足の穴="×",
                 spread_rr=str(round((gain - sp) / (risk + sp), 3)), spread_K56=OK if gain - sp >= 2 * (risk + sp) - 1e-9 else NG, K56_spread=OK if gain - sp >= 2 * (risk + sp) - 1e-9 else NG,
                 stop_at_open=OK if sg * (float((m1.BidOpen if sg > 0 else m1.AskOpen).iat[k]) - S) <= 5e-4 else NG,
                 線からの離れ_pips=str(round(100 * sg * (E - float(y["c_line_px"])), 1)), 線からの離れ_ATR=str(round(sg * (E - float(y["c_line_px"])) / float(d.X["atr"]["M5"][d.n_at("M5", Te) - 1]), 2)))
        same = line[line["向き"] == x["向き"]]
        near = OK if (abs(pd.to_datetime(same.入る時刻_utc) - pd.Timestamp(Te)) <= pd.Timedelta("30min")).any() else NG
        o.update(元のid=i, 確かめ_向きは今と=c_.向きが今と, 印_同じ抜けの2行目以後=c_.同じ抜けの2行目以後, 印_時刻と向きが同じ行あり=dup[i], 印_線の場面と30分以内同じ向き=near,
                 印_最後の20=OK if i in BAN else NG, K42_out=T.load("s1", "cf")[i]["K42_out"], K42_lastbar=x["K42_lastbar"], K42_body=x["K42_body"], brk_t=x["brk_t"], K33_step=x["K33_step"])
        rows.append(o)
    R = pd.DataFrame(rows); assert len(R) == len(X) and R.id.is_unique
    OUTTAB.write_bytes(gzip.compress(("# 実験。観測専用 / READY通知不可 / 売買未使用。三角の主=確かめてから入る形(2倍以上の行)。列の並びは step_cy_trades と同じ+後ろに印。45項目は入る時刻。勝ち負けは計算していない。作り方 code/step_cx2_trirows.py, _out.py。\n" + R.to_csv(index=False)).encode(), mtime=0))
    print("行", len(R), R.数える組.value_counts().to_dict(), {k: int((R[k] == OK).sum()) for k in R.columns if k.startswith("印_")}, "向き", R.向き.value_counts().to_dict())
    print("K28 が ○ でない", R[R.K28 != OK][["id", "K28"]].values.tolist())
    # 作り方の確かめ: 今の106行を同じ道で作り直して数える表と比べる
    now_raw = T.rows_frame("now").set_index("id"); cyt = cy[cy.形 == "c"].set_index("id")
    print("今の106: 作り直し(後の列を当てる前)と数える表が違う項目", {k: int((now_raw.loc[cyt.index, k] != cyt[k]).sum()) for k in ITEMS if (now_raw.loc[cyt.index, k] != cyt[k]).any()})
    N_ = merged("now")
    cnt = []
    for k in ITEMS:
        r = dict(item=k)
        for tag, t in (("確かめ89", R), ("今106_同じ作り方", N_), ("今106_数える表", cyt)):
            v = t[k].value_counts()
            r.update({f"{tag}_{w}": int(v.get(a, 0)) for w, a in (("○", OK), ("×", NG), ("まだ", "まだ"))}); r[f"{tag}_ほか"] = int(len(t) - v.get(OK, 0) - v.get(NG, 0) - v.get("まだ", 0))
        cnt.append(r)
    C = pd.DataFrame(cnt); C.to_csv(TAB / "step_cx2_trirows_counts.csv", index=False); print(C.to_string(index=False))
    # 後の足を消した 30 行
    if T.load("s6", "cf_cut"):
        Z = merged("cf_cut").set_index("id"); F = merged("cf").set_index("id")
        diff = [(i, k, F.at[i, k], Z.at[i, k]) for i in Z.index for k in ITEMS if Z.at[i, k] != F.at[i, k]]
        print("後の足を消した", len(Z), "行で違い", len(diff), diff[:10])


def pics(one=None):
    R = rd(OUTTAB.name); z = R[(R.印_最後の20 == NG)]
    pick = z.iloc[np.sort(np.random.RandomState(515).choice(len(z), 6, replace=False))]
    if one:                                                           # 1 枚だけの描き直し(K36 は EA の K36_turn、矢印は K28 の外へ出た足の 1 つ)
        z = rd("step_cx2_trirows2.csv.gz"); pick = z[z.id == one]; assert len(pick) == 1 and pick.iloc[0].印_最後の20 == NG
    src = (HERE / "code/step_cx2_tri_k33.py").read_text(encoding="utf-8")
    for a, b in (("CX2_TK_", "CX2_TF_"), ("top=.92", "top=.915"), ("抜けた足の終わり)", "確かめた次の足の終わり)"), ("三角は抜けた足の終わりで入る", "三角は確かめた次の足の終わりで入る")):
        assert a in src, a; src = src.replace(a, b)
    ea = rd("step_ea_k36.csv.gz").set_index("id")
    n = 3 if one else 1
    while not one and any((HERE.parents[1] / "docs/research/v7_scenes/step_cx2").glob(f"CX2_TF_*{'' if n == 1 else f'_v{n}'}.png" if n > 1 else "CX2_TF_??.png")): n += 1      # 同じ名前で上書きしない
    if n > 1: src = src.replace('f"CX2_TF_{no:02d}.png"', 'f"CX2_TF_{no:02d}_v%d.png"' % n); assert "_v%d" % n in src
    # 今の抜けが始まった足の矢印と、K42 の文(主=その足から入るまで。小数 3 桁)
    for a, b in (("            for j, word, col in marks:\n", """            bk = int(x["_bt5"])
            if any(m[0] == bk for m in marks): marks = [(j, w + "=今の抜けの始まり" if j == bk else w, c_) for j, w, c_ in marks]
            else: marks = marks + [(bk, "今の抜けが始まった足", "#d35400")]
            for j, word, col in marks:
"""), ('if t == "M5" or word == "外へ出た足":', 'if t == "M5" or word.startswith("外へ出た足") or "今の抜け" in word:'),
                 ('off = 42 if word.startswith("外へ出た足") else', 'off = 60 if word == "今の抜けが始まった足" else 42 if word.startswith("外へ出た足") else'),
                 ('K38=o["K38_why"], K42=o.get("K42_why", "") + f"(抜けた足から入るまでの一番大きい実体 ATRの {o.get(\'k42_max_body_atr\')} 倍)", K43=',
                  'K38=o["K38_why"], K42=f"今の抜けが始まった足 {x[\'brk_t\']} から入るまで。入る向きの一番大きい実体 = ATRの {float(x[\'K42_body\']):.3f} 倍。前の答え(最後の1本だけ)= {x[\'K42_lastbar\']}", K43='),
                 ('assert k36["kept"] == k36r["K36_kept"]', 'assert k36["kept"] == k36r["K36_kept"]\n    if "turn" in k36r: k36 = dict(k36, kept=k36r["turn"], marks=[], stage="帯への1回の出入りで数える(EA の K36_turn)", text=k36r["turn_text"])'),
                 ('K36="2回抑えられ、強く抜け、逆の役になった帯で入る。抜け返されたら×"', 'K36="帯への 1 回の出入りを 1 回と数える形(K36_turn)。' + "" + '"'),
                 ('if o.get(k) != x[k]]', 'if o.get(k) != x["K42_lastbar" if k == "K42" else k]]'),
                 ('K42="抜けの向きに実体 ATR×1.0 以上の足"', 'K42="今の抜けの足から入るまでに、抜けの向きの実体 ATR×1.000 以上(逆のひげが実体より長くない)の足"')):
        assert a in src, a; src = src.replace(a, b)
    K = {"__name__": "tf_draw", "__file__": str(HERE / "code/step_cx2_tri_k33.py")}; exec(compile(src, "tf_draw", "exec"), K)
    bn = _load("trbnp", "step_bn_items.py"); m1, c, d = bn.A.load(); new = bn.news(); order = bn.tris(d); Y = T.ids_of("cf")[1]
    k36 = rd("step_cx2_k36.csv.gz")
    for no, x in enumerate(pick.to_dict("records"), 1):
        i = x["元のid"]; y = Y.loc[i].to_dict(); real = bn.line_entry; got = {}

        def spy(*a):
            got["e"], N = real(*a); return got["e"], N
        bn.line_entry = spy
        o = bn.one(d, c, y, order[int(i[2:]) - 1][1], new); bn.line_entry = real
        v = dict(y=y, o={a: str(b) for a, b in o.items()}, e=got["e"])
        why = "首の型が成立" if x["K33_step"] and o["K33"] == OK else x["K33_step"]
        start = x.get("今の抜けの始まり") or x["brk_t"]; x["brk_t"] = start
        x["_bt5"] = d.n_at("M5", np.datetime64(start, "ns")) - 1
        r36 = dict(K36_kept=x["K36"])
        if one:
            e_ = ea.loc[x["id"]]; no = 4
            r36.update(turn=e_.K36_turn, turn_text=f"帯への出入り {e_.出入り_全部} 回のうち数えた {e_.回_数えた} 回。{e_.reason}")
        K["draw"](d, i, v, x, r36, dict(K33_tri=x["K33"], 理由=why), no)


if __name__ == "__main__":
    dict(table=table, pics=pics, k24=k24)[sys.argv[1]](*sys.argv[2:])
