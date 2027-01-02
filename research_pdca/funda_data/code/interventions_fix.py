# 財務省の公式 CSV は、同じ月の 2 行目以降で年・月を省く(例: 2022-10-24 の行は「,,24日,,,24,7296」)。
# 最初の読み方はその行を落としていた(設計者が元の行 520 を開いて確かめた)。年・月を前の行から引き継いで読み直す。
import csv, gzip, io
SRC = "https://www.mof.go.jp/english/policy/international_policy/reference/feio/foreign_exchange_intervention_operations.csv"
M = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
txt = gzip.open("cache/mof_feio.csv.gz").read().decode("cp932", "replace")
out, y, mo = [], None, None
for r in csv.reader(io.StringIO(txt)):
    if len(r) < 9: continue
    if r[3].strip() and not r[3].strip().isdigit(): continue      # 期の合計の行
    if r[3].strip().isdigit(): y = int(r[3])
    if r[4].strip()[:3] in M: mo = M[r[4].strip()[:3]]
    d, amt = r[5].strip(), r[6].replace(",", "").strip()
    if y and d.isdigit() and amt.isdigit() and int(amt) > 0 and y >= 2022:
        out.append((f"{y:04d}-{mo:02d}-{int(d):02d}", amt, r[8].strip(), SRC))
with open("data/interventions.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["date", "amount_100m_yen", "direction", "source"]); w.writerows(out)
print(len(out)); [print(x[:2]) for x in out]
