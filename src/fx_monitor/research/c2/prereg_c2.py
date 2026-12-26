"""事前登録の JSON を作る (CYCLE2_PLAN 1.9)。中身は計画 3.4・3.5 の写し。結果を見てから変えない。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from fx_monitor.research.c2 import stats_c2 as S
from fx_monitor.research.c2.exits_c2 import exits_json
from fx_monitor.research.c2.params_c2 import params_json
from fx_monitor.research.c2.profiles import PROFILES, SWAP_SENS_PIPS_PER_NIGHT, profiles_json
from fx_monitor.research.c2.registry_c2 import registry_c2_json
from fx_monitor.research.costs import cost_table_json

PREREG_DIR = "research_state/c2/prereg"
ROOT = Path(__file__).resolve().parents[4]

_FAMILIES = (
    ("F1", "トリガは公平なランダム基準より良いか",
     "FairBaseline.diff と p_real_ge (2,000 seed)。UNMEASURABLE は「測定不能」で検定の数に入れない",
     "(時間足, 種類 13, 基準の出口)。上限 P_M5: 2×13×1、P_H1: 1×13×2"),
    ("F2", "本物はプラセボより良いか", "diff2 (REAL − PLACEBO) の p_a",
     "(時間足, 種類)。水準 5 種・線 5 種・CV_BREAK。上限 時間足 × 11"),
    ("F3", "確認・リテストに価値があるか", "diff2 の p_a",
     "(時間足, 組)。T3_REJECTION − B1_TOUCH、T2_BREAK_CONFIRM − B2_BREAK、"
     "T1_BREAK_RETEST − B2_BREAK、線の同じ 3 組、PN_BREAK の pn_break_thr 1 − 0、pn_late 0 − 1。"
     "上限 時間足 × 8"),
    ("F4", "重なりの数が増えると良くなるか",
     "r を c2_groups_tech に回帰した傾き (block_bootstrap_slope、ブロック A)。隣にプラセボの行で "
     "c2_groups_placebo に回帰した傾きを表示 (検定しない)。本物の傾きの下限 > プラセボの傾き、も表示",
     "(時間足)。本物の全種類 (LEGACY_VOTE を除く) をまとめる。時間足 × 1"),
    ("F5", "上位足の向きにそろうと良くなるか",
     "stratified_lift (向きで層に分ける) の p_a。c_htf2_n の傾きは表示だけ",
     "(時間足, 列)。f_htf2_all、f_htf2_none (逆向き。期待は負)、上位足 3 本の f_ma_side_* 各 1。"
     "時間足 × 5"),
    ("F6", "イベント (区分 S) の近さ・後の局面で変わるか",
     "stratified_lift / diff2 の p_a。範囲内の行の割合を必ず表示",
     "(時間足, 比べ方)。f_ev2_s_clear の 1 − 0、x_ev2_regime の PRE_2H・POST_2H・POST_DAY・"
     "EVENT_DAY_PRE それぞれ − CLEAR。x_ev2_cov_s == 1 の行だけ。時間足 × 5"),
    ("F7", "因子ごとの成立 − 不成立 (向きで層別)",
     "stratified_lift の p_a。表は lo_a の降順 (sort_lifts) で、sign_agree・lift_long・lift_short・"
     "single_side の列を付ける",
     "(時間足, 列)。第 1 周の台帳で test=True の f_ 列 (P_H1 では C1_NOT_TESTED_IN_H1 を除く) と "
     "REGISTRY_C2 の test=True の列。列の数 × 時間足 (実数を印字)"),
    ("F8", "時間帯で変わるか", "diff2 の p_a。UTC の時ごとの表は探索 (p 値なし)",
     "(時間足, セッション)。x_session の各値 − それ以外。時間足 × 5"),
)

_GATES = (
    ("G_EVENT_S", "f_ev2_s_clear", "==", 0, "区分 S の発表の前後（−30〜+60 分）は見送る"),
    ("G_HTF_NONE", "f_htf2_none", "==", 1, "上位足 3 本が全部逆向きなら見送る"),
    ("G_STOP_COST", "t_stop_ge_5x_cost", "==", 0, "損切り幅が往復コストの 5 倍未満なら見送る"),
    ("G_SESSION", "x_session", "==", "OFF", "主要市場が開いていない時間は見送る"),
    ("G_CONFL_LT2", "c2_groups_tech", "<", 2, "重なりが 2 グループ未満なら見送る"),
)


def _dump(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1) + "\n"


def analysis_plan_json() -> str:
    return _dump({
        "families": [{"id": i, "name_ja": n, "statistic": s, "tests": t, "bh_q": S.FDR_Q}
                     for i, n, s, t in _FAMILIES],
        "common_ja": "主要行、主軸の出口、コスト x1、統計量はコスト後の期待値 (R)。p 値はブロック A "
                     "(両側。F1 だけ片側の p_real_ge)。多重比較は族ごと・プロファイルごとに BH。"
                     "時間足は混ぜない。「支持」= BH を通り、差が正で、比べる群が全部 100 件以上",
        "main_rows_ja": "source が対象のもの、dup_of が空、overlap でない、outcome が CLOSED、"
                        "主軸の出口、コスト x1",
        "blocks": {pid: {"a": p.block_a, "b": p.block_b} for pid, p in PROFILES.items()},
        "min_cell": S.MIN_CELL,
        "ref_cell": S.REF_CELL,
        "n_boot": S.N_BOOT,
        "boot_seed": S.BOOT_SEED,
        "mde": {"power": S.POWER, "alpha_ja": "q / m (m は族の検定の数)"},
        "baseline": {
            "seeds": S.BASELINE_SEEDS,
            "pool_ja": "同じ区分・同じ UTC の時・前後 baseline_max_days 日以内・同じ向き・損益が確定・"
                       "ATR が有効。外すのは突き合わせるトリガ自身の前後 3 本だけ",
            "pool_min_median": S.POOL_MIN_MEDIAN,
            "unmeasurable_ja": "候補の中央値が 20 未満、候補 0 の行が 1 つでもある、本物が 30 件未満の"
                               "どれかなら「測定不能」",
            "max_days": {pid: p.baseline_max_days for pid, p in PROFILES.items()},
            "exits": {pid: list(p.baseline_exits) for pid, p in PROFILES.items()},
        },
        "candidate_gate": [
            "n >= 100",
            "期待値のブロック A の下限 > 0 かつ ブロック B の下限 > 0",
            "偏りの警告なし (ブロック A の軸)",
            "コスト 2 倍でも期待値 > 0 (主軸の出口が感度の対象のとき)",
            "P_H1 はスワップ感度の期待値 > 0",
        ],
        "candidate_slots": {
            "A": "時間足ごとに g = 2, 3, 4, 5 の小さい方から、c2_groups_tech >= g の行が関門を通る"
                 "最初の g。複数の時間足で通れば A の下限が大きい方",
            "B": "F5・F6・F7 で「支持」になった因子のうち lo_a が最大の 1 つ。成立行が関門を通る時だけ "
                 "(通らなければ空。次点に進まない)",
            "C": "(時間足, 種類) のセルのうち関門を通り、かつ F1 が測定可能なら FairBaseline.lo_a > 0 "
                 "のもので、期待値の A の下限が最大の 1 つ。LEGACY_VOTE は対象外",
        },
        "max_candidates": S.MAX_CANDIDATES,
        "validation_verdict": {
            "rows_ja": "候補だけ・VALIDATION の主要行",
            "rules_ja": ["n < 30: 件数不足", "A・B の下限が両方 > 0: 検証期間でも正",
                         "期待値 > 0: 向きは同じ・未確定", "それ以外: 再現せず"],
            "note_ja": "検証を通っても採用ではない。検証は 1 回",
        },
        "lockbox": "第 2 周では開けない",
        "gates": [{"gate_id": g, "column": c, "op": o, "value": v, "name_ja": n}
                  for g, c, o, v, n in _GATES],
        "concentration_share": S.CONC_SHARE,
    })


def cost_json() -> str:
    data = json.loads(cost_table_json())
    data.update(swap_modelled=False, swap_sens_pips_per_night=SWAP_SENS_PIPS_PER_NIGHT)
    return _dump(data)


def _event_coverage_json() -> str:
    owner = ROOT / "owner_inputs"
    coverage = json.loads((owner / "event_coverage.json").read_text(encoding="utf-8"))
    hashes = {d["file"]: hashlib.sha256((owner / d["file"]).read_bytes()).hexdigest()
              for d in coverage["declarations"] if (owner / d["file"]).exists()}
    return _dump({"coverage": coverage, "files_sha256": hashes})


def prereg_files() -> dict[str, str]:
    return {
        "profiles_c2.json": profiles_json(),
        "exits_c2.json": exits_json(),
        "cost_c2.json": cost_json(),
        "analysis_plan_c2.json": analysis_plan_json(),
        "event_coverage_c2.json": _event_coverage_json(),
        "params_c2.json": params_json(),
        "registry_c2.json": registry_c2_json(),
    }


def prereg_hash(directory: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(Path(directory).glob("*.json"), key=lambda x: x.name):
        h.update((p.name + "\n").encode())
        h.update(p.read_bytes())
    return h.hexdigest()


def check_prereg(directory: Path) -> list[str]:
    bad = []
    for name, text in prereg_files().items():
        p = Path(directory) / name
        if not p.exists() or p.read_bytes() != text.encode("utf-8"):
            bad.append(name)
    return bad
