"""Usage: python score.py answers.jsonl [--key key.json] [--json out.json]
answers: one JSON object per line (see QUESTIONS.md). Missing/unparseable images count as wrong."""
import argparse
import itertools
import json
from pathlib import Path

CLASSES = ["double_top", "double_bottom", "head_and_shoulders", "inverse_head_and_shoulders",
           "triangle", "trend_up", "trend_down", "none"]


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def load(path):
    out, bad = {}, 0
    for line in Path(path).read_text().splitlines():
        line = line.strip().rstrip(",")
        if not line.startswith("{"):
            continue
        try:
            a = json.loads(line)
            out[str(a["image"]).replace(".png", "")] = a
        except (ValueError, KeyError):
            bad += 1
    return out, bad


def match(keyp, ansp):
    """One-to-one assignment minimising total bar distance; returns [(key, answer)]."""
    ansp = [p for p in ansp if isinstance(p, dict) and num(p.get("bar")) is not None][:8]
    n = min(len(keyp), len(ansp))
    if not n:
        return []
    best = None
    for ks in itertools.combinations(range(len(keyp)), n):
        for perm in itertools.permutations(range(len(ansp)), n):
            cost = sum(abs(keyp[k]["bar"] - float(ansp[a]["bar"])) for k, a in zip(ks, perm))
            if best is None or cost < best[0]:
                best = (cost, ks, perm)
    return [(keyp[k], ansp[a]) for k, a in zip(best[1], best[2])]


def mean(v):
    return round(sum(v) / len(v), 3) if v else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("answers")
    ap.add_argument("--key", default=str(Path(__file__).with_name("key.json")))
    ap.add_argument("--json")
    args = ap.parse_args()
    key = json.loads(Path(args.key).read_text())
    ans, bad = load(args.answers)
    conf = {t: {p: 0 for p in CLASSES + ["missing"]} for t in CLASSES}
    acc = {"A": [], "B": []}
    lenient_b, fp_strict, fp, prior, neck, comp_conf = [], [], [], [], [], []
    bar_err, price_err, hit, covered = [], [], [], []
    facts = {}
    for q, k in sorted(key.items()):
        a = ans.get(q, {})
        rng_ = k["price_max"] - k["price_min"]
        g = k["group"]
        for f, tol in (("highest_high_bar", 2), ("lowest_low_bar", 2)):
            v = num(a.get(f))
            d = facts.setdefault(g, {})
            d.setdefault(f + "_exact", []).append(v is not None and v == k[f])
            d.setdefault(f + "_within2", []).append(v is not None and abs(v - k[f]) <= tol)
        if g == "C":
            d = facts["C"]
            for f in ("highest_high_price", "lowest_low_price"):
                v = num(a.get(f))
                d.setdefault(f + "_within1pct", []).append(v is not None and abs(v - k[f]) <= .01 * rng_)
            v = a.get("last_close_above_first")
            d.setdefault("last_close_above_first", []).append(isinstance(v, bool) and v == k["last_close_above_first"])
            v = num(a.get("swing_count"))
            d.setdefault("swing_count_exact", []).append(v is not None and v == k["swing_count"])
            d.setdefault("swing_count_within2", []).append(v is not None and abs(v - k["swing_count"]) <= 2)
            if v is not None:
                d.setdefault("swing_count_abs_error", []).append(abs(v - k["swing_count"]))
            continue
        pred = a.get("pattern") if a.get("pattern") in CLASSES else "missing"
        truth = k["class"]
        conf[truth][pred] += 1
        ok = pred == truth
        acc[g].append(ok)
        if num(a.get("confidence")) is not None:
            comp_conf.append((float(a["confidence"]), ok))
        if k.get("prior_trend"):
            prior.append(a.get("prior_trend") == k["prior_trend"])
        if g == "B":
            drift = "trend_" + k["prior_trend"] if k["prior_trend"] else None
            lenient_b.append(pred == "none" or pred == drift)
            if pred != "missing":
                fp_strict.append(pred != "none")
                fp.append(pred not in ("none", drift))
            continue
        pairs = match(k["points"], a.get("points") or [])
        covered.append(len(pairs) / min(len(k["points"]), 5))
        for kp, ap_ in pairs:
            e = abs(kp["bar"] - float(ap_["bar"]))
            bar_err.append(e)
            p = num(ap_.get("price"))
            if p is not None:
                price_err.append(100 * abs(p - kp["price"]) / rng_)
        for kp in k["points"]:
            hit.append(any(x is kp and abs(x["bar"] - float(y["bar"])) <= 3 for x, y in pairs))
        v = num(a.get("neckline"))
        if v is not None:
            neck.append(100 * abs(v - k["neckline"]) / rng_)
    res = {
        "answered": sum(q in ans for q in key), "total": len(key), "unparseable_lines": bad,
        "class_accuracy_A_B": mean(acc["A"] + acc["B"]), "class_accuracy_A": mean(acc["A"]),
        "class_accuracy_B_strict": mean(acc["B"]), "class_accuracy_B_drift_trend_allowed": mean(lenient_b),
        "false_positive_rate_B": mean(fp), "false_positive_rate_B_strict": mean(fp_strict),
        "prior_trend_accuracy": mean(prior),
        "turning_point_bar_MAE": mean(bar_err), "turning_point_price_MAE_pct_range": mean(price_err),
        "turning_point_coverage": mean(covered), "key_points_found_within_3_bars": mean(hit),
        "neckline_MAE_pct_range": mean(neck),
        "mean_confidence_when_right": mean([c for c, ok in comp_conf if ok]),
        "mean_confidence_when_wrong": mean([c for c, ok in comp_conf if not ok]),
        "facts": {g: {f: mean(v) for f, v in d.items()} for g, d in sorted(facts.items())},
        "per_class_accuracy": {t: round(conf[t][t] / sum(conf[t].values()), 3) for t in CLASSES if sum(conf[t].values())},
        "confusion_true_to_predicted": {t: {p: n for p, n in r.items() if n} for t, r in conf.items() if sum(r.values())},
    }
    print(json.dumps(res, indent=1))
    if args.json:
        Path(args.json).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
