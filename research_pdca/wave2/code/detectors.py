"""Run all detectors on one series."""
import det_geo
import det_pip
import ensemble
import old_port
import skeleton


def run_all(b, a_scales=old_port.SCALES, extras=False, with_a=True, a_start=14, c_start=0, a_cache=None, a_shape=False):
    ws = skeleton.compute(b)
    geo, near, loose = det_geo.detect(b, ws, extras=True)
    pip = det_pip.detect(b, ws.atr_w, start=c_start)
    out = {"B": geo, "C": pip, "E": ensemble.combine(geo, pip)}
    if with_a:
        shape = [] if a_shape else None
        a = old_port.detect(b, scales=a_scales, start=a_start, cache=a_cache, shape_only=shape)
        if a_shape:
            out["A82shape"] = shape
        out["A82"], out["A70"] = a[0.82], a[0.70]
    if extras:
        out["NEAR"], out["LOOSE"] = near, loose
    out["_ws"] = ws
    return out
