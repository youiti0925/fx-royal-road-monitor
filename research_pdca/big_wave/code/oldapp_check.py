"""前のアプリ(test_rr)の形の見分けを、今の 14 回の入りに当てる(CORE K39)。前のアプリは読むだけ。
判断の時までに閉じた足だけを渡す。比べ方は 11 回目(triple2_draft/round11)と同じ。使い方: python oldapp_check.py --out <フォルダ>"""
import argparse
import contextlib
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, "/home/user/youiti0925/test_rr")   # 前のアプリ(このリポジトリの外。無ければ動かない)

import numpy as np
import pandas as pd
import record as Rc
from src.fx.chart_patterns import detect_patterns
from src.fx.chart_reconstruction import SCALES
from src.fx.pattern_shape_review import build_pattern_shape_review
from src.fx.patterns import analyse
from src.fx.risk import atr as old_atr
from src.fx.waveform_encoder import encode_wave_skeleton

NECK_ATR = 0.5     # 首の値段が同じとみなす幅(11回目と同じ。AI の仮定。比べるだけで、入る・見送るには使わない)
MAXBARS = 1000     # 前のアプリの一番長い窓


def one(book, r):
    T = np.datetime64(pd.Timestamp(r.time))
    d = book.view(1, "M15", T).tail(MAXBARS)
    w = d[["o", "h", "l", "c"]].rename(columns={"o": "open", "h": "high", "l": "low", "c": "close"})
    w.index = pd.DatetimeIndex(d.t).tz_localize("UTC")
    w["volume"] = 0
    a = float(old_atr(w, period=14).iloc[-1])
    long = r.side == "long"
    sk = {n: encode_wave_skeleton(w.iloc[-k:], scale=n, atr_value=a) for n, k in SCALES.items() if len(w) >= k}
    best = build_pattern_shape_review(sk).to_dict().get("best_pattern") or {}
    rule = analyse(w, lookback=3)
    sel = detect_patterns(w, atr_value=a, last_close=float(w.close.iloc[-1])).selected_patterns_top5
    c = sel[0] if sel else None
    near = lambda p: p is not None and abs(p - r.neck) <= NECK_ATR * a
    return dict(scene=r.scene, side=r.side, kind=r.kind, time=r.time, 今の首=r.neck,
                お手本重ね_形=best.get("kind", ""), お手本重ね_向き=best.get("side_bias", ""), お手本重ね_点=round(best.get("shape_score", 0), 3),
                山谷数え_形=rule.detected_pattern or "", 山谷数え_首=rule.neckline, 山谷数え_首が近い=bool(near(rule.neckline)),
                首抜け選び_形=c.kind if c else "", 首抜け選び_向き=c.side_bias if c else "",
                首抜け選び_同じ向き=bool(c and c.side_bias == ("BUY" if long else "SELL")),
                首抜け選び_首が近い=bool(c and near(c.neckline)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    out = Path(ap.parse_args().out)
    with contextlib.redirect_stdout(io.StringIO()):
        book, _, chosen = Rc.load()
    t = pd.DataFrame([one(book, r) for r in chosen.itertuples()])
    t.to_csv(out / "oldapp.csv", index=False, encoding="utf-8-sig")
    print(t.drop(columns=["time"]).to_string(index=False))
