"""Pre-breakout PIP templates with per-point tolerance boxes, written for TOP shapes (bottoms use y -> 1-y).
x: fixed 0 / 1 at the window ends; 'x' = absolute window, 'r' = (x - x_prev_main)/(x_next_main - x_prev_main).
y: (lo, hi); the right end 'R' is relative to the pattern's own points (see det_pip)."""

DOUBLE = {"K": 5, "names": ("P0", "T1", "NL", "T2", "R"), "kinds": "HLH",
          "boxes": {"P0": {"y": (0.00, 0.35)}, "T1": {"x": (0.20, 0.60), "y": (0.85, 1.00)},
                    "NL": {"r": (0.25, 0.75, "T1", "T2"), "y": (0.30, 0.70)},
                    "T2": {"x": (0.55, 0.95), "y": (0.80, 1.00)}},
          "right": ("NL", -0.10, "T2"), "extra": None}

HS = {"K": 7, "names": ("P0", "LS", "N1", "H", "N2", "RS", "R"), "kinds": "HLHLH",
      "boxes": {"P0": {"y": (0.00, 0.35)}, "LS": {"x": (0.10, 0.45), "y": (0.55, 0.90)},
                "N1": {"r": (0.25, 0.75, "LS", "H"), "y": (0.20, 0.65)},
                "H": {"x": (0.30, 0.70), "y": (0.98, 1.00)},
                "N2": {"r": (0.25, 0.75, "H", "RS"), "y": (0.20, 0.65)},
                "RS": {"x": (0.55, 0.95), "y": (0.55, 0.90)}},
      "right": ("minN", -0.10, "RS"), "extra": ("N1", "N2", 0.20)}

_TRI_NAMES = ("P0", "H1", "L1", "H2", "L2", "H3", "R")


def _tri(l1, h2y, l2, h3y, p0):
    return {"K": 7, "names": _TRI_NAMES, "kinds": "HLHLH",
            "boxes": {"P0": {"y": p0}, "H1": {"x": (0.10, 0.45), "y": (0.85, 1.00)},
                      "L1": {"r": (0.20, 0.80, "H1", "H2"), "y": l1},
                      "H2": {"x": (0.30, 0.75), "y": h2y},
                      "L2": {"r": (0.20, 0.80, "H2", "H3"), "y": l2},
                      "H3": {"x": (0.55, 0.97), "y": h3y}},
            "right": ("L2", 0.0, "H3"), "extra": None}


TRI_FLAT = _tri((0.10, 0.50), (0.85, 1.00), (0.35, 0.75), (0.85, 1.00), (0.00, 0.45))  # flat top, rising lows
TRI_SYM = _tri((0.00, 0.30), (0.65, 0.90), (0.15, 0.45), (0.50, 0.80), (0.00, 0.45))

# (family, template, mirrored)
ALL = (("double_top", DOUBLE, False), ("double_bottom", DOUBLE, True),
       ("head_and_shoulders", HS, False), ("inverse_head_and_shoulders", HS, True),
       ("triangle_asc", TRI_FLAT, False), ("triangle_desc", TRI_FLAT, True),
       ("triangle_sym", TRI_SYM, False), ("triangle_sym", TRI_SYM, True))
