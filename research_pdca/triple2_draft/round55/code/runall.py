"""55回目: 切り替えの組をぜんぶ回す。  python runall.py <出力のフォルダ> [名前 ...]"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
S_OFF = dict(A133="on", A129="valid", A134="off", A135="off", A136="off", A137="off", A138="off")     # 53回目の作り
B_OFF = dict(N53="on", N60="off", N61="off", N62="off", N63="off", N64="off", N65="off")
S_ONE = dict(cross=dict(A134="margin"), retest=dict(A133="off"), bc=dict(A129="close"), neck=dict(A135="on"),
             since=dict(A136="on"), shoulder=dict(A137="on"), other=dict(A138="on"))
B_ONE = dict(cross=dict(N60="margin"), retest=dict(N53="off", N64="on", N65="on"), neck=dict(N61="on"),
             since=dict(N62="on"), shoulder=dict(N63="on"))
PAIRS = ("EURJPY", "EURUSD", "GBPUSD", "AUDUSD")


def jobs():
    out = {}
    for kind, off, one, pre, strict in (("small", S_OFF, S_ONE, "SW", dict(A134="inside")), ("big", B_OFF, B_ONE, "BW", dict(N60="inside"))):
        k = kind[0]
        out[f"{k}_all"] = (kind, {})
        out[f"{k}_base"] = (kind, {f"{pre}_OVERRIDE": off})
        for n, v in one.items():
            out[f"{k}_{n}"] = (kind, {f"{pre}_OVERRIDE": dict(off, **v)})
        out[f"{k}_strict"] = (kind, {f"{pre}_OVERRIDE": strict})
        for p in PAIRS:
            env = {f"{pre}_PAIR": p}
            if not p.endswith("JPY"):                                    # 円でない通貨はキリ番を見ない
                env[f"{pre}_OVERRIDE"] = {"A50": "0"} if k == "s" else {"N44": "0円ごと"}
            out[f"{k}_pair_{p}"] = (kind, env)
    return out


if __name__ == "__main__":
    res = Path(sys.argv[1])
    res.mkdir(parents=True, exist_ok=True)
    todo = jobs()
    for name in sys.argv[2:] or list(todo):
        kind, extra = todo[name]
        env = dict(os.environ, SW_CACHE=str(res / "cache_s"), TRIPLE2_CACHE=str(res / "cache_b" / name.split("_pair_")[-1] if "_pair_" in name else res / "cache_b" / "USDJPY"),
                   **{k: json.dumps(v) if isinstance(v, dict) else v for k, v in extra.items()})
        p = subprocess.run([sys.executable, str(HERE / "collect.py"), kind, str(res / f"{name}.pkl")], env=env, capture_output=True, text=True)
        print(name, "ok" if p.returncode == 0 else "NG " + p.stderr[-1500:], flush=True)
