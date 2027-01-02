"""第 2 周の因子の列と台帳 (CYCLE2_PLAN 2.8)。並びは計画の表の順。"""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Sequence

from fx_monitor.research.factor_registry import REGISTRY, FactorDef, factor_columns

_BOTH = ("P_M5", "P_H1")
_TEST = frozenset({
    "f_ev2_s_clear", "f_ma_side_w1", "f_ma_slope_w1", "f_htf2_all", "f_htf2_none", "f_rsi_div",
    "f_ln_near_behind", "f_ln_near_ahead", "f_ln_slope_behind_with", "f_lnh_near_behind",
    "f_ch_in", "f_ch_slope_with", "f_pn_with", "f_lv_with", "ln_slope_with", "ln_body_viol0",
    "pn_late", "pn_rsi_div", "cv_break_up"})
_W1_ONLY = ("f_ma_side_w1", "f_ma_slope_w1")


def _d(col: str, group: str, kind: str, scope: str, name_ja: str, formula: str) -> FactorDef:
    if kind == "DIR":
        name, columns = col, (f"f_{col}", f"d_{col}")
    else:
        name, columns = col, (col,)
    return FactorDef(name, columns, group, kind, False, columns[0] in _TEST, scope, name_ja,
                     formula, "C2:§2.8")


def _bar_defs() -> list[FactorDef]:
    F, T, MO, ST, PA = "FUNDAMENTAL", "TREND", "MOMENTUM", "STRUCTURE", "PATTERN"
    rows = [
        ("x_ev2_cov_s", F, "RAW", "区分 S の申告の範囲内", "前後 24 時間が範囲内なら 1"),
        ("f_ev2_s_clear", F, "FLAG", "区分 S の停止時間でない", "not event_s_block"),
        ("x_ev2_min_to_next_s", F, "RAW", "次の S までの分", "24 時間以内、無ければ 1440"),
        ("x_ev2_min_since_s", F, "RAW", "直前の S からの分", "24 時間以内、無ければ 1440"),
        ("x_ev2_regime", F, "CAT", "区分 S の前後の局面", "PRE_2H ほか"),
        ("x_ev2_kind_near", F, "CAT", "近い S の種類", "NFP/CPI/FOMC/ECB/NONE"),
        ("ma_side_w1", T, "DIR", "終値と W1 の SMA20 の上下", "c[k] > sma20_W1[jW] / <"),
        ("ma_slope_w1", T, "DIR", "W1 の SMA20 の傾き", "sma20_W1[jW]-sma20_W1[jW-5] の符号"),
        ("c_htf2_n", T, "RAW", "向きと同じ上位足の本数", "上位足 3 本の MA の上下"),
        ("c_htf2_known", T, "RAW", "判定できた上位足の本数", "None でない数"),
        ("f_htf2_all", T, "FLAG", "上位足 3 本が全部同じ向き", "known==3 のとき n==3"),
        ("f_htf2_none", T, "FLAG", "上位足 3 本が全部逆", "known==3 のとき n==0"),
        ("rsi_div", MO, "DIR", "RSI ダイバージェンス", "div_at"),
        ("ln_dist_behind_atr", ST, "RAW", "背中側の斜め線までの距離", "|c-L|/atr"),
        ("ln_dist_ahead_atr", ST, "RAW", "進行方向の斜め線までの距離", "|c-L|/atr"),
        ("f_ln_near_behind", ST, "FLAG", "背中を支える斜め線が近い", "距離 <= LINE_TAU"),
        ("f_ln_near_ahead", ST, "FLAG", "進行方向の斜め線が近い", "距離 <= LINE_TAU"),
        ("lnp_dist_behind_atr", ST, "RAW", "背中側のプラセボ線までの距離", "|c-L|/atr"),
        ("lnp_dist_ahead_atr", ST, "RAW", "進行方向のプラセボ線までの距離", "|c-L|/atr"),
        ("f_lnp_near_behind", ST, "FLAG", "背中側のプラセボ線が近い", "距離 <= LINE_TAU"),
        ("f_lnp_near_ahead", ST, "FLAG", "進行方向のプラセボ線が近い", "距離 <= LINE_TAU"),
        ("x_ln_n_live", ST, "RAW", "本物の線の本数", "live[k] の REAL"),
        ("f_ln_slope_behind_with", ST, "FLAG", "背中側の線の傾きが向きと同じ", "傾き 0 は None"),
        ("lnh_dist_behind_atr", ST, "RAW", "上位足の背中側の線までの距離", "トリガ足の ATR で割る"),
        ("f_lnh_near_behind", ST, "FLAG", "上位足の背中側の線が近い", "距離 <= LINE_TAU"),
        ("f_ch_in", ST, "FLAG", "チャネルの中", "best_channel(REAL) がある"),
        ("x_ch_type", ST, "CAT", "チャネルの型", "CONVERGING/PARALLEL/DIVERGING"),
        ("x_ch_ratio", ST, "RAW", "幅の縮み率", "width(k)/width(a)"),
        ("x_ch_width_atr", ST, "RAW", "チャネルの幅", "width(k)/atr"),
        ("x_ch_pos", ST, "RAW", "チャネル内の位置", "(c-L(k))/width(k)"),
        ("f_ch_slope_with", ST, "FLAG", "チャネルの傾きが向きと同じ", "2 本の傾きの和の符号"),
        ("x_pn_active", PA, "CAT", "待ち状態の型", "conf_k が最も新しい型"),
        ("f_pn_with", PA, "FLAG", "型の向きが同じ", "型が無ければ None"),
        ("x_lv_buy", MO, "RAW", "多数決の買いの票", "0..4"),
        ("x_lv_sell", MO, "RAW", "多数決の売りの票", "0..4"),
        ("f_lv_with", MO, "FLAG", "多数決が向きと同じ", "action[k] の向き"),
        ("c2_groups_tech", "META", "RAW", "成立グループの数 (第 2 周)",
         "c_groups_tech + f_ln_near_behind"),
        ("c2_groups_placebo", "META", "RAW", "成立グループの数 (第 2 周・プラセボ)",
         "c_groups_placebo + f_lnp_near_behind"),
    ]
    return [_d(c, g, k, "BAR", ja, f) for c, g, k, ja, f in rows]


