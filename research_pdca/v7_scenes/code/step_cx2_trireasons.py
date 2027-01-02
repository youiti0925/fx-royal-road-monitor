"""実験。観測専用 / READY通知不可 / 売買未使用。勝ち負けは計算しない。
三角の確かめ後 89 行の 14 項目の「○× の理由」。答えは step_cx2_trirows5 のまま(決め直さない)。理由は答えを出した段(step_cx2_trirows s1..s7)の保存した材料の数字。
材料から出る答えと表の答えも突き合わせる。python -B code/step_cx2_trireasons.py build / cut"""
import gzip
import hashlib
import importlib.util
import pickle
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; OUT = TAB / "step_cx2_trireasons.csv.gz"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


TR = _load("rsnrows", "step_cx2_trirows.py"); WORK, rd, np, pd, OK, NG, NA = TR.WORK, TR.rd, TR.np, TR.pd, TR.OK, TR.NG, TR.NA
ITEMS = "K01 K02 K03 K05 K07 K08 K13 K15 K18 K31 K34 K44 K45 K59".split()
pk = lambda f: pickle.loads((WORK / f).read_bytes())


class Env:
    def __init__(self):
        B = _load("rsnn", "step_bn_items.py"); self.G = B.BG.G; self.B = B; self.NEWS = B.news()
        r2 = self.NEWS[0].copy()                                   # step_cx2_trirows.s7 と同じ FOMC 会見の時刻の足し方
        for t in rd("step_cx2a_fomc_times.csv").itertuples():
            mm = r2.title.astype(str).str.contains("FOMC press conference") & (r2.date_local == t.date_local) & r2.start.isna()
            utc = lambda hm: pd.Timestamp(f"{t.date_local} {hm}").tz_localize(t.tz).tz_convert("UTC").tz_localize(None)
            r2.loc[mm, "start"], r2.loc[mm, "stop"], r2.loc[mm, "time_local"] = utc(t.time_local), utc(t.time_end_local), t.time_local
        self.r2 = r2; self.conf = r2[(r2.org == "FED") & (r2.kind == "press_conference") & r2.title.astype(str).str.contains("FOMC") & r2.start.notna()]
        X = {}
        for f in (WORK / "bm2_cf").glob("tri_*of2.pkl"): X.update(pickle.loads(f.read_bytes()))
        self.X = X; self.k44 = pk("k44.pkl"); self.k44_old = rd("step_bn_items2.csv.gz").set_index("id")
        self.Y = pk("y_cf.pkl").set_index("id", drop=False)


