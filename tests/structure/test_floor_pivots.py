from __future__ import annotations

from fx_monitor.structure.floor_pivots import floor_pivot_levels


def test_floor_pivot_example():
    expected = {
        "pp_trad_P": 1.1006666667, "pp_trad_R1": 1.1063333333, "pp_trad_S1": 1.0963333333,
        "pp_trad_R2": 1.1106666667, "pp_trad_S2": 1.0906666667, "pp_trad_R3": 1.1163333333,
        "pp_trad_S3": 1.0863333333,
        "pp_fib_R1": 1.1044866667, "pp_fib_R2": 1.1068466667, "pp_fib_R3": 1.1106666667,
        "pp_fib_S1": 1.0968466667, "pp_fib_S2": 1.0944866667, "pp_fib_S3": 1.0906666667,
        "pp_cam_R1": 1.1029166667, "pp_cam_R2": 1.1038333333, "pp_cam_R3": 1.1047500000,
        "pp_cam_R4": 1.1075000000, "pp_cam_S1": 1.1010833333, "pp_cam_S2": 1.1001666667,
        "pp_cam_S3": 1.0992500000, "pp_cam_S4": 1.0965000000,
    }
    got = floor_pivot_levels(1.1050, 1.0950, 1.1020)
    assert set(got) == set(expected)
    for key, value in expected.items():
        assert abs(got[key] - value) < 1e-9, key
