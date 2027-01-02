"""実験。観測専用 / READY通知不可 / 売買未使用。step_f20_pics.py の 4 枚目(絵)と 5 枚目(字の表)。
最初の 3 枚で目で確かめられない項目の、元の足・点・数字を出す。数字は表か、表を作ったプログラムを呼んで取る。呼んだ答えが表と違えば止める。推測で埋めない(出せない物は「出せない」と理由を書く)。
勝ち負けは読まない。足は入る時刻までに始まった物だけ。言葉の記録(当局の発言)は入る時刻までに終わった物だけ。予定は前もって分かる物なので前後 24 時間を出す。"""
import contextlib
import gc
import io
import re
import sys
import types
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
sys.path.append(str(Path(__file__).resolve().parent))          # step_fb5 などは隣の部品を名前で読む
import picture_gate as PG  # noqa: E402

H24, H1_ = pd.Timedelta("24h"), pd.Timedelta("60min")
TF_J = {"5分足": "M5", "15分足": "M15", "1時間足": "H1", "4時間足": "H4"}


class P4:
    def __init__(self, F, geo):
        self.F, self.geo, self.c = F, geo, {}

    def mod(self, key, fn):
        if key not in self.c:
            with contextlib.redirect_stdout(io.StringIO()):
                self.c[key] = fn()
        return self.c[key]

    def L(self, name, file):
        return self.mod(name, lambda: self.F._load(name, file))

    def row(self, table_, i):
        t = self.F.table(table_)
        t = t[t["id"] == i]
        assert len(t) == 1, ("行が 1 つでない", table_, i, len(t))
        return t.iloc[0]

    def jst(self, t):
        return self.F.jst(np.datetime64(t, "ns"))

    # ---------------- 週足・日足…の向き(K07) ----------------
    def flows(self, sc):
        R = self.F.DB.CY.read
        d, T = sc.d, sc.T
        held = R.h4_held(d)
        view, shape = {}, {}
        for tf in ("W", "D", "H4", "H1"):
            i = d.n_at(tf, T) - 1
            view[tf] = int(R.view_series(d, tf, held if tf == "H4" else R.flow_series(d, tf))[0][i])
            shape[tf] = int(R.shape_info(d, T, tf)[0])
        if R.conflict_h4(d, T, dict(shape=shape, flow_h4_held=int(held[0][d.n_at("H4", T) - 1]))):
            view["H4"] = 0
        word = {tf: {1: "上", -1: "下", 0: "様子見"}[v] for tf, v in view.items()}
        why = sc.D.items.at[sc.i, "K07_理由"]
        m = re.search(r"週(上|下|様子見)・日(上|下|様子見)・4時間(上|下|様子見)・1時間(上|下|様子見)", why)
        assert m, ("K07 の理由の書き方が読めない", sc.i)
        got = [word[t] for t in ("W", "D", "H4", "H1")]
        assert got == list(m.groups()), ("K07: 呼んだ向きが表と違う", sc.i, got, m.groups())
        return "・".join(f"{n}{w}" for n, w in zip(("週", "日", "4時間", "1時間"), got))

    # ---------------- K06 ----------------
    def k06(self, sc):
        K = self.L("f20_k06", "step_tr_k06k01.py")

        def bars():
            BR = self.F._load("f20_br", "step_br_check.py")
            m = BR.minutes()
            m = m[m.t < K.LIMIT]
            h1, h4 = BR.bars(m, "H1"), BR.bars(m, "H4")
            h4["w"] = BR.wilder(h4)
            return m.t.values.astype("datetime64[ns]"), {k: m[k].values for k in "ohlc"}, h1, h4
        t, mm, h1, h4 = self.mod("k06bars", bars)
        got = {}
        orig = K.measure

        def spy(o, h, l, c, A):
            got.update(h=np.array(h), l=np.array(l))
            return orig(o, h, l, c, A)
        K.measure = spy
        try:
            r = K.traded24(mm, t, h1, h4, sc.T)
        finally:
            K.measure = orig
        x = self.row("step_tr4_k06k01", sc.i)
        assert (f"{r['fall']:.2f}", f"{r['rise']:.2f}") == (f"{float(x['K06_下げATR']):.2f}", f"{float(x['K06_上げATR']):.2f}"), ("K06: 呼んだ値が表と違う", sc.i, r["fall"], r["rise"])
        h, l = got["h"], got["l"]
        jf, jr = int((np.maximum.accumulate(h) - l).argmax()), int((h - np.minimum.accumulate(l)).argmax())
        i_f, i_r = int(h[:jf + 1].argmax()), int(l[:jr + 1].argmin())
        a = int(h1["end"].searchsorted(sc.T, "right")) - int(r["closed"])
        ends = [h1["end"][a + k] if a + k < len(h1["end"]) and h1["end"][a + k] <= sc.T else sc.T for k in range(24)]
        pts = [("下げの始まり(高値)", ends[i_f], h[i_f]), ("下げの終わり(安値)", ends[jf], l[jf]),
               ("上げの始まり(安値)", ends[i_r], l[i_r]), ("上げの終わり(高値)", ends[jr], h[jr])]
        text = (f"24本の1時間足(閉じた{r['closed']}本+作りかけ{r['forming']}本)。普段の値幅(4時間足){r['pips']}pips。"
                f"一番大きい下げ {100 * float(h[i_f] - l[jf]):.1f}pips={r['fall']:.2f}本分、上げ {100 * float(h[jr] - l[i_r]):.1f}pips={r['rise']:.2f}本分。3本分以上で印 → 印は{r['state']}")
        return pts, text

    # ---------------- K45 ----------------
    def k45(self, sc):
        T2 = self.L("f20_it2", "step_it2.py")
        MI = self.geo.t.ind if hasattr(self.geo.t.ind, "indicators") else self.mod("mi", lambda: self.F._load("f20_mi", "../../missing_items/code/items.py"))
        x = self.row("step_it4_k45", sc.i)
        tf = x["K45_足"]
        m = self.mod("m1bid", T2.m1_bid)
        T = pd.Timestamp(sc.T)
        bars = self.mod("closes" + tf, lambda: T2.closes(m, {"M5": 5, "M15": 15}[tf]))
        c = bars[bars.index <= T].iloc[-1000:]
        X = pd.DataFrame(dict(o=c, h=c, l=c, c=c))
        I = MI.indicators(X)
        got = (f"{I['rsi'].iat[-1]:.1f}", f"{I['mac'].iat[-1]:.3f}", f"{I['sig'].iat[-1]:.3f}", f"{I['his'].iat[-1]:.3f}")
        want = (f"{float(x['K45_RSI']):.1f}", f"{float(x['K45_MACD']):.3f}", f"{float(x['K45_シグナル']):.3f}", f"{float(x['K45_ヒスト']):.3f}")
        assert all(abs(float(a) - float(b)) < .0015 if k else abs(float(a) - float(b)) < .051 for k, (a, b) in enumerate(zip(got, want))), ("K45: 呼んだ値が表と違う", sc.i, got, want)
        s20, s75 = I["s20"], I["s75"]
        ms = MI.market_state(X)
        text = (f"{self.F.TFJ[tf]}の終値(最後に閉じた足 {self.jst(c.index[-1])})。終値 {c.iat[-1]:.3f}・20本平均 {s20.iat[-1]:.3f}(1本前 {s20.iat[-2]:.3f})・75本平均 {s75.iat[-1]:.3f}。"
                f"MACD {got[1]}・シグナル {got[2]}・ヒスト {got[3]}(1本前 {I['his'].iat[-2]:.3f})・RSI {got[0]}。状態 {x['K45_状態']}。平均線の並び(呼んだ値) {ms.get('平均線の並び', '読めない')}")
        return tf, c, I, text

    # ---------------- K36 ----------------
    def k36(self, sc):
        def make():
            G4 = self.F._load("f20_g4", "step_gb4.py")
            m = G4.load_gb2("roled4_both.pkl", "/nonexistent/f20_never_written")      # out() は呼ばない(書かない)
            N = self.F._load("f20_ea", "step_ea_k36.py")
            _a, _b, d = N.M.A3.A.load()
            m.k36_wrap(N)
            return m.K36All(N), d
        G6 = self.L("f20_gb6", "step_gb6.py")        # read.pivots を差し替える(下の印が False の間は元のまま)
        was = G6.NOW["on92"]; G6.NOW["on92"] = True
        G7 = self.L("f20_gb7", "step_gb7.py") if self.F.SW.GB == "step_gb7_cols" else None      # 決め 98(帯のまとめ)・99 も入れて呼ぶ。下で表と照らす
        if G7: G7.ON.update(on98=True, on99=True); G7.g.NOW["on92"] = True
        try:
            A, d = self.mod("k36", make)
            r = self.row("step_dw7_main", sc.i)
            o = A.one(d, r["入る時刻_utc"][:16], r["向き"], float(r["入る値段"]))
        finally:
            G6.NOW["on92"] = was
            if G7: G7.ON.update(on98=False, on99=False); G7.g.NOW["on92"] = False
        x = self.row(self.F.SW.GB, sc.i)
        num = lambda v: "" if v in ("", None) else f"{float(v):.3f}"
        assert (num(o["band_lo"]), num(o["band_hi"]), str(o["n_stop"])) == (num(x["K36_帯の下"]), num(x["K36_帯の上"]), str(x["K36_数え直し後の止まり回数"])), \
            ("K36: 呼んだ帯・回数が表と違う", sc.i, o["band_lo"], o["band_hi"], o["n_stop"])
        return o

    # ---------------- K23 ----------------
    def k23(self, sc):
        """表(step_sl_k23)と同じ部品で 4 条件を数え直し(違えば止める)、止まりの足の組を返す。-> (足, 値段, [(足の終わり, 終わり)])"""
        F, i = self.F, sc.i

        def env():
            def mod(name, file):           # 控えの置き場だけ自分の scratchpad に替えて読む(step_sl_k23 と同じやり方)
                p = F.HERE / "code" / file
                src = p.read_text(encoding="utf-8").replace('scratchpad/tr_k"', 'scratchpad/f20/trk"')
                m = types.ModuleType(name)
                m.__file__ = str(p)
                sys.modules[name] = m
                exec(compile(src, str(p), "exec"), m.__dict__)
                return m
            T5 = mod("f20_tr5", "step_tr5_k23.py")
            T5._load = mod
            _K, E = T5.four_env()
            for m in [x for x in gc.get_objects() if isinstance(x, types.ModuleType)]:      # 帯の幅は表と同じ(ちょうど 3.0 pips は中)
                z = m.__dict__.get("Z")
                if type(z) is float and z == .03 and str(m.__dict__.get("__file__", "")).startswith(str(F.HERE.parent)):
                    m.Z = .03 + 1e-9
            return T5, E
        T5, E = self.mod("k23env", env)
        d, T, sg = E.d, np.datetime64(sc.T, "ns"), sc.sg
        g = lambda c: sc.D.cell(F.K23_TABLE, i, c)
        tf, px = g("場面の線_足"), float(g("場面の線_値段"))
        lt = np.datetime64(self.row("step_fr5_brk", i)["抜けの始まり"][:16], "ns")
        with contextlib.redirect_stdout(io.StringIO()):
            bits, n = T5.line4(E, d, T, tf, px, lt, sg, tf)
            _o, info = E.B5.count5(d, T, tf, px, lt, sg, tf)
        want = "".join(g(f"場面の線_条件{k}") for k in (1, 2, 3, 4))
        assert bits == want and str(n) == g("場面の線_条件数"), ("K23: 呼んだ 4 条件が表と違う", i, bits, want)
        end = np.asarray(d.end[tf], "datetime64[ns]")
        return tf, px, [(end[q[0]["first"] - 1], end[q[-1]["last"]]) for q in info[("1", "k05")][0]]

    # ---------------- K27 ----------------
    def k27(self, sc):
        Fr = self.L("f20_fr5", "step_fr5_brk.py")
        C = self.mod("fr5c", Fr.setup)
        d, i = C["d"], sc.i
        tab = dict(self.row("step_fr5_brk", i))
        now = self.row(self.F.SW.K27T, i)
        start, tf, sg = tab["抜けの始まり"], tab["K27の足"], sc.sg
        with contextlib.redirect_stdout(io.StringIO()):
            if self.row("step_dw7_main", i)["形"] == "e2":
                x = C["it"].loc[i]
                s = Fr.BI.setup(d, dict(src=C["src"][i], time_utc=x.time_utc, side=x.side))
                assert s["line_tf"] == tf, ("K27: 足が違う", i, s["line_tf"], tf)
            else:
                import types
                q = C["TR"]["bl"].loc[i.replace("_cf", "")]
                k = "upper" if sg > 0 else "lower"
                ia, ib = (int(np.searchsorted(d.end[q.tf], np.datetime64(q[f"{k}_{z}_t"], "ns"), "left")) for z in "ab")
                va, vb = float(q[f"{k}_a_px"]), float(q[f"{k}_b_px"])
                s = dict(xl=dict(d=d, tf=q.tf, sg=sg), e=dict(ln=(ia, va, ib, (vb - va) / (ib - ia), [])), tf=q.tf, line_tf=q.tf, sg=sg, rep=types.SimpleNamespace(type="1"))
            o = Fr.BI.k27_cols(d, s, start)
        ref, i0, i1, a10, gap = Fr.KB.step10(d, tf, start, sg)
        _lv, _A, near, other = Fr.BI.I.k27_cluster(s["xl"], s["e"], ref)
        G6 = self.L("f20_gb6", "step_gb6.py")
        was = G6.NOW["on92"]; G6.NOW["on92"] = True      # 決め92: 消えた同値の山谷(1時間足より上)も数える
        try:
            _lv, _A, near, other = Fr.BI.I.k27_cluster(s["xl"], s["e"], ref)
        finally:
            G6.NOW["on92"] = was
        if s["rep"].type == "4":
            k_ = Fr.BI.S.pivot_i(d, s["rep"].tf, s["rep"].a_t)
            end = d.end[s["rep"].tf]
            other = [q for q in near if not (end[k_ - 1] < d.end[tf][q] <= end[k_])]
        if s["rep"].type in ("2", "3"):              # 決め94: 首を作った山谷(首の値段と同じ)は数えない
            px_ = d.arr[tf][1 if sg > 0 else 2]
            other = [q for q in other if abs(float(px_[q]) - _lv) > 5e-4]
        assert ("○" if other else "×") == now["K27_線の向こうに注文"], ("K27: 問3 の山谷が今の表と違う", i, len(other), now["K27_線の向こうに注文"])
        tab.update({k: v for k, v in now.items() if k.startswith("K27_") and k in tab})
        got = (a10, "○" if float(o["k27_squeeze_ratio_10"]) < 1 else "×", now["K27_線の向こうに注文"], o["k27_dir_brk"])
        want = (tab["K27_step10"], tab["K27_値幅が縮んだ"], tab["K27_線の向こうに注文"], tab["K27_上の足と同じ向き"])
        assert got == want and abs(float(o["k27_squeeze_ratio_10"]) - float(tab["K27_値幅の比"])) < 5e-4, ("K27: 呼んだ答えが表と違う", i, got, want, o["k27_squeeze_ratio_10"])
        h, l = d.arr[tf][1], d.arr[tf][2]
        wid = [float(h[a:b].max() - l[a:b].min()) for a, b in ((ref - 20, ref - 10), (ref - 10, ref))]
        bc = Fr.BI.BH.bar_cols(d, np.datetime64(start, "ns"), sg)
        pts = [("4問1 前の10本の端", i0, float((l if sg > 0 else h)[i0])), ("4問1 後の10本の端", i1, float((l if sg > 0 else h)[i1]))]
        name = "安値切上げ" if sg > 0 else "高値切下げ"
        flows = "・".join(f"{n}{bc[f'k08_{k}_flow']}(形{bc[f'k08_{k}_shape']})" for k, n in (("w", "週"), ("d", "日"), ("h4", "4時間"), ("h1", "1時間")))
        lines = [f"抜けの始まり {self.jst(start)}。4つの問いは {self.F.TFJ[tf]}の、抜けより前に閉じた足で数える。",
                 f"問1 {name}: {a10}(後の端が前の端より {gap}pips、入る向きが正)",
                 f"問2 値幅の縮み: {tab['K27_値幅が縮んだ']}(抜け前10本 {100 * wid[1]:.1f}pips ÷ その前10本 {100 * wid[0]:.1f}pips = {tab['K27_値幅の比']}。1未満で○)",
                 f"問3 線の向こうに注文(山谷のかたまり): {tab['K27_線の向こうに注文']}(数えた山谷 {len(other)}個、線の点を含めた全部は {len(near)}個)",
                 f"問4 上の足と同じ向き: {tab['K27_上の足と同じ向き']}({flows})"]
        return tf, pts, [int(q) for q in other], (ref - 20, ref - 10, ref), start, lines

    # ---------------- K38・K39 ----------------
    def stamp(self, sc, tf, t):
        """理由の文の "MM-DD HH:MM"(UTC の足の終わり)-> (足の番号, 時刻)"""
        year = str(np.datetime64(sc.T, "Y"))
        end = np.asarray(sc.d.end[tf], "datetime64[ns]")
        tt = np.datetime64(f"{year}-{t.replace(' ', 'T')}", "ns")
        if tt > sc.T:
            tt = np.datetime64(f"{int(year) - 1}-{t.replace(' ', 'T')}", "ns")
        j = int(np.searchsorted(end, tt, "left"))
        assert end[j] == tt, ("型の点の時刻の足が無い", sc.i, t)
        return j, tt

    def peaks(self, sc, name, tf, why, why39):
        """首の型(二つの山・底、三尊)と三つの山・底: 線でなく山と底の点。表を作った部品 step_dr_cols.neck_points を呼ぶ。"""
        m = re.search(r"[)）] (山|底) ((?:\d\d-\d\d \d\d:\d\d \d{2,3}\.\d+・?)+)", why)
        if not m:
            return None, [f"K38・K39 の点: 出せない(表の理由に山・底の時刻が無い。型={name} {tf}足)"]
        side, listed = m[1], re.findall(r"(\d\d-\d\d \d\d:\d\d) (\d{2,3}\.\d+)", m[2])
        d = sc.d
        top = side == "山"
        tops = [self.stamp(sc, tf, t) + (float(p),) for t, p in listed]
        DR = self.L("f20_dr", "step_dr_cols.py")
        if name in ("二つの山", "二つの底", "三尊", "逆三尊"):
            neck = dict(name=name + "の首", a_t=str(tops[0][1])[:16], b_t=str(tops[-1][1])[:16], a_px=tops[0][2], b_px=tops[-1][2])
            got, _n = DR.neck_points(d, dict(id=sc.i, tf=tf, neck=neck), np.datetime64(sc.T, "ns"))
        elif name in ("三つの山", "三つの底") and len(tops) == 3:              # step_fs2.tri_type と同じ: 3 つの点と、間の一番の逆の点
            hi, lo = (d.arr[tf][1], d.arr[tf][2]) if top else (d.arr[tf][2], d.arr[tf][1])
            got = [(j, float(hi[j]), "H" if top else "L") for j, _t, _p in tops]
            for (u, _a, _b), (v, _c, _e) in zip(tops, tops[1:]):
                k = u + 1 + int(np.argmin((1 if top else -1) * lo[u + 1:v]))
                got.append((k, float(lo[k]), "L" if top else "H"))
            got.sort()
        else:
            return None, [f"K38・K39 の点: 出せない(この型の点の作り方を持っていない: {name} {tf}足)"]
        want = "H" if top else "L"
        for j, _t, p in tops:
            assert any(q[0] == j and q[2] == want and abs(q[1] - p) < .0015 for q in got), ("呼んだ点が理由の点と違う", sc.i, j, p)
        end = np.asarray(d.end[tf], "datetime64[ns]")
        P = [(j, p, k, end[j]) for j, p, k in got]
        m_ = re.search(r"首 ?(\d{2,3}\.\d+)", why)
        if m_:
            between = [p for _j, p, k in got if k != want]
            assert abs((min if top else max)(between) - float(m_[1])) < .0015, ("呼んだ首が理由の首と違う", sc.i, between, m_[1])
        B5 = self.L("f20_fb5", "step_fb5.py")
        with contextlib.redirect_stdout(io.StringIO()):
            new, atr = self.skel100(B5, DR, d, tf, d.n_at(tf, sc.T), min(p[0] for p in P))
        flags = B5.flags(new, [p[:3] for p in P], atr)
        lines = [f"K38 {name}は2本の線の型でないので「線がそろった時刻」は無い(左20本で一番外か・崩れていないか、の決まり)。"]
        c = re.search(r"照らした (\d+)/(\d+)", why39) or re.search(r"点(\d+)個中(\d+)個が合う", sc.D.items.at[sc.i, "K39_理由"])
        if c:
            pair = (int(c[1]), int(c[2])) if "照らした" in c[0] else (int(c[2]), int(c[1]))
            assert (sum(flags), len(flags)) == pair, ("K39: 呼んだ合う数が表と違う", sc.i, sum(flags), len(flags), c[0])
        else:
            lines.append(f"K39 の表の答え({sc.D.items.at[sc.i, 'K39']})は点の数を書いていない(形の決まりで決めた)。下の○×は同じ部品で照らした参考。")
        lines.append("K39 点ごと(骨組みに合う=○): " + " / ".join(f"点{k + 1} {self.jst(p[3])} {p[1]:.3f} {'○' if ok else '×'}" for k, (p, ok) in enumerate(zip(P, flags))))
        return dict(tf=tf, name=name, P=P, ready=None, flags=flags), lines

    def skel100(self, B5, DR, d, tf, n, first):
        """B5.skel と同じ。決め 100: 骨組みで山と谷が同じ足の時は陽線=谷→山、陰線=山→谷、寄り引け同じは両方数えない(step_bi39.reorder と同じ並べ替え)。"""
        op = DR.old_port; orig = op.swings; st = max(0, first - 20); o, c = d.arr[tf][0][st:n], d.arr[tf][3][st:n]

        def swings(pr, s_, e_, *a, **kw):
            out = orig(pr, s_, e_, *a, **kw); res = []; k = 0
            assert s_ == 0 and len(pr.h) == len(o) == e_, "骨組みの足が違う"
            while k < len(out):
                if k + 1 < len(out) and out[k][0] == out[k + 1][0]:
                    i_, H_, L_ = out[k][0], out[k], out[k + 1]
                    assert H_[2] == "H" and L_[2] == "L"
                    if c[i_] > o[i_]: res += [L_, H_]
                    elif c[i_] < o[i_]: res += [H_, L_]
                    k += 2
                else:
                    res.append(out[k]); k += 1
            return res
        op.swings = swings
        try:
            new, _o, _sw, atr = B5.skel(DR, d, tf, n, first, 2)
        finally:
            op.swings = orig
        return new, atr

    def pattern(self, sc):
        why = sc.D.cell("step_fs13_cols", sc.i, "K38_理由")          # 点の時刻(UTC)が書いてある元の理由
        why39 = sc.D.cell(self.F.SW.K39T, sc.i, "K39_理由")
        for k in ("K38", "K39"):
            assert sc.D.cell("step_fs13_cols" if k == "K38" else self.F.SW.K39T, sc.i, f"{k}_main") == sc.D.items.at[sc.i, k], (f"{k}: 元の表の答えが今の答えと違う", sc.i)
        head = re.search(r"見る型=([^(（]+)[(（](M5|M15|H1|H4)足[)）]", why)
        pts = re.findall(r"(\d\d-\d\d \d\d:\d\d) (\d{2,3}\.\d+)", why.split("線の点")[-1].split("。")[0]) if "線の点" in why else []
        if not head:
            if "見る型が無い" in why or "型が無い" in why or "どの型も無い" in why:
                return None, ["K38・K39: 見る型が無いので、線がそろった時刻も型の点も無い。"]
            return None, [f"K38 の線がそろった時刻・K39 の合った点: 出せない(理由の文から型と点が読めない: {why[:60]})"]
        if not pts:
            return self.peaks(sc, head[1], head[2], why, why39)
        name, tf = head[1], head[2]
        d, T = sc.d, sc.T
        end = np.asarray(d.end[tf], "datetime64[ns]")
        year = str(np.datetime64(T, "Y"))
        P = []
        for t, p in pts:
            tt = np.datetime64(f"{year}-{t.replace(' ', 'T')}", "ns")
            if tt > T:
                tt = np.datetime64(f"{int(year) - 1}-{t.replace(' ', 'T')}", "ns")
            j = int(np.searchsorted(end, tt, "left"))
            p = float(p)
            kind = "H" if abs(float(d.arr[tf][1][j]) - p) <= abs(float(d.arr[tf][2][j]) - p) else "L"
            assert end[j] == tt and abs(float(d.arr[tf][1 if kind == "H" else 2][j]) - p) < .0015, ("型の点が足と合わない", sc.i, t, p)
            P.append((j, p, kind, tt))
        lines = []
        DS = self.L("f20_ds", "step_ds_cols.py")
        main = self.row("step_dw7_main", sc.i)
        rr = dict(id=sc.i, pattern_name=name, name=name, bin="なし", tf=tf, 入る時刻_utc=main["入る時刻_utc"])
        if main["形"] == "e2":
            rr.update(src="線の型", tri=None)
        else:
            y = self.geo.t.table(self.geo.fy.AUX["tri"]).set_index("id", drop=False).loc[sc.i.replace("_cf", "")]
            rr.update(src="三角の行", tri=y.to_dict())
        ready = None
        m = re.search(r"上 (\d+) 点・下 (\d+) 点", why)
        if m:
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    q = DS.loose(d, rr)
            except AssertionError:
                q = None
            if q is None:
                lines.append("K38 の線がそろった時刻: 出せない(線を作り直すプログラムが、この型の線を作れない)")
            else:
                assert (q["up_n"], q["dn_n"]) == (int(m[1]), int(m[2])), ("K38: 呼んだ点の数が表と違う", sc.i, q["up_n"], q["dn_n"])
                ready = end[q["start"]]
                lines.append(f"K38 2本の線がそろった時刻: {self.jst(ready)}({self.F.TFJ[tf]})。そろった後の点 上{q['up_n']}・下{q['dn_n']}(両方2以上で○)")
        else:
            lines.append("K38 の線がそろった時刻: 出せない(表の理由が、そろった後の点の数で決めた形でない)")
        flags = None
        m = re.search(r"照らした (\d+)/(\d+)", why39)
        if m:
            B5, DR = self.L("f20_fb5", "step_fb5.py"), self.L("f20_dr", "step_dr_cols.py")
            with contextlib.redirect_stdout(io.StringIO()):
                new, atr = self.skel100(B5, DR, d, tf, d.n_at(tf, T), min(p[0] for p in P))
            f = B5.flags(new, [p[:3] for p in P], atr)
            assert (sum(f), len(f)) == (int(m[1]), int(m[2])), ("K39: 呼んだ合う数が表と違う", sc.i, sum(f), len(f), m[0])
            flags = f
            lines.append("K39 点ごと(骨組みに合う=○): " + " / ".join(f"点{k + 1} {self.jst(p[3])} {p[1]:.3f} {'○' if ok else '×'}" for k, (p, ok) in enumerate(zip(P, f))))
        else:
            lines.append("K39 の合った点: 出せない(表の理由に、骨組みで照らした数が無い)")
        return dict(tf=tf, name=name, P=P, ready=ready, flags=flags), lines

    # ---------------- 字の表 ----------------
    def funda(self, sc):
        """K01・K02・K03・K05。"""
        K = self.L("f20_k06", "step_tr_k06k01.py")
        CK = self.mod("checks", lambda: self.F._load("f20_checks", "../../v7_checks/code/checks.py"))
        S = []
        D = self.mod("daily", CK.load_daily)
        T = pd.Timestamp(sc.T)
        day = CK.ny_date(T)
        cur = D["cur"][D["cur"].date < K.LIMIT]
        D2 = dict(D, cur=cur[cur.usable_from <= day])
        _words, parts = K.mats(CK, T, sc.sg, D2)
        why = sc.D.items.at[sc.i, "K01_理由"]
        m = re.search(r"金利(資料なし|中立|味方|逆)・中銀(資料なし|中立|味方|逆)・通貨の強さ(資料なし|中立|味方|逆)・リスク(資料なし|中立|味方|逆)", why)
        assert m, ("K01 の理由の書き方が読めない", sc.i, why[:200])
        short = lambda v: "資料なし" if v.startswith("集めていない") else "中立" if v in ("どちらでもない", "中立") else v
        got = [short(_words[k]) for k in ("金利", "中銀", "通貨の強さ", "リスク")]
        assert got == list(m.groups()), ("K01: 呼んだ材料が表の理由と違う", sc.i, got, m.groups())
        jp = CK.jp_known(D["jp10"], day)
        u = D["us10"][D["us10"].index < day]
        s = D["spx"][D["spx"].index < day]
        c = D2["cur"][D2["cur"].usable_from <= T.normalize()].sort_values("date").iloc[-20:]
        fed, boj = (D[k][D[k].datetime_utc < T].sort_values("datetime_utc").iloc[-1] for k in ("fed", "boj"))
        S.append(f"K01 元の数字(NY の日付 {day:%Y-%m-%d} より前の値):")
        S.append(f"  金利: {parts['金利'][1]}。米10年の最後 {u.index[-1]:%m/%d} {u.iat[-1]:.2f}%(rates_direction/data/DGS10.csv)・日10年の最後 {jp[1]:%m/%d} {jp[0]:.3f}%(v7_checks/data/jgb10y_mof.csv)")
        S.append(f"  中銀: {parts['中銀の姿勢'][1]}(funda_data/data/fed_stance.csv {fed.datetime_utc:%Y-%m-%d}・boj_stance.csv {boj.datetime_utc:%Y-%m-%d})")
        S.append(f"  通貨の強さ: {c.date.iloc[0]:%m/%d}〜{c.date.iloc[-1]:%m/%d} の20日の合計 USD {c.strength_USD.sum():+.2f}・JPY {c.strength_JPY.sum():+.2f}(funda_data/data/currency_strength_daily.csv)")
        S.append(f"  リスク: S&P500 {s.index[-21]:%m/%d} {s.iat[-21]:.2f} → {s.index[-1]:%m/%d} {s.iat[-1]:.2f}(yucheru_claims/data/SP500.csv)。{parts['リスクの向き'][1]}")
        # K02・K03: 予定
        W = self.mod("windows", self.L("f20_k03", "step_dw6_k03_by_designer.py").windows)
        near = sorted((a, b, n, k) for k, n, a, b in W if a <= T + H24 and b >= T - H24)
        hit = [x for x in near if x[0] - H1_ <= T <= x[1] + H1_]
        assert ("×" if hit else "○") == sc.D.items.at[sc.i, "K03"], ("K03: 予定の一覧と表の答えが違う", sc.i, hit)
        rel = lambda a: f"{abs((a - T).total_seconds()) / 60:.0f}分{'後' if a > T else '前'}"
        S.append("K02・K03 入る時刻の前後24時間の予定(発表・会見・PMI。日本時間。funda_data k02_k03_events.csv・FOMC の時刻表・news_surprise events.csv):")
        S.append("  " + ("無し" if not near else " / ".join(f"{n} {self.jst(a)}(入る時刻の{rel(a)})" for a, _b, n, _k in near)) + f"。前後60分の中: {len(hit)}件 → K03 {'×' if hit else '○'}")
        cov = self.F.table("step_bg2_coverage") if (self.F.TAB / "step_bg2_coverage.csv.gz").exists() else pd.read_csv(self.F.TAB / "step_bg2_coverage.csv", comment="#", dtype=str)
        miss = cov[(cov.state == "集めていない") & (cov["to"] >= str((T - H24).date())) & (cov["from"] <= str((T + H24).date()))]
        first, last = min(x[2] for x in W), max(x[2] for x in W)
        S.append(f"  K02 記録の範囲: 予定は {first:%Y-%m-%d}〜{last:%Y-%m-%d} の {len(W)}件。発言の記録で前後24時間に「集めていない」区切り: "
                 + ("無し" if not len(miss) else " / ".join(f"{r.org} {r['from']}〜{r['to']}" for _k, r in miss.iterrows())) + "(step_bg2_coverage.csv)")
        # K05
        BG = self.L("f20_bg", "step_bg2_table.py")
        r_, w, _e, _iv, ann = self.mod("bgdata", BG.new_data)
        q = w[w.quote_ja.notna() & w.stop.notna() & (w.stop <= T)]
        S.append(f"K05 入る値段 {sc.E:.3f}、158円まで {100 * (158 - sc.E):.1f}pips({'158円以上' if sc.E >= 158 else '158円より下'})。")
        day24 = q[q.stop >= T - H24]
        strong = [(x.stop, x.speaker, k) for x in day24.itertuples() for k in BG.G.STRONG if k in x.quote_ja]
        S.append(f"  直近24時間の当局の言葉 {len(day24)}件、その中の強い言葉({'・'.join(BG.G.STRONG)}): {'無し' if not strong else ' / '.join(f'{s_} {k}({self.jst(t)})' for t, s_, k in strong)}")
        if len(q):
            z = q[q.stop == q.stop.max()].iloc[-1]
            S.append(f"  一番新しい記録(入る時刻までに終わった会見): {self.jst(z.stop)} {z.speaker}「{z.quote_ja[:90]}{'…' if len(z.quote_ja) > 90 else ''}」(official_remarks fx_words.csv と step_bg(2)_fx_words.csv)")
        if sc.D.items.at[sc.i, "K05"] == "○" and sc.sg > 0:
            assert sc.E < 158 and not strong, ("K05: ○ なのに 158円以上か強い言葉がある", sc.i, strong)
        return S

    def k44(self, sc):
        x = self.row("step_fi2_k44", sc.i)
        main = self.row("step_dw7_main", sc.i)
        same = x["今の表と違う列"] == "無し" and all(x[c] == main[c] or float(x[c]) == float(main[c]) for c in ("入る値段", "損切り", "利確")) and x["入る時刻_utc"][:16] == main["入る時刻_utc"][:16]
        assert same == (sc.D.items.at[sc.i, "K44"] == "○"), ("K44: 作り直しの表と答えが合わない", sc.i, x["今の表と違う列"])
        return [f"K44 指標を止めた作り直し(tables/step_fi2_k44、作り方 {x['作り方']}): 時刻 {self.jst(x['入る時刻_utc'])}・入る値段 {float(x['入る値段']):.3f}・損切り {float(x['損切り']):.3f}・利確 {float(x['利確']):.3f}。今の表と違う列: {x['今の表と違う列']}"]

    def eight(self, sc, ans):
        """K47〜K50。つないだ表の内訳の列。"""
        x = sc.D.items.loc[sc.i]
        names = ("上の足の向き", "ダウの形", "支え・抵抗", "型", "ローソク足", "指標", "ファンダ", "損切りの位置")
        S = []
        cited = []

        def line(head, a, why):
            cited.extend(k for k in re.findall(r"K\d\d", why) if k in ans)
            S.append(f"  {head}: {a} — {why}")
        S.append(f"K47 8つ(○=味方・×=逆・分からない)。K47={x['K47']}")
        vals = []
        for n in names:
            vals.append(x[f"K47_{n}"])
            line(n, x[f"K47_{n}"], x[f"K47_{n}_理由"])
        got = (vals.count("○"), vals.count("×"), len(vals) - vals.count("○") - vals.count("×"))
        assert got == tuple(int(x[n]) for n in ("K47_賛成の数", "K47_反対の数", "K47_分からない数")), ("K47: 8つの数が表の数と違う", sc.i, got)
        S.append(f"  数: 味方{got[0]}・逆{got[1]}・分からない{got[2]}")
        S.append(f"K48={x['K48']}(逆が0なら○。逆の数 {got[1]}) — {x['K48_理由']}")
        assert (x["K48"] == "×") == (got[1] > 0), ("K48: 逆の数と答えが合わない", sc.i)
        S.append(f"K49={x['K49']} — {x['K49_理由']}")
        S.append(f"  比べる列(上の K49 の答えには使わない。数え方を替えた時の記録で、○の数が上と違う事がある): 線の軸を替えた時 {x['K49_line2_理由']} / 場面の足の形だけで見た時: {x['K49_ダウ場面だけ_理由']} / 25本の指数平均: 場面の足 {x['K49_EMA25_場面の足'] or '無し'}・1時間足 {x['K49_EMA25_1時間足'] or '無し'}")
        S.append(f"K50 6問(問4=指標は記録だけ)。K50={x['K50']}")
        q = []
        for n in range(1, 7):
            if n != 4:
                q.append(x[f"問{n}"])
            line(f"問{n}", x[f"問{n}"], x[f"問{n}_理由"])
        assert (x["K50"] == "×") == ("×" in q), ("K50: 問の × と答えが合わない", sc.i, q)
        S.append("上の問いが引いている項目の数字:")
        for k in dict.fromkeys(cited):
            S.append(f"  {k} {ans[k][0]} — {ans[k][1]}")
        return S


