"""実験。観測専用。FZ9: PREREG_clean.md の「線の場面の見つけ方」23 個だけで、水平・首・斜めの線の場面を作る。勝ち負けは計算しない。
順: run <h|neck|slant> <YYYY-MM> → out <YYYY-MM>...。 足は線の場面の控え bars.pkl(1分足から作った 5分・15分・1時間・4時間・日。区切りは文に無い)。
文で決まらず仮に選んだ所(答えの表を開く前に決めた):
 c1 足の区切りは控えのまま(4時間はNY時刻合わせ、日足は22:00)。1時間・4時間の山谷は 2022-02-11 より後の足だけ(前の足は左側だけ)。
 c2 水平の抜け(8): K の足の終値は側に数えない。右の足が閉じた時に 5分足が無ければ直前の足を K。
 c3 水平の抜けの後の状態(15)は抜けの足から読み始める。後で (8) の逆の抜けが出たら「別の足の抜け」で終わり。
 c4 止まった(5): 足 k は窓の中(1本前は窓の外でもよい)。終わり(反対側も)の次から探す。ATR は終わりの足の物。窓の終わりで6本ない時は数えない。
 c5 役割(6): 新しい方の z 1つだけ(上下合わせて)。「z か次の足の実体」の ATR は z の物。「zより前の反対側の止まった」= 抜ける向きと逆の側から来て止まり、止まりが終わった足が z の始まりまでに閉じた物。
 c6 まとめ(4): 「山谷の足が新しい」は足の閉じた時刻。抜けの回数・止まったは窓の中。
 c7 首(9): ATR は今の足(n-1番)。「a と最後の山より後の終値」= a の後の全部の足。三尊が上回りで落ちたら二つの山は探さない。線の値段 = 首。
 c8 首・斜めの線が「今ある」: 5分足 j の抜けは、j が閉じた時に閉じている足の本数 n で引いた線。15分の線も 5分ごとに見る。
 c9 返しの ATR(首・斜め)は返しの足が閉じた時に閉じている線の足の ATR。色は終値と始値。
 c10 代表(19)の差は、返しの足の時の線の値と戻りの足の安値(高値)の差。「同じ線」= 種類・足・2点(水平は山谷の足と山か谷か)。
 c11 月の区切りは場面の時刻(世界時)。R/X をまたぐ同じ時刻は無いとして 1つにまとめる。
FZ9b(表と照らした後の直し。出力は step_fz9b_blind_line.csv.gz):
 c3 をやめた(水平も (8) の逆の抜けでは追うのをやめない)/(5) の反対側は端とちょうど同じも入る(表に合わせ小数のまま比べる=MODE 0)
 /1・4時間の止まった・抜けは 2022-02-11 より後の足だけ/抜けの日本の日付が 2022-02-11〜2024-01-31 の外と 3 日(23)は落とす
 /(19) の差は戻りの足の時の線の値
 /(7) の上の足の山谷は、左の足も窓(600本・800本)の中にある物だけ/(13) の旗の手前の動きは線と逆向き(前の書き方は向きが逆だった)。MODE 1・2 は 0.001円の整数で比べた時(端を入れる・入れない)の数え(出力には使わない)。
"""
import ctypes as ct, pickle, subprocess, sys, time
from pathlib import Path
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
H_ = Path(__file__).resolve().parents[1]
W = Path("/tmp/claude-0/s/297670254253/scratchpad/fz9b"); W.mkdir(exist_ok=True)
T0 = time.time()
B = pickle.load(open("/tmp/claude-0/s/297670254253/scratchpad/fz/bars.pkl", "rb"))
START = np.datetime64("2022-02-11", "ns")
END = {k: B["end"][k].astype("datetime64[ns]") for k in B["end"]}
A = {k: tuple(np.ascontiguousarray(x, float) for x in v) for k, v in B["arr"].items()}
DUR = {"M5": 5, "M15": 15, "H1": 60, "H4": 240}
def atr_of(tf):
    o, h, l, c = A[tf]; pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h, pc) - np.minimum(l, pc); tr[0] = h[0] - l[0]
    return np.ascontiguousarray(pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values)
