#!/bin/bash
# Runs every time the owner sends a message. Puts the order of work in front of the AI each turn,
# so the rule does not depend on the AI remembering it.
cat <<'TXT'
== 毎回の確認(所有者 M385・M386。答える前に、今の作業がこの順を守っているか見る) ==
1. 作る前に、所有者の条件と資料の必須項目を全部並べたか。
2. 入れられない項目を、作る前に理由付きで所有者に言ったか。黙って外していないか。
3. 見本 1 枚を自分で開いて確かめ、所有者に見せたか。見せる前に数を増やしていないか。
4. 報告の最初に「何項目のうち何項目を入れたか」を書いたか。
5. 聞かれた事に、短く答えているか。忘れた事は、記録を開いて確かめたか。
6. 新しく試す前に、結果の一覧(docs/research/RESULTS_LEDGER.md)を読んだか。前に同じ事を試していないか。数えたら一覧に足したか。
7. 目的は勝つ事(所有者 M397)。結果が負けなら、まず「使っていない所有者の条件」を並べたか。それを入れた形を先に試したか。
TXT
exit 0
