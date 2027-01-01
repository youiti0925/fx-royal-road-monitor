"""実験。観測専用 / READY通知不可 / 売買未使用。手順CX-2a: K17 K18 K20 K22 K23 K24 K25 K27 の ○× を線と点で目で確かめる絵。
元の点は step_cx2_facts.py(元の関数をそのまま呼ぶ)。足は描く時刻までに閉じた物だけ。勝ち負けは計算しない。
python -B step_cx2a_pics.py pick / facts 番号… / draw 番号…"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


C1 = _load("cx2ac1", "step_cx1_pics.py")
np, pd, plt, PG, rd, JST = C1.np, C1.pd, C1.plt, C1.PG, C1.rd, C1.JST
KS = "K17 K18 K20 K22 K23 K24 K25 K27".split()
OUT = ROOT / "docs/research/v7_scenes/step_cx2a"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/req45/cx2a")


def banned():
    ban = next(l for l in (HERE / "FINAL32.md").read_text(encoding="utf-8").splitlines() if "最後の 20(" in l)
    ban = set(re.findall(r"\b(?:R\d{4}|X\d{4}|BL\d{4})\b", ban)); assert len(ban) == 20; return ban


def pick():
    X = rd(C1.ITEMS); X = X[~X.id.isin(banned())].reset_index(drop=True)
    need = {(k, v): min(3, int((X[k] == v).sum())) for k in KS for v in ("○", "×")}
    R = np.random.RandomState(20270124); got = []; have = {k: 0 for k in need}
    while True:
        gain = np.zeros(len(X))
        for (k, v), n in need.items():
            if have[(k, v)] < n: gain += (X[k] == v).values * (1 + (int((X[k] == v).sum()) < 150))
        gain[X.id.isin(got)] = -1
        tri = sum(i.startswith("BL") for i in got)
        if tri >= 2: gain[X.id.str.startswith("BL").values] = -1          # 三角は2場面まで
        if gain.max() <= 0: break
        i = R.choice(np.flatnonzero(gain == gain.max())); got.append(X.id[i])
        for k, v in need: have[(k, v)] += X[k][i] == v
    P = X.set_index("id").loc[got, ["形", "線の種類"] + KS].reset_index(); P.insert(0, "no", range(1, len(P) + 1))
    P.to_csv(TAB / "step_cx2a_pick.csv", index=False); print(P.to_string(index=False))
    print({f"{k}{v}": f"{have[(k, v)]}/{int((X[k] == v).sum())}" for k, v in need})


def ids(nos):
    P = rd("step_cx2a_pick.csv"); return [P[P.no == str(n)].id.iat[0] for n in nos]


def facts(nos):
    F = _load("cx2af", "step_cx2_facts.py"); F.OUTDIR = WORK; load = F._load

    def patched(n, f):
        m = load(n, f)
        if f == "step_ck_build.py":
            orig = m.rd
            def rd2(name):
                X = orig(name)
                if name == "step_bp_main.csv":                    # 増えた行はこの表に無い。私の8項目は値段を使わないので cm の行で足す
                    Y = orig(C1.ITEMS); X = pd.concat([X, Y[~Y.id.isin(X.id)].reindex(columns=X.columns).fillna("").assign(**{c: Y[~Y.id.isin(X.id)][c].values for c in ("入る値段", "損切り", "利確")})])
                return X
            m.rd = rd2
        return m
    F._load = patched
    F.main([i for i in ids(nos) if not i.startswith("BL")])


if __name__ == "__main__":
    if sys.argv[1] == "pick": pick()
    elif sys.argv[1] == "facts": facts(sys.argv[2:])
    else:
        M = _load("cx2adraw", "step_cx2a_draw.py"); K = M.Ctx(sys.modules[__name__])
        for a in sys.argv[2:]: M.draw(K, int(a))
