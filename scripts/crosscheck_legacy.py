"""旧アプリとの突き合わせ (CYCLE2_PLAN 段階 5)。

    python scripts/crosscheck_legacy.py [--legacy-root DIR] [--h1 CSV] [--max-bars N] [--out MD]

旧アプリは pandas と anthropic を要求するので、別のプロセス (--worker) で動かす。子はこの repo の
パッケージを読み込まない。このため、この repo の読み込みは親の関数の中だけに置く。
足は P_H1 の DISCOVERY の終わりまで。VALIDATION・LOCKBOX の足では突き合わせない。通信はしない。
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import types
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEFAULT_LEGACY = "/home/user/youiti0925/test"
DEFAULT_H1 = REPO / "data" / "ohlc" / "yf_eurusd_h1_730d_20261222.csv"
DEFAULT_OUT = REPO / "docs" / "research" / "crosscheck_legacy.md"

WARMUP = 50
STOP_ATR = 2.0
TP_ATR = 3.0
MAX_HOLD = 48
TOL_PIPS = 2.0  # [C2-26] 結果を見て変えない
_REASON = {"stop": "STOP", "take_profit": "TARGET", "max_holding": "TIMEOUT"}
CLASSES = ("SAME", "ENTRY_PRICE", "EXIT_REASON", "NO_ENTRY_HERE", "WEEKEND_HERE")
_ACT = {1: "BUY", -1: "SELL", 0: "HOLD"}

DIFFERENCES = (
    "約定: T はシグナルの足の終値、こちらは次の足の始値 (T `backtest_engine.py:201-215` の "
    "`fill_model: close_price`)。",
    "コスト: T は 0 (スプレッド・滑りなし、と T 自身が申告)。こちらはこの突き合わせでは 0 に合わせ、"
    "研究では仮定のコストを入れる。",
    "ATR: T は `ewm(alpha=1/14, adjust=False, min_periods=14)` (T `risk.py:22-25`)、こちらは窓 "
    "(週末) の足を除いた Wilder の ATR。損切り・利確の幅が少し違う。",
    "損切りと利確が同じ足: どちらも損切りを優先 (T `backtest_engine.py:786-795`)。同じ。",
    "窓: T は窓を飛び越えても損切りの価格で決済、こちらは足の始値 (不利な方) で決済。",
    "期限: T は 48 本目の終値、こちらは `TIMEOUT` (48 本)。週末: こちらは金曜に強制決済・週の端では"
    "入らない。T は持ち越す。",
    "T は同時に 1 つしか持たない。こちらは全部の行を残し、重なりに印を付ける。",
    "T の最終判断には、型・上位足・リスク関門・(偽の) LLM の助言の鎖が入る。こちらの `LEGACY_VOTE` は "
    "4 指標の多数決だけ。",
    "T のシグナルは「状態」(BUY が続く足は全部 BUY)、こちらのトリガは「立ち上がり」(変わった足だけ)。",
    "期間: 発見期間まで。T の数字は T の資金・複利の計算を含むので、損益率ではなく pips で比べる。",
)


# ---------------------------------------------------------------- 子 (旧アプリだけを読む)

def run_worker(csv_path: str, legacy_root: str, out_json: str) -> int:
    sys.dont_write_bytecode = True  # 旧アプリの中に何も書かない
    sys.modules["anthropic"] = types.ModuleType("anthropic")  # 偽物。通信はしない
    sys.path.insert(0, str(Path(legacy_root) / "src"))
    try:
        import pandas as pd
        from fx.backtest_engine import run_engine_backtest
    except Exception as exc:  # noqa: BLE001
        Path(out_json).write_text(json.dumps({"error": f"{type(exc).__name__}: {exc}"}),
                                  encoding="utf-8")
        return 0

    df = pd.read_csv(csv_path)
    df.index = pd.DatetimeIndex(pd.to_datetime(df.pop("t_utc"), utc=True))
    if "volume" not in df.columns:
        df["volume"] = 0
    res = run_engine_backtest(df[["open", "high", "low", "close", "volume"]], "EURUSD=X",
                              interval="1h", warmup=50, stop_atr_mult=2.0, tp_atr_mult=3.0,
                              max_holding_bars=48, events=(), llm_signal_fn=None,
                              use_higher_tf=False, capture_traces=True)

    def epoch(x) -> int:
        return int(pd.Timestamp(x).timestamp())

    meta = res.run_metadata.to_dict() if res.run_metadata is not None else {}
    metrics = res.metrics()
    keys = ("synthetic_execution", "fill_model", "spread_mode", "slippage_mode", "bid_ask_mode")
    assumptions = {k: metrics[k] for k in keys if k in metrics}
    assumptions.update({k: meta[k] for k in ("execution_mode", "engine_version") if k in meta})
    out = {
        "bars": [{"ts": epoch(t.timestamp),
                  "technical_only_action": t.decision.technical_only_action,
                  "final_action": t.decision.final_action} for t in res.decision_traces],
        "trades": [{"side": t.side, "entry": float(t.entry), "exit": float(t.exit),
                    "entry_ts": epoch(t.entry_ts), "exit_ts": epoch(t.exit_ts),
                    "bars_held": int(t.bars_held), "exit_reason": t.exit_reason}
                   for t in res.trades],
        "assumptions": assumptions,
    }
    Path(out_json).write_text(json.dumps(out), encoding="utf-8")
    return 0


# ---------------------------------------------------------------- 親

def cut_bars(bars):
    """P_H1 の DISCOVERY の終わりまで (終値時刻 < 検証期間の開始)。"""
    import numpy as np

    from fx_monitor.research.c2.profiles import P_H1

    n = int(np.searchsorted(bars.t_close, P_H1.t_validation_start, side="left"))
    return bars.slice(0, n)


def classify(t_reason: str, our_outcome: str, diff_pips: float | None,
             entered: bool = True) -> str:
    """T の 1 取引と、こちらの 1 件の比べ (5.3 の表)。"""
    if our_outcome in ("NO_ENTRY", "UNEVALUABLE") or not entered:
        return "NO_ENTRY_HERE"
    if our_outcome == "WEEKEND":
        return "WEEKEND_HERE"
    if _REASON.get(t_reason) != our_outcome or diff_pips is None:
        return "EXIT_REASON"
    return "SAME" if abs(diff_pips) <= TOL_PIPS + 1e-9 else "ENTRY_PRICE"


def _iso(t: int) -> str:
    return datetime.fromtimestamp(t, tz=timezone.utc).isoformat()


def _write_csv(bars, path: Path) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("t_utc,open,high,low,close\n")
        for t, o, h, l, c in zip(bars.t.tolist(), bars.o.tolist(), bars.h.tolist(),
                                 bars.l.tolist(), bars.c.tolist()):
            f.write(f"{_iso(t)},{o!r},{h!r},{l!r},{c!r}\n")


def compare_signals(bars, legacy_bars: list[dict]) -> dict:
    from fx_monitor.research.c2.legacy_vote import vote_series

    vs = vote_series(bars.c)
    index = {t: k for k, t in enumerate(bars.t.tolist())}
    n = same = changed = 0
    mismatches: list[tuple] = []
    for row in legacy_bars:
        k = index[row["ts"]]
        if k < WARMUP:
            continue
        n += 1
        theirs = row["technical_only_action"]
        ours = _ACT[int(vs.action[k])]
        if theirs == ours:
            same += 1
        else:
            mismatches.append((row["ts"], theirs, ours, int(vs.buy[k]), int(vs.sell[k])))
        changed += row["final_action"] != theirs
    return {"n": n, "same": same, "mismatches": mismatches, "final_changed": changed,
            "missing": max(len(bars) - WARMUP, 0) - n}


def compare_trades(bars, trades: list[dict]) -> list[dict]:
    from fx_monitor.market.symbol import symbol_meta
    from fx_monitor.research.c2.exits_c2 import exit_by_id_c2
    from fx_monitor.research.costs import ZERO_COST
    from fx_monitor.research.sim import simulate
    from fx_monitor.research.triggers import Trigger
    from fx_monitor.structure.waves import gap_flags, wilder_atr14

    pip = symbol_meta("EURUSD").pip
    spec = exit_by_id_c2("P_H1", "X_HA20_30")
    atr = wilder_atr14(bars, gap_flags(bars))
    index = {t: k for k, t in enumerate(bars.t.tolist())}
    rows: list[dict] = []
    for n, tr in enumerate(trades):
        k = index[tr["entry_ts"]]
        t_close = int(bars.t_close[k])
        c = float(bars.c[k])
        a = float(atr[k])
        side = "LONG" if tr["side"] == "BUY" else "SHORT"
        sign = 1.0 if side == "LONG" else -1.0
        trig = Trigger(
            id=f"LEGACY_VOTE-H1-{t_close}-{side[0]}-T{n}", kind="LEGACY_VOTE", tf="H1", k=k,
            t_close_k=t_close, side=side, source="REAL", object_id="LV|H1", family="LEGACY",
            level_type="vote", origin="LEGACY", level_price=c, stop=c - sign * STOP_ATR * a,
            atr_pips=a / pip, timeout_t=t_close + MAX_HOLD * 3600, dup_of=None, attrs=())
        res = simulate(bars, trig, spec, ZERO_COST, pip, cost_tag="zero")
        theirs = sign * (tr["exit"] - tr["entry"]) / pip
        diff = None if res.pips is None else res.pips - theirs
        rows.append({
            "entry_ts": tr["entry_ts"], "side": tr["side"], "t_reason": tr["exit_reason"],
            "t_pips": theirs, "our_outcome": res.outcome, "our_reason": res.reason,
            "our_pips": res.pips, "diff": diff,
            "cls": classify(tr["exit_reason"], res.outcome, diff, res.entry is not None)})
    return rows


def _num(x: float | None) -> str:
    return "-" if x is None else f"{x:+.1f}"


def render(bars, sig: dict, rows: list[dict], assumptions: dict) -> str:
    rate = "-" if not sig["n"] else f"{100.0 * sig['same'] / sig['n']:.2f}%"
    out = [
        "# 旧アプリとの突き合わせ (暫定)",
        "",
        "生成: `python3 scripts/crosscheck_legacy.py`。データは yfinance の 1 時間足 (bid/ask なし)。",
        "コストは 0、T は終値約定の数字なので、この結果を旧アプリが勝てる／勝てないの根拠にしない。",
        "",
        f"- 使った足: {len(bars)} 本 ({_iso(int(bars.t[0]))} 〜 {_iso(int(bars.t[-1]))}、始値の時刻)。"
        "発見期間の終わりまで (前の暖機を含む)。VALIDATION・LOCKBOX は使わない。",
        "- T の約定の前提 (T の申告): "
        + "、".join(f"{k}={v}" for k, v in sorted(assumptions.items())),
        "",
        "## 違いの一覧",
        "",
        *[f"{i}. {text}" for i, text in enumerate(DIFFERENCES, 1)],
        "",
        "## (A) シグナル (足ごと、足 50 以降)",
        "",
        "| 項目 | 値 |",
        "|---|---|",
        f"| 比べた足 | {sig['n']} |",
        f"| T の記録が無い足 | {sig['missing']} |",
        f"| 一致 | {sig['same']} |",
        f"| 不一致 | {len(sig['mismatches'])} |",
        f"| T の `final_action` が `technical_only_action` と違う足 | {sig['final_changed']} |",
        "",
        f"シグナルの一致率: {rate}",
        "",
    ]
    if sig["mismatches"]:
        out += ["不一致の最初の 20 件:", "",
                "| 足の時刻 (始値, UTC) | T | こちら | こちらの票 (買い/売り) |", "|---|---|---|---|"]
        out += [f"| {_iso(ts)} | {t} | {o} | {b}/{s} |"
                for ts, t, o, b, s in sig["mismatches"][:20]]
    else:
        out.append("不一致はありません。")
    out += ["", "## (B) 取引 (T の取引ごと)", "",
            f"こちらは T の ENTRY の足にトリガを置き、`X_HA20_30`・コスト 0 で計算した。"
            f"`SAME` は理由が同じで損益の差が {TOL_PIPS} pips 以内。", "",
            "| 分類 | 件数 |", "|---|---|"]
    out += [f"| {c} | {sum(r['cls'] == c for r in rows)} |" for c in CLASSES]
    out += [f"| 合計 | {len(rows)} |", ""]
    both = [r for r in rows if r["our_pips"] is not None]
    out += [
        f"両方に損益がある {len(both)} 件の合計: T {_num(sum(r['t_pips'] for r in both))} pips、"
        f"こちら {_num(sum(r['our_pips'] for r in both))} pips。",
        "",
        "| ENTRY の足 (始値, UTC) | 向き | T の理由 | T pips | こちらの結果 | こちら pips | 差 | 分類 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        outcome = r["our_outcome"] + (f" ({r['our_reason']})" if r["our_reason"] else "")
        out.append(f"| {_iso(r['entry_ts'])} | {r['side']} | {r['t_reason']} | {_num(r['t_pips'])} "
                   f"| {outcome} | {_num(r['our_pips'])} | {_num(r['diff'])} | {r['cls']} |")
    return "\n".join(out) + "\n"


def run_parent(args: argparse.Namespace) -> int:
    legacy_root = Path(args.legacy_root).resolve()
    if not (legacy_root / "src" / "fx" / "backtest_engine.py").is_file():
        print(f"旧アプリのクローンが見つかりません（{args.legacy_root}）。突き合わせを飛ばします。")
        return 0

    from fx_monitor.market.bars import load_ohlc_csv

    bars = cut_bars(load_ohlc_csv(Path(args.h1), "H1"))
    if args.max_bars is not None:
        bars = bars.slice(0, min(args.max_bars, len(bars)))
    if len(bars) <= WARMUP:
        print(f"足が足りません: {len(bars)} 本 ({WARMUP} 本より多く必要)")
        return 2

    with tempfile.TemporaryDirectory() as tmp:
        csv_path = Path(tmp) / "h1_cut.csv"
        json_path = Path(tmp) / "legacy.json"
        _write_csv(bars, csv_path)
        done = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker",
                               str(csv_path), str(legacy_root), str(json_path)], check=False)
        if done.returncode != 0 or not json_path.is_file():
            print(f"旧アプリの実行が失敗しました (終了コード {done.returncode})")
            return 1
        data = json.loads(json_path.read_text(encoding="utf-8"))
    if "error" in data:
        print(f"旧アプリを読み込めません: {data['error']}。突き合わせを飛ばします。")
        return 0

    sig = compare_signals(bars, data["bars"])
    rows = compare_trades(bars, data["trades"])
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(bars, sig, rows, data["assumptions"]), encoding="utf-8")

    print(f"足 {len(bars)} 本、比べた足 {sig['n']}、シグナル一致 {sig['same']}、"
          f"不一致 {len(sig['mismatches'])}、T の関門で変わった足 {sig['final_changed']}")
    print("取引 " + str(len(rows)) + " 件: "
          + "、".join(f"{c}={sum(r['cls'] == c for r in rows)}" for c in CLASSES))
    print(f"書き出し: {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["--worker"]:
        return run_worker(*argv[1:4])
    ap = argparse.ArgumentParser(description="旧アプリとの突き合わせ")
    ap.add_argument("--legacy-root", default=DEFAULT_LEGACY)
    ap.add_argument("--h1", default=str(DEFAULT_H1))
    ap.add_argument("--max-bars", type=int, default=None)
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    return run_parent(ap.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