ATR = {k: atr_of(k) for k in A}
e5 = END["M5"]; O5, H5, L5, C5 = A["M5"]; N5 = len(C5); atr5 = ATR["M5"]
CNT = {tf: np.ascontiguousarray(np.searchsorted(END[tf], e5, "right"), np.int64) for tf in A}
EPS = 1e-9

def pivots(x, left, right, strict_left):
    n = len(x); ok = np.zeros(n, bool); ok[left:n - right] = True
    for k in range(1, left + 1):
        p = np.roll(x, k); ok &= (x > p) if strict_left else (x >= p)
    for k in range(1, right + 1):
        ok &= x >= np.roll(x, -k)
    return np.nonzero(ok)[0]

# ---------------- 抜けの状態(15)
class Machine:
    def __init__(s, sgn, start, val, ratr):
        s.sgn = sgn; s.pos = start; s.val = val; s.ratr = ratr; s.cur = None; s.st = 0; s.br = {}
    def to(s, upto):
        g = s.sgn
        for j in range(s.pos, min(upto + 1, N5)):
            y = s.val(j); d = g * (C5[j] - y)
            if s.st == 0:
                if d > EPS:
                    s.cur = dict(k=j, y=y, pull=None, ret=None); s.br[j] = s.cur; s.st = 1
            elif s.st == 1:
                pd_ = g * (C5[j - 1] - s.val(j - 1))
                if d <= EPS: s.st = 0
                elif pd_ >= 0.3 * atr5[j - 1] - EPS and g * (C5[j] - C5[j - 1]) > EPS: s.st = 2
            else:
                r = s.cur
                if -d >= 0.3 * atr5[j] - EPS: s.st = 0
                elif r["pull"] is None:
                    if (L5[j] - y if g > 0 else y - H5[j]) <= 0.01 + EPS: r["pull"] = j
                elif r["ret"] is None:
                    over = C5[j] > H5[j - 1] + EPS if g > 0 else C5[j] < L5[j - 1] - EPS
                    if over and g * (C5[j] - O5[j]) > EPS and d > 0.25 * s.ratr(j) + EPS: r["ret"] = j; r["yret"] = y
        s.pos = max(s.pos, min(upto + 1, N5))

def month_range(mon):
    a = np.datetime64(mon + "-01", "ns"); b = (np.datetime64(mon, "M") + np.timedelta64(1, "M")).astype("datetime64[ns]")
    return int(np.searchsorted(e5, a - np.timedelta64(4, "D"), "right")), int(np.searchsorted(e5, b, "left")), a, b

def row(**kw):
    return kw

# ---------------- 首(9・10)
def neck_lines(tf, n, piv, top):
    o, h, l, c = A[tf]; x = h if top else -l; other = l if top else -h; cl = c if top else -c
    i0 = np.searchsorted(piv, n - 210); i1 = np.searchsorted(piv, n - 3, "right")
    P = piv[i0:i1]
    if len(P) < 2: return None
    at = ATR[tf][n - 1]; got = None
    if len(P) >= 3:
        a, b, e = (int(v) for v in P[-3:])
        if b - a >= 2 and e - b >= 2 and x[b] > x[a] + EPS and x[b] > x[e] + EPS and abs(x[a] - x[e]) <= 0.5 * at + EPS:
            neck = min(other[a + 1:b].min(), other[b + 1:e].min()); got = (2, a, e, neck, x[b])
    if got is None:
        a, e = (int(v) for v in P[-2:])
        if e - a >= 4 and abs(x[a] - x[e]) <= 0.5 * at + EPS:
            got = (3, a, e, other[a + 1:e].min(), max(x[a], x[e]))
    if got is None: return None
    kind, a, e, neck, peak = got
    if (cl[a + 1:n] > peak + 0.01 + EPS).any(): return None
    return kind, a, e, float(neck if top else -neck)

