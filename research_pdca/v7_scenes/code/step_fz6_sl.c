/* 手順FZ6(実験・観測専用)。斜めの線 1 本を、文(fz6_line_text.csv「斜めの線の引き方」)のとおりに引く。
   n を 5..ntot、窓 210・120・60 の順に全部。out: [a, b, 触れの数, 触れ...] / 傾き(符号つき)。a=-1 は線なし。 */
#include <math.h>
#define MT 52
void lines(const double *px, const double *cl, const double *atr, int off, int ntot, const int *P, int np, int up, int *iout, double *sout) {
  static const int WIN[3] = {210, 120, 60};
  double sign = up ? 1.0 : -1.0;
  int lo[3] = {0, 0, 0}, hi = 0;
  for (int n = 0; n <= ntot; n++) {
    while (hi < np && P[hi] <= n - 3) hi++;
    for (int w = 0; w < 3; w++) {
      int *o = iout + ((long)n * 3 + w) * (MT + 3); double *so = sout + (long)n * 3 + w;
      o[0] = -1; *so = 0;
      int N = WIN[w];
      while (lo[w] < np && P[lo[w]] < n - N) lo[w]++;
      int cnt = hi - lo[w];
      if (n < N || cnt < 4) continue;
      double tol = .25 * atr[n - 1 - off];
      int s = P[lo[w]];
      for (int k = lo[w] + 1; k < hi; k++) if (sign * px[P[k]] > sign * px[s]) s = P[k];
      double bsl = -1; int bc = 0, bb = -1, ba = 0, bt[MT];  double bsig = 0;
      for (int k = lo[w]; k < hi; k++) {
        int e = P[k]; if (e - s < 20 && s - e < 20) continue;
        int a = s < e ? s : e, b = s < e ? e : s;
        double ya = sign * px[a], sl = (sign * px[b] - ya) / (b - a), as = fabs(sl);
        if (bb >= 0 && as < bsl) continue;
        int t[MT], nt = 0;
        for (int q = lo[w]; q < hi; q++) {
          int i = P[q]; if (i < a + 4 || i > b - 4) continue;
          if (fabs(sign * px[i] - (ya + sl * (i - a))) <= tol && (!nt || i - t[nt - 1] >= 4) && nt < MT) t[nt++] = i;
        }
        if (nt < 2) continue;
        if (bb >= 0 && !(as > bsl || nt > bc || (nt == bc && b > bb))) continue;
        int bad = 0;
        for (int i = a; i < n; i++) if (sign * cl[i] > ya + sl * (i - a) + .001) { bad = 1; break; }
        if (bad) continue;
        bsl = as; bc = nt; bb = b; ba = a; bsig = sign * sl;
        for (int q = 0; q < nt; q++) bt[q] = t[q];
      }
      if (bb >= 0) { o[0] = ba; o[1] = bb; o[2] = bc; for (int q = 0; q < bc; q++) o[3 + q] = bt[q]; *so = bsig; }
    }
  }
}
