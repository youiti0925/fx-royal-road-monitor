"""実験。観測専用 / READY通知不可 / 売買未使用。手順BE の表。勝ち負けは計算しない。行は消さない。止める条件は足さない。
python -B step_be_table.py facts DIR                     step_be_rows.py の控えから tables/step_be_facts_*.jsonl.gz を作る
python -B step_be_table.py build DIR                     tables/step_be_{halfyear,2y_extra}.csv.gz と数の表
python -B step_be_table.py check                         今の items45 の答えを recompute で付け直して同じになるか
python -B step_be_table.py recompute 期間 別の表.csv 出力.csv K31=列名 K36=列名 ...   ほかの係の新しい答えに差し替えて K09・K47〜K50 を付け直す
関数 recompute(table, facts, choice) が本体。table は id と項目の列を持つ DataFrame。"""
import gzip
import importlib.util
import json
import pickle
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
RP = HERE.parent
TAB = HERE / "tables"
_sp = importlib.util.spec_from_file_location("v7checks_be", RP / "v7_checks/code/checks.py")
C = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(C)
np, pd = C.np, C.pd
OK, NG, WAIT, UNK, NA = C.OK, C.NG, C.WAIT, C.UNK, C.NA
PERIODS = ("halfyear", "2y_extra")
OTHER = "K08 K15 K17 K31 K31_why K33 K33_why K36 K40 K42 K42_why K43 K43_why K53 K53_why".split()
SUMMARY = ["K09", "K45", "K47", "K48", "K49", "K50"]
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BE(K02 K09 K18 K39 K40 K41 K44 K45 K47〜K50)。勝ち負けは計算していない。"
        "行は消していない。止める条件は足していない。案の列(_h _j _k _g _m _v)は AI の仮定で、どれも選んでいない。\n")


def read_table(path):
    return pd.read_csv(path, comment="#", dtype=str, keep_default_na=False)


def base_table(period):
    return read_table(TAB / f"items45_{period}.csv.gz")


def _plain(v):
    if isinstance(v, np.generic): return v.item()
    if isinstance(v, pd.Timestamp): return str(v)
    if isinstance(v, np.datetime64): return str(v)
    if isinstance(v, (set, tuple)): return list(v)
    raise TypeError(type(v))


def load_rows(folder, period, prefix="be"):
    got = {}
    for p in sorted(Path(folder).glob(f"{prefix}_{period}_*.pkl")): got.update(pickle.loads(p.read_bytes()))
    return got


def save_facts(folder):
    for period in PERIODS:
        K = load_rows(folder, period); T = base_table(period)
        miss = [i for i in T.id if i not in K]
        if miss: raise SystemExit(f"{period} 残り {len(miss)}")
        with gzip.GzipFile(TAB / f"step_be_facts_{period}.jsonl.gz", "wb", mtime=0) as z:
            for i in T.id:
                f = dict(K[i]["facts"])
                if f.get("dwave"): f["dwave"] = {k: v for k, v in f["dwave"].items() if k != "wave"}
                f["a_wave"] = None
                z.write((json.dumps(dict(id=i, facts=f, pattern_break=K[i]["pattern_break"]), ensure_ascii=False, default=_plain) + "\n").encode())
        print(period, "facts", len(T))


def load_facts(period):
    with gzip.open(TAB / f"step_be_facts_{period}.jsonl.gz", "rt", encoding="utf-8") as z:
        return {r["id"]: r for r in map(json.loads, z)}


# ---------------- K47〜K50 と K09 を、表の答えから付け直す ----------------
def _other(r, pattern_break):
    o = {k: r[k] for k in OTHER if k in r and r[k] != ""}
    for k in ("K31", "K33", "K36", "K40", "K42", "K43", "K53", "K17", "K08", "K15"):
        if o.get(k) in ("付けられない",): o.pop(k)
    if o.get("K53") == WAIT and "損切りが無い" in o.get("K53_why", ""):      # items45 の置いただけの K53 は「まだ表が無い」と同じ
        o.pop("K53"); o.pop("K53_why", None)
    o["pattern_break"] = pattern_break
    return o


