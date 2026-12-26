"""Write docs/research/oldapp_charts/README.md from out/index.json (the earlier app's own verdict fields)."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOC = Path("/home/user/fx-royal-road-monitor/docs/research/oldapp_charts/README.md")
rows = json.loads((HERE / "out" / "index.json").read_text())


def p(x):
    return "-" if x is None else (f"{x:.5f}" if x < 20 else f"{x:.3f}")


L = []
L += ["# 旧アプリ（test_rr）が描くチャートと判定", "",
      "旧アプリのコードは一切変更せず、こちらの1分足bidから作った1時間足・15分足を入力しただけです。画像は旧アプリ自身が出力したSVGと、それをそのままPNG化したものです（自作の描画はありません）。", "",
      "## 実行条件", "",
      "- 入口: `run_engine_backtest(decision_profile=royal_road_decision_v2_integrated, integrated_balanced)` → `render_visual_audit_mobile_single_file`",
      "- 時刻: 2022-03から7か月おきの月の第1火曜 13:00 UTC（直前に確定した足は12:00-13:00）。結果では選んでいません。EURUSD / USDJPY / GBPUSD 各8件。",
      "- 足: 1時間足560本（約1か月強）と同じ期間の15分足。560本を超えると旧アプリの描画では最新の足が右端からはみ出し、600本を超えると斜め線の位置もずれるためです。",
      "- 参考に、旧アプリのバックテスト既定の180日分で判定だけも出しました（各項の「180日版」）。",
      "- 上位足は旧アプリが内部で1時間足を日足にまとめて判定します（560本だと日足は三十数本）。", "",
      "## 動かなかった・入力がなかった部分", "",
      "- 経済指標カレンダー、マクロデータ、ニュース、手描きの線は与えていません（該当パネルは警告か空欄）。",
      "- 統合判定のうちフィボ・サポレジ評価・移動平均・RSI・BB・MACD・ダイバージェンスの各軸は「利用できません」になります。`backtest_engine` が `audit_panels` を統合判定に渡さないためで、旧アプリのままの挙動です。",
      "- LLM（anthropic）は呼んでいません。importに必要なためパッケージだけ一時フォルダに入れました。",
      "- 詳しいHTMLパネル（文章の一覧）は `research_pdca/trendfirst/oldapp/out/*.html` にあります。", "",
      "## 画像を見るときの注意（旧アプリ側の描画の癖）", "",
      "- 縦軸の数字は左端が欠け、長いラベルは重なります。波形のみの図は右端と下の帯が切れることがあります。",
      "- 構造ライン STL は左端の短い線になりがちです（短い区間内の番号を、図全体の番号として描いているように見えます）。",
      "- 図のどこにも上位足トレンドの表示はありません。", "",
      "## 一覧（判定は旧アプリの出力そのまま）", "",
      "| # | 通貨 | 日時(UTC) | 上位足(日足) | 波形候補（方向） | エントリー状態 | 判断 | 180日版の判断 |", "|---|---|---|---|---|---|---|---|"]
for i, r in enumerate(rows, 1):
    v = r["verdict"]
    L.append(f"| {i} | {r['pair']} | {r['t'][:16]} | {v['htf_trend']} | {v['pattern'][0]}（{v['pattern'][4]}） | "
             f"{v['entry_plan']['entry_status']} | {v['action']} | {r['verdict_180d']['action']}（上位足 {r['verdict_180d']['htf_trend']}） |")
for i, r in enumerate(rows, 1):
    v, a, ep = r["verdict"], r["verdict_180d"], r["verdict"]["entry_plan"]
    main = [n for n in r["svgs"] if n.endswith("_main.svg")][0]
    wave = [n for n in r["svgs"] if n.endswith("_wave.svg")]
    L += ["", f"## {i}. {r['pair']} {r['t'][:16]} UTC", "",
          f"![main]({main[:-4]}.png)", ""]
    if wave:
        L += [f"波形のみ: [{wave[0][:-4]}.png]({wave[0][:-4]}.png) / SVG: [{main}]({main}), [{wave[0]}]({wave[0]})", ""]
    L += [f"- 上位足トレンド: {v['htf_trend']} ／ 1時間足ダウ: {v['dow']}",
          f"- 波形: {v['pattern'][0]} `{v['pattern'][1]}` 区間={v['pattern'][2]} 状態={v['pattern'][3]} 方向={v['pattern'][4]}",
          "- 波形由来の線: " + (", ".join(f"{k} {p(x)}" for k, x in v["wave_lines"]) or "なし"),
          "- 構造ライン: " + (", ".join(f"{k}({role}) {p(x) if x is not None else '斜め'}" for k, role, x in v["structural_lines"]) or "なし")
          + f" ／ 水平サポレジ帯 {v['sr_zones']}本 ／ 数値斜め線 {v['trendlines']}本",
          f"- エントリープラン: {ep['entry_status']} 方向={ep['side']} 入={p(ep['entry_price'])} 損切={p(ep['stop_price'])} 利確={p(ep['target_price'])} RR={'-' if ep['rr'] is None else round(ep['rr'], 2)}",
          f"  - 理由: {ep['reason_ja']}",
          f"  - 待つもの: {ep['what_to_wait_for_ja']}",
          f"- ブレイク品質ゲート: 全体 {v['bq'][0]} ／ 上位足一致 {v['bq'][1]}",
          f"- 判断: **{v['action']}**（{v['label']}、side_bias={v['side_bias']}）",
          f"- 止めた理由: {', '.join(v['block_reasons'] or []) or 'なし'}",
          f"- 旧アプリの説明文: {v['explanation_ja']}",
          f"- 180日版: 判断 {a['action']}、波形 {a['pattern'][0]}（{a['pattern'][4]}）、上位足 {a['htf_trend']}"]
DOC.write_text("\n".join(L) + "\n")
print(DOC, len(rows))
