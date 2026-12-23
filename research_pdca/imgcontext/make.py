"""Build the sample, names, numeric twins, key and pictures (DESIGN.md). No trade is simulated, no outcome is read,
and no price after the decision bar is used. One process.

python make.py key        -> key/key.csv, key.sha256, sample_log.json
python make.py --block 3  -> pictures of reader block 3 (img/ and read/b3/)
python make.py check A Z  -> leak tests on key rows A..Z-1"""
import hashlib
import io
import json
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / "imgfilter"))

import make_part2 as M2  # noqa: E402  (imgfilter, read only; its common.py puts wave2 code on the path)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

import render  # noqa: E402
import w2data  # noqa: E402

IMG, KEY, READ = HERE / "img", HERE / "key", HERE / "read"
SEED_SAMPLE, SEED_BLOCK, SEED_NAMES, SEED_DUP, SEED_TIE = (2026122311 + i for i in range(5))
K_BIG = {"M15": 16, "H1": 24, "H4": 6}
# the task caps all pictures at 480 (DESIGN.md had 480 originals + 40 copies): 440 originals + 40 copies
N_ORIG, N_READERS, N_SAME, N_CROSS = 440, 8, 3, 2
PER_BLOCK = N_ORIG // N_READERS + N_SAME + N_CROSS  # 60
LIMIT = int(pd.Timestamp("2025-07-01").timestamp())
COLUMNS = ["image", "reader_block", "pos", "is_dup", "dup_of", "dup_kind", "pair", "tf", "eid", "level", "family",
           "side", "time_block", "first_part_i", "i_decision", "t_decision_utc", "P", "stop", "target_1r", "e_target",
           "atr", "width", "quality", "parts", "K_big", "n_big", "k_agg", "n_bars_shown", "tie", "twin_a", "twin_b",
           "twin_c", "twin_d", "twin_e"]


def overlaps(c, spans):
    return any(c["start"] <= z and a <= c["close"] for a, z in spans)