def one(f, other, choice):
    f = dict(f)
    if choice.get("K09") == "g2" and f.get("base_broken") == "yes": f["extreme"] = None      # 朝の質問 g の案2: 割れた時は測れない
    o = C.assemble(f, other)
    if choice.get("K50_q1") == "m2" and f["shape"][f["tf"]] != f["sg"]:                       # 朝の質問 m: 問1は入る向きと同じ時だけ○
        o = _redo_k50(o, {C.QS[0]: C.A(NG, "場面の足の形が入る向きと同じでない")})
    if choice.get("K49_line") == "m2":                                                       # 朝の質問 m: 線の軸は、入る向きを支える線(支え・抵抗)だけ
        sr = {"a": o["K47_支え・抵抗"], "reason": o["K47_支え・抵抗_reason"], "why": o["K47_支え・抵抗_why"]}
        axes = {k: dict(a=o[f"K49_{k}"], reason=o[f"K49_{k}_reason"], why=o[f"K49_{k}_why"]) for k in C.AXES}
        axes["線"] = sr
        v, lo, hi = C.k49(axes); o.update(K49=v["a"], K49_why=v["why"], K49_reason=v["reason"], K49_lo=lo, K49_hi=hi, **{"K49_線": sr["a"], "K49_線_why": sr["why"], "K49_線_reason": sr["reason"]})
    return o


def _redo_k50(o, replace):
    q = {k: replace.get(k) or dict(a=o[f"K50_{k}"], reason=o[f"K50_{k}_reason"], why=o[f"K50_{k}_why"]) for k in C.QS}
    v = C.k50(q)
    o = dict(o, K50=v["a"], K50_reason=v["reason"], K50_why=v["why"])
    for k, x in q.items(): o.update({f"K50_{k}": x["a"], f"K50_{k}_reason": x["reason"], f"K50_{k}_why": x["why"]})
    return o


def recompute(table, facts, choice=None):
    """table: id と K08 K15 K17 K31 K31_why K33 K33_why K36 K40 K42 K42_why K43 K43_why K53 K53_why の列。facts: load_facts(期間)。
    choice: {"K09": "g1"/"g2", "K40": 列名, "K50_q1": "m1"/"m2", "K49_line": "m1"/"m2"}(無ければ今の形)。
    -> DataFrame(id, K09, K45, K47〜K50 と、その中の8項目・5軸・6問の答えと理由)。
    式: K09←K31(と上の足の線・日足の帯)。K47の8項目: 上の足の向き←K08 / ダウの形←場面の足の形 / 支え・抵抗←K09の届いた線・K36 /
    型←K33・型の抜け / ローソク足←K40・K42 / 指標←K45 / ファンダ←金利差 / 損切りの位置←K53。
    K48←8項目に×が無く、まだ見られない項目が無い。K49←ダウ・線(支え・抵抗かK17)・平均線・オシレーター・値動きの○の数(3以上○)。
    K50←問1 形 / 問2 支え・抵抗かK43 / 問3 上の足の向きとK15 / 問4(止めない)/ 問5 K36かローソク足 / 問6 K53。
    K10・K23・K29・K30・K56・K57 はこの式に入っていない(変えても K47〜K50 は変わらない)。K31 は K09 にだけ入る。"""
    choice = choice or {}; k40 = choice.get("K40"); rows = []
    for r in table.to_dict("records"):
        if k40: r = dict(r, K40=r[k40])
        F = facts[r["id"]]
        o = one(F["facts"], _other(r, F["pattern_break"]), choice)
        keep = dict(id=r["id"], K09_lines=" / ".join(_reached(o["K09_why"])))
        for k, v in o.items():
            if k in SUMMARY or k in ("K48_against", "K49_lo", "K49_hi", "K09_base_broken") or k.split("_")[0] in SUMMARY and k.startswith(("K09_why", "K09_reason", "K45_", "K47_", "K48_why", "K48_reason", "K49_", "K50_")):
                keep[k] = v
        rows.append(keep)
    return pd.DataFrame(rows)


def _reached(why):
    got = why.split("届いた物: ", 1)
    if len(got) < 2: return []
    s = got[1].split(" / ")[0]
    return [] if s == "無し" else s.split("、")


def eight_blockers(R):
    """K48 を ○ にできない理由: 項目ごとに ×の行・まだ見られない行の数。"""
    rows = []
    for k in C.EIGHT:
        a, why = R[f"K47_{k}"], R[f"K47_{k}_reason"]
        rows.append(dict(item=k, maru=int((a == OK).sum()), batsu=int((a == NG).sum()), unknown_neither=int(((a == UNK) & (why == C.NEITHER)).sum()),
                         unknown_open=int(((a == UNK) & (why != C.NEITHER)).sum())))
    return pd.DataFrame(rows)


