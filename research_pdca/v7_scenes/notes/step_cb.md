# 手順CB 数える前の支度(勝ち負け・合計は計算していない)

実験・観測専用。本番の封は作っていない。

- 封の試し:code/step_cb_seal.py(freeze.py は変えていない)。decided_utc は e2=max(越えた1分足の終わり, 場面の時刻)、三角=抜けた型の足(M5 か M15)の終わり。
- 作り直し:code/step_cb_repro.py → tables/step_cb_repro.csv(200行、種 20270103)。線は場面の表(水平)・三角の表の部品を使う。場面の見つけ方は確かめていない。
- 絵の見本:code/step_cb_pics.py → docs/research/v7_scenes/step_cb/CB_sample_1・2.png、tables/step_cb_sample.csv(種 20270104、FINAL32.md の番号は使わない)。部品は step_bp_cards.py の panel()。押しの外の損切り・t7・前の入り方は描かない。
- 全部描く見積もり:主に数える 1,563 場面 → 391 枚、1枚 約0.5秒・約75KB。係1つで約4分(1分ずつ分けて描く形は未作成)、約30MB。
- looked_gate.py:同じ絵を4行で使っても通る(仮の記録で確かめた)。理由は行ごとに違う文が要る。絵を描き直すと4場面とも見直し。