def _trigger_defs() -> list[FactorDef]:
    rows = [
        ("ln_gen", "CAT", "線の作り方"), ("ln_slope_atr", "RAW", "線の傾き (ATR/足)"),
        ("ln_slope_with", "FLAG", "線の傾きが向きと同じ"), ("ln_touches", "RAW", "線のタッチ数"),
        ("ln_body_viol", "RAW", "実体抜けの本数"), ("ln_body_viol0", "FLAG", "実体抜けなし"),
        ("ln_duration", "RAW", "端点の間の本数"), ("ln_age_bars", "RAW", "始点からの本数"),
        ("ln_since_anchor", "RAW", "終点からの本数"), ("cv_ratio", "RAW", "収束の縮み率"),
        ("cv_width_atr", "RAW", "収束の幅 (ATR 倍)"), ("cv_to_apex", "RAW", "交点までの本数"),
        ("cv_n_ov", "RAW", "収束の重なり本数"), ("cv_break_up", "FLAG", "上の線を上に抜けた"),
        ("cv_slope_sum_atr", "RAW", "2 本の傾きの和 (ATR)"), ("pn_type", "CAT", "型の種類"),
        ("pn_late", "FLAG", "確定前に一度抜けていた"), ("pn_height_atr", "RAW", "型の高さ"),
        ("pn_width_bars", "RAW", "型の幅 (本)"), ("pn_peak_diff_atr", "RAW", "極値の差"),
        ("pn_since_conf", "RAW", "確定からの本数"),
        ("pn_rsi_div", "FLAG", "RSI ダイバージェンスが向きと同じ"),
        ("pn_break_thr", "FLAG", "水準の閾値でも越えた"), ("lv_buy", "RAW", "買いの票"),
        ("lv_sell", "RAW", "売りの票"),
    ]
    return [_d(c, "META", k, "TRIGGER", ja, "トリガの attrs") for c, k, ja in rows]


REGISTRY_C2: tuple[FactorDef, ...] = tuple(_bar_defs() + _trigger_defs())

TESTED_IN: dict[str, tuple[str, ...]] = {
    fd.columns[0]: (("P_H1",) if fd.columns[0] in _W1_ONLY else _BOTH)
    for fd in REGISTRY_C2 if fd.test
}

# P_H1 で検定から外す第 1 周の列。D1 の EMA200 の列は第 1 周の台帳に無い
C1_NOT_TESTED_IN_H1: tuple[str, ...] = tuple(
    col for col in factor_columns(("BAR", "LEVEL", "GROUP"))
    if (col.startswith("f_") and col.endswith("_h1")) or col.startswith("lv_SW_LTF_"))
assert all(any(col in fd.columns for fd in REGISTRY) for col in C1_NOT_TESTED_IN_H1)


def c2_columns(scope: Sequence[str] = ("BAR", "TRIGGER")) -> list[str]:
    return [col for fd in REGISTRY_C2 if fd.scope in scope for col in fd.columns]


def registry_c2_json() -> str:
    data = {"factors": [asdict(fd) for fd in REGISTRY_C2],
            "tested_in": {k: list(v) for k, v in TESTED_IN.items()},
            "c1_not_tested_in_h1": list(C1_NOT_TESTED_IN_H1)}
    return json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