def check():
    for period in PERIODS:
        T = base_table(period); R = recompute(T, load_facts(period))
        for k in SUMMARY:
            if k in R: print(period, k, "違う行", int((R[k].values != T[k].values).sum()), dict(R[k].value_counts()))


def main_recompute(period, other_path, out_path, maps):
    T = base_table(period); O = read_table(other_path).set_index("id"); facts = load_facts(period)
    if "src" in O: pass
    for spec in maps:
        k, col = spec.split("=", 1)
        new = O[col].reindex(T.id).fillna("").values
        changed = (new != "") & (new != T[k].values)
        T[k] = np.where(new != "", new, T[k].values)
        why = f"{k}_why"
        if why in T:
            T[why] = np.where(changed, O[f"{col}_why"].reindex(T.id).fillna("").values if f"{col}_why" in O else "(別の表の答え)", T[why].values)
        print(k, "<-", col, "変わった行", int(changed.sum()))
    R = recompute(T, facts)
    old = recompute(base_table(period), facts)
    for k in ("K09", "K47", "K48", "K49", "K50"):
        print(k, "前", dict(old[k].value_counts()), "後", dict(R[k].value_counts()), "変わった行", int((old[k] != R[k]).sum()))
    Path(out_path).write_text(HEAD); R.to_csv(out_path, mode="a", index=False)


# ---------------- BE の表を作る ----------------
def speech_days():
    s = pd.read_csv(RP / "funda_data/data/speeches.csv", dtype=str, keep_default_na=False)
    got = {}
    for r in s.itertuples():
        got.setdefault((r.bank, r.date_local), []).append(f"{r.bank} {r.speaker} {r.kind}")
    return got


def events_named():
    e = pd.read_csv(RP / "funda_data/data/k02_k03_events.csv", usecols=["event_utc", "type", "group"])
    return e.assign(t=pd.to_datetime(e.event_utc))


REMARKS = ("2022-09-01", "2023-02-28")
NEVER = "ECB・BOEの発言、地区連銀総裁、日銀審議委員の講演、財務官の単独の発言、国会答弁、報道だけの発言、ISM/PMIの公式の予定"


def k02_cols(T, old, old_why, ev, days):
    p = pd.Timestamp(T); H1 = pd.Timedelta("60min")
    cal = bool(ev.t.min() <= p - H1 and p + H1 <= ev.t.max())
    hit = ev[(ev.t >= p - H1) & (ev.t <= p + H1) & (ev.group == "named_in_K02")]
    tz = dict(FED="America/New_York", BOJ="Asia/Tokyo")
    today = sorted({x for bank, z in tz.items() for t in (p - H1, p + H1) for x in days.get((bank, str(t.tz_localize("UTC").tz_convert(z).date())), [])})
    d_all = {str(t.tz_localize("UTC").tz_convert(z).date()) for t in (p - H1, p + H1) for z in tz.values()}
    minister = all(REMARKS[0] <= x <= REMARKS[1] for x in d_all)
    a = OK if cal else NG
    if minister: b, c, src = old, old, "指標の予定表+発言の時刻(FRB理事会・日銀総裁副総裁・大臣会見)"
    else:
        b = NG if not cal else UNK if today else OK
        c, src = old, "指標の予定表+FRB理事会・日銀総裁副総裁の講演と会見の日付(時刻なし)"
    missing = NEVER if minister else "大臣会見(この月は集めていない)、発言の時刻、" + NEVER
    say = (f"指標の予定表は覆っている={a}(前後60分: {'、'.join(hit.type) or '無し'})。"
           + (f"同じ日の講演・会見(時刻なし): {' / '.join(today)[:200]}。" if today and not minister else "") + f"集めていない: {missing}")
    return dict(K02=old, K02_a_calendar=a, K02_b_cal_speechday=b, K02_c_all=c, K02_source=src, K02_speech_day=len(today), K02_missing=missing,
                K02_new_why=say if not minister else old_why)


