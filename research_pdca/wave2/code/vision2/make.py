"""Re-test material for an image model: 100 synthetic charts where the consensus detector marks the planted shape
and 100 charts where a detector marks a structure that is not one. The key is written separately."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.dont_write_bytecode = True

import numpy as np  # noqa: E402

import bench_gen as G  # noqa: E402
import chartlib  # noqa: E402
import detectors  # noqa: E402
import w2data  # noqa: E402
from events import same_place  # noqa: E402

OUT = w2data.OUT / "vision2"
JA_NAME = {"double_top": "ダブルトップ", "double_bottom": "ダブルボトム", "head_and_shoulders": "三尊",
           "inverse_head_and_shoulders": "逆三尊", "triangle_asc": "上昇三角形", "triangle_desc": "下降三角形",
           "triangle_sym": "対称三角形"}


def main():
    rng = np.random.default_rng(w2data.SEED + 7)
    jobs = G.jobs()
    jobs = [jobs[i] for i in rng.permutation(len(jobs))]
    pos, neg = [], []
    for job in jobs:
        group = job[0]
        if group == "ctl":
            continue
        if (group == "pos" and len(pos) >= 100) or (group != "pos" and len(neg) >= 100):
            if len(pos) >= 100 and len(neg) >= 100:
                break
            continue
        b, key = G.build(job)
        res = detectors.run_all(b, with_a=False, c_start=G.WARM)
        if group == "pos":
            hit = [e for e in res["E"] if e.family == key["family"]
                   and same_place(e.family, e.parts, key["parts"], key["width"])]
            if hit:
                pos.append((job, b, hit[0], True))
        else:
            cand = [e for e in res["B"] + res["C"] if e.t_forming >= G.WARM and e.family == key["family"]
                    and same_place(e.family, e.parts, key["parts"], max(key["width"], e.width))]
            cand = cand or [e for e in res["B"] + res["C"] if e.t_forming >= G.WARM]
            if cand:
                neg.append((job, b, cand[0], False))
    items = pos + neg
    OUT.mkdir(parents=True, exist_ok=True)
    keys, qs = {}, []
    for n, j in enumerate(rng.permutation(len(items)).tolist(), 1):
        job, b, e, real = items[j]
        last = max(v[0] for v in e.parts.values())
        fig, ax = chartlib.plt.subplots(figsize=(12, 6.5), dpi=80)
        a, z = chartlib.candles(ax, b, G.WARM - 20, last + 25)
        chartlib.shape(ax, b, e, a, z, levels=False)
        ax.set_xticklabels([])
        ax.set_yticklabels([])
        fig.tight_layout()
        name = f"v{n:03d}"
        fig.savefig(OUT / f"{name}.png")
        chartlib.plt.close(fig)
        keys[name] = {"valid": real, "family": e.family, "group": job[0]}
        qs.append(f"- {name}.png: 印の付いた構造は妥当な{JA_NAME[e.family]}ですか (yes / no)")
    (OUT / "key_do_not_show.json").write_text(json.dumps(keys, indent=1))
    (OUT / "QUESTIONS.md").write_text(
        '各画像について 1 行の JSON で答える: {"image": "v001", "answer": "yes"}\n\n' + "\n".join(qs) + "\n")
    print("vision2: real", len(pos), "fake", len(neg))


if __name__ == "__main__":
    main()
