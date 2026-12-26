"""フロア・ピボット (追補 2.3.1)。H, L, C は最後に完成した日足。"""

from __future__ import annotations


def floor_pivot_levels(h: float, l: float, c: float) -> dict[str, float]:
    rng = h - l
    p = (h + l + c) / 3
    k = 1.1 * rng
    out = {
        "pp_trad_P": p,
        "pp_trad_R1": 2 * p - l,
        "pp_trad_R2": p + rng,
        "pp_trad_R3": h + 2 * (p - l),
        "pp_trad_S1": 2 * p - h,
        "pp_trad_S2": p - rng,
        "pp_trad_S3": l - 2 * (h - p),
    }
    for i, ratio in enumerate((0.382, 0.618, 1.000), start=1):
        out[f"pp_fib_R{i}"] = p + ratio * rng
        out[f"pp_fib_S{i}"] = p - ratio * rng
    for i, div in enumerate((12, 6, 4, 2), start=1):
        out[f"pp_cam_R{i}"] = c + k / div
        out[f"pp_cam_S{i}"] = c - k / div
    return out
