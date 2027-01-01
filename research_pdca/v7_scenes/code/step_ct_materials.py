"""実験。観測専用 / 売買未使用。手順CT: まとめと絵が scratchpad の途中の物(pickle)から読んでいた材料を、tables/ の csv.gz にする。
python -B step_ct_materials.py export DIR  (DIR = be/ の場所。bm2/k09.pkl・bm2/tri_*of2.pkl・bm3/in_*of4.pkl を読む。元は消さない)
読む側は load_k09() / load_pb() / load_tri()。勝ち負けは計算しない。"""
import gzip
import json
import pickle
import sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
TAB = Path(__file__).resolve().parents[1] / "tables"
NAMES = dict(k09="step_ct_mat_k09.csv.gz", pb="step_ct_mat_pb.csv.gz", tri="step_ct_mat_tri.csv.gz")
HEAD = "# 実験。観測専用 / 売買未使用。手順CT の材料。作り方 ../code/step_ct_materials.py\n"


def plain(o):
    return o.item() if hasattr(o, "item") else str(o)


def save(key, X):
    (TAB / NAMES[key]).write_bytes(gzip.compress((HEAD + X.to_csv(index=False)).encode(), mtime=0))


def read(key):
    return pd.read_csv(TAB / NAMES[key], comment="#", dtype=str, keep_default_na=False)


def load_json(key):
    t = read(key); return {i: json.loads(s) for i, s in zip(t.id, t.json)}


def load_k09():
    return load_json("k09")


def load_tri():
    return load_json("tri")


def load_pb():
    t = read("pb"); return {i: dict(pb=a, pb_text=b) for i, a, b in zip(t.id, t.pb, t.pb_text)}


def pickles(folder, pat):
    out = {}
    for f in sorted(Path(folder).glob(pat)): out.update(pickle.loads(f.read_bytes()))
    assert out, (folder, pat); return out


def export(be):
    be = Path(be)
    for key, x in (("k09", pickles(be / "bm2", "k09.pkl")), ("tri", pickles(be / "bm2", "tri_*of2.pkl"))):
        J = {i: json.dumps(v, ensure_ascii=False, default=plain) for i, v in sorted(x.items())}
        save(key, pd.DataFrame(dict(id=list(J), json=list(J.values()))))
        norm = lambda v: json.loads(json.dumps(v, default=plain)); back = load_json(key)
        assert all(json.dumps(back[i], sort_keys=True) == json.dumps(norm(x[i]), sort_keys=True) for i in x), key
    IN = pickles(be / "bm3", "in_*of4.pkl")
    save("pb", pd.DataFrame([dict(id=i, pb=v["pb"], pb_text=v["pb_text"]) for i, v in sorted(IN.items())]))
    back = load_pb(); assert all(back[i] == dict(pb=v["pb"], pb_text=v["pb_text"]) for i, v in IN.items())
    for k, f in NAMES.items(): print(k, f, len(read(k)), "行", (TAB / f).stat().st_size // 1024, "KB")


if __name__ == "__main__":
    assert sys.argv[1] == "export"; export(sys.argv[2])
