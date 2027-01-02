"""因子の唯一の一覧 (事前登録)。並びは計画 2.8, 2.9, 2.10, 3.6 の表の順。"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Literal, Sequence

from fx_monitor.structure.level_sets import FAMILIES

Direction = Literal["LONG", "SHORT", "BOTH", "NEUTRAL"]


@dataclass(frozen=True)
class FactorValue:
    value: float | int | str | None
    direction: Direction | None
    group: str


@dataclass(frozen=True)
class FactorDef:
    name: str
    columns: tuple[str, ...]
    group: str
    kind: Literal["DIR", "FLAG", "RAW", "CAT"]
    voter: bool
    test: bool
    scope: Literal["BAR", "LEVEL", "GROUP", "TRIGGER"]
    name_ja: str
    formula: str
    source: str


_D = "design:付録C"
_A = "addendum:§2.4.2"
_C = "C1"


def _bar(name: str, group: str, kind: str, voter: int, test: int, name_ja: str, formula: str,
         source: str = _C) -> FactorDef:
    columns = {"DIR": (f"f_{name}", f"d_{name}"), "FLAG": (f"f_{name}",),
               "RAW": (f"x_{name}",), "CAT": (f"x_{name}",)}[kind]
    return FactorDef(name, columns, group, kind, bool(voter), bool(test), "BAR", name_ja,
                     formula, source)


def _bar_defs() -> list[FactorDef]:
    out: list[FactorDef] = []
    add = lambda *a, **kw: out.append(_bar(*a, **kw))  # noqa: E731
    T, MR, MO, PA, ST = "TREND", "MEAN_REVERSION", "MOMENTUM", "PATTERN", "STRUCTURE"
    add("ma_side_x", T, "DIR", 1, 1, "終値と SMA75 の上下", "c[k] > sma75[k] / <", _D)
    add("ma_slope_x", T, "DIR", 1, 1, "SMA20 の傾き", "sma20[k]-sma20[k-5] > 0 / < 0", _D)
    add("ma_po_x", T, "DIR", 1, 1, "移動平均の整列", "sma20>sma75>ema200 かつ sma20,sma75 が上向き / 逆", _D)
    add("ema200_side_x", T, "DIR", 0, 1, "終値と EMA200 の上下", "c[k] > ema200[k] / <", _A)
    for h in ("h1", "h4", "d1"):
        add(f"ma_side_{h}", T, "DIR", 1, 1, f"終値と {h.upper()} の SMA75 の上下",
            "c[k] > sma75_H[jH] / <", _D)
    for h in ("h1", "h4", "d1"):
        add(f"ma_slope_{h}", T, "DIR", h == "h4", 1, f"{h.upper()} の SMA20 の傾き",
            "sma20_H[jH]-sma20_H[jH-5] > 0 / < 0", _D)
    for h in ("h1", "h4"):
        add(f"ma_po_{h}", T, "DIR", 0, 1, f"{h.upper()} の移動平均の整列", "ma_po_x を上位足の jH で", _D)
    add("htf_ma_all", T, "DIR", 0, 1, "上位足 3 本の向きがそろう",
        "ma_side_h1,h4,d1 が全部 LONG / 全部 SHORT")
    add("bb_rev", MR, "DIR", 1, 1, "BB の外から戻る",
        "l<=bb_lo かつ c>bb_lo / h>=bb_up かつ c<bb_up。両方は NEUTRAL", _D)
    add("rsi_extreme", MR, "DIR", 1, 1, "RSI の行き過ぎ", "rsi14<=30 / >=70", _D)
    add("ma_dev", MR, "DIR", 1, 1, "SMA20 からの離れ", "z=(c-sma20)/atr。z<=-1.5 / z>=1.5", _A)
    add("ma_dev", MR, "RAW", 0, 0, "SMA20 からの離れ (ATR 倍)", "(c-sma20)/atr", _A)
    add("rsi_side", MO, "DIR", 1, 1, "RSI が 50 の上下", "rsi14>50 / <50", _A)
    add("rsi14", MO, "RAW", 0, 0, "RSI14", "rsi14[k]", _A)
    add("macd_zero", MO, "DIR", 1, 1, "MACD の符号", "macd>0 / <0", _A)
    add("macd_sig", MO, "DIR", 0, 1, "MACD とシグナルの上下", "macd>signal / <", _A)
    add("macd_hist3", MO, "DIR", 1, 1, "MACD ヒストグラムが 3 本続けて増減",
        "hist[k]>hist[k-1]>hist[k-2]>hist[k-3] / 厳密に減少", _A)
    add("bar_body", MO, "DIR", 1, 1, "大きい実体", "c-o>=1.0*atr / o-c>=1.0*atr", _D)
    add("bar_pin", PA, "DIR", 1, 1, "ピンバー", "is_pin UP / DOWN。両方は NEUTRAL", _D)
    add("bar_engulf", PA, "DIR", 1, 1, "包み足", "is_engulf UP / DOWN", _D)
    for s in ("s", "m", "l"):
        add(f"wave_dow_x_{s}", ST, "DIR", s == "m", 1, f"波のダウ状態 (段 {s})",
            "wave_dow_state UP / DOWN / MIXED は NEUTRAL")
    for s in ("m", "l"):
        add(f"wave_dow_h1_{s}", ST, "DIR", s == "m", 1, f"H1 の波のダウ状態 (段 {s})",
            "H1 の波を jH1 で")
    add("wave_break_x_m", ST, "DIR", 1, 1, "確定した中の波の高安を終値が超える", "c>PH / c<PL")
    add("wave_break_h1_m", ST, "DIR", 0, 1, "H1 の中の波の高安を超える", "c>PH_H1 / c<PL_H1")
    add("wave_leg_x_m", ST, "DIR", 1, 1, "最後の脚が推進", "impulse かつ up / impulse かつ down")
    add("otl_cross", ST, "DIR", 1, 1, "owner の線を終値で抜ける",
        "上の線を上抜け / 下の線を下抜け。両方・なしは NEUTRAL")
    add("otl_slope", ST, "DIR", 1, 1, "owner の線の傾き", "全部 >0 / 全部 <0。他は NEUTRAL")
    add("otl_side", ST, "DIR", 0, 1, "owner の線の外側にいる", "c>上の線 / c<下の線")
    add("otl_exists", ST, "CAT", 0, 0, "owner の線の有無", "NONE/HIGH/LOW/BOTH")
    add("otl_res_dist_atr", ST, "RAW", 0, 0, "上の線までの距離", "(c-price_last)/atr")
    add("otl_sup_dist_atr", ST, "RAW", 0, 0, "下の線までの距離", "(c-price_last)/atr")
    add("otl_res_slope", ST, "RAW", 0, 0, "上の線の傾き", "slope_pip_per_bar")
    add("otl_sup_slope", ST, "RAW", 0, 0, "下の線の傾き", "slope_pip_per_bar")
    V = "VOLATILITY"
    R = "addendum:§2.6"
    add("vol_rank", V, "RAW", 0, 0, "同時刻で見た ATR の順位", "同じ時刻の過去最大 20 本のうち <= atr の割合", R)
    add("vol_regime", V, "CAT", 0, 0, "ボラの区分", "<0.20 LOW, <=0.80 MID, <=0.95 HIGH, 他 EXTREME", R)
    add("vol_mid", V, "FLAG", 1, 1, "ボラが中〜高", "vol_regime in {MID, HIGH}", R)
    add("atr_ge_5x_spread", V, "FLAG", 1, 1, "ATR がスプレッドの 5 倍以上", "atr/pip >= 5*spread", R)
    add("shock_clear", V, "FLAG", 1, 1, "直近 3 本の H1 が急変でない",
        "max(h)-min(l) (H1 3 本) < 3*atr_H1", "design:§5.5")
    add("vol_contracting", V, "FLAG", 0, 1, "値幅の縮小", "rv_ratio < 0.7", R)
    add("rv_ratio", V, "RAW", 0, 0, "短期と長期の TR の比", "mean(tr 12)/mean(tr 96)", R)
    add("squeeze", V, "FLAG", 0, 1, "BB 幅が小さい", "bb_width <= 直近 300 本の 20% 点", _A)
    add("tr_trend", V, "FLAG", 0, 1, "効率比が高い", "er20 >= 0.30", R)
    add("er20", V, "RAW", 0, 0, "効率比", "er20[k]", R)
    TM = "TIME"
    add("time_liquid", TM, "FLAG", 1, 1, "流動性のある時間",
        "LONDON/NY/OVERLAP かつロールオーバーでなくフィックス外")
    add("session", TM, "CAT", 0, 0, "セッション", "session_label(asof_t)", _D)
    add("fix_window", TM, "CAT", 0, 0, "フィックスの時間帯", "fix_window(asof_t)")
    add("hour_utc", TM, "CAT", 0, 0, "UTC の時", "0..23")
    add("dow_ny", TM, "CAT", 0, 0, "NY の曜日", "月=0")
    add("month_end", TM, "FLAG", 0, 1, "月末の 2 営業日", "is_month_end")
    add("rollover", TM, "FLAG", 0, 1, "ロールオーバー", "is_rollover")
    add("week_open6h", TM, "FLAG", 0, 1, "週の最初の 6 時間", "week_open_hours(6)")
    add("week_close6h", TM, "FLAG", 0, 1, "週の最後の 6 時間", "week_close_hours(6)")
    add("thin_day", TM, "FLAG", 0, 1, "薄商いの日", "fixed_thin_day")
    add("calendar_status", "META", "CAT", 0, 0, "カレンダーの状態", "KNOWN/UNKNOWN")
    F = "FUNDAMENTAL"
    E = "addendum:§2.5"
    add("ev_clear60", F, "FLAG", 1, 1, "重要イベントの前後 60 分でない",
        "S・A・HIGH が |ts-asof|<=3600 に無い", E)
    add("ev_s_clear", F, "FLAG", 1, 1, "区分 S の停止時間でない", "not event_s_block", E)
    add("ev_post_clear", F, "FLAG", 1, 1, "発表直後でない", "S・A が 0<=asof-ts<3600 に無い", E)
    add("ev_tier_near", F, "CAT", 0, 0, "前後 60 分の最上位の区分", "S>A>B、無ければ NONE", E)
    add("ev_min_to_next", F, "RAW", 0, 0, "次の S・A までの分", "24 時間以内のみ", E)
    add("ev_min_since", F, "RAW", 0, 0, "直前の S・A からの分", "24 時間以内のみ", E)
    add("spread_model", "COST", "RAW", 0, 0, "仮定のスプレッド", "spread_pips(asof_t)", "design:§5.3")
    return out


def _level_defs() -> list[FactorDef]:
    out: list[FactorDef] = []

    def add(col: str, kind: str, name_ja: str, formula: str, *, voter=False, test=False):
        out.append(FactorDef(col, (col,), "LEVEL", kind, voter, test, "LEVEL", name_ja, formula,
                             "addendum:§2.3.2"))

    specs = (("dist_atr", "RAW", "最も近い水準までの距離", "|c-Lv|/atr"),
             ("type", "CAT", "最も近い水準の型", "Lv.level_type"),
             ("dist_behind_atr", "RAW", "背中側の水準までの距離", "|c-Lv_b|/atr"),
             ("dist_ahead_atr", "RAW", "進行方向の水準までの距離", "|c-Lv_a|/atr"),
             ("near_behind", "FLAG", "背中を支える水準が近い", "dist_behind_atr<=0.25"),
             ("near_ahead", "FLAG", "進行方向の壁が近い", "dist_ahead_atr<=0.25"))
    for p, label in (("lv", "本物"), ("lvp", "プラセボ")):
        for fam in FAMILIES:
            for suffix, kind, ja, formula in specs:
                add(f"{p}_{fam}_{suffix}", kind, f"{label} {fam} {ja}", formula,
                    test=p == "lv" and suffix.startswith("near_"))
    for p, label in (("lv", "本物"), ("lvp", "プラセボ")):
        for side, ja in (("behind", "背中側"), ("ahead", "進行方向")):
            add(f"{p}_any_{side}_count", "RAW", f"{label} {ja}の近い水準の出どころの数",
                f"near_{side} の family を出どころに直した種類数")
    for fam in ("FIBR", "FIBE"):
        add(f"lv_{fam}_separable", "FLAG", f"{fam} のプラセボが分離できた", "1/0/None")
    add("f_lv_confl", "FLAG", "水準の重なり", "lv_any_behind_count>=2", voter=True, test=True)
    add("f_lvp_confl", "FLAG", "プラセボ水準の重なり", "lvp_any_behind_count>=2")
    return out


_GROUP_NAMES = ("TREND", "MEAN_REVERSION", "MOMENTUM", "STRUCTURE", "PATTERN", "LEVEL", "TIME",
                "VOLATILITY", "FUNDAMENTAL")


def _group_defs() -> list[FactorDef]:
    def make(col: str, kind: str, ja: str, formula: str) -> FactorDef:
        return FactorDef(col, (col,), "META", kind, False, False, "GROUP", ja, formula,
                         "addendum:§2.4.3")

    out = [make(f"grp_{g}", "FLAG", f"グループ {g} の成立", "投票列の平均 >= 0.5") for g in _GROUP_NAMES]
    out += [
        make("c_groups", "RAW", "成立グループの数", "9 グループのうち 1 の数"),
        make("c_groups_known", "RAW", "判定できたグループの数", "None でない数"),
        make("c_groups_tech", "RAW", "成立グループの数 (ファンダ以外)", "8 グループのうち 1 の数"),
        make("c_groups_tech_known", "RAW", "判定できた数 (ファンダ以外)", "None でない数"),
        make("c_groups_placebo", "RAW", "成立グループの数 (プラセボ水準)", "lvp で数えた c_groups_tech"),
    ]
    return out


_TRIGGER_COLUMNS = (
    ("t_family", "CAT", "対象の水準の family", "Level.family"),
    ("t_level_type", "CAT", "対象の水準の型", "Level.level_type"),
    ("t_origin", "CAT", "対象の水準の出どころ", "ORIGIN[family]"),
    ("t_source", "CAT", "本物かプラセボか", "REAL/PLACEBO/RANDOM"),
    ("t_obj_gen", "RAW", "対象の世代", "gen"),
    ("t_obj_age_bars", "RAW", "対象の経過本数", "k-created_k"),
    ("t_touch_events", "RAW", "タッチイベントの数", "その世代のタッチ数"),
    ("t_touches3", "FLAG", "タッチが 3 回以上", "t_touch_events>=3"),
    ("t_confirm_kind", "CAT", "確認足の種類", "BODY/PIN/ENGULF"),
    ("t_break_body50", "FLAG", "ブレイク足の実体が半分以上", "|c-o|>=0.5*(h-l)"),
    ("t_retest_events", "RAW", "リテストの回数", "T1 のみ"),
    ("t_cluster_n", "RAW", "同じ足の重複の件数", "計画 3.4"),
    ("t_cluster_origins", "RAW", "同じ足の出どころの種類数", "計画 3.4"),
    ("t_stop_dist_pips", "RAW", "損切りまでの幅 (pips)", "|c-stop|/pip"),
    ("t_stop_dist_atr", "RAW", "損切りまでの幅 (ATR 倍)", "|c-stop|/atr"),
    ("t_stop_ge_5x_cost", "FLAG", "損切り幅がコストの 5 倍以上", "dist>=5*往復コスト"),
)


def _trigger_defs() -> list[FactorDef]:
    return [FactorDef(col, (col,), "META", kind, False, False, "TRIGGER", ja, formula,
                      "C1:§3.6") for col, kind, ja, formula in _TRIGGER_COLUMNS]


REGISTRY: tuple[FactorDef, ...] = tuple(
    _bar_defs() + _level_defs() + _group_defs() + _trigger_defs()
)


def factor_columns(scope: Sequence[str] = ("BAR", "LEVEL", "GROUP")) -> list[str]:
    return [col for fd in REGISTRY if fd.scope in scope for col in fd.columns]


def registry_json() -> str:
    return json.dumps([asdict(fd) for fd in REGISTRY], ensure_ascii=False, indent=1,
                      sort_keys=True) + "\n"
