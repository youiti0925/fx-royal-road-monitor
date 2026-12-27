#include <stdint.h>
/* lo/hi: exit-side prices for this side. cut = exclusive end. */
void walk(long n, const double *lo, const double *hi, const double *op, const long *i, int s,
          const double *stop, const double *tgt, const long *cut, long *x, int *kind, double *px) {
  for (long k = 0; k < n; k++) {
    x[k] = -1; kind[k] = 0; px[k] = 0;
    for (long j = i[k]; j < cut[k]; j++) {
      if (s > 0 ? lo[j] <= stop[k] : hi[j] >= stop[k]) {
        x[k] = j; kind[k] = 1; px[k] = s > 0 ? (op[j] < stop[k] ? op[j] : stop[k]) : (op[j] > stop[k] ? op[j] : stop[k]); break; }
      if (s > 0 ? hi[j] >= tgt[k] - 1e-9 : lo[j] <= tgt[k] + 1e-9) { x[k] = j; kind[k] = 2; px[k] = tgt[k]; break; }
    }
  }
}
/* first minute in [i,cut) that touches level (-1 none) and the worst adverse exit-side price up to and including it */
void touch(long n, const double *lo, const double *hi, const long *i, int s, const double *lv, const long *cut,
           long *x, double *worst) {
  for (long k = 0; k < n; k++) {
    x[k] = -1; double w = s > 0 ? 1e18 : -1e18;
    for (long j = i[k]; j < cut[k]; j++) {
      if (s > 0) { if (lo[j] < w) w = lo[j]; if (hi[j] >= lv[k] - 1e-9) { x[k] = j; break; } }
      else { if (hi[j] > w) w = hi[j]; if (lo[j] <= lv[k] + 1e-9) { x[k] = j; break; } }
    }
    worst[k] = w;
  }
}
/* first entry-frame bar >= b whose close is beyond level: returns bar or -1 */
void closeout(long n, long m, const double *cl, const long *b, int s, const double *lv, long *out) {
  for (long k = 0; k < n; k++) {
    out[k] = -1;
    for (long j = b[k]; j < m; j++) if (s * (cl[j] - lv[k]) < 0) { out[k] = j; break; }
  }
}
