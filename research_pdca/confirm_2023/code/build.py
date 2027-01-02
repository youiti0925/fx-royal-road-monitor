"""一覧だけを作る(勝ち負けは数えない)。"""
from common import *
sys.path.append(str(ROOT / "research_pdca/deck_wave/code"))
import data as D, scan as S, tables as Tb

M = load()
print("1分足", len(M), M.t.min(), M.t.max())
m1 = M.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c", AskClose="ac"))[["t", "o", "h", "l", "c", "ac"]]
out = []
for lad in ("H1>M5", "M15>M5", "H4>M15", "H1>M15"):
    h, l = lad.split(">")
    d = S.find(D.Market(m1=m1), h, l, methods=("reversal", "line_htf"))
    d = d[d.method.isin(("reversal", "line_htf"))]
    d = Tb.gate(d, **Tb.BASE).copy()
    d["time"], d["ladder"] = pd.to_datetime(d.time), lad
    d = d[(d.time >= START) & (d.time < END)]
    anti = np.where(d.side == "long", "下", "上")
    d = d[(d.dir_D != anti) & (d.dir_D != "不明") & (d.dir_H4 == np.where(d.side == "long", "上", "下"))]
    out.append(d[["ladder", "side", "time", "etype", "pattern", "entry", "stop", "target", "opp", "news_day_unknown"]])
    print(lad, len(d), "news_day_unknown", int(d.news_day_unknown.sum()), flush=True)
d = pd.concat(out, ignore_index=True)
d.to_csv(OUT / "entries.csv", index=False, encoding="utf-8-sig")
for k, v in FORMS.items():
    x = pick(d, v[4])
    print(k, "場面", len(x), x.side.value_counts().to_dict())
# 大きい波は、前からある一覧(窓の行だけ読む)と同じか
lines = (ROOT / "research_pdca/deck_wave/tables/mainline_entries_big.csv").read_text(encoding="utf-8-sig").splitlines()
head = lines[0].split(",")
keep = [x for x in lines[1:] if "2023-02-01" <= x.split(",")[head.index("time")] < "2024-02-01" and x.startswith(ORIG)]
old = pd.read_csv(io.StringIO("\n".join([lines[0]] + keep)), parse_dates=["time"])
key = lambda x: set(zip(x.ladder, x.side, x.time, x.etype, x.entry.round(3), x.stop.round(4), x.target.round(3)))
a, b = key(d[d.ladder.str.endswith("M15") & d.ladder.str.startswith(("H4", "H1"))]), key(old)
print("big rebuilt", len(a), "old list", len(b), "same", len(a & b))