# ---------------- 斜め(11〜13)
def sline(x, c, piv, born, N, atr):
    i0, i1 = np.searchsorted(piv, (born - N, born - 2))
    P = piv[i0:i1]
    if len(P) < 4: return None
    V = x[P]; s0 = P[int(np.argmax(V))]
    E = P[np.abs(P - s0) >= 20]
    if not len(E): return None
    p1 = np.minimum(E, s0); p2 = np.maximum(E, s0); s = (x[p2] - x[p1]) / (p2 - p1); v1 = x[p1]
    lo = p1.min(); J = np.arange(lo, born)
    D = c[lo:born][None, :] - (v1[:, None] + s[:, None] * (J[None, :] - p1[:, None]))
    D[J[None, :] < p1[:, None]] = -np.inf
    good = np.nonzero(D.max(1) <= 0.001 + EPS)[0]
    if not len(good): return None
    tol = 0.25 * atr + EPS; order = good[np.argsort(-np.abs(s[good]), kind="stable")]
    best = None
    for q in order:
        sl = abs(s[q])
        if best is not None and sl < best[0][0] - EPS: break
        mid = P[(P >= p1[q] + 4) & (P <= p2[q] - 4)]
        if len(mid) < 2: continue
        near = mid[np.abs(x[mid] - (v1[q] + s[q] * (mid - p1[q]))) <= tol]
        tc = []
        for k in near:
            if not tc or k - tc[-1] >= 4: tc.append(int(k))
        if len(tc) < 2: continue
        key = (sl, len(tc), int(p2[q]))
        if best is None or (key[1], key[2]) > (best[0][1], best[0][2]): best = (key, (int(p1[q]), int(p2[q]), float(s[q]), tc))
    return best[1] if best else None

def named(tf, U, Lw, born):
    o, h, l, c = A[tf]
    p1u, p2u, su, tu = U; p1d, p2d, sd, td = Lw
    left = max(p1u, p1d)
    if born - left < 10: return False
    up = lambda x: h[p1u] + su * (x - p1u); dn = lambda x: l[p1d] + sd * (x - p1d)
    w0 = up(left) - dn(left); wn = up(born) - dn(born)
    if not (w0 > 0 and wn > 0): return False
    def dr(s): return 0 if abs(s * (born - left)) <= 0.25 * w0 + EPS else (1 if s > 0 else -1)
    du, dd = dr(su), dr(sd); r = wn / w0
    if r <= 0.75 + EPS:
        return (du == dd and du != 0) or (du == -1 and dd == 1) or (du == 0 and dd == 1) or (du == -1 and dd == 0)
    if r <= 1.25 + EPS and du == dd and du != 0 and born - left <= 100:
        a = max(0, left - (born - left))
        if left > a:
            mid = (up(left) + dn(left)) / 2
            rise = mid - l[a:left].min() >= 2 * w0 - EPS; fall = h[a:left].max() - mid >= 2 * w0 - EPS   # rise=手前が上げ(下から来た)
            return rise != fall and du == (-1 if rise else 1)
    return False

def born_info(tf, born, ph, pl, cache):
    if born in cache: return cache[born]
    o, h, l, c = A[tf]; at = ATR[tf][born - 1]; up = dn = None; pairs = []
    for N in (210, 120, 60):
        if born < N: continue
        U = sline(h, c, ph, born, N, at); D = sline(-l, -c, pl, born, N, at)
        if D is not None: D = (D[0], D[1], -D[2], D[3])
        if up is None: up = U
        if dn is None: dn = D
        if U is not None and D is not None and named(tf, U, D, born):
            left = max(U[0], D[0])
            ok = any(k >= left for k in [U[0], U[1]] + U[3]) and any(k >= left for k in [D[0], D[1]] + D[3])
            pairs.append((U, D, ok))
    cache[born] = (up, dn, pairs); return cache[born]

