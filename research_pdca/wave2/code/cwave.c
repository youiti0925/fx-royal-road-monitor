#include <math.h>
/* Unbanded DTW with |a-b| cost, identical operation order to the old app; returns cost/(n+m). */
void dtw_batch(const double *a, int n, const double *tm, int nt, int m, double *out) {
    double prev[130], cur[130];
    for (int k = 0; k < nt; k++) {
        const double *b = tm + (long)k * m;
        for (int j = 0; j <= m; j++) prev[j] = INFINITY;
        prev[0] = 0.0;
        for (int i = 1; i <= n; i++) {
            double ai = a[i - 1];
            cur[0] = INFINITY;
            for (int j = 1; j <= m; j++) {
                double d = fabs(ai - b[j - 1]);
                double x = prev[j];
                if (cur[j - 1] < x) x = cur[j - 1];
                if (prev[j - 1] < x) x = prev[j - 1];
                cur[j] = d + x;
            }
            for (int j = 0; j <= m; j++) prev[j] = cur[j];
        }
        out[k] = prev[m] / (n + m);
    }
}
/* Perceptually important points: endpoints fixed, add the point with max vertical distance to the segment
   joining its neighbours. order[k] = index added at step k (first two are the endpoints). */
void pip(const double *y, int n, int K, int *order) {
    int pts[32];
    int np = 2;
    pts[0] = 0; pts[1] = n - 1; order[0] = 0; order[1] = n - 1;
    for (int k = 2; k < K; k++) {
        double best = -1.0; int bi = -1, bs = 0;
        for (int s = 0; s + 1 < np; s++) {
            int i0 = pts[s], i1 = pts[s + 1];
            if (i1 - i0 < 2) continue;
            double slope = (y[i1] - y[i0]) / (i1 - i0);
            for (int i = i0 + 1; i < i1; i++) {
                double d = fabs(y[i] - (y[i0] + slope * (i - i0)));
                if (d > best) { best = d; bi = i; bs = s; }
            }
        }
        if (bi < 0) { for (; k < K; k++) order[k] = -1; return; }
        for (int j = np; j > bs + 1; j--) pts[j] = pts[j - 1];
        pts[bs + 1] = bi; np++; order[k] = bi;
    }
}
