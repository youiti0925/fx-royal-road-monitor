"""実験。観測専用。数えた後の道具の入口が、数えた時と違う表を黙って読まないかの確かめ。作り物の表だけ(一時の置き場)。値動きは読まない(読みに行ったら落ちる)。
python3 -B step_bn_counted_test.py"""
import contextlib
import gzip
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import types
from pathlib import Path
sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent; ROOT = CODE.parents[2]
sys.path.insert(0, str(CODE)); sys.path.insert(0, str(ROOT / "scripts"))
import pandas as pd  # noqa: E402

NAMES = ("ROYAL1_TRADES.csv.gz", "step_dw7_main.csv.gz", "step_ck_items3.csv.gz")
WORD = "王道を1回数えた後"


def load(file, name=None):
    sp = importlib.util.spec_from_file_location(name or "t_" + file[:-3], CODE / file); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def put(p, T): p.write_bytes(gzip.compress(T.to_csv(index=False).encode("utf-8"), mtime=0))


def world(d, ids=("SYN1", "SYN2")):
    T = pd.DataFrame(dict(id=list(ids), 組="主", 三角だけの主="", 形="e2", 組_合わせ="主"))
    for n in NAMES: put(d / n, T)
    (d / "ROYAL1_RESULT.json").write_text(json.dumps({"指紋": {n: hashlib.sha256((d / n).read_bytes()).hexdigest() for n in NAMES}}), encoding="utf-8")


def changed(d, name):
    world(d); put(d / name, pd.DataFrame(dict(id=["SYN1", "SYN3"], 組="主", 三角だけの主="", 形="e2")))


def stops(job, word):
    try:
        with contextlib.redirect_stdout(io.StringIO()): job()
    except SystemExit as e:
        return word in str(e.code)
    except BaseException as e:
        return f"別の所で落ちた {type(e).__name__}: {str(e)[:60]}"
    return "止まらない"


class Reached(Exception):
    pass


def no_prices(*_a, **_k): raise Reached("値段を読みに行った")


def guard_load(m):
    real = m._load
    m._load = lambda name, file, *a: no_prices() if "royal_engine" in file else real(name, file, *a)


def entries(d):
    """(道具, 呼び方)。TAB を一時の置き場に替え、門は偽物にする。値段の道具を読みに行ったら Reached。"""
    def ej():
        m = load("step_ej_before.py"); m.TAB = d; m.run_real()
    def pm():
        m = load("step_pm_prob.py"); m.TAB = d; guard_load(m); m.run_real()
    def pm2():
        m = load("step_pm2_check.py"); m.FOLDER = d.parent; m.run_real()
    def tw():
        m = load("step_tw_both.py"); m.TAB = d; guard_load(m); m.run()
    def rc():
        m = load("step_rc_run_r29.py"); m.TAB = d; guard_load(m); m.run_real()
    def pm_all():
        m = load("step_pm_all.py"); m.TAB = d; m.real_data = no_prices; m.real()
    def rv():
        m = load("step_rv_tables.py"); m.TAB = d; m.mode(["--許し", WORD])
    def fq():
        m = load("step_fq_first.py"); m.TAB = d; m.load = no_prices; old = sys.argv; sys.argv = ["x", "--許し", WORD]
        try: m.main()
        finally: sys.argv = old
    def fm():
        m = load("step_fm_casebook.py"); m.TAB = d; m.gate(d / "ROYAL1_TRADES.csv.gz")
    return [("EJ", ej), ("PM", pm), ("PM の照らし", pm2), ("TW", tw), ("比べる形", rc), ("降り方まとめ", pm_all), ("振り返り・お金", rv), ("ヒント1", fq), ("似た場面の絵", fm)]