def slant_set(tf, n, ph, pl, cache):
    out = {}; first = None; pick = None
    born = n
    while born > max(n - 24, 60):
        up, dn, pairs = born_info(tf, born, ph, pl, cache)
        if up is not None: out[(1, up[0], up[1])] = up[2]
        if dn is not None: out[(-1, dn[0], dn[1])] = dn[2]
        for U, D, ok in pairs:
            if first is None: first = (U, D)
            if ok and pick is None: pick = (U, D)
        born -= 1
    pick = pick or first
    if pick:
        out[(1, pick[0][0], pick[0][1])] = pick[0][2]; out[(-1, pick[1][0], pick[1][1])] = pick[1][2]
    return out

def run_born(mon):
    """斜めの born ごとの線を先に作る(時間で切って続きから)"""
    k0, k1, a_, b_ = month_range(mon)
    for tf in ("M15", "M5"):
        f = W / f"born_{mon}_{tf}.pkl"; cache = pickle.load(open(f, "rb")) if f.exists() else {}
        h, l = A[tf][1], A[tf][2]; ph = pivots(h, 2, 2, False); pl = pivots(-l, 2, 2, False)
        lo = max(61, int(CNT[tf][k0]) - 23); hi = int(CNT[tf][min(k1, N5) - 1]); left = 0
        for born in range(lo, hi + 1):
            if born in cache: continue
            if time.time() - T0 > 50: left = hi + 1 - born; break
            born_info(tf, born, ph, pl, cache)
        pickle.dump(cache, open(f, "wb"))
        print("born", mon, tf, len(cache), "残り", left, round(time.time() - T0), "秒", flush=True)

def run_lines(kind, mon):
    k0, k1, a_, b_ = month_range(mon); rows = []
    for tf in ("M15", "M5"):
        o, h, l, c = A[tf]; cnt = CNT[tf]; et = END[tf]; atrt = ATR[tf]
        ph = pivots(h, 2, 2, False); pl = pivots(-l, 2, 2, False)
        ratr = lambda j, cnt=cnt, atrt=atrt: atrt[cnt[j] - 1]
        machines = {}; last_n = None; cur = []
        cache = pickle.load(open(W / f"born_{mon}_{tf}.pkl", "rb")) if kind == "slant" else {}
        for k in range(k0, k1):
            n = int(cnt[k])
            if n != last_n:
                last_n = n; cur = []
                if kind == "neck":
                    for top, piv in ((True, ph), (False, pl)):
                        g = neck_lines(tf, n, piv, top)
                        if g:
                            typ, a, e, price = g; sg = -1 if top else 1
                            cur.append((("N", typ, tf, a, e, sg, price), sg, e, (lambda j, price=price: price), 0.0))
                else:
                    for (side, a, b), sl in slant_set(tf, n, ph, pl, cache).items():
                        va = h[a] if side > 0 else l[a]
                        val = lambda j, va=va, sl=sl, a=a, cnt=cnt: va + sl * (cnt[j - 1] - a)
                        cur.append((("S", 1, tf, a, b, side, 0.0), side, b, val, sl))
            for key, sg, last, val, sl in cur:
                m = machines.get(key)
                if m is None:
                    if last + 2 >= len(et): continue
                    st = int(np.searchsorted(e5, et[last + 2], "right"))
                    m = machines[key] = Machine(sg, st, val, ratr)
                if k < m.pos - 49: pass
                m.to(k)
                r = m.br.get(k)
                if r is None: continue
                m.to(k + 48)
                if r["ret"] is None or r["ret"] - k > 48: continue
                _, typ, tf_, a, b, side, price = key
                if key[0] == "N":
                    x = h if sg < 0 else l; va, vb, slope = x[a], x[b], (x[b] - x[a]) / (b - a)
                else:
                    x = h if side > 0 else l; va, vb, slope = x[a], x[b], sl
                rows.append(row(type=typ, tf=tf, side=sg, lid=(typ if key[0] == "N" else 1, tf, int(a), int(b), sg),
                                p1t=et[a], p1v=float(va), p2t=et[b], p2v=float(vb), lv=float(r["y"]), k=k, pull=r["pull"], ret=r["ret"],
                                yret=float(r["yret"]), ypull=float(val(r["pull"])), slope=float(slope)))
        print(kind, mon, tf, len(rows), round(time.time() - T0), "秒", flush=True)
        pickle.dump(rows, open(W / f"{kind}_{mon}_{tf}.pkl", "wb"))

