# AI-assumed, alt-route experiment (観測専用 / READY通知不可 / 売買未使用). Columns only; no outcomes.
import glob
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / 'research_pdca/v9_maride/tables'
CUT = pd.Timestamp('2024-02-01')

a = pd.read_csv(HERE / 'dride26_exits.csv', comment='#',
                usecols=['row', 'N', 'side', 'attempt', 'in_utc', 'in_price', 'stop_price', 'target_price', 'R_pips'],
                parse_dates=['in_utc'])
parts = []
for f in sorted(glob.glob(str(ROOT / 'data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz'))):
    d = pd.read_csv(f, usecols=['DateTime', 'BidOpen', 'BidHigh', 'BidLow', 'BidClose'])
    d.index = pd.to_datetime(d.pop('DateTime'), format='%m/%d/%Y %H:%M:%S.%f')
    parts.append(d[d.index < CUT])
m = pd.concat(parts).sort_index()
m = m[~m.index.duplicated()]
m.columns = ['o', 'h', 'l', 'c']


def bars(rule, width):
    b = m.resample(rule).agg({'o': 'first', 'h': 'max', 'l': 'min', 'c': 'last'}).dropna()
    b['end'] = b.index + pd.Timedelta(width)
    return b


B = {k: bars(*v) for k, v in {'5': ('5min', '5min'), '60': ('60min', '60min'),
                              '4h': ('4h', '4h'), 'd': ('1D', '1D')}.items()}
first = a[a.attempt == 1].groupby(['row', 'N']).in_utc.first()

out = []
for r in a.itertuples():
    t, sg, R = r.in_utc, 1 if r.side == 'BUY' else -1, r.R_pips / 100
    # only bars whose whole interval ends at or before in_utc
    H = {k: b.iloc[:b['end'].searchsorted(t, side='right')] for k, b in B.items()}
    c5, c60, c4, cd = (H[k].c.values for k in ('5', '60', '4h', 'd'))
    h5, h60 = H['5'], H['60']

    def side(c):
        return sg * (c[-1] - c[-20:].mean()) / R if len(c) >= 20 else np.nan

    def slope(c, k):
        return sg * (c[-20:].mean() - c[-20 - k:-k].mean()) / R if len(c) >= 20 + k else np.nan

    def run(c, k):
        return sg * (c[-1] - c[-1 - k]) / R if len(c) > k else np.nan

    rng = pos = np.nan
    if len(h60) >= 24:
        hi, lo = h60.h.values[-24:].max(), h60.l.values[-24:].min()
        rng = (hi - lo) / R
        if hi > lo:
            pos = (r.in_price - lo) / (hi - lo) if sg > 0 else (hi - r.in_price) / (hi - lo)
    atr = lambda b, n: (b.h.values[-n:] - b.l.values[-n:]).mean() / R if len(b) >= n else np.nan
    t0 = t - pd.Timedelta('24h')
    n_have = m.index.searchsorted(t) - m.index.searchsorted(t0)
    out.append(dict(
        row=r.row, N=r.N, side=r.side, attempt=r.attempt, in_utc=t,
        hours_since_first=(t - first[(r.row, r.N)]).total_seconds() / 3600,
        prev_stops=r.attempt - 1,
        ma60_side=side(c60), ma60_slope=slope(c60, 5),
        ma4h_side=side(c4), ma4h_slope=slope(c4, 3),
        mad_side=side(cd),
        run24=run(c60, 24), run72=run(c60, 72),
        range24_R=rng, pos24=pos,
        atr5_R=atr(h5, 12), atr60_R=atr(h60, 14),
        last5_body=sg * (h5.c.values[-1] - h5.o.values[-1]) / R if len(h5) else np.nan,
        m5_run12=run(c5, 12),
        hour_utc=t.hour, weekday=t.weekday(),
        gap_bars=1440 - n_have))

o = pd.DataFrame(out)
p = HERE / 'dride27_columns.csv'
with open(p, 'w') as f:
    f.write('# AI-assumed, experiment only (観測専用 / READY通知不可 / 売買未使用). Per attempt of dride26_exits; columns only, no outcomes. '
            'Bid data < 2024-02-01, only bars complete by in_utc. sg=+1 BUY/-1 SELL, R=R_pips/100. ma*_side=sg*(last close-SMA20)/R; '
            'slope=sg*SMA20 change/R (60m 5 bars, 4h 3); run*=sg*60m close change/R; pos24 0=losing end,1=winning end; '
            'atr=mean high-low/R; weekday 0=Mon; gap_bars=1440 minus 1m bars in prior 24h (includes weekend closure). Blank=not enough bars.\n')
    o.to_csv(f, index=False, float_format='%.4f')
print(len(o))
print(o.isna().sum()[lambda s: s > 0].to_dict())
print(o.describe().loc[['min', 'max']].T.to_string())