def main():
    bad = []; n = 0
    def check(what, got):
        nonlocal n
        n += 1
        if got is not True: bad.append((what, got))
    BN = load("step_bn_common.py")
    fake = lambda name, **kw: types.SimpleNamespace(__name__=name, **kw)
    stubs = {"study_gate": fake("study_gate", require=lambda *_: None), "conditions_gate": fake("conditions_gate", require=lambda *_: "作り物"),
             "looked_gate": fake("looked_gate", require=lambda *_: None), "table_gate": fake("table_gate", require=lambda *_: None)}
    keep = {k: sys.modules.get(k) for k in stubs}
    try:
        sys.modules.update(stubs)
        with tempfile.TemporaryDirectory() as top:
            d = Path(top) / "tables"; d.mkdir()
            world(d); BN.check_counted(d); n += 1
            for name in NAMES:
                changed(d, name); check("指紋 " + name, stops(lambda: BN.check_counted(d), "指紋"))
            world(d, ("SYN1", "SYN1")); check("同じ id が 2 行", stops(lambda: BN.check_counted(d), "2 行"))
            world(d); (d / "ROYAL1_RESULT.json").unlink(); check("結果が無い", stops(lambda: BN.check_counted(d), "数えていない"))
            world(d); (d / "ROYAL1_RESULT.json").write_text("{}", encoding="utf-8"); check("指紋の欄が無い", stops(lambda: BN.check_counted(d), "指紋"))
            for label, job in entries(d):
                changed(d, "ROYAL1_TRADES.csv.gz"); check(label + ": 数えた後に表が替わると止まる", stops(job, "指紋"))
        G = load("step_go_money.py"); R = load("step_rv_tables.py", "t_rv2")
        two = pd.DataFrame(dict(id=["SYN1", "SYN1"], 向き="買い", 入る時刻="2022-03-01T10:00", 出た時刻="2022-03-01T11:00", 理由="利確", 入る値段="150.000", 出た値段="150.300", 損切り="149.900", 利確="150.300", 組="主", 三角だけの主=""))
        check("お金の道具: 作り物置き場で同じ回が 2 行", stops(lambda: G.from_trades(two), "2 行"))
        with tempfile.TemporaryDirectory() as top:
            d = Path(top); (d / "ROYAL1_TRADES.csv.gz").write_bytes(gzip.compress(("# にせの結果\n" + two.to_csv(index=False)).encode(), mtime=0))
            R.PLACE = d; check("振り返り: 作り物置き場で同じ回が 2 行", stops(lambda: R.trades(True), "2 行"))
        # 数えた後に打つプログラムは、PREREG に並ぶ(本番の門は、並んでいない名前で打つと止める。門の中で呼ぶ R.mode も、打った名前で調べる)
        listed = set(load("step_ok_pack.py").programs())
        for name in ("royal_count", "step_ft_judge", "step_go_money", "step_cost_side", "step_rc_run_r29", "step_pm_all", "step_cu_post", "step_sd_similar", "step_fq_first", "step_fq2",
                  "step_rv_tables", "step_rv_m1", "step_rv_pics", "step_fm_casebook", "step_ed_report"):
            check(f"PREREG に並ぶ: {name}.py", f"research_pdca/v7_scenes/code/{name}.py" in listed)
        S = load("step_bn_tfsplit.py")
        with tempfile.TemporaryDirectory() as top:
            d = Path(top); why = "上の足に逆らわない決まり。買い。日足は流れ上・並び上、4時間足は流れ下・並び下→×"
            put(d / "step_dw7_main.csv.gz", pd.DataFrame(dict(id=["SYN1"], 形="e2", 組_合わせ="主"))); put(d / "step_ck_items3.csv.gz", pd.DataFrame(dict(id=["SYN1"], K08_理由=why)))
            put(d / "step_bh2_table.csv.gz", pd.DataFrame(dict(id=["SYN1"], k08_d_flow="上", k08_h4_flow="下")))
            head = "".join(f"# 元 {n} sha256={hashlib.sha256((d / n).read_bytes()).hexdigest()}\n" for n in S.SOURCES)
            T = S.build(*(pd.read_csv(d / n, dtype=str) for n in S.SOURCES))[0]; out = d / "out.csv.gz"; out.write_bytes(gzip.compress((head + T.to_csv(index=False)).encode(), mtime=0))
            check("小さい表: 合っている", S.check(out, d) == [])
            put(d / "step_ck_items3.csv.gz", pd.DataFrame(dict(id=["SYN1"], K08_理由=why, K99="○"))); check("小さい表: 指紋だけ古い", S.check(out, d) == ["step_ck_items3.csv.gz"])
            put(d / "step_dw7_main.csv.gz", pd.DataFrame(dict(id=["SYN1"], 形="e2", 組_合わせ="重ね"))); check("小さい表: 行が古いと止まる", stops(lambda: S.check(out, d), "古い"))
    finally:
        for k, v in keep.items():
            if v is None: sys.modules.pop(k, None)
            else: sys.modules[k] = v
    for w, g in bad: print("違", w, "|", g)
    print("確かめ", n, "違い", len(bad)); sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