def k39_cols(k39, tf):
    o = {}
    fam = {"二つの底": ("二つの底",), "二つの山": ("二つの山",), "三尊": ("三尊",), "逆三尊": ("逆三尊",), "上昇フラッグ": ("上昇フラッグ",), "下降フラッグ": ("下降フラッグ",),
           "上昇ウェッジ": ("上昇ウェッジ",), "下降ウェッジ": ("下降ウェッジ",), "上昇三角": ("上昇三角",), "下降三角": ("下降三角",), "対称三角": ("対称三角", "三角保ち合い", "対称三角")}
    for pre, key in (("", tf), ("_H1", "H1")):
        q = k39[key]
        if q is None:
            o.update({f"K39{pre}_same": "", f"K39{pre}_old_only": "", f"K39{pre}_new_only": "", f"K39{pre}_old_name": "", f"K39{pre}_new_name": "", f"K39_v1_half{pre}": UNK, f"K39_v2_last{pre}": UNK})
            continue
        n = q["same"] + q["old_only"] + q["new_only"]
        o.update({f"K39{pre}_same": q["same"], f"K39{pre}_old_only": q["old_only"], f"K39{pre}_new_only": q["new_only"],
                  f"K39{pre}_old_name": q["old_name"] if q["old_kind"] else "型なし", f"K39{pre}_new_name": q["new_names"],
                  f"K39_v1_half{pre}": UNK if not n else OK if 2 * q["same"] >= n else NG, f"K39_v2_last{pre}": OK if q["last2"] else NG})
    q = k39[tf]
    if q is None: o["K39_v3_name"] = UNK
    else:
        new = q["new_names"]
        if not q["old_kind"]: o["K39_v3_name"] = OK if new == "型なし" else NG
        else: o["K39_v3_name"] = OK if any(w in new for w in fam.get(q["old_name"], (q["old_name"],))) else NG
    o["K39"] = "付けられない"
    o["K39_why"] = (f"{tf}: 同じ点{o['K39_same']}・前のアプリだけ{o['K39_old_only']}・新しい読みだけ{o['K39_new_only']}。型の名前 前={o['K39_old_name']} 新={o['K39_new_name']}。"
                    f"1時間足: 同じ点{o['K39_H1_same']}・前だけ{o['K39_H1_old_only']}・新だけ{o['K39_H1_new_only']}。案の○×は AI の仮定" if q else "前のアプリの一番短い段に足が足りない")
    return o


def k44_cols(period, T, k44):
    L = pd.read_csv(TAB / f"scene_lines_{period}.csv", comment="#", keep_default_na=False, dtype=str)
    L = L[L.after_outcome == "戻って返した"]
    lines = {}
    for r in L.itertuples(): lines.setdefault((r.after_back_t, r.side), []).append(r)
    out = []
    for r in T.itertuples():
        g = lines[(r.time_utc, r.side)]
        got = [k44[x.time_utc][x.line_id] for x in g]
        n = sum(found and back == x.after_back_t for x, (found, back) in zip(g, got))
        why = f"指標を外して探し直し: この場面の線{len(g)}本のうち{n}本が、同じ抜けの足・同じ返した足・同じ向きで出た"
        if n < len(g): why += "。出ない線: " + "、".join(f"{x.line_id}({'線が出ない' if not f else '返した足が ' + (b or '無し')})" for x, (f, b) in zip(g, got) if not (f and b == x.after_back_t))[:200]
        out.append(dict(K44=OK if n == len(g) else NG, K44_lines=f"{n}/{len(g)}", K44_why=why))
    return out


def k40_answer(now, gap):
    return now if now != OK else OK if gap is not None and gap <= .5 + 1e-9 else NG


