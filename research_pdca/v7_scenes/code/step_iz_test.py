"""実験。観測専用 / 売買未使用。step_iz_compare の確かめ。作り物だけ(本物の値段・本物の表の結果は開かない。場面の id は SYN)。
python3 -B step_iz_test.py gate|hand|mutate|reprint|sim|plant|noise 始め 数   (省くと gate・hand・mutate・reprint・sim・plant と noise 0 20)"""
import gzip
import hashlib
import pickle
import sys
import tempfile
import types
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[2] / "scripts"))
import step_iz_compare as Z

NG = 0


def ok(label, cond, extra=""):
    global NG
    NG += not cond; print("合" if cond else "違", label, "" if cond else extra)


def must_stop(label, f):
    try: f(); ok(label + " → 止まる", False, "止まらない")
    except SystemExit as e: ok(label + " → 止まる | " + str(e)[:60], True)


# ---------------- 門 ----------------
def gate():
    d = Path(tempfile.mkdtemp())
    must_stop("(a) ROYAL1_RESULT.json が無い", lambda: Z.gate_counted(d))
    (d / "ROYAL1_TRADES.csv.gz").write_bytes(b"x"); must_stop("(a) 結果の表だけある", lambda: Z.gate_counted(d))
    pics = []
    for k in range(3):
        p = d / f"p{k}.png"; p.write_bytes(bytes([k]) * 10); pics.append((p.name, hashlib.sha256(p.read_bytes()).hexdigest()))
    row = lambda i, k, why: dict(name=i, picture=pics[k][0], sha256=pics[k][1], enter="no", reason=why)
    L = pd.DataFrame([row("SYN1", 0, "作り物の理由その一。長さは二十字より長い文です"), row("SYN2", 0, "作り物の理由その二。長さは二十字より長い文です")])
    F = pd.DataFrame([row("SYN3", 1, "作り物の理由その三。長さは二十字より長い文です"), row("SYN4", 2, "作り物の理由その四。長さは二十字より長い文です")])
    T = F[["name", "picture", "sha256"]].copy(); ids = ["SYN1", "SYN2", "SYN3", "SYN4"]
    ok("(b) 全部そろえば通る", Z.looked_all(ids, L, F, T, d) == 4)
    must_stop("(b) 場面の記録が 1 つ無い", lambda: Z.looked_all(ids + ["SYN5"], L, F, T, d))
    must_stop("(b) 一覧にあるのに LOOKED_FH3 に無い", lambda: Z.looked_all(ids, L, F.iloc[:1], T, d))
    def change(X, i, c, v): Y = X.copy(); Y.loc[i, c] = v; return Y
    must_stop("(b) 同じ文", lambda: Z.looked_all(ids, L, change(F, 0, "reason", L.reason[0]), T, d))
    must_stop("(b) 指紋違い(記録)", lambda: Z.looked_all(ids, change(L, 0, "sha256", "0" * 64), F, T, d))
    must_stop("(b) 指紋違い(一覧と記録)", lambda: Z.looked_all(ids, L, F, change(T, 0, "sha256", "0" * 64), d))
    must_stop("(b) 欠けた絵", lambda: Z.looked_all(ids, change(L, 0, "picture", "nai.png"), F, T, d))
    (d / "p2.png").write_bytes(b"kaeta"); must_stop("(b) 見た後に絵が変わった", lambda: Z.looked_all(ids, L, F, T, d))
    import verified_tables
    t = d / "t.csv"; t.write_text("id\nSYN1\n"); book = d / "book.csv"; book.write_text(f"table,sha,when_utc,what\n{t.resolve()},{verified_tables.sha(t.read_bytes())},x,y\n")
    Z.verified([t], book); ok("(c) 照らした指紋の表は通る", True)
    t.write_text("id\nSYN2\n"); must_stop("(c) 指紋が違う表", lambda: Z.verified([t], book))
    entry = {"SYN1": "2022-03-01T10:00"}
    X = pd.DataFrame(dict(id=["SYN1"], M1_足の時刻=["2022-03-01T09:00 / 2022-03-01T10:00"], T6_次の指標時刻=["2022-03-02T00:00"]))
    ok("先の足: 入る時刻までなら通る", Z.no_later_bars("作り物", X, entry) == 1)
    must_stop("入る時刻より後の足を見た列", lambda: Z.no_later_bars("作り物", X.assign(M1_足の時刻="2022-03-01T10:05"), entry))
    must_stop("決めが 1 つ無い", lambda: Z.decisions(_dec(d, drop="E6の判定")))
    must_stop("決めのファイルが無い", lambda: Z.decisions(d / "none.csv"))
    ok("決めがそろえば読める", Z.decisions(_dec(d)) == Z.fake_decisions())


