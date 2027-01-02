/* EXACT neighbour search over an eligible PREFIX of a time-sorted library (LB_Keogh + early abandoning; a cosine
   top-kpre pass only chooses which candidates are scored first, it drops nothing): the earlier app's composite 0.75*exp(-DTW/(n+m), band 6) + 0.25*structure overlap; min_score; top-k. */
#include <math.h>
#include <stdlib.h>
#include <string.h>
#define W 60
#define P 64
#define BAND 6

double wm_dtw(const double *a, const double *b) {
    double prev[W + 1], cur[W + 1];
    for (int j = 0; j <= W; j++) prev[j] = INFINITY;
    prev[0] = 0.0;
    for (int i = 1; i <= W; i++) {
        int lo = i - BAND < 1 ? 1 : i - BAND, hi = i + BAND > W ? W : i + BAND;
        for (int j = 0; j <= W; j++) cur[j] = INFINITY;
        double left = INFINITY, ai = a[i - 1];
        for (int j = lo; j <= hi; j++) {
            double m = prev[j] < prev[j - 1] ? prev[j] : prev[j - 1];
            if (left < m) m = left;
            left = fabs(ai - b[j - 1]) + m;
            cur[j] = left;
        }
        memcpy(prev, cur, sizeof(cur));
    }
    return prev[W] / (2.0 * W);
}

static double struct_sim(const signed char *a, int na, const signed char *b, int nb, int K) {
    if (!na || !nb) return 0.0;
    int k = na < nb ? na : nb, m = 0;
    a += K - k; b += K - k;
    #pragma omp simd reduction(+:m)
    for (int i = 0; i < k; i++) m += a[i] == b[i];
    return (double)m / k;
}

typedef struct { float s; int i; } hp;
static void sift(hp *h, int n, int r) {
    for (;;) {
        int c = 2 * r + 1;
        if (c >= n) return;
        if (c + 1 < n && h[c + 1].s < h[c].s) c++;
        if (h[r].s <= h[c].s) return;
        hp t = h[r]; h[r] = h[c]; h[c] = t; r = c;
    }
}
typedef struct { double s; int i; } sc;
static int cmp(const void *a, const void *b) {
    const sc *x = a, *y = b;
    if (x->s != y->s) return x->s < y->s ? 1 : -1;
    return x->i - y->i;
}

/* same DTW, abandoned (returns INFINITY) once every cell of a row exceeds the limit on the total cost */
static double dtw_cut(const double *a, const double *b, double lim) {
    double buf[2][W + 2];
    double *prev = buf[0], *cur = buf[1];
    for (int j = 0; j <= W + 1; j++) prev[j] = cur[j] = INFINITY;
    prev[0] = 0.0;
    for (int i = 1; i <= W; i++) {
        int lo = i - BAND < 1 ? 1 : i - BAND, hi = i + BAND > W ? W : i + BAND;
        double left = INFINITY, ai = a[i - 1], best = INFINITY;
        cur[lo - 1] = INFINITY;
        for (int j = lo; j <= hi; j++) {
            double m = prev[j] < prev[j - 1] ? prev[j] : prev[j - 1];
            if (left < m) m = left;
            left = fabs(ai - b[j - 1]) + m;
            cur[j] = left;
            if (left < best) best = left;
        }
        if (best > lim) return INFINITY;
        if (hi < W) cur[hi + 1] = INFINITY;
        double *t = prev; prev = cur; cur = t;
    }
    return prev[W] / (2.0 * W);
}

