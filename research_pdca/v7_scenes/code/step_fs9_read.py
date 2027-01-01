"""実験。観測専用 / 売買未使用。手順FS9: 絵と紙の道具が型の名前を FS8 の表から読むための小さい入口。"""
import functools
import re
from pathlib import Path
import pandas as pd
TAB = Path(__file__).resolve().parents[1] / "tables"
TYPE = "上昇三角|下降三角|対称三角|上昇ウェッジ|下降ウェッジ"


def _rd(name): return pd.read_csv(TAB / f"{name}.csv.gz", comment="#", dtype=str, keep_default_na=False)


@functools.lru_cache(None)
def _tables():
    Z = _rd("step_fs8_names"); S = _rd("step_fs9_scene_names").set_index("id")
    return Z, S


def seen(i, old):
    """理由の文から取った型の名前 old の新しい名前(見る型 → 場面の型 → 逆の型の順)。線の型でなければ old のまま。"""
    z = _tables()[0]; z = z[(z.id == i) & (z.前の名前 == old)]
    for place in ("見る型", "場面の型", "逆の型"):
        hit = z[z.型を見る項目.str.startswith(place)]
        if len(hit): return hit.新しい名前.iat[0]
    return old


def tri(i):
    """三角の行の2本の線の名前。"""
    z = _tables()[0]; z = z[(z.id == i) & z.型を見る項目.str.startswith("場面の型")]
    assert len(z) == 1, ("三角の行の名前が FS8 の表に無い", i)
    return z.新しい名前.iat[0]


def scene(i, text):
    """場面の線の呼び名(「型の線:上昇三角」など)の中の型の名前を替える。"""
    s = _tables()[1]
    if i not in s.index or not re.search(TYPE, text): return text
    return re.sub(TYPE, s.新しい名前[i], text)