def _dec(d, drop=None):
    p = d / f"dec_{drop is None}.csv"
    pd.DataFrame([dict(key=k, value=v) for k, v in Z.fake_decisions().items() if k != drop]).to_csv(p, index=False); return p


# ---------------- 手の答え ----------------
def hand():
    # 1. Holm: 小さい順に ×3, ×2, ×1(下がらない)
    ok("手1 Holm", np.allclose(Z.holm(np.array([.01, .04, .03])), [.03, .06, .06]))
    # 2. 傾き(0/1) = 2 組の平均の差。週 24・R は良い側 +1、ほか -1 → 差 2、幅 0
    t = pd.Series([pd.Timestamp("2022-03-07") + pd.Timedelta(weeks=k // 2) for k in range(48)])
    g = np.array([1, 0] * 24); got = Z.test_value(np.where(g == 1, 1.0, -1.0), g, t)
    ok("手2 差 2・幅 2〜2・p 0", abs(got["b"] - 2) < 1e-12 and abs(got["lo"] - 2) < 1e-9 and got["p"] == 0)
    # 3. 平均の週のまとまりの標準誤差: 24 週・週ごとに 1 つ、値 ±1 が交互 → 平均 0、p = 1
    t2 = t.iloc[::2].reset_index(drop=True); got = Z.test_value(np.array([1.0, -1.0] * 12), None, t2)
    ok("手3 平均 0・p 1", got["b"] == 0 and got["p"] == 1)
    ok("手3b 週が 20 に足りないと出さない", Z.test_value(np.ones(19), None, t2.iloc[:19]) is None)
    # 4. 入り方の状態
    ok("手4 入る/入らない/分からない/対象外", [Z.e_value(s, 1.5, "0") for s in ("入る", "入らない", "見送り(2倍に足りない)", "分からない", "対象外(もう越えている)")] == [1.5, 0, 0, None, None]
       and Z.e_value("入らない", 1.5, "外す") is None)
    # 5. 手の足: 買い 100.000・損切り 99.900・利確 100.200。4 本目で利確 → +2R。損切り 99.950 の形は 2 本目の安値 99.940 で -1R
    B = Z._load("ix_base_t", "step_ix_base.py"); ts = pd.date_range("2001-03-05 10:00", periods=6, freq="1min")
    rows = [(100.00, 100.02, 99.99, 100.01), (100.01, 100.03, 99.94, 99.98), (99.98, 100.10, 99.97, 100.08), (100.08, 100.25, 100.05, 100.22), (100.22, 100.23, 100.2, 100.21), (100.21, 100.22, 100.2, 100.2)]
    dd = {"t": ts}
    for j, k in enumerate(("Open", "High", "Low", "Close")): dd["Bid" + k] = [r[j] for r in rows]; dd["Ask" + k] = [r[j] for r in rows]
    足 = B.足(pd.DataFrame(dd)); main = {"SYN1": B.場面(1, ts[0], 100.0, 99.9, 100.2, id="SYN1")}; base = {"SYN1": 2.0}
    M = Z._load("ix_bsbe_t", "step_ix_bsbe.py")
    S = pd.DataFrame([dict(id="SYN1", S1_状態="使う", S1_損切り="99.950", S1_2倍="○")]).set_index("id")
    q = Z.s_pairs(B, M, 足, main, S, 1, base); ok("手5 損切り 99.950 は -1R(主 +2R)", len(q) == 1 and abs(q.形R[0] + 1) < 1e-9 and q.主R[0] == 2.0, q.to_dict())
    q = Z.s_pairs(B, M, 足, main, S.assign(S1_2倍="2倍に足りない"), 1, base); ok("手5b 損切りを替えて 2 倍に足りない場面は 0", list(q.形R) == [0] and list(q.主R) == [2], q.to_dict())
    ok("手5c 置けない = 0、対象外は比べない", list(Z.s_pairs(B, M, 足, main, S.assign(S1_状態="置けない"), 1, base).形R) == [0] and len(Z.s_pairs(B, M, 足, main, S.assign(S1_状態="対象外"), 1, base)) == 0)
    # 6. 利確の形 P2(2 pips 手前 = 100.180)→ +1.8R。P5(1 倍 100.100 で半分、残り 100.200)→ 0.5×1+0.5×2 = 1.5R
    BT = Z._load("ix_bt_t", "step_ix_bt.py")
    T = pd.DataFrame([dict(id="SYN1", P2_作れる="○", P2_2倍未満="○", P5_作れる="○", P5_2倍未満="×")]).set_index("id")
    D = Z.fake_decisions()
    q5 = Z.p_pairs(B, BT, 足, main, T, 5, base, D); ok("手6 P5 = 1.5R", len(q5) == 1 and abs(q5.形R[0] - 1.5) < 1e-9, q5.to_dict())
    q = Z.p_pairs(B, BT, 足, main, T, 2, base, D); ok("手6b 2倍未満の P2 は比べから外し、外した数 1 が残る(pickle の後も)", len(q) == 0 and pickle.loads(pickle.dumps(q)).attrs["外した"] == 1, q.attrs)
    ok("手6d 利確が置けない P2 は 0", list(Z.p_pairs(B, BT, 足, main, T.assign(P2_作れる="×"), 2, base, D).形R) == [0])
    q2 = Z.p_pairs(B, BT, 足, main, T, 2, base, Z.fake_decisions(利確形の2倍未満="入れる")); ok("手6c 入れるなら P2 = +1.8R", abs(q2.形R[0] - 1.8) < 1e-9, q2.to_dict())
    # 7. 入り方: SYN1(主)は 2 本目の 99.98 で入り直した形(損切り 99.930・利確 100.180)= +4R。SYN2(主に無い場面)は入らない=0、SYN3(主に無い)は入る
    def e(i, group, st, before):
        return {"id": i, "向き": "買い", "主の組": group, "E1_状態": st, "E1_時刻": str(ts[2])[:16], "E1_値段": "99.98", "E1_損切り": "99.93", "E1_利確": "100.18", "E1_途中入り": "", "E1_主より": before}
    A = pd.DataFrame([e("SYN1", "主", "入る", "前"), e("SYN2", "e2 が来ない", "入らない", ""), e("SYN3", "e2 が来ない", "入る", "主は入らない")]).set_index("id")
    q, full = Z.e_pairs(B, 足, A, 1, base, D); q = q.set_index("id")
    ok("手7 前に入る形は全部の場面・主に無い場面は主 0", full and np.allclose(q.主R, [2, 0, 0]) and np.allclose(q.形R, [4, 0, 4]), q.to_dict())
    # e0 の表(3 場面)。3 つは同じ分に入るので、向きを 買い・売り・買い にして重ならない形で先に確かめる
    def w(i, st): return dict(id=i, 形="e0", 状態=st, 入る時刻_utc=str(ts[2])[:16], 入る値段="99.98", 損切り="99.93", 利確="100.18")
    E = pd.DataFrame([w("SYN1", "入る"), w("SYN2", "見送り(2倍に足りない)"), w("SYN3", "入る")]).set_index(["id", "形"])
    res = {"SYN1": B.走らせる(足, main["SYN1"])}; rank = {f"SYN{k}": (3, "") for k in (1, 2, 3)}
    later = {"SYN1": B.場面(1, ts[2], 99.98, 99.93, 100.18, id="SYN1")}                 # 主は e0 と同じ分(自分とは重ならない)
    res2 = {"SYN1": res["SYN1"]}
    run = lambda name, A_=A, E_=E, m=later: Z.e0_pairs(B, 足, A_, E_, name, m, res2, rank)
    A1 = A.assign(向き=["買い", "買い", "売り"]); E1s = E.copy(); E1s.loc[("SYN3", "e0"), ["入る値段", "損切り", "利確"]] = ["99.98", "100.03", "99.78"]
    # SYN3 は売り 99.98・損切り 100.03 → 3 本目の高値 100.10 で -1R
    q = run("E6", A1, E1s); ok("手8 E6 = 半分ずつ: (4+2)/2, (0+0)/2, (-1+0)/2", np.allclose(q.形R, [3, 0, -.5]) and np.allclose(q.主R, [2, 0, 0]), q.to_dict())
    q = run("e0", A1, E1s); ok("手8b e0: 4, 0(2倍に足りない), -1。主に無い場面は主 0", np.allclose(q.形R, [4, 0, -1]) and np.allclose(q.主R, [2, 0, 0]), q.to_dict())
    q = run("G8", A1, E1s); ok("手8c G8 = e0 3 分の 1 + 主 3 分の 2: 8/3, 0, -1/3", np.allclose(q.形R, [8 / 3, 0, -1 / 3]), q.to_dict())
    A3 = A1.assign(E3_e0_状態=["対象外", "入る", "入る"])
    q = run("E3_e0", A3, E1s); ok("手8d E3_e0: 合図が無い場面は 0、合図があっても e0 が 2 倍に足りなければ 0", np.allclose(q.形R, [0, 0, -1]), q.to_dict())
    e1t = E1s.rename(index={"e0": "e1"}, level=1).assign(状態=["合図が来ない", "三角には無い", "入る"])
    q = run("e1", A1, e1t); ok("手8e e1: 来ない・三角は 0", np.allclose(q.形R, [0, 0, -1]), q.to_dict())
    overlap(B, ts, 足)
    A5 = A.rename(columns=lambda c: c.replace("E1_", "E5_")).assign(E5_主より="後")
    q, full = Z.e_pairs(B, 足, A5, 5, base, D); ok("手9 後に入る形は主の場面だけ", not full and list(q.id) == ["SYN1"])
    # 10. 入り直し: 主が損切り(-1R)の後、R2 は反対へ。R2 の作りを置き換えて +2R を足す → 形R = +1
    loss = {"SYN1": dict(できない=None, R=-1.0, 終わった=True, 理由="損切り")}
    fake = types.SimpleNamespace(R2=lambda P, q, r: B.場面(1, ts[2], 99.98, 99.93, 100.08, id="SYN1"))
    q = Z.r_pairs(B, fake, 足, main, {"SYN1": {}}, None, 2, loss); ok("手10 R2 は主 -1 に +2 を足して +1", q.主R[0] == -1 and abs(q.形R[0] - 1) < 1e-9, q.to_dict())


def overlap(B, ts, 足):
    """重なる場面(決め 88)。手の足: 100.000 の買いは 4 本目(ts[3])で利確に届く → その足が閉じる ts[4] まで持っている。"""
    ids = ["SYN1", "SYN2", "SYN3", "SYN4", "SYN5"]
    def row(i, side, k, px, stop, tp): return dict(id=i, 形="e0", 状態="入る", 入る時刻_utc=str(ts[k])[:16], 入る値段=px, 損切り=stop, 利確=tp)
    E = pd.DataFrame([row("SYN1", 1, 0, "100.00", "99.90", "100.20"),          # +2R
                      row("SYN2", 1, 2, "99.98", "99.93", "100.18"),           # 持っている → 0(入れば +4R)
                      row("SYN3", -1, 2, "99.98", "100.03", "99.78"),          # 反対向き → 入る -1R
                      row("SYN4", 1, 3, "100.08", "99.98", "100.23"),          # 利確の足の中でまだ持っている → 0(入れば 0 でない)
                      row("SYN5", 1, 4, "100.22", "100.21", "100.25")]).set_index(["id", "形"])   # 閉じた後 → 入る
    A = pd.DataFrame(dict(id=ids, 向き=["買い", "買い", "売り", "買い", "買い"], 主の組=["e2 が来ない"] * 5)).set_index("id")
    rank = {i: (3, "") for i in ids}
    q = Z.e0_pairs(B, 足, A, E, "e0", {}, {}, rank)
    five = B.走らせる(足, B.場面(1, ts[4], 100.22, 100.21, 100.25, id="SYN5"))["R"]
    ok("手11 重なる: SYN2・SYN4 は 0、反対向きと閉じた後は入る", len(q) == 5 and np.allclose(q.形R[:4], [2, 0, -1, 0]) and five is not None and np.isclose(q.形R.iloc[-1], five) and five != 0 and q.attrs["持っている"] == 2, (q.to_dict(), five))
    ok("手11b 重ね込みの列は入った事にした値", np.allclose(q.形R重ね込み[:3], [2, 4, -1]) and q.形R重ね込み[3] != 0, q.to_dict())
    ok("手11c pickle の後も数が残る", pickle.loads(pickle.dumps(q)).attrs["持っている"] == 2)
    # 半分ずつの形: 主の分だけが重なる時は主の半分だけ 0。一番目の分が重なれば場面ごと 0
    T = lambda k: ts[k].to_datetime64().astype("datetime64[ns]")
    no = Z.held([(T(0), (3, ""), "a", 1, T(1)), (T(3), (3, ""), "b", 1, T(5)), (T(4), (3, ""), "a", 1, T(5))])      # a の後の分は b を持っている
    ok("手11d 後の分だけ重なる", no == {("a", T(4))}, no)
    no = Z.held([(T(0), (3, ""), "a", 1, None), (T(1), (3, ""), "b", 1, T(2)), (T(4), (3, ""), "b", 1, T(5))])
    ok("手11e 一番目が重なれば後の分も入れない・終わっていなければ持ち続ける", no == {("b", T(1)), ("b", T(4))}, no)
    no = Z.held([(T(1), (4, ""), "a", 1, T(3)), (T(1), (3, ""), "b", 1, T(3))])
    ok("手11f 同じ分は大きい足が先", no == {("a", T(1))}, no)


def mutate():
    """わざと間違えた作りで、手の答えが「違」になる(見つけられる)事を見る。"""
    global NG
    real = Z.held
    def never(parts): return set()
    def no_minute(parts): return real([(t, k, i, s, None if e is None else e - np.timedelta64(1, "m")) for t, k, i, s, e in parts])
    def any_side(parts): return real([(t, k, i, 1, e) for t, k, i, _s, e in parts])
    B = Z._load("ix_base_mu", "step_ix_base.py"); ts = pd.date_range("2001-03-05 10:00", periods=6, freq="1min")
    rows = [(100.00, 100.02, 99.99, 100.01), (100.01, 100.03, 99.94, 99.98), (99.98, 100.10, 99.97, 100.08), (100.08, 100.25, 100.05, 100.22), (100.22, 100.23, 100.2, 100.21), (100.21, 100.22, 100.2, 100.2)]
    dd = {"t": ts}
    for j, k in enumerate(("Open", "High", "Low", "Close")): dd["Bid" + k] = [r[j] for r in rows]; dd["Ask" + k] = [r[j] for r in rows]
    足 = B.足(pd.DataFrame(dd))
    for name, f in (("重なりを見ない", never), ("足が閉じる前に手放す", no_minute), ("向きを見ない", any_side)):
        Z.held = f; before = NG
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()): overlap(B, ts, 足)
        found = NG - before; NG = before; Z.held = real
        ok(f"わざと間違え「{name}」を手の答えが見つける({found} 個違う)", found > 0)
    d = Path(tempfile.mkdtemp())
    A = pd.DataFrame(dict(id=["SYN1"], 向き=["買い"], 主の組=["e2 が来ない"])).set_index("id")
    E = pd.DataFrame([dict(id="SYN1", 形="e0", 状態="たぶん")]).set_index(["id", "形"])
    must_stop("知らない状態", lambda: Z.e0_pairs(B, 足, A, E, "e0", {}, {}, {"SYN1": (3, "")}))
    must_stop("順の鍵が無い", lambda: Z.e0_pairs(B, 足, A, E, "e0", {}, {}, {}))


def reprint():
    """○× の表の指紋が替わった時: 指紋の門は、記録を足すまで止まり、足せば通る。G1 の ○ の数は新しい表の中身を読む(表も記録も作り物)。"""
    import ast, json, verified_tables
    # royal_count は読み込むだけで数える門が動くので、指紋の門の関数だけを取り出して動かす
    src = (HERE / "royal_count.py").read_text(encoding="utf-8")
    f = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "verified")
    ns = dict(Path=Path, ROOT=Z.ROOT, verified_tables=verified_tables, stop_if=Z.stop_if, read=Z.rd, pd=pd)
    exec(compile(ast.Module(body=[f], type_ignores=[]), "royal_count.py", "exec"), ns); RC = types.SimpleNamespace(verified=ns["verified"])
    d = Path(tempfile.mkdtemp()); t = d / "step_ck_items3.csv.gz"; book = d / "book.csv"
    X = pd.DataFrame(dict(id=["SYN1", "SYN2"], 形="e2", K01=["○", "×"], K02=["○", "○"], K03=["○", "○"], K59=["○", "○"]))
    def put(x): t.write_bytes(gzip.compress(x.to_csv(index=False).encode(), mtime=0))
    def note(): 
        with open(book, "a") as h: h.write(f"{t.resolve()},{verified_tables.sha(t.read_bytes())},x,作り物\n")
    book.write_text("table,sha,when_utc,what\n"); put(X); note(); old = verified_tables.sha(t.read_bytes())
    Z.verified([t], book); RC.verified([t], book)
    put(X.assign(K01="○"))
    ok("指紋が替わった", verified_tables.sha(t.read_bytes()) != old)
    must_stop("案の比べ: 替わった表(記録前)", lambda: Z.verified([t], book))
    must_stop("数える道具: 替わった表(記録前)", lambda: RC.verified([t], book))
    note(); Z.verified([t], book); RC.verified([t], book); ok("記録の行を足せば 2 つとも通る(一番下の行を読む)", True)
    for f in ("ROYAL1_TRADES.csv.gz", "step_dw7_main.csv.gz"): (d / f).write_bytes(b"x")
    def result(): (d / "ROYAL1_RESULT.json").write_text(json.dumps(dict(指紋={f: hashlib.sha256((d / f).read_bytes()).hexdigest() for f in ("ROYAL1_TRADES.csv.gz", "step_ck_items3.csv.gz", "step_dw7_main.csv.gz")})))
    result(); Z.same_as_counted(d); ok("数えた時と同じ指紋は通る", True)
    put(X); must_stop("数えた後に ○× の表を作り直した", lambda: Z.same_as_counted(d))
    # G1: 新しい表の ○ の数を読む
    keep = Z.TAB; Z.TAB = d
    try:
        class G:
            def 並び(self, 足, both): return pd.DataFrame(dict(id=["SYN1", "SYN2"]))
            def G1(self, q): return q
        B = types.SimpleNamespace(主の場面=lambda *a: [])
        a = list(Z._money(B, G(), None, {}, "G1", Z.fake_decisions()).丸の数); put(X.assign(K01="○")); b = list(Z._money(B, G(), None, {}, "G1", Z.fake_decisions()).丸の数)
        ok("G1 の丸の数は表の中身どおり(K01・K02 → 2,1 → 2,2)", a == [2, 1] and b == [2, 2], (a, b))
    finally: Z.TAB = keep


# ---------------- 値段の上で step_ix_* を呼ぶ(作り物の足)----------------
def sim():
    B = Z._load("ix_base_s", "step_ix_base.py"); BX = Z._load("ix_bx_s", "step_ix_bx.py"); G = Z._load("ix_money_s", "step_ix_money.py")
    足 = B.作り物の足(3, n=30000); rng = np.random.RandomState(5); main = {}
    for i in range(12):
        s = BX.random_scene(足, rng); s.id = f"SYN{i}"; main[s.id] = s
    base = {i: B.走らせる(足, s)["R"] for i, s in main.items()}
    env = BX.neutral_env(足); env["K08"] = {i: "○" for i in main}
    done = 0
    for n in range(1, 19):
        q = Z.x_pairs(BX, 足, main, env, n, base); done += len(q) > 0
    ok("X1〜X18 の 18 形が作り物の足で動き、行が出る", done == 18, done)
    ms = list(main.values())
    for s in ms[:3]: s.組 = "主"
    both = ms
    q = G.並び(足, both); q["丸の数"] = np.arange(len(q)) % 7; q["前の含み"] = np.nan
    # 作り物は 2001 年なので、前の年・後の年の境に入るように時刻をずらす
    q["in"] = q["in"] + (pd.Timestamp("2022-09-01") - q["in"].min()); q["out"] = q["out"] + (pd.Timestamp("2022-09-01") - pd.Timestamp("2001-01-01")) - pd.Timedelta(days=0)
    q["out"] = q["in"] + pd.Timedelta("1h")
    rows = Z.compare_money({k: getattr(G, k)(q) for k in ("G1", "G2", "G3", "G4", "G5", "G7", "G9")} | {"G6": G.G6(G.G6の並び(足, ms))})
    ok("G1〜G7・G9 の 8 行(G8 は形として比べる)。どれも「判定しない」", len(rows) == 8 and all(r["答え"] == Z.NOJ for r in rows.values()), {k: r["答え"] for k, r in rows.items()})


# ---------------- 良い案を仕込む・でたらめ ----------------
def fake_world(seed, n=1693, plant=True):
    rng = np.random.RandomState(seed)
    t = pd.Series(pd.to_datetime(np.sort(rng.randint(Z.START.value // 10**9, Z.END.value // 10**9, n)), unit="s"))
    ids = [f"SYN{i}" for i in range(n)]
    S = Z.spec(); side = S.良いはずの側.to_dict()
    IC = Z._load("iz_count_w", "step_ix_count.py")
    X = {}
    for c in Z.COL_IDS:
        sd = "無" if side[c] == "無し" else side[c]
        X[c] = rng.choice(["○", "×"], n) if sd == "○" else rng.choice(["有", "無"], n) if sd == "無" else np.round(rng.rand(n), 3).astype(str)
    X = pd.DataFrame(X, index=ids)
    R = np.where(rng.rand(n) < .36, 2.0, -1.0)
    good = rng.randint(0, 30, n).astype(float)
    if plant:
        R = R + 1.0 * (X.L1.astype(float).values > .5) + .08 * (good - good.mean())
    main = pd.DataFrame(dict(id=ids, t=t, R=R, 良い数=good))
    got = {}
    for k in Z.FORM_IDS:
        d = rng.normal(0, 1.0, n) + (.4 if plant and k == "X5" else 0)
        got[k] = pd.DataFrame(dict(id=ids, 主R=R, 形R=R + d))
    # 足した形(2,415 場面。主に入らない 722 場面は主 = 0。場面の時刻は別)
    more = [f"SYNA{i}" for i in range(722)]
    t2 = pd.to_datetime(rng.randint(Z.START.value // 10**9, Z.END.value // 10**9, len(more)), unit="s")
    all_ids, R0 = ids + more, np.r_[R, np.zeros(len(more))]
    for k in Z.ADDED + ["G8", "E6"]:
        d = rng.normal(0, 1.0, len(all_ids)) + (.4 if plant and k == "e1" else 0)
        got[k] = pd.DataFrame(dict(id=all_ids, 主R=R0, 形R=R0 + d))
    return S, side, X, main, got, dict(zip(ids, t)) | dict(zip(more, t2))


def run_world(seed, plant):
    S, side, X, main, got, when = fake_world(seed, plant=plant); D = Z.fake_decisions()
    colrows, first, 運 = Z.compare_columns(X, side, main, D)
    formrows = Z.compare_forms(got, when, D, full=set(Z.E0_FORMS) | {"E1", "E2"})
    return Z.assemble(S, colrows, first, formrows, Z.compare_money({k: pd.DataFrame([dict(組="作り物", 期間="全期間", 回数=10, 元手の倍=1.1, 一番大きい減り=.05)]) for k in Z.G_IDS if k != "G8"})), 運


def plant():
    X, 運 = run_world(1, True); a = X.set_index("番号").答え
    ok("仕込んだ列 L1(差 +1R)は残った", a["L1"] == Z.WIN, a["L1"])
    ok("仕込んだ列の一番目は残った", a["列の一番目"] == Z.WIN, a["列の一番目"])
    ok("仕込んだ形 X5(差 +0.4R)は残った", a["X5"] == Z.WIN, a["X5"])
    ok("仕込んだ足した形 e1(差 +0.4R)は残った", a["e1"] == Z.WIN, a["e1"])
    ok("行の数 = 1 + 107 + 足した形 4 + 判定しない 3", len(X) == 115, len(X))
    ok("足した形・E6・G8 は 2,415 場面で判定した", all(a[k] != Z.NOJ and X.set_index("番号").何回[k] == 2415 for k in Z.E0_FORMS), a[Z.E0_FORMS].to_dict())
    ok("番号の抜け 0", not (set(Z.COL_IDS + Z.FORM_IDS + Z.G_IDS) - set(X.番号)))
    for k in ("T1", "G1", "E1_e0", "E2_e0", "E4_e0"): ok(f"{k} は判定しない・差を出さない", a[k] == Z.NOJ and pd.isna(X.set_index("番号").差R[k]), a[k])
    w = Z.writeback(X)
    IDEAS = pd.read_csv(Z.ROOT / "docs/research/IDEAS.csv", dtype=str, keep_default_na=False)
    ok("書き戻しの id は全部 IDEAS.csv にある", set(w.id) <= set(IDEAS.id), sorted(set(w.id) - set(IDEAS.id))[:5])
    ok("案の番号の抜け 0(作り方の案の欄 = 書き戻し)", set(w.id) == {i for v in Z.spec().案 for i in v.split()})
    d = Path(tempfile.mkdtemp()); Z.write_outputs(X, 運, d)
    text = (d / "IZ_COMPARE.txt").read_text(encoding="utf-8") + w.to_csv(index=False)
    ok("「効かない」と書いていない", "効かない" not in text)
    must_stop("もう 1 回出す", lambda: Z.write_outputs(X, 運, d))
    must_stop("行が 1 つ抜けた", lambda: Z.assemble(Z.spec(), {}, X.iloc[0].to_dict(), {}, {}))
    must_stop("決めに無い値(列の知らない値)", lambda: _bad_value())


def _bad_value():
    S, side, X, main, got, when = fake_world(2); X = X.copy(); X.loc["SYN0", "F1"] = "たぶん"
    Z.compare_columns(X, side, main, Z.fake_decisions())


def noise(start, count):
    """でたらめな世界を何回も通して、残った数を数える。途中は scratch に残す。"""
    p = Path(tempfile.gettempdir()) / "iz_noise.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    for seed in range(start, start + count):
        X, 運 = run_world(1000 + seed, False); a = X.set_index("番号").答え
        done[seed] = (int((a[Z.COL_IDS] == Z.WIN).sum()), int((a[Z.FAMILY] == Z.WIN).sum()), int(a["列の一番目"] == Z.WIN), 運)
    p.write_bytes(pickle.dumps(done))
    v = [done[s] for s in sorted(done)]
    print(f"でたらめ {len(v)} 回: 列の二番目で 1 つでも残った {sum(x[0] > 0 for x in v)} 回 / 形で 1 つでも残った {sum(x[1] > 0 for x in v)} 回 / 列の一番目が残った {sum(x[2] for x in v)} 回")
    print("  まぐれで良く見える列の数(入れ替えの中央値・上から 5% の、世界ごとの平均)", round(float(np.mean([x[3][1] for x in v])), 2), round(float(np.mean([x[3][2] for x in v])), 2))
    ok("まぐれの割合が大きすぎない(1 つでも残るのが 20% 未満)", len(v) < 20 or max(sum(x[i] > 0 for x in v) for i in (0, 1)) < .2 * len(v))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: gate(); hand(); mutate(); reprint(); sim(); plant(); noise(0, 20)
    elif a[0] == "noise": noise(int(a[1]), int(a[2]))
    else: dict(gate=gate, hand=hand, mutate=mutate, reprint=reprint, sim=sim, plant=plant)[a[0]]()
    print("違い", NG)
    sys.exit(1 if NG else 0)
