"""日本語の報告 (計画 4.6)。同じ入力なら同じ文字列。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Mapping, Sequence

from fx_monitor.research.analysis import SHORT_N, SUPPORT, UNMEASURABLE
from fx_monitor.research.exits import PRIMARY_EXIT
from fx_monitor.research.stats import MIN_CELL

FORBIDDEN_WORDS: tuple[str, ...] = ("確認済み", "保証")
PROVISIONAL_LINE: str = ("※ この節の数字はすべて暫定です（データ: yfinance の 5 分足 約 12 週、"
                         "価格 約 1.2 pips 刻み、スプレッドは仮定）。")
_MINUS = "−"
_DASH = "—"


def _f(v: float | None, digits: int = 3, signed: bool = False) -> str:
    if v is None:
        return _DASH
    s = f"{v:+.{digits}f}" if signed else f"{v:.{digits}f}"
    return s.replace("-", _MINUS)


def _pct(v: float | None) -> str:
    return _DASH if v is None else f"{v * 100:.1f}%"


def _range(lo: float | None, hi: float | None) -> str:
    return _DASH if lo is None or hi is None else f"{_f(lo, signed=True)} 〜 {_f(hi, signed=True)}"


def _yen(v: float) -> str:
    n = round(v)
    return f"{'+' if n >= 0 else _MINUS}{abs(n):,} 円"


def yen_example(exp_r: float | None, lo: float | None, hi: float | None, *, n_trades: int = 100,
                account_jpy: int = 100_000, risk_pct: float = 0.5) -> str:
    if exp_r is None:
        return "計算できません（件数不足）"
    unit = account_jpy * risk_pct / 100 * n_trades
    text = _yen(exp_r * unit)
    if lo is None or hi is None:
        return text + "（ぶれ幅は計算できません）"
    return f"{text}（{_yen(lo * unit)} 〜 {_yen(hi * unit)}）"


def _table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> list[str]:
    if not rows:
        return ["（該当する行はありません）", ""]
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(x).replace("|", "/") for x in r) + " |" for r in rows]
    out.append("")
    return out


# 勝率を出す時はこの 4 列を一緒に出す
_STAT_HEAD = ("件数", "勝率（95%幅）", "損益分岐", "期待値(R)（週の幅）")


def _stat(c: Mapping) -> list[str]:
    if c["flag"] == "INSUFFICIENT":
        return [str(c["n"]), SHORT_N, SHORT_N, SHORT_N]
    return [str(c["n"]),
            f"{_pct(c['win_rate'])}（{_pct(c['win_lo'])} 〜 {_pct(c['win_hi'])}）",
            _pct(c["breakeven"]),
            f"{_f(c['exp_r'], signed=True)}（{_range(c['exp_r_lo_w'], c['exp_r_hi_w'])}）"]


def _note(*cells: Mapping) -> str:
    return "参考" if any(c["flag"] == "REF" for c in cells) else ""


def _bh(v: bool | None) -> str:
    return _DASH if v is None else ("通過" if v else "不通過")


def _p(v: float | None) -> str:
    return _DASH if v is None else f"{v:.3f}"


def _section(title: str, body: Sequence[str]) -> list[str]:
    return [f"## {title}", PROVISIONAL_LINE, ""] + list(body) + [""]


def _verdicts(results: Sequence[Mapping]) -> str:
    """仮説 1 つの 1 行の結論。"""
    count = {v: sum(1 for r in results if r["verdict"] == v)
             for v in (SUPPORT, "不支持", SHORT_N, UNMEASURABLE)}
    if count[SUPPORT]:
        head = "発見期間では支持あり"
    elif count["不支持"]:
        head = "不支持（見つからなかった）"
    elif count[SHORT_N]:
        head = SHORT_N
    else:
        head = UNMEASURABLE
    detail = "、".join(f"{k} {v}" for k, v in count.items() if v)
    reverse = sum(1 for r in results if r["bh"] and r["verdict"] != SUPPORT
                  and (r.get("diff_exp_r", r.get("diff", r.get("slope"))) or 0) < 0)
    if reverse:
        detail += f"。うち {reverse} 件は BH を通ったが向きが逆（仮説と反対に悪い）"
    return f"{head}（{detail}）"


def _sec0(s: Mapping, m: Mapping) -> list[str]:
    q5, q1 = m["quality"]["m5"], m["quality"]["h1"]
    out = [
        "### なぜ暫定なのか",
        "- 期間が約 12 週しかありません（発見 8 週、検証 3 週と 2 日）。",
        "- 価格が約 1.2 pips 刻みで、bid/ask がありません。スプレッドと滑りは仮定です。",
        "- 1 分足がないので、同じ 5 分足の中に損切りと利確の両方があれば損切りとして数えます。",
        "- 損切り幅か利確幅が 5 pips 未満の取引は評価不能です。",
        "",
        "### データの欠点",
        "（下の実測値は、この区分で読み込んだ足だけのものです）",
        f"- 5 分足 {int(q5['n']):,} 本: 高値=安値 {_pct(q5['share_h_eq_l'])}、ヒゲなし "
        f"{_pct(q5['share_wickless'])}、値幅の中央値 {q5['median_range_pips']:.2f} pips、刻みの中央値 "
        f"{q5['tick_pips_median']:.2f} pips、30 分を超える欠落 {int(q5['n_gaps_gt_30min'])} 箇所"
        "（週末を含む）。",
        f"- 1 時間足 {int(q1['n']):,} 本: 30 分を超える欠落 {int(q1['n_gaps_gt_30min'])} 箇所"
        "（週末を含む）。",
        "",
        "### 勝率だけでは増えない",
        "勝率 60% でも、勝ち 5 pips・負け 10 pips なら 100 回で −100 pips です。",
        "この報告では勝率の隣に必ず損益分岐の勝率・件数・期待値を書きます。",
        "",
        "### 見つかったこと／見つからなかったこと",
    ]
    labels = (("H1", "トリガはでたらめな ENTRY より良いか"), ("H2", "本物の水準はプラセボより良いか"),
              ("H3", "確認足・続きの足・リテストに価値はあるか"), ("H4", "根拠の重なりで上がるか"),
              ("H5", "因子が成立すると上がるか"), ("H6", "上位足そろいの方向は良いか"),
              ("H7", "重要イベントから離れると良いか"))
    out += [f"- {k}（{ja}）: {_verdicts(s[k]['rows'] if k == 'H5' else s[k])}" for k, ja in labels]
    cal = m["calendar_status"]
    draft = cal != "SOURCED_HISTORY" and "history_events.csv" in m["inputs"]
    fib = "、".join(f"{fam} {v['not_separable']}/{v['n']} 件" for fam, v in s["fib_separable"].items())
    none_cols = "、".join(s["all_none_columns"]) or "なし"
    out += [
        "",
        "### 測れなかったこと",
        "- 5 pips 未満の損切り・利確（X_P2_2・X_P3_3・X_P6_3、5 分足の ATR 系やトリガの損切り系の多く）。",
        "- 同じ足の中で損切りと利確のどちらが先だったか（1 分足が要ります。損切り扱いにしています）。",
        "- イベントの因子と H7: " + ("使えるカレンダーがありません（出典と対象期間の申告がそろった表が"
                                 "必要です）。" if cal != "SOURCED_HISTORY" else "カレンダーの範囲内だけです。"),
        *(["- history_events.csv は読みましたが、対象期間の申告が無いので因子にもスプレッドにも"
           "使っていません。"] if draft else []),
        "- D1 の EMA200、スプレッドの実測、12 週より長い期間での再現。",
        f"- 全部の行が不明（None 率 1.0）の因子: {none_cols}。",
        f"- プラセボと分離できなかったフィボ（トリガの行の数）: {fib}。",
    ]
    return out


def _sec1(s: Mapping) -> list[str]:
    head = ("時間足", "トリガ", "水準", "全トリガ", "重複", "NO_ENTRY", "評価不能", "NO_DATA",
            "損益確定", "保有中の重なり", "主要統計")
    rows = [[r["tf"], r["kind"], r["source"], r["total"], r["dup"], r["no_entry"],
             r["unevaluable"], r["no_data"], r["closed"], r["overlap"], r["main"]]
            for r in s["funnel"]]
    return [f"主軸の出口 {PRIMARY_EXIT}。行は消していません。全トリガ = 重複 + NO_ENTRY + 評価不能 + "
            "NO_DATA + 保有中の重なり + 主要統計 です。", ""] + _table(head, rows)


def _sec2(s: Mapping) -> list[str]:
    weeks = s["weeks_in_split"]
    out = [f"本物の水準・主要統計の行だけです。週の幅は {s['n_weeks']} ブロック、日の幅は約 "
           f"{s['n_days']} ブロックで、粗い幅です。", "",
           f"### 主軸の出口 {PRIMARY_EXIT}（10 pips 対 10 pips、仮定コスト）", ""]
    head = ("時間足", "トリガ") + _STAT_HEAD + ("日の幅", "pips", "PF", "最大連敗", "最大の下げ(R)",
                                           "週あたり", "注")
    rows, yen = [], []
    for c in s["cells"]:
        x = c["exits"][PRIMARY_EXIT]["x1"]
        if x["flag"] == "INSUFFICIENT":
            extra = [SHORT_N] * 6 + [""]
        else:
            extra = [_range(x["exp_r_lo_d"], x["exp_r_hi_d"]), _f(x["exp_pips"], 2, True),
                     _f(x["pf"]), x["max_losing_streak"], _f(x["max_dd_r"]),
                     _f(x["n"] / weeks, 1), _note(x)]
        rows.append([c["tf"], c["kind"]] + _stat(x) + extra)
        yen.append([c["tf"], c["kind"],
                    yen_example(x["exp_r"], x["exp_r_lo_w"], x["exp_r_hi_w"])])
    out += _table(head, rows)
    out += ["### 円の例（100 回・口座 10 万円・1 回の損失 0.5% = 500 円。仮の計算で、利益を約束する"
            "ものではありません）", ""]
    out += _table(("時間足", "トリガ", "100 回の損益（週の幅）"), yen)
    for exit_id, title in (("X_RR1", "X_RR1（トリガの損切り・1:1。評価できた行だけ）"),
                           ("X_P5_5", "X_P5_5（5 pips 対 5 pips。粗い・参考）")):
        rows = []
        for c in s["cells"]:
            x = c["exits"][exit_id]["x1"]
            rows.append([c["tf"], c["kind"]] + _stat(x)
                        + [_pct(c["unevaluable_rate"][exit_id]), _note(x)])
        out += [f"### {title}", ""]
        out += _table(("時間足", "トリガ") + _STAT_HEAD + ("評価不能の率", "注"), rows)
    out += ["### コストの設定ごとの期待値(R)", ""]
    rows = []
    for c in s["cells"]:
        for exit_id in (PRIMARY_EXIT, "X_RR1", "X_P5_5"):
            vals = []
            for tag in ("zero", "x1", "x2"):
                x = c["exits"][exit_id][tag]
                vals.append(SHORT_N if x["exp_r"] is None else _f(x["exp_r"], signed=True))
            rows.append([c["tf"], c["kind"], exit_id, c["exits"][exit_id]["x1"]["n"]] + vals)
    out += _table(("時間足", "トリガ", "出口", "件数(1 倍)", "コスト 0", "コスト 1 倍", "コスト 2 倍"), rows)
    return out


def _sec3(s: Mapping) -> list[str]:
    out = ["### H1: ランダム基準との差（同じ時間帯・同じ方向、200 seed）", ""]
    rows = []
    for r in s["H1"]:
        if r["n"] < MIN_CELL:
            vals = [r["n"], r["n_unmatched"]] + [SHORT_N] * 7 + [_DASH, _DASH, r["verdict"]]
        else:
            vals = [r["n"], r["n_unmatched"], _pct(r["real_win_rate"]), _pct(r["win_rate_mean"]),
                    _pct(r["real"]["breakeven"]), _f(r["real_exp_r"], signed=True),
                    _f(r["exp_r_mean"], signed=True), _range(r["exp_r_lo"], r["exp_r_hi"]),
                    _f(r["diff_exp_r"], signed=True), _p(r["p"]), _bh(r["bh"]), r["verdict"]]
        rows.append([r["tf"], r["kind"]] + vals)
    out += ["件数は、条件の合うでたらめな足が 1 本以上あったトリガだけです。本物・基準の勝率と期待値は"
            "その行で計算します（損益分岐だけは主要統計の全行）。", ""]
    out += _table(("時間足", "トリガ", "件数", "比べられない件数", "本物の勝率", "基準の勝率",
                   "損益分岐(本物の全行)",
                   "本物の期待値(R)", "基準の期待値(R)", "基準の seed 間の幅", "差", "p(片側)", "BH", "結論"),
                  rows)
    out += ["### H2: 本物の水準とプラセボ水準（ずらした偽の水準）の差", ""]
    out += _diff_table(s["H2"], "本物", "プラセボ", lambda r: [r["tf"], r["kind"]],
                       ("時間足", "トリガ"))
    out += ["### 全部の足で入った時（両方向。参考）", ""]
    rows = [[b["tf"], b["exit_id"], b["n_matched"], _f(b["exp_r_mean"], signed=True),
             _f(b["exp_pips_mean"], 2, True)] for b in s["all_bars"]]
    out += _table(("時間足", "出口", "件数", "期待値(R)", "pips"), rows)
    return out


def _diff_table(results: Sequence[Mapping], a: str, b: str, key, key_head) -> list[str]:
    head = tuple(key_head)
    for name in (a, b):
        head += tuple(f"{name}: {h}" for h in _STAT_HEAD)
    head += ("差(R)", "差の幅", "p", "BH", "結論", "注")
    rows = []
    for r in results:
        rows.append(key(r) + _stat(r["cell1"]) + _stat(r["cell0"])
                    + [_f(r["diff"], signed=True), _range(r["lo"], r["hi"]), _p(r["p"]),
                       _bh(r["bh"]), r["verdict"], _note(r["cell1"], r["cell0"])])
    return _table(head, rows)


def _sec4(s: Mapping) -> list[str]:
    out = ["確認足（T3 と B1）、続きの足（T2 と B2）、リテスト（T1 と B2）の期待値の差です。", ""]
    return out + _diff_table(s["H3"], "あり", "なし",
                             lambda r: [r["tf"], f"{r['a']} − {r['b']}"], ("時間足", "比較"))


def _sec5(s: Mapping) -> list[str]:
    out = []
    for r in s["H4"]:
        out += [f"### {r['tf']}", "",
                f"傾き（グループが 1 つ増えるごとの期待値(R)）: {_f(r['slope'], signed=True)}、幅 "
                f"{_range(r['lo'], r['hi'])}、p {_p(r['p'])}、BH {_bh(r['bh'])}、件数 {r['n']}、"
                f"結論: {r['verdict']}。プラセボ水準で数えた傾き（検定しない）: "
                f"{_f(r['placebo']['slope'], signed=True)}", ""]
        for title, table in (("本物の水準 (c_groups_tech)", r["table"]),
                             ("プラセボ水準 (c_groups_placebo)", r["placebo_table"])):
            out += [title, ""]
            out += _table(("グループ数",) + _STAT_HEAD + ("注",),
                          [[t["g"]] + _stat(t["cell"]) + [_note(t["cell"])] for t in table])
    return out


def _factor_table(results: Sequence[Mapping], placebo: bool) -> list[str]:
    head = ("因子", "列", "時間足")
    for name in ("成立", "不成立"):
        head += tuple(f"{name}: {h}" for h in _STAT_HEAD)
    head += ("差(R)", "差の幅", "p", "BH", "結論", "None の率")
    if placebo:
        head += ("プラセボの差(R)",)
    head += ("注",)
    ranked = sorted(results, key=lambda r: (r["diff"] is None, -(r["diff"] or 0.0), r["col"],
                                            r["tf"]))
    rows = []
    for r in ranked:
        row = [r["name_ja"], r["col"], r["tf"]] + _stat(r["cell1"]) + _stat(r["cell0"])
        row += [SHORT_N if r["verdict"] == SHORT_N else _f(r["diff"], signed=True),
                _range(r["lo"], r["hi"]), _p(r["p"]), _bh(r["bh"]), r["verdict"],
                _pct(r["none_rate"])]
        if placebo:
            twin = r.get("placebo")
            row.append(_DASH if twin is None
                       else (SHORT_N if twin["diff"] is None else _f(twin["diff"], signed=True)))
        row.append(_note(r["cell1"], r["cell0"]))
        rows.append(row)
    return _table(head, rows)


def _sec6(s: Mapping) -> list[str]:
    out = [f"H5: 5 種のトリガを合わせ、時間足ごとに比べます。検定の数（件数不足を除く）は "
           f"{s['H5']['n_tests']} 個です。上乗せの大きい順です。p 値は日ブロックで、日をまたぐ相関は"
           "無視しています。", ""]
    out += _factor_table(s["H5"]["rows"], True)
    out += ["### H6: 上位足（H1・H4・D1）の向きがそろっている方向", ""]
    out += _factor_table(s["H6"], False)
    out += ["### H7: 重要イベントから離れている時", ""]
    if all(r["verdict"] == UNMEASURABLE for r in s["H7"]):
        out += ["測定不能（出典と対象期間の申告がそろったイベント表がありません）。", ""]
    else:
        out += _factor_table(s["H7"], False)
    return out


def _sec7(s: Mapping) -> list[str]:
    h8 = s["H8"]
    out = [f"この節は p 値を付けない探索です。比較の数は {h8['n_comparisons']} 個あり、偶然に良く"
           "見える行が混ざります。本物の水準・主要統計の行です。", ""]
    for t in h8["tables"]:
        out += [f"### {t['title']}", ""]
        out += _table(("時間足", "区分") + _STAT_HEAD + ("注",),
                      [[r["tf"], r["label"]] + _stat(r["cell"]) + [_note(r["cell"])]
                       for r in t["rows"]])
    out += ["### 出口の一覧", ""]
    rows = []
    for r in h8["exits"]:
        if not r["computed"]:
            rows.append([r["tf"], r["label"]] + ["評価不能"] * 4 + ["100.0%", "計算しない"])
        else:
            rows.append([r["tf"], r["label"]] + _stat(r["cell"])
                        + [_pct(r["unevaluable_rate"]), _note(r["cell"])])
    out += _table(("時間足", "出口") + _STAT_HEAD + ("評価不能の率", "注"), rows)
    return out


def _disc_cell(d: Mapping) -> list[str]:
    return [str(d["n"]), _pct(d["win_rate"]), _pct(d["breakeven"]),
            f"{_f(d['exp_r'], signed=True)}（{_range(d['exp_r_lo_w'], d['exp_r_hi_w'])}）"]


def _sec8(candidates: Sequence[Mapping] | None) -> list[str]:
    if candidates is None:
        return ["候補ファイルがまだ作られていません。"]
    if not candidates:
        return ["候補なし。事前に決めた基準（件数 100 以上、期待値の週の幅の下限が 0 より大きい、"
                "因子は BH 通過）を満たすものが見つかりませんでした。検証は行いません。"]
    rows = [[c["slot"], c["desc_ja"], c["exit_id"]] + _disc_cell(c["discovery"]) for c in candidates]
    return (["選んだ理由: 事前に決めた機械的な規則（A = 重なりの数、B = 因子、C = トリガ）を満たした"
             "ためです。", ""]
            + _table(("枠", "条件", "出口", "件数", "勝率", "損益分岐", "期待値(R)（週の幅）"), rows))


def _sec9(validation: Mapping | None, log: Sequence[Mapping], candidates_sha: str | None) -> list[str]:
    out: list[str] = []
    runs = len(log)
    if runs >= 2:
        out += [f"**警告: 検証の記録が {runs} 回あります。検証期間は 1 回だけ使う決まりで、"
                "やり直した結果は弱い証拠です。**", ""]
    if validation is None:
        out += ["未実施。"]
    else:
        rows = []
        for r in validation["results"]:
            c = r["cell"]
            rows.append([r["candidate"]["slot"], r["candidate"]["desc_ja"]] + _stat(c)
                        + [SHORT_N if c["exp_r"] is None
                           else _range(c["exp_r_lo_d"], c["exp_r_hi_d"]), r["verdict"], _note(c)])
        out += _table(("枠", "条件") + _STAT_HEAD + ("日の幅", "判定", "注"), rows)
        out += ["検証期間は 3 週と 2 日しかないので、正の結果でも規則には昇格させません。"]
    out += ["", f"検証の記録（validation_log.jsonl）: {runs} 回。"]
    out += [f"- {r.get('run')} 回目: {r.get('reason')}" for r in log]
    if candidates_sha and any(r.get("candidates_sha256") != candidates_sha for r in log):
        out += ["", "**警告: 検証の時の候補ファイルと、今の候補ファイルが違います。**"]
    return out


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def render_report(state_dir: Path) -> str:
    state_dir = Path(state_dir)
    s = _load(state_dir / "discovery" / "summary.json")
    m = _load(state_dir / "discovery" / "manifest.json")
    if s is None or m is None:
        raise FileNotFoundError("発見期間の表と要約がありません")
    cand_path = state_dir / "prereg" / "candidates_c1.json"
    cand_file = _load(cand_path)
    candidates = None if cand_file is None else cand_file["candidates"]
    cand_sha = hashlib.sha256(cand_path.read_bytes()).hexdigest() if cand_path.exists() else None
    validation = _load(state_dir / "validation" / "summary.json")
    log_path = state_dir / "validation_log.jsonl"
    log = [] if not log_path.exists() else [
        json.loads(x) for x in log_path.read_text(encoding="utf-8").splitlines() if x.strip()]

    out = ["# 第 1 周の研究報告（暫定）", ""]
    out += [f"- 入力 `{name}`（sha256 {sha[:12]}）" for name, sha in sorted(m["inputs"].items())]
    out += [f"- 発見期間: 5 分足 {m['n_m5']:,} 本、1 時間足 {m['n_h1']:,} 本、トリガ "
            f"{m['n_triggers']:,} 件、結果 {m['n_outcomes']:,} 行", ""]
    out += _section("0. 最初に読む所", _sec0(s, m))
    out += _section("1. 件数の流れ", _sec1(s))
    out += _section("2. トリガ別の成績（主軸の出口 X_P10_10）", _sec2(s))
    out += _section("3. 腕なしとの比較", _sec3(s))
    out += _section("4. 要素の価値", _sec4(s))
    out += _section("5. 重なりの数と成績", _sec5(s))
    out += _section("6. 因子ごとの上乗せ", _sec6(s))
    out += _section("7. 探索の表（p 値なし）", _sec7(s))
    out += _section("8. 検証に進める候補（最大 3）", _sec8(candidates))
    out += _section("9. 検証の結果", _sec9(validation, log, cand_sha))
    out += _section("10. 次に何が要るか", [
        "- 長い期間の M5 と M1（bid/ask つき）。",
        "- 出典と対象期間の申告がそろった経済イベント表。",
        "- ownerの口座で実測したスプレッド。",
        "",
        "この報告だけで規則を決めません。"])
    return "\n".join(out).rstrip() + "\n"


def write_report(state_dir: Path, out_path: Path) -> None:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_report(state_dir), encoding="utf-8")