# ---------------- 水平(3〜8)は C
CSRC = r'''
#include <math.h>
#include <stdlib.h>
#define E 1e-9
typedef struct { const double *o,*h,*l,*c,*atr; } Bars;
typedef struct { int id,tf,i,peak; double p; int role,lt3,up,stops; double pend; double dist; } Ln;
static int cmp(const void *x,const void *y){ const Ln*a=x,*b=y;
 if(a->role!=b->role) return b->role-a->role; if(a->lt3!=b->lt3) return b->lt3-a->lt3; if(a->up!=b->up) return b->up-a->up;
 if(a->stops!=b->stops) return b->stops-a->stops; if(a->pend!=b->pend) return a->pend<b->pend?1:-1;
 if(a->tf!=b->tf) return b->tf-a->tf; if(a->dist!=b->dist) return a->dist<b->dist?-1:1;
 if(a->peak!=b->peak) return b->peak-a->peak; return a->i-b->i; }
/* tf: 0=15分 1=1時間 2=4時間 */
int MODE=0; int NE=0; int EQ[200000],EJ[200000],ER[200000]; int STOPS[20000];
void eval(int k,int nl,const int*ltf,const int*li,const int*lk,const int*lpeak,const double*lp,
 const double*const*ba,const long long*const*ends,const long long*cnt3,
 const double*o5,const double*h5,const double*l5,const double*c5,const double*a5,const long long*e5,
 int n4p,const int*p4,const double*v4,int ndp,const int*pd,const double*vd,long long nh4,long long nd,double atr4,int*kept){
 static Ln ln[4000]; int n=0; static int stop_side[2000]; static int stop_end[2000];
 for(int q=0;q<nl;q++){ int tf=ltf[q]; int i=li[q]; long long m=cnt3[tf]; int rng= tf==0?960:(tf==1?240:60); int lr= tf==0?2:5;
  if(i<m-rng || i>m-1-lr) continue; if(lk[q]>k) continue;
  const double*h=ba[tf*5+1],*l=ba[tf*5+2],*c=ba[tf*5+3],*at=ba[tf*5+4]; const long long*et=ends[tf]; double p=lp[q];
  int w0=(int)(m-rng); if(w0<0)w0=0; while(w0<m && et[w0]<=1644537600000000000LL) w0++;
  int ns=0,s=w0>1?w0:1;
  while(s<m){ int prev = c[s-1]>p+0.03+E?1:(c[s-1]<p-0.03-E?-1:0);
   if(prev && l[s]<=p+0.03+E && h[s]>=p-0.03-E){ int j,done=0; for(j=s;j<s+6&&j<m;j++){ int side=c[j]>p+0.03+E?1:(c[j]<p-0.03-E?-1:0);
        if(side==prev && prev*(c[j]-p)>=at[j]-E){ if(ns<2000){stop_side[ns]=prev; stop_end[ns]=j; ns++;} done=1; break; }
        long long di=llround(c[j]*1000)-llround(p*1000); int raw= prev==1? c[j]<=p-0.03 : c[j]>=p+0.03;
        if(MODE==0 && di==-prev*30 && NE<200000){EQ[NE]=q; EJ[NE]=j; ER[NE]=raw; NE++;}
        if(MODE==0? raw : (MODE==1? -prev*di>=30 : -prev*di>30)){done=1;break;} }
      if(done) s=j+1; else s=s+6; }
   else s++; }
  int br=0,last=0; for(int j=w0;j<m;j++){ int side=c[j]>p+0.03+E?1:(c[j]<p-0.03-E?-1:0); if(side){ if(last && side!=last) br++; last=side; } }
  int role=0;
  for(int z=k-1; z>=lk[q]+1; z--){ int d=0;
    for(int g=1;g>=-1;g-=2){ if(g*(c5[z]-p)>=0.3*a5[z]-E && g*(c5[z]-o5[z])>E && g*(c5[z+1]-c5[z])>E && g*(c5[z-1]-p)<0.3*a5[z]-E
        && (fabs(c5[z]-o5[z])>=a5[z]-E || fabs(c5[z+1]-o5[z+1])>=a5[z]-E)){ d=g; break; } }
    if(d){ if(br<3){ int cnt=0; for(int t=0;t<ns;t++) if(stop_side[t]==-d && et[stop_end[t]]<=e5[z-1]) cnt++;
             if(cnt>=2){ int back=0; for(int j=z;j<=k;j++) if(d*(c5[j]-p)<-0.10-E){back=1;break;} if(!back) role=1; } }
       break; } }
  int up=0; if(tf<2){ for(int t=0;t<n4p;t++){ if(p4[t]>=nh4-598 && p4[t]<=nh4-3 && fabs(v4[t]-p)<=0.25*atr4+E){up=1;break;} } }
  else { for(int t=0;t<ndp;t++){ if(pd[t]>=nd-795 && pd[t]<=nd-6 && fabs(vd[t]-p)<=0.25*atr4+E){up=1;break;} } }
  STOPS[q]=ns;
  Ln*x=&ln[n++]; x->id=q; x->tf=tf; x->i=i; x->peak=lpeak[q]; x->p=p; x->role=role; x->lt3=br<3; x->up=up; x->stops=ns; x->pend=(double)(et[i]/1000000000LL);
  x->dist=floor(fabs(p-c5[k])/0.001+0.5);
 }
 qsort(ln,n,sizeof(Ln),cmp);
 static double kp[4000]; int nk=0;
 for(int a=0;a<n;a++){ int drop=0; for(int b=0;b<nk;b++) if(fabs(ln[a].p-kp[b])<=0.03+E){drop=1;break;}
   if(!drop){ kp[nk++]=ln[a].p; kept[ln[a].id]=1; } }
}
'''

