"""Assembles docs/research/xpair_untuned.md: hand-written text + per-pair tables from doc_tables.txt."""
from indep_x import OUT, ROOT

t = open(OUT / "doc_tables.txt").read()
pairs = t[t.index("### GBPUSD"):t.index("## POOLED")].strip()
names = {"GBPUSD": "ポンド/ドル(GBPUSD)", "USDJPY": "ドル/円(USDJPY)", "AUDUSD": "豪ドル/ドル(AUDUSD)", "EURJPY": "ユーロ/円(EURJPY)",
         "EURUSD": "参考:ユーロ/ドル(EURUSD)= ルールを作った通貨ペア。SWEEP は2025年7月以降を読んでいません"}
for k, v in names.items():
    pairs = pairs.replace(f"### {k}\n", f"### {v}\n")
head = open(ROOT / "research_pdca/code/xpair/audit/doc_head.md").read()
tail = open(ROOT / "research_pdca/code/xpair/audit/doc_tail.md").read()
(ROOT / "docs/research/xpair_untuned.md").write_text(head.rstrip() + "\n\n" + pairs + "\n\n" + tail.lstrip())
print("written")