void wm_search(int nq, const double *qv, const float *qf, const signed char *qs, const int *qn, const int *cut,
               const double *lv, const float *lf, const signed char *ls, const int *ln, int K,
               int kpre, int topk, double min_score, int *out_i, double *out_s) {
    #pragma omp parallel
    {
        hp *h = malloc(sizeof(hp) * kpre);
        float *d = NULL; char *seen = NULL; int cap = 0;
        sc *c = malloc(sizeof(sc) * topk);
        #pragma omp for schedule(dynamic, 8)
        for (int q = 0; q < nq; q++) {
            int n = cut[q], nh = 0, m = 0;
            if (n > cap) { cap = n * 2; d = realloc(d, sizeof(float) * cap); seen = realloc(seen, cap); }
            const float *a = qf + (size_t)q * P;
            const double *x = qv + (size_t)q * W;
            double up[W], dn[W];
            for (int j = 0; j < W; j++) {
                up[j] = -INFINITY; dn[j] = INFINITY;
                for (int k = j - BAND < 0 ? 0 : j - BAND; k <= j + BAND && k < W; k++) {
                    if (x[k] > up[j]) up[j] = x[k];
                    if (x[k] < dn[j]) dn[j] = x[k];
                }
            }
            for (int r = 0; r < n; r++) {
                const float *b = lf + (size_t)r * P;
                float s = 0;
                #pragma omp simd reduction(+:s)
                for (int j = 0; j < P; j++) s += a[j] * b[j];
                d[r] = s;
            }
            for (int r = 0; r < n; r++) {
                if (nh < kpre) {
                    h[nh].s = d[r]; h[nh].i = r; nh++;
                    if (nh == kpre) for (int y = kpre / 2 - 1; y >= 0; y--) sift(h, nh, y);
                } else if (d[r] > h[0].s) { h[0].s = d[r]; h[0].i = r; sift(h, nh, 0); }
            }
            if (n > 0) memset(seen, 0, (size_t)n);
            for (int y = 0; y < nh + n; y++) {
                int r = y < nh ? h[y].i : y - nh;
                if (seen[r]) continue;
                seen[r] = 1;
                /* score needed to enter: min_score, or the current k-th best */
                double need = m < topk ? min_score : c[0].s;
                double st = 0.25 * struct_sim(qs + (size_t)q * K, qn[q], ls + (size_t)r * K, ln[r], K);
                double req = (need - st) / 0.75;
                if (req > 1.0) continue;
                double lim = req > 0 ? -log(req) * 2.0 * W + 1e-9 : INFINITY;
                const double *b = lv + (size_t)r * W;
                if (lim < INFINITY) {
                    double lb = 0;
                    #pragma omp simd reduction(+:lb)
                    for (int j = 0; j < W; j++) {
                        double o = b[j] - up[j], u = dn[j] - b[j], v = o > u ? o : u;
                        lb += v > 0 ? v : 0;
                    }
                    if (lb > lim) continue;
                }
                double dist = dtw_cut(x, b, lim);
                if (dist == INFINITY) continue;
                double s = 0.75 * exp(-dist) + st;
                if (s < min_score) continue;
                /* c[] is a min-heap on (score, then later index is worse) */
                if (m < topk) {
                    int z = m++; c[z].s = s; c[z].i = r;
                    while (z > 0 && cmp(&c[z], &c[(z - 1) / 2]) > 0) { sc t = c[z]; c[z] = c[(z - 1) / 2]; c[(z - 1) / 2] = t; z = (z - 1) / 2; }
                } else {
                    sc nw = { s, r };
                    if (cmp(&nw, &c[0]) < 0) {
                        c[0] = nw;
                        int z = 0;
                        for (;;) {
                            int k = 2 * z + 1;
                            if (k >= m) break;
                            if (k + 1 < m && cmp(&c[k + 1], &c[k]) > 0) k++;
                            if (cmp(&c[k], &c[z]) <= 0) break;
                            sc t = c[z]; c[z] = c[k]; c[k] = t; z = k;
                        }
                    }
                }
            }
            qsort(c, m, sizeof(sc), cmp);
            for (int y = 0; y < topk; y++) {
                out_i[(size_t)q * topk + y] = y < m ? c[y].i : -1;
                out_s[(size_t)q * topk + y] = y < m ? c[y].s : NAN;
            }
        }
        free(h); free(d); free(seen); free(c);
    }
}
