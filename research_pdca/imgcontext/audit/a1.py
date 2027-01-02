"""Auditor step 1 (own code, no outcome): hashes, totals, thirds, reliability, overlap with the old 120."""
import hashlib, json, sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import spearmanr
H = Path(__file__).resolve().parents[1]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
print("key hash ok", sha(H/"key/key.csv") == (H/"key/key.sha256").read_text().split()[0])
print("ans hash ok", sha(H/"out/answers.csv") == (H/"out/answers.sha256").read_text().split()[0], sha(H/"out/answers.csv")[:12])
key = pd.read_csv(H/"key/key.csv"); ans = pd.read_csv(H/"out/answers.csv")
ans["image"] = ans.file.str[:4]
print("rows", len(ans), "unique", ans.image.nunique(), "valid", ans[list("abcde")].isin([0,5,10,15,20]).all().all())
d = key.merge(ans, on="image"); d["total"] = d[list("abcde")].sum(axis=1)
d["session"] = d.image.str[1:].astype(int)//80   # readers took 80 consecutive names
sess = json.loads((H/"out/sessions.json").read_text())
chk = pd.Series({k[:4]: v for k, v in sess.items()})
print("sessions = name//80:", d.groupby("session").image.apply(lambda s: chk[s].nunique()).eq(1).all(), chk.nunique())
o = d[d.is_dup == 0].copy(); c = d[d.is_dup == 1]
print("originals", len(o), "copies", len(c), "dup key (pair,tf,eid) among originals", o.duplicated(["pair","tf","eid"]).sum())
# copies really byte-identical
same = [ (H/"img"/f"{r.image}.png").read_bytes() == (H/"img"/f"{r.dup_of}.png").read_bytes() for r in c.itertuples()]
print("copies byte-identical", sum(same), "/", len(same))
allh = pd.Series({p.name: hashlib.md5(p.read_bytes()).hexdigest() for p in sorted((H/"img").glob("c*.png"))})
print("png files", len(allh), "distinct", allh.nunique())
m = c.merge(o[["image","total","session"]+list("abcde")], left_on="dup_of", right_on="image", suffixes=("","_o"))
for name, g in (("all", m), ("same", m[m.session==m.session_o]), ("cross", m[m.session!=m.session_o])):
    print("rel", name, len(g), "MAD", round(np.abs(g.total-g.total_o).mean(),2), "rho", round(spearmanr(g.total,g.total_o)[0],3))
# thirds within session
o["third"] = "mid"
for s, g in o.groupby("session"):
    idx = g.sort_values(["total","tie"]).index; k = len(idx)//3
    o.loc[idx[:k],"third"] = "low"; o.loc[idx[-k:],"third"] = "high"
sc = pd.read_csv(H/"out/scored.csv").set_index("image")
print("thirds equal to scorer:", (o.set_index("image").third == sc.third.reindex(o.image.values)).all(), o.third.value_counts().to_dict())
print("total by session\n", o.groupby("session").total.agg(["count","mean","std","min","max"]).round(1))
print("score dist", o.total.describe().round(1).to_dict()); print(o[list("abcde")].mean().round(1).to_dict())
print("total>=60 share", (o.total>=60).mean().round(3))
# overlap with the previous 120
old = pd.read_csv(H.parent/"imgfilter/key/key_p2.csv")
print("old cols", list(old.columns))
oldk = set(zip(old.pair, old.tf, old.eid))
print("same (pair,tf,eid) as old 120:", sum((r.pair,r.tf,r.eid) in oldk for r in o.itertuples()))
o.to_csv(Path(__file__).parent/"a1_scored.csv", index=False)
print("dates", o.t_decision_utc.min(), o.t_decision_utc.max())
