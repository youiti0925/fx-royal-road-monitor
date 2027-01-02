"""同じ式で、実験の1年(2022-02-11〜2023-01-31)の点検の数字が出るか。"""
from common import *
mk = Mk(load(pd.Timestamp("2023-02-01")))
T = ROOT / "research_pdca/experiment_1y/tables"
d = pd.concat([pd.read_csv(T / f"entries_{s}_window.csv", encoding="utf-8-sig", parse_dates=["time"]) for s in ("big", "small")])
d = d[d.source == ORIG]
for f, v in FORMS.items():
    for extra in (0.0, 0.6):
        x = run(mk, pick(d, v[4]), f, extra).net.dropna()
        print(f, extra, len(x), round((x > 0).mean() * 100, 1), round(x.sum(), 1))