def reasons(E, x, s1, s2, s5):
    """-> {項目: (材料から出る答え または None, 理由)}"""
    i = x["元のid"]; a, b = s1[i], s2[i]; T = pd.Timestamp(x["入る時刻_utc"][:16]); side = x["向き"]; sg = 1 if side == "買い" else -1; G = E.G; y = E.Y.loc[i]
    px = float(x["入る値段"]); H = pd.Timedelta("60min"); o = {}
    # K01
    d = b["K01_why"].split("前の答え=", 1)[-1].split(": ", 1)[-1].split("。集めていない")[0]
    good, bad = int(a["k01_agree_n"]), int(a["k01_against_n"])
    o["K01"] = (a["K01_agree"], f"味方 {good}・逆 {bad}・分からない {a['k01_unknown_n']}(味方が多いと○)。{d}")
    # K02
    r, w, ev, iv, ann, gap = E.NEWS; first = s5[i]["o"]["K02"]; use = E.r2 if first == "分からない" else r
    q = G.d05(T, use, ev); mof = any(gap(G.local_date(t, z)) for t in (T - G.H1, T + G.H1) for z in G.TZ)
    ans = NG if q["k02"] != NG and mof else q["k02"]
    tail = f"大臣会見を集めていない日が前後60分にある → ×。" if mof and q["k02"] != NG else ""
    o["K02"] = (ans, f"{tail}{T:%m-%d %H:%M}(UTC)の前後60分: 指標 {q['cal_60m']} / 発言 {q['remarks_60m'] or '集めた中には無い'}"
                     + (f" / 時刻不明の発言 {q['remarks_time_unknown']}" if q["remarks_time_unknown"] else "") + ("。指標の予定と発言の記録がこの日を覆っている" if ans != NG else "。記録がこの日を覆っていない"))
    # K03
    hit = [t for t in E.conf.itertuples() if t.start - H <= T <= t.stop + H]
    near = min(E.conf.itertuples(), key=lambda t: abs((t.start - T).total_seconds()))
    o["K03"] = (NG if hit else b["K03"], f"指標: {b['K03_why'].split('(答えに使う')[0]} / FOMC 会見は一番近い物が {near.date_local}(始まりまで {(near.start - T).total_seconds() / 3600:+.0f} 時間) → 前後60分に{'ある' if hit else '無い'}")
    # K05
    g6 = G.d06(T, side, px, w, iv); k = E.B.k02_k05(np.datetime64(T, "ns"), side, px, E.NEWS)
    why = g6["k05_why"].split("。財務官の発言")[0]
    why = E.B.BG.announced_at(T, side, k["K05_2y"], why, ann)[1]
    said = f"{g6['latest_speaker']} {g6['latest_hours_ago']}時間前・強い言葉 {g6['latest_strong']}" if g6["latest_id"] else "それより前の記録なし"
    o["K05"] = (k["K05_announced"], f"{side} {px:.3f}(158円まで {g6['to_158_pips']:+.0f}pips)。{why}。直近の大臣の発言: {said}")
    # K07 / K08
    o["K07"] = (None, f"{b['K07_why']} / 入る向き {side}")
    rng = a["k08_d_flow"] == "様子見" or "レンジ" in a["k08_d_shape"]
    flows = " / ".join(f"{n} 流れ{a[f'k08_{t}_flow']}・形{a[f'k08_{t}_shape']}" for t, n in (("w", "週"), ("d", "日"), ("h4", "4時間"), ("h1", "1時間")))
    o["K08"] = (a["K08_strict_fs"], f"{flows} / 入る向き {side} → " + ("日足が様子見かレンジなので4時間足に従う" if rng else "日足と4時間足に逆が無く、どちらかが同じ向きなら○"))
    o["K13"] = (None, b["K13_why"])
    o["K15"] = (OK if a["K15"] == OK and a["K15_shape"] == OK else NG, f"{a['K15_why']} / 小さい足の形 {a['K15_shape']}・波の中の進み {a['K15_leg'] or '測れない'}(流れが同じ かつ 形が○ で○)")
    o["K18"] = (None, b["K18_why"])
    # K31
    m = E.X[i]; s0, s9 = float(m["k31C_start_px"]), float(m["k31C_end_px"]); lo, hi = sorted((s9 + .5 * (s0 - s9), s9 + .618 * (s0 - s9)))
    wsg = 1 if s9 > s0 else -1; dep = m["k31C_depth_fix"]
    o["K31"] = (m["k31C_in_zone_fix"], f"4時間足の波 {s0:.3f}→{s9:.3f}({'上げ' if wsg > 0 else '下げ'}、入る向き{side}と{'同じ' if wsg == sg else '逆'})、戻り {float(dep) * 100:.0f}%、50〜61.8%の帯 {lo:.3f}〜{hi:.3f}、入る値段 {px:.3f}"
                                        + ("。波が逆なので対象外" if wsg != sg else f"。帯の中={m['k31C_in_zone_fix']}"))
    # K34
    body = a["k34_mid_body_atr"]
    o["K34"] = (a["K34_body05"], f"{side}・{a['tf'] if 'tf' in a else y['tf']}足 {T:%m-%d %H:%M}(UTC)時点: {a['K34_why']}" + (f" / 間の足の実体は首の内側へ ATR の {body} 倍(0.5以上で○)" if body else ""))
    # K44
    w44 = E.k44[i][1] if i in E.k44 else E.k44_old.at[i, "K44_why"]
    o["K44"] = (E.k44[i][0] if i in E.k44 else E.k44_old.at[i, "K44"], f"{w44}(三角: 上の線 {float(y['upper_a_px']):.3f}→{float(y['upper_b_px']):.3f}、下の線 {float(y['lower_a_px']):.3f}→{float(y['lower_b_px']):.3f}、{y['tf']}足)")
    o["K45"] = (None, b["K45_why"])
    o["K59"] = ("まだ", "結果の後に書く物(振り返り)。入る時刻では まだ")
    return o


def table():
    return rd("step_cx2_trirows5.csv.gz")


def build():
    E = Env(); s1, s2, s5 = pk("s1_cf.pkl"), pk("s2_cf.pkl"), pk("s5_cf.pkl"); R = table(); rows = []; bad = []
    for x in R.to_dict("records"):
        o = reasons(E, x, s1, s2, s5)
        for k in ITEMS:
            got, why = o[k]
            if got is not None and str(got) != x[k]: bad.append((x["id"], k, x[k], got))
            rows.append(dict(id=x["id"], 項目=k, 答え=x[k], 理由=re.sub(r"\s+", " ", why).strip()))
    X = pd.DataFrame(rows); assert len(X) == 89 * 14
    head = "# 実験。観測専用 / READY通知不可 / 売買未使用。三角の確かめ後89行の14項目の理由(答えは step_cx2_trirows5 のまま)。作り方 code/step_cx2_trireasons.py\n"
    OUT.write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    print("行", len(X), "空の理由", int((X.理由 == "").sum()), "材料の答えと表の違い", len(bad), bad[:8])
    for k in ITEMS:
        z = X[X.項目 == k]; print(k, "違う文", z.理由.nunique(), z.答え.value_counts().to_dict())
    for k in ITEMS: print(k, X[X.項目 == k].理由.iloc[3][:230])


def cut():
    """入る時刻より後の足を消して作った段の表(step_cx2_trirows の _cut)から同じ文になるか。10 行は id の sha256 の順。"""
    E = Env(); full = (pk("s1_cf.pkl"), pk("s2_cf.pkl"), pk("s5_cf.pkl")); c = (pk("s1_cf_cut.pkl"), pk("s2_cf_cut.pkl"), pk("s5_cf_cut.pkl"))
    R = table().set_index("元のid", drop=False)
    ids = sorted((i for i in c[2] if i in R.index), key=lambda i: hashlib.sha256(i.encode()).hexdigest())[:10]; bad = []
    for i in ids:
        x = R.loc[i].to_dict(); a, b = reasons(E, x, *full), reasons(E, x, *c)
        bad += [(i, k) for k in ITEMS if a[k] != b[k]]
    print("消して作り直し", len(ids), "行 違い", len(bad), bad[:10])


if __name__ == "__main__":
    dict(build=build, cut=cut)[sys.argv[1]]()