def figures(P, sc, ans, path):
    """4 枚目。"""
    F, plt = P.F, P.F.plt
    assert not path.exists(), ("同じ名前の絵がある。上書きしない", str(path))
    flows = P.flows(sc)
    k06pts, k06text = P.k06(sc)
    tf45, closes, I, k45text = P.k45(sc)
    o36 = P.k36(sc)
    tf27, pts27, orders, win, start27, k27text = P.k27(sc)
    pat, pattext = P.pattern(sc)
    panels = []                  # (題, 足, 印, 本数, 高さ, 文)

    def marks():
        M = F.Marks(sc)
        F.common(M)
        return M

    M = marks()
    F.swings(M, "W", "K13")
    panels.append(("(i) 週足: 向き(K07)と山2・谷2(K13)", "W", M, 70, 3.6, [f"K07 呼んだ向き(表の理由と同じ): {flows}"]))
    M = marks()
    F.swings(M, "H1", "K13")
    for name, t, v in k06pts:
        M.add("point", f"K06 {name}", None, t=np.datetime64(t, "ns"), v=float(v), tf="H1", color="#6a1b9a" if "下げ" in name else "#ef6c00")
    panels.append(("(j) 1時間足: 山2・谷2(K13)と、24本の中の一番大きい下げ・上げ(K06)", "H1", M, 80, 4.2, ["K06 " + k06text]))
    M = marks()
    if o36.get("draw") and o36["band_lo"] != "":
        dr = o36["draw"]
        M.add("band", f"K36 の帯({F.TFJ[o36['band_tf']]})", None, lo=float(o36["band_lo"]), hi=float(o36["band_hi"]), color="#8d6e63")
        for k, t in enumerate(dr["stop_t"], 1):
            M.add("time", f"K36 止めた回{k}", None, t=np.datetime64(t, "ns"), tf="H1", color="#6d4c41")
        if dr["brk_t"]:
            M.add("time", "K36 抜け", None, t=np.datetime64(dr["brk_t"], "ns"), tf="M5", color="#ad1457")
        if dr["ret_t"]:
            M.add("time", "K36 反対側から支えた足", None, t=np.datetime64(dr["ret_t"], "ns"), tf="H1", color="#1565c0")
        ts = [np.datetime64(t, "ns") for t in dr["stop_t"] + [dr["brk_t"], dr["ret_t"]] if t]
        span = max([120] + [sc.d.n_at("H1", sc.T) - sc.d.n_at("H1", t) + 20 for t in ts])
        panels.append(("(k) 1時間足: 役割が変わった帯と、止めた回(K36)", "H1", M, int(span), 4.0, [f"K36 止めた回 {len(dr['stop_t'])}回。表の帯・回数と同じ(呼んだ結果)。帯の最初の山谷の足 {P.jst(dr['first'])}"]))
        k36none = []
    else:
        k36none = ["K36 入る値段の近くに候補の帯が無い(止めた回は 0)。帯の絵は無い。"]
    M = marks()
    end = np.asarray(sc.d.end[tf27], "datetime64[ns]")
    for name, j, v in pts27:
        M.add("point", f"K27 {name}", None, t=end[j], v=v, tf=tf27, color="#00838f")
    for k, j in enumerate(orders, 1):
        M.add("time", f"K27 問3 線の向こうの山谷{k}", None, t=end[j], tf=tf27, color="#ef6c00")
    M.add("time", "抜けの始まり", None, t=np.datetime64(start27, "ns"), tf="M5", color="#ad1457")
    span = max([45, sc.d.n_at(tf27, sc.T) - win[0] + 5] + [sc.d.n_at(tf27, sc.T) - j + 5 for j in orders])
    panels.append((f"(l) {F.TFJ[tf27]}: 抜けの前の4つの問い(K27)。灰色=値幅を比べた 10本と10本", tf27, M, int(min(span, 320)), 4.2, ["K27 " + k27text[0]] + k27text[1:]))
    if pat:
        M = marks()
        tfp = pat["tf"]
        for k, (j, p, kind, t) in enumerate(pat["P"]):
            mark = "" if pat["flags"] is None else ("(骨組みに合う)" if pat["flags"][k] else "(合わない)")
            col = "#6a1b9a" if pat["flags"] is None else "#2e7d32" if pat["flags"][k] else "#d32f2f"
            M.add("point", f"型の点{k + 1}{mark}", None, t=t, v=p, tf=tfp, color=col)
        if pat["ready"] is not None:
            M.add("time", "K38 2本の線がそろった時刻", None, t=pat["ready"], tf=tfp, color="#000000")
        span = sc.d.n_at(tfp, sc.T) - min(p[0] for p in pat["P"]) + 15
        panels.append((f"(m) {F.TFJ[tfp]}: 型の点(K38・K39)。緑=骨組みに合う・赤=合わない", tfp, M, int(span), 4.0, pattext))
    else:
        k36none += pattext
    legs = []
    for _title, _tf, M, _span, _h, text in panels:
        legs.append([x for s in text for x in F.wrap(s, 50)] + [""] + [x for m in M.m for x in F.wrap(F.legend_line(m), 50)])
    hs = [max(h + .55, (len(leg) + 1) * F.LH + .4) for (_a, _b, _c, _d, h, _e), leg in zip(panels, legs)]
    k45lines = F.wrap("K45 " + k45text, 50)
    tail = [x for s in k36none for x in F.wrap(s, 126)]
    h45 = 6.4
    H = sum(hs) + h45 + len(tail) * F.LH + .9
    fig = plt.figure(figsize=(F.W, H), dpi=F.DPI)
    title(F, fig, H, sc, "4/5")
    y = H - .6
    txt = lambda x, yy, s, col="#111111", size=8.5: fig.text(x / F.W, yy / H, s, fontsize=size, color=col, va="top")
    for (name, tf, M, span, ch, _text), leg, h in zip(panels, legs, hs):
        ax = fig.add_axes([.75 / F.W, (y - .25 - ch) / H, 8.9 / F.W, ch / H])
        out = F.draw(sc, ax, tf, M.m, span)
        ax.set_title(name, fontsize=9.5, loc="left")
        if name.startswith("(l)"):
            n = sc.d.n_at(tf, sc.T)
            a0 = n - int(round(ax.get_xlim()[1] - 1)) + (1 if len(sc.bars(tf, n - span)[0]) and sc.bars(tf, n - span)[6] else 0)
            a0 = int(sc.bars(tf, min(n - span, min((int(np.searchsorted(end, m["t"])) - 3 for m in M.m if "t" in m), default=n)))[0][0])
            for k, (a, b) in enumerate(((win[0], win[1]), (win[1], win[2]))):
                ax.axvspan(a - a0 - .5, b - a0 - .5, color="#9e9e9e", alpha=.10 + .08 * k, lw=0, zorder=0)
        F.check_table(sc, [m for m in M.m if m["kind"] != "note"])
        yy = y - .03
        for line in leg:
            m_ = re.match(r"\[(\d+)\]", line)
            txt(10.25, yy, line + ("(絵の外)" if m_ and int(m_[1]) in out else ""), "#37474f", 8)
            yy -= F.LH
        y -= h
        fig.add_artist(plt.Line2D([.01, .99], [(y + .06) / H] * 2, color="#bbbbbb", lw=.6, transform=fig.transFigure))
    # (n) K45: 終値と平均線・MACD・RSI(答えを作った終値の列。閉じた足だけ)
    N = 110
    c = closes.iloc[-N:]
    assert c.index[-1] <= pd.Timestamp(sc.T), "入った後の足が混じった"
    x = np.arange(len(c))
    boxes = [(.75, 2.7, "終値と 20本・75本の平均"), (3.9, 1.1, "MACD(線=MACD・シグナル、棒=ヒスト)"), (5.45, .75, "RSI")]
    for k, (top, hh, name) in enumerate(boxes):
        ax = fig.add_axes([.75 / F.W, (y - top - hh + .45) / H, 8.9 / F.W, hh / H])
        if k == 0:
            ax.plot(x, c.values, color="#111111", lw=1, label="終値")
            ax.plot(x, I["s20"].iloc[-N:].values, color="#1565c0", lw=1, label="20本平均")
            ax.plot(x, I["s75"].iloc[-N:].values, color="#ef6c00", lw=1, label="75本平均")
            ax.legend(fontsize=8, loc="upper left")
        elif k == 1:
            ax.bar(x, I["his"].iloc[-N:].values, color=np.where(I["his"].iloc[-N:].values >= 0, "#2e7d32", "#d32f2f"), width=.7)
            ax.plot(x, I["mac"].iloc[-N:].values, color="#1565c0", lw=1)
            ax.plot(x, I["sig"].iloc[-N:].values, color="#ef6c00", lw=1)
            ax.axhline(0, color="#777777", lw=.6)
        else:
            ax.plot(x, I["rsi"].iloc[-N:].values, color="#6a1b9a", lw=1)
            ax.set_ylim(0, 100)
            for v in (30, 50, 70):
                ax.axhline(v, color="#999999", lw=.5, ls=":")
        ax.set_title(f"(n) K45 {F.TFJ[tf45]}: {name}", fontsize=9, loc="left")
        ax.set_xlim(-1, len(c) + 1)
        tk = list(range(0, len(c), max(1, len(c) // 6)))
        ax.set_xticks(tk)
        ax.set_xticklabels([P.jst(c.index[j])[:11] for j in tk], fontsize=7.5)
        ax.tick_params(labelsize=7.5)
    yy = y - .03
    for line in k45lines:
        txt(10.25, yy, line, "#37474f", 8)
        yy -= F.LH
    y -= h45
    for line in tail:
        txt(.3, y, line)
        y -= F.LH
    finish(F, fig, sc, path)


def title(F, fig, H, sc, no):
    head = PG.headline(sc.sg, sc.E, sc.SL, sc.TP)          # 2 倍に足りない場面は一番上に赤で「見送り」(M543・M544)
    ok = PG.check(sc.sg, sc.E, sc.SL, sc.TP)[0]
    fig.text(.3 / F.W, 1 - .22 / H, f"{head}  {sc.i}  {'買い' if sc.sg > 0 else '売り'}  {PG.entry_label(sc.sg, sc.E, sc.SL, sc.TP)} {F.jst(sc.T)}(日本時間)  {no}", fontsize=13, color="#111111" if ok else "#d50000")
    fig.text(.3 / F.W, 1 - .45 / H, "実験・観測専用(入ってよいではない)。時刻は日本時間。足は入る時刻までに始まった物だけ。数字は表か、表を作ったプログラムを呼んだ値(違えば作らずに止まる)。勝ち負けは無い。", fontsize=8.5, color="#444444")


def finish(F, fig, sc, path):
    wrong = [c for c in sc.checks if not c["ok"]]
    if wrong:
        F.plt.close(fig)
        raise AssertionError(("印が表・1 分足と違う", sc.i, wrong[:4]))
    fig.canvas.draw()
    rd = fig.canvas.get_renderer()
    WW, _HH = fig.get_size_inches() * F.DPI
    for t in fig.texts:
        bb = t.get_window_extent(rd)
        assert bb.x1 <= WW + 1 and bb.y0 >= -1, ("字が紙からはみ出す", t.get_text()[:60])
    fig.savefig(path, dpi=F.DPI)
    F.plt.close(fig)
    im = F.Image.open(path).convert("RGB")
    for colors in (128, 64, 32, 16, 8):
        im.quantize(colors).save(path, optimize=True)
        if path.stat().st_size <= 300 * 1024:
            break
    assert path.stat().st_size <= 300 * 1024, ("1 枚が 300KB を超える", path.name, path.stat().st_size)


def words(P, sc, ans, path):
    """5 枚目(字の表)。"""
    F = P.F
    assert not path.exists(), ("同じ名前の絵がある。上書きしない", str(path))
    S = P.funda(sc) + P.k44(sc) + P.eight(sc, ans)
    lines = [x for s in S for x in F.wrap(s, 126)]
    H = len(lines) * F.LH + 1.0
    fig = F.plt.figure(figsize=(F.W, H), dpi=F.DPI)
    title(F, fig, H, sc, "5/5")
    y = H - .65
    for line in lines:
        fig.text(.3 / F.W, y / H, line, fontsize=8.5, va="top", color="#111111" if line.startswith(" ") else "#0d47a1")
        y -= F.LH
    finish(F, fig, sc, path)