def build(folder):
    ev, days = events_named(), speech_days(); counts = []; blockers = []; months = {}
    for period in PERIODS:
        T = base_table(period); facts = load_facts(period); K = load_rows(folder, period)
        k44 = load_rows(folder, period, "k44")
        R = recompute(T, facts)
        for k in ("K01", "K45", "K47", "K48", "K49", "K50", "K09"):
            if k in R: assert (R[k].values == T[k].values).all(), (period, k)            # 今の表の答えと同じ式
        V = dict(K09_g2=recompute(T, facts, dict(K09="g2")), K50_m2=recompute(T, facts, dict(K50_q1="m2")), K49_m2=recompute(T, facts, dict(K49_line="m2")))
        k44c = k44_cols(period, T, k44); rows = []
        for i, r in enumerate(T.to_dict("records")):
            x = K[r["id"]]; tf = r["tf"]
            o = dict(id=r["id"], time_utc=r["time_utc"], time_jst=r["time_jst"], side=r["side"], tf=tf)
            o.update(k02_cols(r["time_utc"], r["K02"], r["K02_why"], ev, days))
            o.update(K09=r["K09"], K09_g1=r["K09"], K09_g2=V["K09_g2"].K09.iat[i], K09_base_broken=R.K09_base_broken.iat[i], K09_why=r["K09_why"])
            k18 = x["k18"]
            o.update(K18=r["K18"], K18_steep="" if not k18 else C.I.yn(k18[0]), K18_outer="" if not k18 else C.I.yn(k18[1]), K18_j1_either=r["K18"], K18_j2_both=r["K18"] if not k18 else C.I.yn(k18[0] and k18[1]), K18_why=r["K18_why"])
            assert x["k40_now"] == r["K40"], (r["id"], "K40", x["k40_now"], r["K40"])
            gap = x["k40_gap_atr"]
            o.update(K40=r["K40"], K40_h1_with_break=x["k40_old"], K40_h2_with_break_near=k40_answer(x["k40_old"], x["k40_old_gap_atr"]), K40_h3_no_break=r["K40"],
                     K40_h4_no_break_near=k40_answer(r["K40"], gap), K40_gap_atr="" if gap is None else gap, K40_gap_pips="" if x["k40_gap_pips"] is None else x["k40_gap_pips"], K40_why=r["K40_why"])
            same = x["k41_same_side"]
            o.update(K41=r["K41"], K41_same_side=same, K41_k1_named=r["K41"], K41_k2_same_side=NG if r["K41"] == OK and same == 0 else r["K41"], K41_why=r["K41_why"])
            o.update(k39_cols(x["k39"], tf))
            o.update(k44c[i])
            walk = {"上へバンドウォーク": 1, "下へバンドウォーク": -1}
            f45 = facts[r["id"]]["facts"]["k45"][1]["n"]; sg = 1 if r["side"] == "買い" else -1
            rw = f45["状態"] == "レンジ" and f45.get("ボリンジャー") in walk
            o.update(K45=r["K45"], K45_state=f45["状態"], K45_bb=f45.get("ボリンジャー", ""), K45_v2_range_walk=UNK if rw and r["K45"] == OK else r["K45"], K45_why=r["K45_why"])
            q = R.iloc[i]
            for k in ("K47", "K48", "K49", "K50"):
                o[k] = q[k]; o[f"{k}_why"] = q[f"{k}_why"]
            o["K47_agree"] = sum(q[f"K47_{k}"] == OK for k in C.EIGHT); o["K47_disagree"] = sum(q[f"K47_{k}"] == NG for k in C.EIGHT); o["K47_unknown"] = sum(q[f"K47_{k}"] == UNK for k in C.EIGHT)
            o["K48_v2_any_unknown"] = NG if q["K48"] == NG else UNK if o["K47_unknown"] else OK
            o["K49_m1"] = q["K49"]; o["K49_m2_supporting_line"] = V["K49_m2"].K49.iat[i]; o["K50_m1"] = q["K50"]; o["K50_m2_q1_same"] = V["K50_m2"].K50.iat[i]
            for pre, names in (("K47", C.EIGHT), ("K49", C.AXES), ("K50", C.QS)):
                for n in names: o[f"{pre}_{n}"] = q[f"{pre}_{n}"]; o[f"{pre}_{n}_why"] = q[f"{pre}_{n}_why"]
            rows.append(o)
        out = pd.DataFrame(rows)
        with gzip.GzipFile(TAB / f"step_be_{period}.csv.gz", "wb", mtime=0) as z: z.write((HEAD + out.to_csv(index=False)).encode())
        cols = ["K02", "K02_a_calendar", "K02_b_cal_speechday", "K02_c_all", "K09_g1", "K09_g2", "K18_j1_either", "K18_j2_both", "K40_h1_with_break", "K40_h2_with_break_near", "K40_h3_no_break",
                "K40_h4_no_break_near", "K41_k1_named", "K41_k2_same_side", "K39", "K39_v1_half", "K39_v2_last", "K39_v3_name", "K39_v1_half_H1", "K39_v2_last_H1", "K44", "K45", "K45_v2_range_walk",
                "K47", "K48", "K48_v2_any_unknown", "K49_m1", "K49_m2_supporting_line", "K50_m1", "K50_m2_q1_same"]
        for k in cols:
            v = out[k]; counts.append(dict(period=period, column=k, rows=len(out), maru=int((v == OK).sum()), batsu=int((v == NG).sum()), mada=int((v == WAIT).sum()),
                                           wakaranai=int((v == UNK).sum()), taishougai=int((v == NA).sum()), tsukerarenai=int((v == "付けられない").sum())))
        B = eight_blockers(R); B.insert(0, "period", period)
        openu = np.array([[R[f"K47_{k}"].iat[i] == UNK and R[f"K47_{k}_reason"].iat[i] != C.NEITHER for k in C.EIGHT] for i in range(len(R))])
        bad = np.array([[R[f"K47_{k}"].iat[i] == NG for k in C.EIGHT] for i in range(len(R))])
        B["only_this_blocks"] = [int(((openu | bad).sum(1) == 1)[(openu | bad)[:, j]].sum()) for j in range(len(C.EIGHT))]
        B["rows_no_x"] = int((bad.sum(1) == 0).sum())
        blockers.append(B)
        what = R  # K53 が仮に全部○なら(本当の答えではない。何が止めているかを見るためだけ)
        W = recompute(T.assign(K53=OK, K53_why="仮に○(数えるためだけ)"), facts)
        print(period, "行", len(out), "K48 今", dict(what.K48.value_counts()), "/ K53 を仮に全部○にした時", dict(W.K48.value_counts()), "K50", dict(W.K50.value_counts()))
        jst = pd.to_datetime(out.time_utc).dt.strftime("%Y-%m")
        for m, g in out.groupby(jst): months.setdefault(m, [0, 0]); months[m][0] += len(g); months[m][1] += int((g.K02_a_calendar == OK).sum())
    pd.DataFrame(counts).to_csv(TAB / "step_be_counts.csv", index=False)
    pd.concat(blockers).to_csv(TAB / "step_be_k48_blockers.csv", index=False)
    k02_months(months, ev)
    print(pd.DataFrame(counts).to_string(index=False)); print(pd.concat(blockers).to_string(index=False))


