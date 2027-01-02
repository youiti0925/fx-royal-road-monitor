"""模擬の再生の入口 (CYCLE2_PLAN 4.8)。mode は paper だけ。既定は dry-run (ファイルを書かない)。

終了コード: 0 正常 / 2 引数・期間・規則の誤り / 3 突き合わせの不一致 / 4 台帳の連鎖が壊れている。
"""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime, timezone
from pathlib import Path

from fx_monitor.execution.ledger import Ledger, LedgerError, verify_chain
from fx_monitor.execution.mark_loop import load_context, reconcile, replay
from fx_monitor.execution.notifier import ConsoleNotifier, FileNotifier, NullNotifier
from fx_monitor.execution.risk import MAX_RISK_PCT, AccountSpec
from fx_monitor.execution.rules import (BUILTIN_RULES, allowed_range, is_validated, load_rule,
                                        rule_from_candidate)
from fx_monitor.research.c2.profiles import PROFILES
from fx_monitor.research.c2.provenance import ProvenanceError

_M5 = "data/ohlc/yf_eurusd_m5_60d_20261222.csv"
_H1 = "data/ohlc/yf_eurusd_h1_730d_20261222.csv"
_FEW = 30


def _epoch(text: str) -> int:
    d = date.fromisoformat(text)
    return int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp())


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="fx-monitor-paper-replay",
                                description="過去の足の模擬の再生。本物の発注はしません。")
    sub = p.add_subparsers(dest="command", required=True)
    r = sub.add_parser("replay", help="過去の足を再生する")
    r.add_argument("--rule", required=True)
    r.add_argument("--from", dest="start", required=True, help="YYYY-MM-DD (UTC 0 時から)")
    r.add_argument("--to", dest="end", required=True, help="YYYY-MM-DD (UTC 0 時まで。含まない)")
    r.add_argument("--mode", choices=("paper",), default="paper")
    r.add_argument("--ledger", default=None)
    r.add_argument("--no-dry-run", action="store_true")
    r.add_argument("--balance-jpy", type=float, default=1_000_000.0)
    r.add_argument("--risk-pct", type=float, default=0.5, help="%% で指定 (0.5 = 0.5%%)")
    r.add_argument("--usdjpy", type=float, default=150.0, help="仮定の換算レート")
    r.add_argument("--cost-tag", choices=("x1", "x2"), default="x1")
    r.add_argument("--notify", default="none", help="console | file:PATH | none")
    r.add_argument("--m5", default=_M5)
    r.add_argument("--h1", default=_H1)
    r.add_argument("--owner", default="owner_inputs")
    r.add_argument("--state-root", default="research_state/c2")
    v = sub.add_parser("verify", help="台帳の連鎖を検査する")
    v.add_argument("--ledger", required=True)
    s = sub.add_parser("rules", help="規則の一覧")
    s.add_argument("--state-root", default="research_state/c2")
    return p


def _error(text: str, code: int = 2) -> int:
    print(f"エラー: {text}", file=sys.stderr)
    return code


def _rules(state_root: Path) -> int:
    print("組み込みの規則（説明用・成績の裏づけは無い。再生できるのは発見期間だけ）")
    for rule in BUILTIN_RULES.values():
        print(f"  {rule.rule_id}（{rule.profile_id}、出口 {rule.exit_id}）: {rule.note_ja}")
    print("研究の候補（暫定）")
    n = 0
    for pid in PROFILES:
        for slot in "ABC":
            try:
                rule = rule_from_candidate(state_root / pid.lower(), slot)
            except (ValueError, OSError):
                continue
            n += 1
            print(f"  {rule.rule_id}（出口 {rule.exit_id}）: {rule.note_ja}")
    if not n:
        print("  なし")
    return 0


def _verify(path: Path) -> int:
    if not path.is_file():
        return _error(f"台帳がありません: {path}")
    ok, seq = verify_chain(path)
    if not ok:
        print(f"台帳の連鎖が壊れています（最初の seq {seq}）")
        return 4
    print(f"台帳の連鎖は正しいです（{len(Ledger(path).records())} 行）")
    return 0


def _counts(d: dict) -> str:
    return "・".join(f"{k} {v}" for k, v in d.items()) if d else "なし"


def _pct(v: float | None) -> str:
    return "計算不能" if v is None else f"{v * 100:.1f}%"


def _r(v: float | None, digits: int = 2) -> str:
    return "計算不能" if v is None else f"{v:+.{digits}f}R"


