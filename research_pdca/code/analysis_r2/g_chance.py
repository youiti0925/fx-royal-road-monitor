"""Round 2: how likely are the two main splits by chance?  Month-block permutation is overkill here; plain label permutation (20000) on TRAIN."""
from common2 import *
mkt = train_market(); ctx = Context(mkt); rng = np.random.default_rng(7)
def perm(R, mask, n=20000):
    d = R[mask].mean() - R[~mask].mean(); k = mask.sum(); c = 0
    for _ in range(n):
        p = rng.permutation(len(R)); c += abs(R[p[:k]].mean() - R[p[k:]].mean()) >= abs(d)
    return d, c / n
sw = current(mkt, ctx, "SWEEP"); ob = current(mkt, ctx, "ORB")
d, p = perm(sw.R.values, (sw.prev_day_dir_align > 0).values); print(f"SWEEP with vs against prev-day direction: diff {d:+.3f} R, two-sided permutation p = {p:.4f}  (51 features screened -> Bonferroni p = {min(1, p*51):.3f})")
late = (sw.signal_bar.dt.hour >= 12).values; d, p = perm(sw.R.values, late); print(f"SWEEP signal bar 12-15 vs 07-11: diff {d:+.3f}, p = {p:.4f}")
soft = ((sw.prev_day_dir_align > 0) | late).values; d, p = perm(sw.R.values, soft); print(f"SWEEP soft rule kept vs removed: diff {d:+.3f}, p = {p:.4f}, kept n={soft.sum()} meanR={sw.R[soft].mean():+.3f}, removed n={(~soft).sum()} meanR={sw.R[~soft].mean():+.3f}")
mon = (ob.entry_time.dt.weekday == 0).values; d, p = perm(ob.R.values, mon); print(f"ORB Monday vs Tue-Fri: diff {d:+.3f}, p = {p:.4f} (worst of 5 weekdays -> x5 = {min(1, p*5):.3f})")
# the same Monday test on ALL first breaks, including those the prev-day filter rejects (independent extra evidence inside TRAIN)
from d_rules import orb
