# Sources for tp_places (実験 / experiment; study gate not passed)
## Where to take profit: sentences from the materials
- CORE.csv K57 (class doctrine): 「利確目標 / 波形のメジャード・ムーブ、または直近の主要S/R(反対側のサポート/レジスタンスライン到達点)。RR2.0以上を満たすこと。」
- CORE.csv K52: 「9. 先に損切りと利確を決める / 損切りを感情で動かさない」
- CORE.csv K56: 「RR 1:2以上 / 小さく負けて大きく勝つ / **rr_minimum:** 2.0 / **2.0未満なら final_status を HOLD に強制降格**」
- drive/owner_10steps_テキスト.txt line 130: 「利確目標」 (step 9, no rule for the place)
- docs/doctrine_v7.md line 348: 「波形のメジャード・ムーブ、または直近の主要S/R(反対側のサポート/レジスタンスライン到達点)。RR2.0以上を満たすこと。」
- owner_decisions.md Q7 (two targets differ): 「直近の主要な線(反対側の直近の高値・安値)」
- Owner M255: 「損切りの2倍持つが意味わからない」, M256: 「関係ないよね」
- Owner M257: 「えーと損切りの位置と利確の位置は関係ないよね」, M258: 「それはチャートできめるものだよね」
- masterclass_technical slide 8: 「リスクリワード 1:2以上」; slide 19: 「リスクリワード比率は必ず『1：2』以上を目指すこと。」
- masterclass_roadmap slide 4: 「指値(利益確定の予約)」
- scalp_1man slide 8 (another method, its own line type): 「すぐ上にあるピンクのラインにタッチした瞬間」
- LEDGER item doctrine-122: 「②既存ポジションの利確(目立つ水平線を安全な利確目標として一斉に売り)」
## How this experiment uses them
- "A chart place, decided before": K57, K52, M258. Previous swing high/low = 「直近の主要S/R」, Q7. "Nearest beyond entry" and "next-higher frame" are AI readings (ASSUMPTIONS.csv).
- NOT followed: the RR 2.0 minimum (K56, K57, slides 8/19) is not applied; it conflicts with M255-M258. The owner has not been asked whether RR 2.0 is dropped for this.
- NOT tested: the measured move (first half of K57).
- Half take-profit, ladder, break-even are NOT in the materials (CORE K59: the owner must decide).
## Read / not read
Read: CLAUDE.md, LESSONS.md; keyword search (利確, 利食, 決済, target etc.) over CORE.csv, LEDGER.md, owner_decisions.md, drive READINGs and .txt; the matching rows; owner_messages M256-M258; owner_decisions M255-M258 and Q table; both masterclass READINGs whole; owner 10 steps lines 115-135; doctrine_v7 lines 344-352.
Not read: the rest of those files end to end; slide pictures; the other materials. No separate checker.
