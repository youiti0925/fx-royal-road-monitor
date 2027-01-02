"""実験。観測専用 / 売買未使用。手順CV(d): 作業用フォルダ(scratchpad)の物を読まずに表が同じに作り直せるか。
足の控え c.pkl は空のフォルダに作り直して同じ足になるかを見て、表の作り直し中は c.pkl 以外の scratchpad を開いたら止まる。tables/ は書き換えない。
python -B step_cv_repro.py"""
import gzip
import importlib.util
import sys
import tempfile
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sp = importlib.util.spec_from_file_location("cvr", HERE / "code/step_cv_build.py"); V = importlib.util.module_from_spec(sp); sp.loader.exec_module(V)
SCR = "/tmp/claude-0/s/297670254253/scratchpad"


def main():
    old_m1 = V.A.load()[0]
    with tempfile.TemporaryDirectory() as tmp:
        new_m1 = V.A.S.load(Path(tmp))[0]
        print("足の控えを空から作り直して同じ", old_m1.reset_index(drop=True).equals(new_m1.reset_index(drop=True)), len(new_m1))

    def hook(ev, args):
        if ev == "open" and isinstance(args[0], (str, bytes)):
            p = str(args[0])
            if p.startswith(SCR) and not p.endswith("/stepl/c.pkl"): raise RuntimeError("scratchpad を開いた: " + p)
    got = {}
    V.put = lambda df, f, what: got.__setitem__(f, df)
    sys.addaudithook(hook)
    V.table()
    new = got["step_cv_trades.csv.gz"]
    import io
    back = V.pd.read_csv(io.StringIO(new.to_csv(index=False)), dtype=str, keep_default_na=False)
    old = V.pd.read_csv(V.TAB / "step_cv_trades.csv.gz", comment="#", dtype=str, keep_default_na=False)
    same = list(back.columns) == list(old.columns) and len(back) == len(old)
    back, old = (x.sort_values("id").reset_index(drop=True) for x in (back, old))      # 落ちた10行の並びは前の作りでは毎回変わった
    diff = {k: int((back[k] != old[k]).sum()) for k in old.columns if same and (back[k] != old[k]).any()}
    print("表の作り直し: 形が同じ", same, "違う欄", diff or "0")


if __name__ == "__main__":
    main()
