/* 5つ目の実験の約定。買いの向きにそろえた出る側の1分足(o,h,l)で、損切りと利確のどちらが先か。
   始値が損切りの外なら始値で出る。同じ足で両方なら損切り。 */
void first_exit(const double *o, const double *h, const double *l, long n, long i,
                double stop, double target, long *at, double *px)
{
    for (long k = i; k < n; k++) {
        if (o[k] <= stop) { *at = k; *px = o[k]; return; }
        if (l[k] <= stop) { *at = k; *px = stop; return; }
        if (h[k] >= target) { *at = k; *px = target; return; }
    }
    *at = -1; *px = 0;
}
