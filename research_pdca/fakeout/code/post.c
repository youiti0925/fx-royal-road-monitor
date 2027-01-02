/* after a stop-out, on the exit side (hi/lo = bid for long, ask for short).
   ret: first minute after the stop (before end) where price is back at the entry fill, else -1.
   depth: furthest beyond the stop level from the stop minute to the return.
   a2: 1 = target reached before going one more stop distance beyond the stop level (from the stop on). */
void post(long n, long m, const long *xi, const long *end, const signed char *side, const signed char *ct,
          const double *pin, const double *lv, const double *tp, const double *bh, const double *bl,
          const double *ah, const double *al, long *ret, double *depth, signed char *a2){
  for(long j=0;j<n;j++){
    ret[j]=-1; depth[j]=0; a2[j]=0; if(xi[j]<0) continue;
    int s=side[j]; const double *h=s>0?bh:ah, *l=s>0?bl:al;
    long x=xi[j], first=ct[j]?x:x+1; double d=0, w=s*(lv[j]-(s>0?l[x]:h[x])); if(w>d) d=w;
    for(long i=first;i<m && i<end[j];i++){
      w=s*(lv[j]-(s>0?l[i]:h[i])); if(w>d) d=w;
      if(s*((s>0?h[i]:l[i])-pin[j])>=-1e-9){ ret[j]=i; break; } }
    depth[j]=d;
    double far=s*(pin[j]-lv[j]); if(far<0) far=-far; double fail=lv[j]-s*far;
    for(long i=first;i<m;i++){
      if(s*((s>0?l[i]:h[i])-fail)<=1e-9) break;
      if(s*((s>0?h[i]:l[i])-tp[j])>=-1e-9){ a2[j]=1; break; } }
  }
}
/* best move from the fill (first minute st) over [st, stop) on the exit side, in price */
void mfe(long n, const long *st, const long *stop, const signed char *side, const double *pin,
         const double *bh, const double *bl, const double *ah, const double *al, double *out){
  for(long j=0;j<n;j++){ int s=side[j]; double d=0;
    for(long i=st[j];i<stop[j];i++){ double w=s*((s>0?bh[i]:al[i])-pin[j]); if(w>d) d=w; }
    out[j]=d; }
}