def run_h(mon):
    (W / f"h_{mon}.c").write_text(CSRC)
    so = W / f"h_{mon}.so"
    subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", str(so), str(W / f"h_{mon}.c"), "-lm"], check=True)
    lib = ct.CDLL(str(so)); k0, k1, a_, b_ = month_range(mon)
    TF = ("M15", "H1", "H4"); lines = []
    for t, tf in enumerate(TF):
        o, h, l, c = A[tf]; et = END[tf]; lr = 2 if tf == "M15" else 5
        first = int(np.searchsorted(et, START, "right"))
        for peak, x in ((1, h), (0, -l)):
            for i in pivots(x, lr, lr, tf != "M15"):
                if i < first: continue
                i = int(i); conf = et[i + lr]
                if conf > e5[k1 - 1] or i + 1200 < np.searchsorted(et, e5[k0], "right"): continue
                K = int(np.searchsorted(e5, conf, "right")) - 1
                lines.append((t, i, K, peak, float(h[i] if peak else l[i])))
    nl = len(lines)
    ltf, li, lk, lpk = (np.ascontiguousarray([x[j] for x in lines], np.int32) for j in range(4))
    lp = np.ascontiguousarray([x[4] for x in lines], float)
    # (8) 抜けの足は線ごとに決まる
    flips = []; byk = {}
    for q, (t, i, K, peak, p) in enumerate(lines):
        rng = (960, 240, 60)[t]; tf = TF[t]
        stop_i = min(i + rng + 2, len(END[tf]) - 1)
        hi = min(k1 + 60, int(np.searchsorted(e5, END[tf][stop_i], "right")) + 60, N5)
        seg = C5[K + 1:hi]
        side = np.where(seg > p + 0.03 + EPS, 1, np.where(seg < p - 0.03 - EPS, -1, 0))
        nz = np.nonzero(side)[0]; v = side[nz]
        prev = np.r_[-1 if peak else 1, v[:-1]]
        fl = [(int(K + 1 + j), int(s)) for j, s, pv in zip(nz, v, prev) if s != pv]
        flips.append(fl)
        for j, s in fl:
            if k0 <= j < k1: byk.setdefault(j, []).append((q, s))
    ptr = lambda a: a.ctypes.data_as(ct.c_void_p)
    atrs = {tf: ATR[tf] for tf in TF}; ends = {tf: np.ascontiguousarray(END[tf].astype(np.int64)) for tf in TF}
    ba = (ct.c_void_p * 15)(); ep = (ct.c_void_p * 3)()
    for t, tf in enumerate(TF):
        for j in range(4): ba[t * 5 + j] = ptr(A[tf][j])
        ba[t * 5 + 4] = ptr(atrs[tf]); ep[t] = ptr(ends[tf])
    def hp(tf, n):
        o, h, l, c = A[tf]
        idx = np.r_[pivots(h, n, n, False), pivots(-l, n, n, False)]; val = np.r_[h[pivots(h, n, n, False)], l[pivots(-l, n, n, False)]]
        return np.ascontiguousarray(idx, np.int32), np.ascontiguousarray(val, float)
    p4, v4 = hp("H4", 2); pdd, vd = hp("D", 5)
    ec = np.ascontiguousarray(e5.astype(np.int64)); a5c = np.ascontiguousarray(atr5)
    kept = np.zeros(nl, np.int32); rows = [[], [], []]; done = 0; edge = {}
    ck = W / f"h_{mon}.ckpt"
    if ck.exists(): done, rows, edge = pickle.load(open(ck, "rb"))
    todo = sorted(byk)
    gmode = ct.c_int.in_dll(lib, "MODE"); gne = ct.c_int.in_dll(lib, "NE")
    EQ, EJ, ER = (np.ctypeslib.as_array((ct.c_int * 200000).in_dll(lib, x)) for x in ("EQ", "EJ", "ER"))
    STOPS = np.ctypeslib.as_array((ct.c_int * 20000).in_dll(lib, "STOPS"))
    assert nl <= 4000
    while done < len(todo) and time.time() - T0 < 45:
        k = todo[done]; done += 1
        cnt3 = np.ascontiguousarray([CNT[tf][k] for tf in TF], np.int64)
        nh4 = int(CNT["H4"][k]); nd = int(CNT["D"][k])
        for mode in (0, 1, 2):
            gmode.value = mode; gne.value = 0; kept[:] = 0
            lib.eval(ct.c_int(k), ct.c_int(nl), ptr(ltf), ptr(li), ptr(lk), ptr(lpk), ptr(lp), ba, ep, ptr(cnt3),
                     ptr(A["M5"][0]), ptr(A["M5"][1]), ptr(A["M5"][2]), ptr(A["M5"][3]), ptr(a5c), ptr(ec),
                     ct.c_int(len(p4)), ptr(p4), ptr(v4), ct.c_int(len(pdd)), ptr(pdd), ptr(vd), ct.c_longlong(nh4), ct.c_longlong(nd),
                     ct.c_double(ATR["H4"][nh4 - 1]), ptr(kept))
            for e_ in range(gne.value):
                t_, i_, _, pk_, _p = lines[EQ[e_]]
                edge[(TF[t_], i_, pk_, int(EJ[e_]))] = int(ER[e_])
            for q, sd in byk[k]:
                if not kept[q]: continue
                t, i, K, peak, p = lines[q]
                m = Machine(sd, k, (lambda j, p=p: p), lambda j: atr5[j]); m.to(k + 48)
                r = m.br.get(k)
                if r is None or r["ret"] is None or r["ret"] - k > 48: continue
                tf = TF[t]
                rows[mode].append(row(type=4, tf=tf, side=sd, lid=(4, tf, i, peak), p1t=END[tf][i], p1v=p, p2t=END[tf][i], p2v=p, lv=p, k=k,
                                pull=r["pull"], ret=r["ret"], yret=p, ypull=p, slope=0.0, stops=int(STOPS[q])))
    pickle.dump((done, rows, edge), open(ck, "wb"))
    if done == len(todo): pickle.dump((rows, edge), open(W / f"h_{mon}_all.pkl", "wb"))
    print("h", mon, done, "/", len(todo), "行", len(rows[0]), "線", nl, round(time.time() - T0), "秒")

