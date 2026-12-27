# Sources for fade_signs (実験)
## Owner's words (materials/owner_messages.txt, M332, M333)
- 「これエントリーして、なんとかして勢いなくて下がりそうだったり利確か降りるかしないと損するな」
- 「勢いがないって判断方法が良い見方があればいいんだけどね」
## Material sentences about losing force / getting off
- drive/owner_10steps_テキスト.txt line 105 (step 7): 「MACDは単なる正負だけでなく、ゼロライン、クロス、ヒストグラム変化、勢いを見る。」 -> F7
- masterclass_technical slide 16: 「最も実用的なシグナルは『MACD線とシグナル線のクロス』。」 -> F7
- masterclass_technical slide 15: 「『転換のサイン』であって『エントリーのタイミング』ではない。必ずラインブレイクなどの他の根拠と組み合わせて使用すること。」; docs/doctrine_v7.md (ledger item doctrine-216): 「価格は高値更新しているが、オシレーター(RSI/MACD)は高値を切り下げている状態(=エネルギー枯渇)」 -> F6 (tested alone here, which the material says not to do for entries)
- sma_1h slide 11 (早期撤退): 価格が伸びずダラダラ停滞(警告)→「価格が再び20 SMAを逆方向に割り込んだ瞬間に手動で即時決済」 -> F5. (This material is for SMA20-bounce entries, 1:1 target.)
- docs/doctrine_v7.md line 444: 「実体が長い、ATR×2 以上の中型〜大型実体足。安値圏での大陽線=強い反転シグナル、高値圏での大陰線=同様。圧倒的な勢いの可視化。」 (close to F3; F3 uses 1.5 from the task)
- docs/doctrine_v7.md line 448: 「片側のヒゲが実体より明確に長い足。」 (close to F3 wick)
## Related, not coded (would need definitions the materials do not give)
- Double top / head and shoulders neckline break (reversal patterns), harami 「相場の迷い」, RSI 70/30 (materials: ranges only).
- sma_1h slide 11 'stall' (停滞): no definition.
## Not found
- No material sentence defines "勢いがない" with numbers. No rule for half take-profit or trailing (ledger S12).
## Read / not read
Read: keyword search over CORE.csv, LEDGER.md, owner_decisions.md, owner_messages.txt, drive READINGs, drive .txt files, doctrine_v7.md; matching parts of them, the sma_1h READING whole, masterclass_technical READING lines 14-30.
Not read: the other material files end to end; slide pictures.