def k02_months(rows, ev):
    """月ごと・種類ごとの、有る/無い の一覧(2022-02〜2024-01)。"""
    s = pd.read_csv(RP / "funda_data/data/speeches.csv", dtype=str, keep_default_na=False)
    r = pd.read_csv(RP / "official_remarks/data/remarks.csv", dtype=str, keep_default_na=False)
    i = pd.read_csv(RP / "funda_data/data/interventions.csv", dtype=str)
    out = []
    for m in pd.period_range("2022-02", "2024-01", freq="M").astype(str):
        e = ev[ev.t.dt.strftime("%Y-%m") == m]; n = lambda *t: int(e.type.isin(t).sum())
        sm = s[s.date_local.str[:7] == m]; rm = r[r.date_local.str[:7] == m]
        out.append(dict(month=m, scene_rows=rows.get(m, [0, 0])[0], FOMC=n("FOMC"), BOJ=n("BOJ"), ECB=n("ECB"), BOE=n("BOE"), CPI=n("CPI"), PCE=n("PCE"), NFP=n("NFP"), GDP=n("GDP_advance", "GDP_second", "GDP_third"),
                        FRB_speech_date_only=int((sm.bank == "FED").sum()), BOJ_speech_date_only=int((sm.bank == "BOJ").sum()),
                        FRB_remarks_with_time=int(((rm.org == "FED") & (rm.datetime_utc != "")).sum()), BOJ_remarks_with_time=int(((rm.org == "BOJ") & (rm.datetime_utc != "")).sum()),
                        minister_conf_with_time=int(((rm.org == "MOF") & (rm.datetime_utc != "")).sum()), remarks_collected="集めた" if "2022-09" <= m <= "2023-02" else "集めていない",
                        ECB_BOE_speech="集めていない", regional_Fed_BOJ_board_MOF_official="集めていない", ISM_PMI_official_schedule="集めていない"))
    pd.DataFrame(out).to_csv(TAB / "step_be_k02_months.csv", index=False)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "facts": save_facts(a[1])
    elif a[0] == "build": build(a[1])
    elif a[0] == "check": check()
    elif a[0] == "recompute": main_recompute(a[1], a[2], a[3], a[4:])
    else: raise SystemExit(__doc__)