# ---------------- まとめ(18・19・21)
NAMES = {1: "斜め", 2: "三尊", 3: "二山", 4: "水平"}
SKIP = {"2023-12-25", "2023-12-26", "2024-01-02"}
def in_period(k):
    d = str(e5[k] + np.timedelta64(9 * 60 - 1, "m"))[:10]
    return "2022-02-11" <= d <= "2024-01-31" and d not in SKIP
def out(mons):
    allrows = []
    for mon in mons:
        _, _, a, b = month_range(mon)
        rs = list(pickle.load(open(W / f"h_{mon}_all.pkl", "rb"))[0][0])
        for kind in ("neck", "slant"):
            rs += pickle.load(open(W / f"{kind}_{mon}_M5.pkl", "rb"))   # M15 と M5 の両方が入る
        allrows += [r for r in rs if a <= e5[r["ret"]] < b and in_period(r["k"])]
    groups = {}
    for r in allrows: groups.setdefault((r["ret"], r["side"]), []).append(r)
    tforder = {"H4": 0, "H1": 1, "M15": 2, "M5": 3}; res = []
    for (ret, side), g in sorted(groups.items()):
        latest = {}
        for r in g:
            if r["lid"] not in latest or r["k"] > latest[r["lid"]]["k"]: latest[r["lid"]] = r
        def key(r):
            z = latest[r["lid"]]; j = z["pull"]
            diff = round(abs((L5[j] if side > 0 else H5[j]) - z["ypull"]), 6)
            return ({1: 0, 2: 1, 3: 1, 4: 2}[r["type"]], diff, tforder[r["tf"]], r["lv"], r["p1t"], r["p2t"])
        best = min(g, key=key)
        same = [r for r in g if r["lid"] == best["lid"]]
        z = min(same, key=lambda r: r["pull"]); k = latest[best["lid"]]["k"]; lb = latest[best["lid"]]
        t = lambda x: str(x)[:16]
        res.append({"場面の時刻": t(e5[ret]), "向き": "買い" if side > 0 else "売り", "線の種類": NAMES[best["type"]], "種類": best["type"], "足": best["tf"],
                    "点1時刻": t(best["p1t"]), "点1値段": round(best["p1v"], 3), "点2時刻": t(best["p2t"]), "点2値段": round(best["p2v"], 3),
                    "線の値段": round(lb["lv"], 3), "触れた時刻": t(e5[z["pull"]]), "抜けた足": t(e5[k]), "行の数": len(g)})
    X = pd.DataFrame(res)
    X.to_csv(H_ / "tables/step_fz9b_blind_line.csv.gz", index=False, compression="gzip")
    pickle.dump(allrows, open(W / "rows.pkl", "wb"))
    print("行", len(allrows), "場面", len(X), X["線の種類"].value_counts().to_dict())

if __name__ == "__main__":
    a = sys.argv[1]
    if a == "run":
        if sys.argv[2] == "h": run_h(sys.argv[3])
        elif sys.argv[2] == "born": run_born(sys.argv[3])
        else: run_lines(sys.argv[2], sys.argv[3])
    else: out(sys.argv[2:])
