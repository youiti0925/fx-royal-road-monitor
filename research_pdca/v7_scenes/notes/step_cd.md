# 手順CD 数える時の表と、全部の絵を描く道具(勝ち負け・合計は計算していない)

実験・観測専用。

- 表:code/step_cd_final.py → tables/step_cd_trades.csv.gz(2,483 行・105 列)、step_cd_check.csv、step_cd_sources.csv。元の表が変わったら打ち直すだけ。
- 絵:code/step_cd_draw.py(--part i/n、--list、--shuffle 種)。全部はまだ描いていない。試し 2 枚は scratchpad。
- 注意1:時刻の順に並べると、後の場面の絵に前の場面の入った後の足が写る。
- 注意2:held_same_side_with_tri は、前の行が損切りか利確に届いた時刻から作っている(code/step_bn_events.py)。判定の絵には出さない。
- 注意3:1,563 行には FINAL32.md の「最後の 20」も入る(20 枚に分かれて入る)。
