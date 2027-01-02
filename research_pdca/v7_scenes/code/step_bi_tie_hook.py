"""実験・観測専用。手順BI-TIE(決め92): 同じ値段の足が並んで消えた山谷(1時間足・4時間足・日足・週足)を、元のプログラムを変えずに read.pivots / step_bx_check.pivots に足す。
import した後に読み込まれる read.py と step_bx_check.py が対象。ON["tie"]=True の間だけ足す(False なら元のまま)。SEEN = 呼んだ所の記録。勝ち負けは読まない。
消えた山谷の決め方は code/pivots_tie_by_designer.py(共通の部品)。"""
import importlib.machinery
import importlib.util
import sys
from functools import lru_cache
from pathlib import Path
import numpy as np
import pandas as pd

TFS = ("H1", "H4", "D", "W")
ON = {"tie": False, "track": False}
SEEN = {}
_exec = importlib.machinery.SourceFileLoader.exec_module


def _tie():
    sp = importlib.util.spec_from_file_location("bitie_pivots", Path(__file__).resolve().parent / "pivots_tie_by_designer.py"); m = importlib.util.module_from_spec(sp); _exec(sp.loader, m); return m


TIE = lru_cache(None)(_tie)


def dropped_idx(v, k, S):
    """共通の部品 pivots_tie_by_designer.side が足す番号(v = 山なら高値、谷なら -安値。S = 元の山)。"""
    return TIE().side(v, k) - S


def note(tf):
    if not ON["track"]: return
    f = sys._getframe(2); chain = []
    while f and len(chain) < 4:
        p = f.f_code.co_filename
        if "fx-royal-road-monitor" in p and "step_bi_tie" not in p: chain.append(f"{p.split('research_pdca/')[-1]}:{f.f_lineno}")
        f = f.f_back
    SEEN.setdefault((tf, " <- ".join(chain)), 0); SEEN[(tf, " <- ".join(chain))] += 1


def wrap_read(mod):
    orig = mod.pivots

    def pivots(d, tf):
        H, L = orig(d, tf)
        if tf not in TFS: return H, L
        note(tf)
        if not ON["tie"]: return H, L

        return d.m(("bitie", tf), lambda: TIE().pivots(d, tf, mod))          # 共通の部品。H1 より上は元の山谷 + 消えた同値の山谷
    pivots.orig = orig; mod.pivots = pivots


def wrap_bx(mod):
    orig = mod.pivots

    def pivots(b, k):
        got = orig(b, k); note(f"bx{k}")
        if not ON["tie"]: return got
        return [np.array(sorted(set(map(int, p)) | dropped_idx(np.asarray(x, float), k, set(map(int, p)))), int) for p, x in zip(got, (b["h"], -b["l"]))]
    pivots.orig = orig; mod.pivots = pivots



def exec_module(self, module):
    _exec(self, module)
    p = str(getattr(module, "__file__", "") or "")
    if p.endswith("v7_reading/code/read.py"): wrap_read(module)
    elif p.endswith("v7_scenes/code/step_bx_check.py"): wrap_bx(module)


importlib.machinery.SourceFileLoader.exec_module = exec_module
assert "read" not in sys.modules and "step_bx_check" not in sys.modules, "先に読み込まれている"