def _report(args, rule, result, rec: dict, path: Path | None) -> str:
    s = result.summary
    n = s["n_trades"]
    kind = "説明用・成績の裏づけは無い" if rule.rule_id in BUILTIN_RULES else "研究の候補・暫定"
    per_r = s["r_per_unit_account"]
    lines = [
        f"[模擬の再生] 規則 {rule.rule_id}（{kind}）／プロファイル {rule.profile_id}／"
        f"{args.start}〜{args.end}／コスト {args.cost_tag}（仮定）",
        "  これは模擬です。本物のお金の発注経路はこのソフトにありません。スワップは入っていません。"
        "結果は暫定です。",
        f"  トリガ {result.n_signals} 件 → 取引 {result.n_taken} 件（決済 {n}・保有中 "
        f"{s['n_open']}）、関門で見送り {result.n_blocked} 件（{_counts(s['blocked'])}）、"
        f"約定せず {result.n_skipped} 件（{_counts(s['skipped'])}）",
        f"  件数 {n}、勝ち {s['wins']}・負け {s['losses']}：勝率 {_pct(s['win_rate'])}"
        f"（損益分岐の勝率 {_pct(s['breakeven'])}）、1 回あたりの期待値 {_r(s['exp_r'])}、"
        f"合計 {_r(s['total_r'])}",
        f"  口座 {s['balance_start']:,.0f} 円・1 回のリスク {args.risk_pct:g}%"
        f"（1R ≈ {per_r:,.0f} 円、USDJPY {args.usdjpy:g} 円と仮定）→ 損益 "
        f"{s['pnl_account']:+,.0f} 円、最大の落ち込み {s['max_dd_r']:.1f}R"
        f"（{s['max_dd_account']:,.0f} 円）、最長の連敗 {s['longest_losing_streak']}",
        f"  研究のシミュレータとの突き合わせ: 決済 {rec['n_closed']} 件中 {rec['n_match']} 件が一致"
        f"（対象トリガ全部の合計 {rec['research_total_r']:+.2f}R、模擬の合計 "
        f"{rec['paper_total_r']:+.2f}R）",
    ]
    if n < _FEW:
        lines.append("  件数が少なく、成績の判断には使えません")
    lines.append("  台帳はメモリだけです（dry-run）。ファイルは書いていません。" if path is None
                 else f"  台帳: {path}")
    return "\n".join(lines)


def _replay(args) -> int:
    if not 0 < args.risk_pct <= MAX_RISK_PCT * 100:
        return _error(f"--risk-pct は 0 より大きく {MAX_RISK_PCT * 100:g} 以下です")
    if not (args.balance_jpy > 0 and args.usdjpy > 0):
        return _error("残高と換算レートは正の値です")
    if args.no_dry_run and not args.ledger:
        return _error("--no-dry-run には --ledger が要ります")
    path = Path(args.ledger) if args.no_dry_run else None
    if args.notify == "console":
        notifier = ConsoleNotifier()
    elif args.notify == "none":
        notifier = NullNotifier()
    elif args.notify.startswith("file:") and len(args.notify) > 5:
        if not args.no_dry_run:
            return _error("dry-run ではファイルを書きません（file: の通知には --no-dry-run が要ります）")
        notifier = FileNotifier(Path(args.notify[5:]))
    else:
        return _error(f"--notify の指定が違います: {args.notify}")

    state_root, owner = Path(args.state_root), Path(args.owner)
    try:
        t_from, t_to = _epoch(args.start), _epoch(args.end)
        rule = load_rule(args.rule, state_root)
        profile = PROFILES[rule.profile_id]
        _lo, hi = allowed_range(rule, profile, is_validated(rule, state_root))
        ledger = Ledger(path)
        account = AccountSpec("JPY", args.balance_jpy, args.risk_pct / 100, args.usdjpy)
        result = replay(rule, profile, m5_path=Path(args.m5), h1_path=Path(args.h1),
                        t_from=t_from, t_to=t_to, account=account, cost_tag=args.cost_tag,
                        ledger=ledger, notifier=notifier, owner_dir=owner,
                        state_root=state_root)
        # 突き合わせは、この規則が見てよい期間の終わりまでの足でやり直す
        full = load_context(profile, m5_path=Path(args.m5), h1_path=Path(args.h1), t_to=hi,
                            owner_dir=owner)
        rec = reconcile(ledger, full, profile, result.triggers)
    except LedgerError as exc:
        return _error(str(exc), 4)
    except ProvenanceError as exc:
        return _error(str(exc))
    except (ValueError, OSError) as exc:
        return _error(str(exc))
    print(_report(args, rule, result, rec, path))
    return 0 if rec["n_match"] == rec["n_closed"] else 3


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "rules":
        return _rules(Path(args.state_root))
    if args.command == "verify":
        return _verify(Path(args.ledger))
    return _replay(args)


if __name__ == "__main__":
    raise SystemExit(main())
