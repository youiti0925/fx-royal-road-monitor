import ctypes as C
import subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SO = HERE / "_cw.so"
if not SO.exists() or SO.stat().st_mtime < (HERE / "cwave.c").stat().st_mtime:
    subprocess.check_call(["gcc", "-O2", "-ffp-contract=off", "-shared", "-fPIC", str(HERE / "cwave.c"), "-o",
                           str(SO), "-lm"])
_L = C.CDLL(str(SO))
_P = C.c_void_p
_L.dtw_batch.argtypes = [_P, C.c_int, _P, C.c_int, C.c_int, _P]
_L.pip.argtypes = [_P, C.c_int, C.c_int, _P]


def dtw_all(a, tm):
    out = np.empty(len(tm))
    _L.dtw_batch(a.ctypes.data, len(a), tm.ctypes.data, len(tm), tm.shape[1], out.ctypes.data)
    return out


def pip(y, K):
    out = np.empty(K, np.int32)
    _L.pip(y.ctypes.data, len(y), K, out.ctypes.data)
    return out