def eligible():
    bars, pop, _ = M2.population()
    log = {"base_population": len(pop)}
    old = pd.read_csv(HERE.parent / "imgfilter" / "key" / "key_p2.csv", usecols=["pair", "tf", "eid"])
    seen = {(r.pair, r.tf, int(r.eid)) for r in old.itertuples()}
    used = [c for c in pop if (c["pair"], c["tf"], c["eid"]) in seen]
    assert len(seen) == 120 and len(used) == 120
    pop = [c for c in pop if (c["pair"], c["tf"], c["eid"]) not in seen]
    log["minus_120_read_before"] = len(pop)
    pop = [c for c in pop if not overlaps(c, [(u["start"], u["close"]) for u in used if u["pair"] == c["pair"]])]
    log["minus_overlapping_those"] = len(pop)
    pop = [c for c in pop if (c["e"].t_retest + 1) // K_BIG[c["tf"]] >= 60]
    log["minus_short_history"] = len(pop)

    def stop_ok(c):
        e = c["e"]
        return e.side * (bars[c["pair"], c["tf"]].c[e.t_retest] - e.stop) > 0
    pop = [c for c in pop if stop_ok(c)]
    log["minus_stop_not_beyond_close"] = len(pop)
    return bars, pop, log


def quotas():
    """14 per time-block x pair cell plus 20 extra cells in pair rotation (88 per pair, 74/74/73/73/73/73)."""
    q, p = np.full((6, 5), N_ORIG // 30), 0
    for block, extra in enumerate((4, 4, 3, 3, 3, 3)):
        for _ in range(extra):
            q[block, p % 5] += 1
            p += 1
    assert q.sum() == N_ORIG
    return q


def sample(pop):
    q = quotas()
    chosen, spans, short_log = [], {p: [] for p in w2data.PAIRS}, []

    def take(c, how):
        c["how"] = how
        spans[c["pair"]].append((c["start"], c["close"]))
        chosen.append(c)

    for block in range(6):
        rest, short = [], 0
        for pi, pair in enumerate(w2data.PAIRS):
            cand = sorted((c for c in pop if c["block"] == block and c["pair"] == pair),
                          key=lambda c: (c["close"], M2.TFS.index(c["tf"]), c["eid"]))
            order = np.random.default_rng([SEED_SAMPLE, block, pi]).permutation(len(cand))
            queue, aside, got = [cand[j] for j in order], [], 0
            while queue and got < q[block, pi]:  # pass 1
                c = queue.pop(0)
                if overlaps(c, spans[pair]):
                    aside.append(c)
                else:
                    take(c, "pass1")
                    got += 1
            while aside and got < q[block, pi]:  # pass 2
                take(aside.pop(0), "pass2_overlap")
                got += 1
            if got < q[block, pi]:
                short_log.append({"block": block, "pair": pair, "got": got, "quota": int(q[block, pi])})
            short += q[block, pi] - got
            rest.append(aside + queue)
        while short and any(rest):  # pass 3
            for left in rest:
                if not short:
                    break
                if left:
                    j = next((j for j, c in enumerate(left) if not overlaps(c, spans[c["pair"]])), None)
                    take(left.pop(j or 0), "pass3" if j is not None else "pass3_overlap")
                    short -= 1
    return chosen, short_log


def big_start(dec, K):
    return dec + 1 - render.big_shape(dec + 1, K) * K


def draw_args(b, e):
    """The only route from a full series to the drawing function: both cuts end at the decision bar."""
    dec, K = int(e.t_retest), K_BIG[b.tf]
    first = e.span()[0]
    left = max(0, first - int(np.clip(round(1.5 * e.width), 30, 300)))
    a = big_start(dec, K)
    assert a <= first
    big, small = b.cut(a, dec + 1), b.cut(left, dec + 1)
    for s in (big, small):
        assert s.t[-1] == b.t[dec] and s.t.max() == b.t[dec]
        assert s.t[-1] + w2data.TF_SEC[b.tf] <= LIMIT
    P, S = float(b.c[dec]), float(e.stop)
    risk = e.side * (P - S)
    assert risk > 0
    points = [(i - left, p) for i, p in sorted(e.parts.values())]
    assert all(0 <= i < len(small) for i, _ in points)
    return dict(big=big, K=K, first_big=first - a, small=small, points=points,
                neck=(e.neck_a + e.neck_b * left, e.neck_b), side=e.side, P=P, S=S, T=P + e.side * risk)


def twins(args, e, b):
    """Plain numbers from exactly the bars drawn on the left panel (DESIGN.md section 6)."""
    s, P = e.side, args["P"]
    risk = s * (P - args["S"])
    K = args["K"]
    m = render.big_shape(len(args["big"]), K)
    _, h, l, c, drop = render.merge(args["big"], K, m)
    jp = max(0, (args["first_big"] - drop) // K)
    tr = np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])
    atr_big = tr[-14:].mean()
    twin_a = s * (c[m - 20:m].mean() - c[m - 30:m - 10].mean()) / atr_big
    levels = []
    for j in range(5, min(jp, m - 5)):
        if h[j] == h[j - 5:j + 6].max():
            levels.append(h[j])
        if l[j] == l[j - 5:j + 6].min():
            levels.append(l[j])
    if jp > 0:
        levels += [h[:jp].max(), l[:jp].min()]
    tops = [p for _, p in e.tops()]
    X = max(tops) if s < 0 else min(tops)
    twin_b = -min(abs(X - v) for v in levels) / risk if levels else -99.0
    t0, t1 = e.t_broken, e.t_retest
    assert t0 < t1
    x = b.l if s > 0 else b.h
    back = max(max(0.0, -s * (x[i] - e.neck(i))) for i in range(t0 + 1, t1 + 1))
    twin_d = (s * (b.c[t0] - e.neck(t0)) - back) / e.atr
    ahead = [s * (v - P) / risk for v in levels if s * (v - P) > 0]
    twin_e = min(min(ahead), 3.0) if ahead else 3.0
    return dict(twin_a=float(twin_a), twin_b=float(twin_b), twin_c=float(e.quality), twin_d=float(twin_d),
                twin_e=float(twin_e)), m


def make_key():
    bars, pop, log = eligible()
    chosen, short = sample(pop)
    assert len(chosen) == N_ORIG
    for n, c in enumerate(chosen):
        c["uid"] = n
    # reader blocks: dealt round-robin, pointer carried over time blocks, so each gets 55
    pointer = 0
    for block in range(6):
        items = [c for c in chosen if c["block"] == block]
        perm = np.random.default_rng([SEED_BLOCK, block]).permutation(len(items))
        order = sorted(range(len(items)), key=lambda j: (w2data.PAIRS.index(items[j]["pair"]), perm[j]))
        for j in order:
            items[j]["reader"] = pointer % N_READERS
            pointer += 1
    rng, taken, copies = np.random.default_rng(SEED_DUP), set(), {b: [] for b in range(N_READERS)}
    for b in range(N_READERS):
        for src, n, kind in ((b, N_SAME, "same"), ((b + 1) % N_READERS, N_CROSS, "cross")):
            cand = [c["uid"] for c in chosen if c["reader"] == src and c["uid"] not in taken]
            for u in rng.choice(cand, n, replace=False):
                taken.add(int(u))
                copies[b].append((int(u), kind))

    ties = np.random.default_rng(SEED_TIE).random(N_ORIG)
    info = {}
    for c in chosen:
        e, b = c["e"], bars[c["pair"], c["tf"]]
        a = draw_args(b, e)
        tw, m = twins(a, e, b)
        k, shown = render.small_shape(len(a["small"]))
        info[c["uid"]] = dict(
            pair=c["pair"], tf=c["tf"], eid=c["eid"], level=e.level, family=e.family, side=e.side,
            time_block=c["block"], first_part_i=e.span()[0], i_decision=int(e.t_retest),
            t_decision_utc=str(pd.Timestamp(c["close"], unit="s")), P=a["P"], stop=a["S"], target_1r=a["T"],
            e_target=e.target, atr=e.atr, width=e.width, quality=e.quality,
            parts=json.dumps({kk: [int(v[0]), float(v[1])] for kk, v in e.parts.items()}), K_big=a["K"], n_big=m,
            k_agg=k, n_bars_shown=shown, tie=ties[c["uid"]], **tw)

    rows = []
    for b in range(N_READERS):
        own = [(c["uid"], False, "") for c in chosen if c["reader"] == b]
        own += [(u, True, kind) for u, kind in copies[b]]
        assert len(own) == PER_BLOCK
        sub = 0
        while True:
            order = np.random.default_rng([SEED_NAMES, b, sub]).permutation(len(own))
            seq = [own[j] for j in order]
            where = {(u, d): p for p, (u, d, _) in enumerate(seq)}
            if all(abs(where[u, True] - where[u, False]) >= 20 for u, kind in copies[b] if kind == "same"):
                break
            sub += 1
        for p, (u, dup, kind) in enumerate(seq):
            rows.append(dict(info[u], image=f"c{PER_BLOCK * b + p:03d}", reader_block=b, pos=p, is_dup=int(dup),
                             dup_kind=kind, uid=u))
    name = {r["uid"]: r["image"] for r in rows if not r["is_dup"]}
    for r in rows:
        r["dup_of"] = name[r["uid"]] if r["is_dup"] else ""
    d = pd.DataFrame(rows).reindex(columns=COLUMNS)
    KEY.mkdir(exist_ok=True)
    d.to_csv(KEY / "key.csv", index=False)
    (KEY / "key.sha256").write_text(hashlib.sha256((KEY / "key.csv").read_bytes()).hexdigest() + "  key.csv\n")

    orig = d[d.is_dup == 0]
    ov = sum(any(o is not c and o["pair"] == c["pair"] and overlaps(c, [(o["start"], o["close"])]) for o in chosen)
             for c in chosen)
    log.update(
        originals=len(orig), copies=int(d.is_dup.sum()), images=len(d), short_cells=short,
        taken_by_pass=pd.Series([c["how"] for c in chosen]).value_counts().to_dict(),
        originals_overlapping_another=ov,
        by_time_block=orig.time_block.value_counts().sort_index().to_dict(),
        by_pair=orig.pair.value_counts().sort_index().to_dict(), by_tf=orig.tf.value_counts().to_dict(),
        by_family=orig.family.value_counts().to_dict(), by_side=orig.side.value_counts().to_dict(),
        by_reader=orig.reader_block.value_counts().sort_index().to_dict(),
        deviations=["DESIGN.md: 480 originals + 40 copies = 520 pictures. The builder task caps pictures at 480 "
                    "including copies: 440 originals (cells of 14 or 15) + 40 copies; 8 reader blocks of 55 + 5 = 60; "
                    "c000..c479. Changed before any picture was rendered or any outcome computed."])
    (KEY / "sample_log.json").write_text(json.dumps(log, indent=1, default=int))
    print(json.dumps(log, indent=1, default=int))


def load_key():
    assert hashlib.sha256((KEY / "key.csv").read_bytes()).hexdigest() == (KEY / "key.sha256").read_text().split()[0]
    bars, pop, _ = M2.population()
    ev = {(c["pair"], c["tf"], c["eid"]): c["e"] for c in pop}
    d = pd.read_csv(KEY / "key.csv")
    return d, bars, ev


def render_block(block):
    d, bars, ev = load_key()
    IMG.mkdir(exist_ok=True)
    folder = READ / f"b{block}"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    for r in d[d.reader_block == block].itertuples():
        b, e = bars[r.pair, r.tf], ev[r.pair, r.tf, r.eid]
        assert int(e.t_retest) == r.i_decision
        render.draw(**draw_args(b, e), path=IMG / f"{r.image}.png")
        shutil.copyfile(IMG / f"{r.image}.png", folder / f"{r.image}.png")
    shutil.copyfile(HERE / "RUBRIC.md", folder / "RUBRIC.md")
    print("block", block, "done", len(list(folder.glob("c*.png"))))


def check(a, z):
    """Re-render pictures a..z-1 from a series truncated at the decision bar, and from one whose later bars are
    garbage; both must equal the saved picture pixel for pixel. Also: no text chunk, bars end at the decision."""
    d, bars, ev = load_key()
    real_draw, seen = render.draw, 0
    for r in d.iloc[a:z].itertuples():
        b, e = bars[r.pair, r.tf], ev[r.pair, r.tf, r.eid]
        dec = int(e.t_retest)
        close = int(b.t[dec]) + w2data.TF_SEC[r.tf]
        assert str(pd.Timestamp(close, unit="s")) == r.t_decision_utc and close <= LIMIT
        saved = Image.open(IMG / f"{r.image}.png")
        assert saved.size == (1800, 800) and saved.mode == "RGB" and not saved.info and not getattr(saved, "text", {})
        saved = np.asarray(saved)
        junk = b.cut(0, len(b))
        for name in "ohlc":
            x = getattr(junk, name).copy()
            x[dec + 1:] = x[dec] * np.linspace(0.5, 1.5, len(x) - dec - 1)
            setattr(junk, name, x)
        for series in (b.cut(0, dec + 1), junk):
            args = draw_args(series, e)
            for s in (args["big"], args["small"]):  # what reaches the drawing function, on both panels
                assert s.t[-1] == b.t[dec] and s.c[-1] == b.c[dec]
            assert len(args["big"]) == r.n_big * r.K_big and len(args["small"]) >= r.n_bars_shown * r.k_agg
            buf = io.BytesIO()
            buf.name = "x.png"
            real_draw(**args, path=buf)
            assert np.array_equal(saved, np.asarray(Image.open(buf))), r.image
        other = d[(d.image == r.dup_of)] if r.is_dup else None
        if other is not None:
            assert (IMG / f"{r.image}.png").read_bytes() == (IMG / f"{other.image.iloc[0]}.png").read_bytes()
        seen += 1
    print("checked", a, z, "ok", seen)


if __name__ == "__main__":
    if sys.argv[1] == "key":
        make_key()
    elif sys.argv[1] == "--block":
        render_block(int(sys.argv[2]))
    else:
        check(int(sys.argv[2]), int(sys.argv[3]))
