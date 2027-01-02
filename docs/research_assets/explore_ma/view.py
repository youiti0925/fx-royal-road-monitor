import json
r=json.load(open('part_b.json'))
def f(k,v):
    if v['n']==0: return f"{k:26s} n=0"
    s=v['sub']
    return (f"{k:26s} n={v['n']:4d} w={v['win']*100:4.1f} be={v['be']*100:4.1f} R={v['R']:+.3f}[{v['R_ci'][0]:+.3f},{v['R_ci'][1]:+.3f}] pip={v['pips']:+.1f} pf={v['pf']:.2f} m={v['permonth']:.1f} st={v['streak']} wst={v['worst']:.2f} dd={v['dd']:.1f} tot={v['totR']:+.1f} bm={v['best_month']:+.1f}{v['best_name']} tail={v['ntail']} | "
      + " ".join(f"{s[p]['n']}:{s[p]['R']:+.2f}" if s[p]['n'] else "0" for p in ('P1','P2','P3')))
for sec in ('main','counter','every'):
    print('==',sec)
    for k,v in r[sec].items():
        line=f(k,v)
        if sec=='main' and k in r['rand']:
            x=r['rand'][k]; line+=f" || rnd {x['R']:+.3f}[{x['lo']:+.3f},{x['hi']:+.3f}] pct={x['pct']:.2f}"
        print(line)
t={}
for sec in ('main','counter','every'):
    for k,v in r[sec].items():
        for x in v.get('tail',[]): t[(x[0],x[1],x[2],x[4],x[3])]=1
print(len(t))
for x in sorted(t): print(x)
