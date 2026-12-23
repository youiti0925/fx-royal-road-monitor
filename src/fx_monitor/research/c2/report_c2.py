"""第 2 周の日本語の報告 (CYCLE2_PLAN 3.8)。同じ入力なら同じ文字列。時刻や所要時間は入れない。

勝率を出す行には必ず損益分岐の勝率・純期待値・件数・区間を並べる。
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping, Sequence

from fx_monitor.research.c2 import stats_c2 as S
from fx_monitor.research.c2.analysis_c2 import (
    FAMILY_IDS,
    LEGACY,
    SHORT_N,
    UNMEASURABLE,
    candidates_sha256,
    read_log,
)
from fx_monitor.research.c2.gate_effect import GATES
from fx_monitor.research.c2.profiles import P_H1, P_M5, PROFILES, Profile
from fx_monitor.research.c2.provenance import Provenance, load_run, provenance_line
from fx_monitor.research.costs import COST_AUTO

_DASH = "—"
_MINUS = "−"
_ORDER: tuple[Profile, ...] = (P_H1, P_M5)
_DIR_NAME = {"P_H1": "p_h1", "P_M5": "p_m5"}
_PROVISIONAL = "※ 暫定の数字です（yfinance、bid/ask なし、コストは仮定、イベント表は owner 未確認）。"
_STAT_HEAD = ("件数", "勝率（95%幅）", "損益分岐", "純期待値(R)", "区間 A", "区間 B", "注")
_FAMILY_JA = {
    "F1": "トリガは公平なランダム基準より良いか", "F2": "本物はプラセボより良いか",
    "F3": "確認・リテストに価値があるか", "F4": "重なりの数が増えると良くなるか",
    "F5": "上位足の向きにそろうと良くなるか", "F6": "区分 S の発表の近さ・後の局面で変わるか",
    "F7": "因子ごとの成立 − 不成立（向きで層別）", "F8": "時間帯で変わるか"}


def _f(v: float | None, digits: int = 3, signed: bool = True) -> str:
    if v is None:
        return _DASH
    s = f"{v:+.{digits}f}" if signed else f"{v:.{digits}f}"
    return s.replace("-", _MINUS)


def _pct(v: float | None) -> str:
    return _DASH if v is None else f"{v * 100:.1f}%"


def _range(lo: float | None, hi: float | None) -> str:
    return _DASH if lo is None or hi is None else f"{_f(lo)} 〜 {_f(hi)}"


def _utc(t: int, fmt: str = "%Y-%m-%d %H:%MZ") -> str:
    return datetime.fromtimestamp(t, tz=timezone.utc).strftime(fmt)


def _table(header: Sequence[str], rows: Sequence[Sequence[object]]) -> list[str]:
    if not rows:
        return ["（該当する行はありません）", ""]
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(x).replace("|", "/") for x in r) + " |" for r in rows]
    out.append("")
    return out


def _warning(w: Mapping, profile: Profile) -> str:
    bucket = str(w["bucket"])
    if w["axis"] == "session":
        unit, label = "時間帯", bucket
    else:
        scheme = profile.block_a if w["axis"] == "block_a" else profile.block_b
        unit = {"month": "月", "week": "週", "day": "日"}[scheme]
        label = (f"{bucket[:4]}-{bucket[4:]}" if scheme == "month"
                 else _utc(int(bucket), "%Y-%m-%d"))
    what = "合計" if w["kind"] == "PNL" else "件数"
    return f"⚠ 1 つの{unit}（{label}）が{what}の {w['share'] * 100:.0f}% を占める"


def _stat(c: Mapping, profile: Profile) -> list[str]:
    if c["flag"] == "INSUFFICIENT":
        return [str(c["n"])] + [SHORT_N] * 5 + [""]
    notes = ["参考"] if c["flag"] == "REF" else []
    notes += [_warning(w, profile) for w in c.get("warnings", ())]
    return [str(c["n"]), f"{_pct(c['win_rate'])}（{_pct(c['win_lo'])} 〜 {_pct(c['win_hi'])}）",
            _pct(c["breakeven"]), _f(c["exp_r"]), _range(c["lo_a"], c["hi_a"]),
            _range(c["lo_b"], c["hi_b"]), "。".join(notes)]


def _bh(v: bool | None) -> str:
    return _DASH if v is None else ("通過" if v else "不通過")


def _p(v: float | None) -> str:
    return _DASH if v is None else f"{v:.4f}"


def _mde_line(fam: Mapping) -> str:
    mde = fam["mde"]
    head = f"検定の数 {fam['m']}、支持 {fam['n_supported']}。"
    if mde is None:
        return head + "区間のある検定が無いので、見つけられる差の大きさは出せません。"
    return (head + f"この族は、差が {mde['mde_median']:.3f}R 以上ないと見つけられない（中央値。最小でも "
            f"{mde['mde_min']:.3f}R。α = {S.FDR_Q}/{mde['m']}、検出力 {S.POWER}）。")


def _pair_table(rows: Sequence[Mapping], profile: Profile, key_head, key, a: str, b: str,
                extra_head=(), extra=lambda r: []) -> list[str]:
    """成立側と不成立側を 2 行に分け、差は 1 行目に置く。"""
    head = tuple(key_head) + ("側",) + _STAT_HEAD + ("差(R)", "差の区間 A", "差の区間 B", "p", "BH",
                                                     "結論") + tuple(extra_head)
    out = []
    for r in rows:
        out.append(key(r) + [a] + _stat(r["cell1"], profile)
                   + [_f(r["diff"]), _range(r["lo_a"], r["hi_a"]), _range(r["lo_b"], r["hi_b"]),
                      _p(r["p"]), _bh(r["bh"]), r["verdict"]] + extra(r))
        out.append(key(r) + [b] + _stat(r["cell0"], profile) + [""] * (6 + len(extra_head)))
    return _table(head, out)


_LIFT_HEAD = ("LONG の差", "SHORT の差", "符号一致", "片側のみ", "不明の率", "プラセボの差")


def _lift_extra(r: Mapping) -> list[str]:
    if "lift_long" not in r:
        return [_DASH] * len(_LIFT_HEAD)
    flag = {None: _DASH, 1: "はい", 0: "いいえ"}
    return [_f(r["lift_long"]), _f(r["lift_short"]), flag[r["sign_agree"]],
            flag[r["single_side"]], _pct(r["none_rate"]), _f(r["placebo_diff"])]


def _funnel_section(s: Mapping) -> list[str]:
    head = ("時間足", "トリガ", "本物/プラセボ", "全トリガ", "重複", "NO_ENTRY", "評価不能", "NO_DATA",
            "損益確定", "保有中の重なり", "主要行")
    keys = ("tf", "kind", "source", "total", "dup", "no_entry", "unevaluable", "no_data",
            "closed", "overlap", "main")
    return ["### 件数の流れ（主軸の出口。行は消していません）", ""] + _table(
        head, [[r[k] for k in keys] for r in s["funnel"]])


def _cells_section(s: Mapping, profile: Profile) -> list[str]:
    swap = profile.profile_id == "P_H1"
    head = ("時間足", "トリガ") + _STAT_HEAD + ("コスト 2 倍の期待値",) + (
        ("スワップ感度の期待値",) if swap else ()) + ("評価不能の率",)
    rate = {(u["tf"], u["kind"]): u["rate"] for u in s["uneval_rate"]}
    rows = []
    for e in s["cells"]:
        c = e["cell"]
        row = [e["tf"], e["kind"]] + _stat(c, profile) + [_f(c["exp_r_x2"])]
        if swap:
            row.append(_f(c["exp_r_swap"]))
        rows.append(row + [_pct(rate.get((e["tf"], e["kind"])))])
    every = [[b["tf"], b["exit_id"], b["n_real"], _f(b["real_exp_r"])] for b in s["all_bars"]]
    return ([f"### 種類ごとの成績（本物・主要行・{profile.primary_exit}・コスト 1 倍）", ""]
            + _table(head, rows)
            + ["全部の足で両方向に入った時（参考）:", ""]
            + _table(("時間足", "出口", "件数", "純期待値(R)"), every))


def _f1_section(s: Mapping) -> list[str]:
    rows = []
    for r in s["F1"]["rows"]:
        rows.append([r["tf"], r["kind"], r["exit_id"], r["n_real"],
                     f"{r['pool_min']}/{_f(r['pool_median'], 0, False)}/{r['pool_max']}",
                     r["n_unmatched"], _f(r["real_exp_r"]), _f(r["base_exp_r"]), _f(r["diff"]),
                     _range(r["lo_a"], r["hi_a"]), _range(r["lo_b"], r["hi_b"]), _p(r["p"]),
                     _bh(r["bh"]), r["verdict"]])
    return ["勝率と損益分岐は「種類ごとの成績」の表を見てください。p は片側です（2,000 seed）。", ""] + _table(
        ("時間足", "トリガ", "出口", "件数", "候補の数（最小/中央/最大）", "候補 0 の行", "本物の期待値",
         "基準の期待値", "差", "差の区間 A", "差の区間 B", "p", "BH", "結論"), rows)


def _f4_section(s: Mapping, profile: Profile) -> list[str]:
    out = []
    for r in s["F4"]["rows"]:
        above = {None: _DASH, 1: "はい", 0: "いいえ"}[r["lo_above_placebo"]]
        out += [f"{r['tf']}: 傾き {_f(r['slope'])}（区間 A {_range(r['lo_a'], r['hi_a'])}、p "
                f"{_p(r['p'])}、BH {_bh(r['bh'])}、件数 {r['n']}、{r['verdict']}）。プラセボ側の傾き "
                f"{_f(r['slope_placebo'])}（件数 {r['n_placebo']}、検定しない）。本物の傾きの下限が"
                f"プラセボの傾きより上: {above}。", ""]
        out += _table(("重なりの数",) + _STAT_HEAD,
                      [[t["g"]] + _stat(t["cell"], profile) for t in r["table"]])
    return out


def _families(s: Mapping, profile: Profile) -> list[str]:
    out: list[str] = []
    for fid in FAMILY_IDS:
        fam = s[fid]
        out += [f"### {fid}: {_FAMILY_JA[fid]}", "", _mde_line(fam), ""]
        if fid == "F1":
            out += _f1_section(s)
        elif fid == "F2":
            out += _pair_table(fam["rows"], profile, ("時間足", "トリガ"),
                               lambda r: [r["tf"], r["kind"]], "本物", "プラセボ")
        elif fid == "F3":
            out += _pair_table(fam["rows"], profile, ("時間足", "組"),
                               lambda r: [r["tf"], r["label"]], "前者", "後者")
        elif fid == "F4":
            out += _f4_section(s, profile)
        elif fid == "F5":
            slopes = "、".join(f"{tf}: {_f(v['slope'])}" for tf, v in fam["slope_c_htf2_n"].items())
            out += [f"上位足の一致本数の傾き（表示だけ）: {slopes}。f_htf2_none は負が期待の向きですが、"
                    "事前の決まりは「差が正」なので支持にはなりません。", ""]
            out += _pair_table(fam["rows"], profile, ("時間足", "列"),
                               lambda r: [r["tf"], r["col"]], "成立", "不成立", _LIFT_HEAD,
                               _lift_extra)
        elif fid == "F6":
            share = "、".join(f"{tf}: {_pct(v)}" for tf, v in fam["covered_share"].items())
            out += [f"申告の範囲内の行の割合: {share}。範囲内の行だけで比べます。", ""]
            out += _pair_table(fam["rows"], profile, ("時間足", "比べ方"),
                               lambda r: [r["tf"], r["label"]], "成立", "不成立（CLEAR）",
                               _LIFT_HEAD, _lift_extra)
        elif fid == "F7":
            out += ["区間 A の下限の降順です。f_ev_* の第 1 周の列は、区分 S の発表だけを見ています"
                    "（A・B の区分は申告が無いので入っていません）。", ""]
            out += _pair_table(fam["rows"], profile, ("因子", "列", "時間足"),
                               lambda r: [r["name_ja"], r["col"], r["tf"]], "成立", "不成立",
                               _LIFT_HEAD, _lift_extra)
        else:
            out += _pair_table(fam["rows"], profile, ("時間足", "時間帯"),
                               lambda r: [r["tf"], r["session"]], "その時間帯", "それ以外")
    return out


def _gate_rows(tf: str, gates: Sequence[Mapping]) -> list[list[object]]:
    names = {g[0]: g[4] for g in GATES}
    out = []
    for g in gates:
        interval = (SHORT_N if g["n_skipped"] < S.MIN_CELL else _range(g["lo_a"], g["hi_a"]))
        out.append([tf, names[g["gate_id"]], g["n_total"], g["n_unknown"], g["n_skipped"],
                    g["protected_n"], _f(g["protected_r"], 1, False), g["cost_n"],
                    _f(g["cost_r"], 1, False), _f(g["net_r"], 1), _f(g["exp_all"]),
                    _f(g["exp_kept"]), g["kept_n"], interval])
    return out


_GATE_HEAD = ("時間足", "関門", "全行", "不明", "見送り", "防いだ数", "防いだR", "逃した数", "逃したR",
              "差引R", "全行の期待値", "残りの期待値", "残りの件数", "見送った行の区間 A")


def _exploratory(s: Mapping, profile: Profile) -> list[str]:
    x = s["exploratory"]
    out = ["この節は p 値を付けない探索です。候補にはしません。偶然に良く見える行が混ざります。", "",
           "#### 出口ごと（本物・主要行・全種類。LEGACY_VOTE を除く）", ""]
    out += _table(("時間足", "出口") + _STAT_HEAD,
                  [[r["tf"], r["exit_id"]] + _stat(r["cell"], profile) for r in x["exits"]])
    out += ["#### コスト 0・1 倍・2 倍の純期待値(R)", ""]
    pivot: dict[tuple, dict] = {}
    for r in x["costs"]:
        pivot.setdefault((r["tf"], r["kind"], r["exit_id"]), {})[r["cost_tag"]] = r
    out += _table(("時間足", "トリガ", "出口", "件数（1 倍）", "コスト 0", "コスト 1 倍", "コスト 2 倍"),
                  [list(k) + [v["x1"]["n"]] + [_f(v[t]["exp_r"]) for t in ("zero", "x1", "x2")]
                   for k, v in pivot.items()])
    out += ["#### UTC の時ごと", ""]
    out += _table(("時間足", "UTC の時") + _STAT_HEAD,
                  [[r["tf"], r["hour"]] + _stat(r["cell"], profile) for r in x["hours"]])
    out += ["#### 旧アプリの仮説 R6（NY の時間は弱いか）・R8（保有時間の違い）", ""]
    out += _table(("時間足", "NY の件数", "NY 以外の件数", "NY − NY 以外(R)", "区間 A"),
                  [[r["tf"], r["n1"], r["n0"], _f(r["diff"]), _range(r["lo_a"], r["hi_a"])]
                   for r in x["R6"]])
    out += _table(("時間足", "利確の件数", "利確の平均本数", "利確の中央値", "損切りの件数",
                   "損切りの平均本数", "損切りの中央値"),
                  [[r["tf"]] + [v for k in ("TARGET", "STOP")
                                for v in (r[k]["n"], _f(r[k]["mean_bars"], 1, False),
                                          _f(r[k]["median_bars"], 1, False))]
                   for r in x["R8"]])
    return out


def _profile_section(s: Mapping, prov_line: str, profile: Profile) -> list[str]:
    out = [prov_line, ""] + _funnel_section(s) + _cells_section(s, profile)
    if profile.profile_id == "P_H1":
        out += ["X_H30_30 と X_HA10_20 は表では 72 本ですが、トリガの期限が 48 本なので実際の保有は"
                "最大 48 本です。", ""]
    out += _families(s, profile)
    out += ["### 関門の効果（行は消していません。「見送っていたら」の損益）", ""]
    out += _table(_GATE_HEAD, [row for tf, g in s["gates"].items() for row in _gate_rows(tf, g)])
    out += ["### 主要行全体の偏り", ""]
    lines = [f"- {tf}: " + ("。".join(_warning(w, profile) for w in ws) or "警告なし")
             for tf, ws in s["concentration"].items()]
    out += lines + ["", "### 探索", ""] + _exploratory(s, profile)
    out += ["斜め線の成績は、プラセボの線との差（F2）と合わせて読んでください（合成データのランダム"
            "ウォークで、線のトリガは 3 標準誤差の中ですが端に近い値が出ています）。", ""]
    return out


def _load_state(state_root: Path, profile: Profile) -> dict | None:
    base = Path(state_root) / _DIR_NAME[profile.profile_id]
    disc = base / "discovery"
    if not (disc / "summary.json").exists():
        return None
    manifest = load_run(disc, profile_id=profile.profile_id, split="DISCOVERY")
    summary = json.loads((disc / "summary.json").read_text(encoding="utf-8"))
    candidates = json.loads((disc / "candidates.json").read_text(encoding="utf-8"))["candidates"]
    validation = None
    if (base / "validation" / "summary.json").exists():
        load_run(base / "validation", profile_id=profile.profile_id, split="VALIDATION")
        validation = json.loads((base / "validation" / "summary.json").read_text(encoding="utf-8"))
    d = dict(manifest["_provenance"])
    d["inputs"] = tuple(tuple(x) for x in d["inputs"])
    return {"manifest": manifest, "summary": summary, "candidates": candidates,
            "validation": validation, "log": read_log(base), "prov": Provenance(**d)}


def _conclusion(states: Mapping[str, dict | None]) -> list[str]:
    n_cand, verdicts, supported = [], [], []
    for p in _ORDER:
        st = states[p.profile_id]
        if st is None:
            n_cand.append(f"{p.profile_id}: 表がありません")
            continue
        n_cand.append(f"{p.profile_id}: {len(st['candidates'])} 件")
        total = sum(st["summary"][f]["n_supported"] for f in FAMILY_IDS)
        supported.append(f"{p.profile_id}: {total} 件")
        if st["validation"]:
            verdicts += [f"{p.profile_id} の枠 {r['candidate']['slot']} は「{r['verdict']}」"
                         for r in st["validation"]["results"]]
        elif st["candidates"]:
            verdicts.append(f"{p.profile_id} は未実施")
    return [
        f"- 候補の数: {'、'.join(n_cand)}。",
        "- 検証の結果: " + ("、".join(verdicts) if verdicts else "候補がないので検証期間は開けていません") + "。",
        f"- 言えること・言えないこと: 発見期間の検定で支持になった数は {'、'.join(supported) or 'なし'}。"
        "支持や検証の結果があっても規則の採用ではありません。支持が無いことは「効かない」の証明ではありません。",
    ]


def _changes(states: Mapping[str, dict | None]) -> list[str]:
    share = []
    for p in _ORDER:
        st = states[p.profile_id]
        if st is not None:
            share.append(f"{p.profile_id} は {_pct(st['summary']['coverage']['share_of_trigger_rows'])}")
    return [
        "- 経済イベント（ファンダ）の因子が、不明ではなく実際の値になりました（申告の範囲内の行の割合: "
        f"{'、'.join(share) or _DASH}）。ただし区分 S だけで、owner 未確認です。",
        "- 斜めの線・チャネル・型が「入る場所」になりました。",
        "- 1 時間足では、下げと上げの両方がある約 2 年 9 か月のデータを使いました（今回見たのはその一部です）。",
        "- ランダム基準を公平にしました（外すのは比べる相手のトリガの近くだけ、2,000 seed）。",
        "- 候補の関門を厳しくしました（2 種類の区間の下限、偏り、コスト 2 倍、スワップの感度）。",
        "- 旧アプリの 4 指標の多数決を、コスト込みで測り直しました。",
        "",
        "変わっていない点: データは yfinance、価格は約 1.2 pips 刻み、bid/ask なし、コストは仮定、"
        "1 分足（M1）なし。",
    ]


def _data_section(states: Mapping[str, dict | None]) -> list[str]:
    rows = []
    for p in _ORDER:
        st = states[p.profile_id]
        bars = _DASH
        if st is not None:
            bars = "、".join(f"{k} {v:,} 本" for k, v in st["manifest"]["n_bars"].items())
        lock = (f"{_utc(p.t_lockbox_start)} 〜（未開封）" if p.t_lockbox_start else "なし")
        rows.append([p.profile_id, "・".join(p.trigger_tfs), "・".join(p.htf_tfs),
                     f"{_utc(p.t_discovery_start)} 〜", f"{_utc(p.t_validation_start)} 〜", lock,
                     _utc(p.t_data_end), bars, p.primary_exit])
    c = COST_AUTO
    out = _table(("設定", "トリガの足", "上位足", "発見期間", "検証期間", "LOCKBOX", "データの終わり",
                  "発見期間の表で読んだ足", "主軸の出口"), rows)
    out += ["コストの前提（仮定。実測ではありません）:", ""]
    out += _table(("項目", "pips"), [
        ["スプレッド（昼）", c.spread_day_pips], ["スプレッド（夜）", c.spread_night_pips],
        ["スプレッド（ロールオーバー）", c.spread_rollover_pips], ["ENTRY の滑り", c.slip_entry_pips],
        ["損切りの滑り", c.slip_stop_pips]])
    out += [
        "モデルに入っていないもの:",
        "",
        "1. **スワップ（ロールオーバーの金利）は入っていない。** P_H1 の保有は最大 48〜72 本で、NY 17:00 を"
        "またぐ。スワップは向きで符号が逆になり、水曜は 3 日分になる。金額は業者と時期で変わるので、"
        "仮定の数字を置かない。",
        "2. その代わりに感度を 1 つだけ出す: 各取引の nights_held（ENTRY から決済までにまたいだ NY 17:00 の"
        "回数）× 0.5 pips を、向きに関係なく差し引いた期待値（悲観側）。これはモデルではなく「1 泊 0.5 pips "
        "取られたとしたら」の目安。",
        "3. ロールオーバー時刻のスプレッド拡大は 2.5 pips で入っている（その時刻に決済した場合だけ）。",
        "4. bid/ask の実測なし、約定拒否なし、週明けの窓は WEEKEND 扱いのまま。",
        "",
        "イベント表: owner 未確認。使うのは区分 S（雇用統計・米 CPI・FOMC・ECB）だけです。",
    ]
    for p in _ORDER:
        st = states[p.profile_id]
        if st is None:
            continue
        cov = st["manifest"]["coverage"]
        checked = "owner 確認あり" if cov["owner_verified"] else "owner 未確認"
        out.append(f"- {p.profile_id}: 読み込んだ発表 {cov['n_events']} 件（{checked}。無いファイル: "
                   f"{'、'.join(cov['missing_files']) or 'なし'}）。")
    return out


def _honesty(states: Mapping[str, dict | None]) -> list[str]:
    out = [
        "- 見た期間: P_H1 の発見期間（2024-09 〜 2026-01）と P_M5 の発見期間（2026-10 〜 11）。",
        "- 見ていない期間: 候補が無い設定の検証期間。P_H1 の LOCKBOX（最後の 24 週）は**未開封**で、"
        "読む経路もありません。",
        "- ただし LOCKBOX の暦の期間（2026-07-05 〜）は、第 1 周で見た 5 分足の期間を含みます。P_M5 の結果は"
        " P_H1 の候補選びに使っていません。",
        "- P_M5 の発見期間は第 1 周で見た 8 週間（下げ 1 本）の**再利用**です。新しい確認になるのは検証期間"
        "だけです。",
    ]
    for p in _ORDER:
        st = states[p.profile_id]
        if st is None:
            continue
        s = st["summary"]
        rows = [r for f in FAMILY_IDS for r in s[f]["rows"]]
        unmeasurable = sum(1 for r in rows if r["verdict"] == UNMEASURABLE)
        short = sum(1 for e in s["cells"] if e["cell"]["flag"] == "INSUFFICIENT")
        short_tests = sum(1 for r in rows if r["verdict"] == SHORT_N)
        out.append(f"- {p.profile_id}: 検定の総数 {sum(s[f]['m'] for f in FAMILY_IDS)}、測定不能 "
                   f"{unmeasurable}、件数不足の検定 {short_tests}、件数不足の種類別セル {short}。"
                   "MDE は各族の見出しの下に書いています。")
    return out


def _legacy(states: Mapping[str, dict | None]) -> list[str]:
    out = ["旧アプリの方法（4 指標の多数決が立ち上がった足）の測り直しです。**件数が少ない**ので、"
           "判断の材料にはしません。採用の候補にもしません。X_HA20_30 は P_H1 だけの出口で、コスト 1 倍だけ"
           "計算しています。", ""]
    for p in _ORDER:
        st = states[p.profile_id]
        if st is None:
            continue
        x = st["summary"]["exploratory"]
        out += [f"### {p.profile_id}", ""]
        out += _table(("時間足", "出口", "コスト") + _STAT_HEAD,
                      [[r["tf"], r["exit_id"], {"zero": "0", "x1": "1 倍", "x2": "2 倍"}[r["cost_tag"]]]
                       + _stat(r["cell"], p) for r in x["legacy_vote"]])
        out += [f"{LEGACY} の行だけの関門の効果:", ""]
        out += _table(_GATE_HEAD, [row for tf, g in x["legacy_gates"].items()
                                   for row in _gate_rows(tf, g)])
    return out


def _candidates(states: Mapping[str, dict | None]) -> list[str]:
    out = ["規則（人は選びません。プロファイルごとに最大 3）: 枠 A は重なりの数、枠 B は支持になった因子のうち"
           "区間 A の下限が最大の 1 つ、枠 C は種類ごとのセル。関門は全部必要: 件数 100 以上、区間 A と B の"
           "下限がどちらも 0 より上、区間 A の塊の損益の偏りの警告なし、コスト 2 倍でも正、P_H1 はスワップ"
           "感度でも正。", ""]
    for p in _ORDER:
        st = states[p.profile_id]
        out += [f"### {p.profile_id}", ""]
        if st is None:
            out += ["発見期間の表がありません。", ""]
            continue
        if not st["candidates"]:
            out += ["候補なし。検証期間は開けていない。", ""]
            continue
        head = ("枠", "条件", "出口") + _STAT_HEAD + ("コスト 2 倍", "スワップ感度")
        out += ["発見期間の値（関門の各条件）:", ""]
        out += _table(head, [[c["slot"], c["desc_ja"], c["exit_id"]] + _stat(c["discovery"], p)
                             + [_f(c["discovery"]["exp_r_x2"]), _f(c["discovery"]["exp_r_swap"])]
                             for c in st["candidates"]])
        v = st["validation"]
        if v is None:
            out += ["検証は未実施です。", ""]
            continue
        out += ["検証期間の結果:", ""]
        out += _table(("枠", "条件") + _STAT_HEAD + ("判定",),
                      [[r["candidate"]["slot"], r["candidate"]["desc_ja"]] + _stat(r["cell"], p)
                       + [r["verdict"]] for r in v["results"]])
        runs = [r for r in st["log"] if r["result"] == "RUN"]
        out += [f"検証の記録: {len(runs)} 回。検証を通っても採用ではありません。"
                + ("P_H1 は LOCKBOX が残っています。" if p.profile_id == "P_H1"
                   else "P_M5 の発見期間は第 1 周で見た期間です。"), ""]
        if len(runs) >= 2:
            out += ["**警告: 検証期間を 2 回以上使っています。やり直した結果は弱い証拠です。**", ""]
        if runs and runs[-1]["candidates_sha256"] != candidates_sha256(st["candidates"]):
            out += ["**警告: 検証の時の候補と、今の候補が違います。**", ""]
    return out


def render_report_c2(state_root: Path = Path("research_state/c2")) -> str:
    states = {pid: _load_state(Path(state_root), p) for pid, p in PROFILES.items()}
    if all(v is None for v in states.values()):
        raise FileNotFoundError("発見期間の集計がありません")

    def section(title: str, body: Sequence[str]) -> list[str]:
        return [f"## {title}", _PROVISIONAL, ""] + list(body) + [""]

    out = ["# 第 2 周の研究報告（暫定）", ""]
    out += section("0. 結論", _conclusion(states))
    out += section("1. 第 1 周からの変化", _changes(states))
    out += section("2. データと前提", _data_section(states))
    out += section("3. 正直ブロック", _honesty(states))
    for n, p in zip((4, 5), _ORDER):
        st = states[p.profile_id]
        body = (["発見期間の表がありません。"] if st is None else
                _profile_section(st["summary"], provenance_line(st["prov"]), p))
        out += section(f"{n}. プロファイル {p.profile_id}", body)
    out += section("6. 旧アプリの多数決（LEGACY_VOTE）", _legacy(states))
    out += section("7. 候補と検証", _candidates(states))
    out += section("8. 次に必要なもの", [
        "owner さんにお願いしたいこと:",
        "",
        "- 経済イベント表の確認（時刻が未確認の行を含みます）。",
        "- bid/ask のあるデータ（実際のスプレッド）。",
        "- 1 分足（M1）。同じ足の中の損切りと利確の順番を知るためです。"])
    return "\n".join(out).rstrip() + "\n"
