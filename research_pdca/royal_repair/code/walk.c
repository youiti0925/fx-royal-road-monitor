/* one trade per row on 1-minute bid/ask. res: 1 finished, 0 still open at end of data.
   ctype 0: stop is a price touched by the exit side. ctype 1: body close (bid close of an entry-frame bar) beyond the
   level, exit at the next minute's open. Same minute stop and target = stop. */
void walk(long n, long m, const long *start, const signed char *side, const signed char *ctype, const double *stop,
          const double *target, int bidonly,
          const double *bo, const double *bh, const double *bl, const double *bc,
          const double *ao, const double *ah, const double *al, const unsigned char *barend,
          double *pin, double *pout, long *xi, signed char *res){
  for(long j=0;j<n;j++){
    long i=start[j]; res[j]=0; xi[j]=-1; pin[j]=0; pout[j]=0;
    if(i<0 || i>=m) continue;
    int s=side[j], ct=ctype[j]; double st=stop[j], tg=target[j];
    const double *eo = (bidonly||s<0)?bo:ao;
    const double *o = (bidonly||s>0)?bo:ao, *h=(bidonly||s>0)?bh:ah, *l=(bidonly||s>0)?bl:al;
    pin[j]=eo[i];
    long first=i;
    for(;i<m;i++){
      if(!ct && (s>0 ? l[i]<=st+1e-9 : h[i]>=st-1e-9)){
        pout[j] = (s>0 ? o[i]<=st : o[i]>=st) ? o[i] : st; res[j]=1; xi[j]=i; break; }
      if(s>0 ? h[i]>=tg-1e-9 : l[i]<=tg+1e-9){
        pout[j] = (i==first && (s>0 ? o[i]>=tg : o[i]<=tg)) ? o[i] : tg; res[j]=1; xi[j]=i; break; }
      if(ct && barend[i] && s*(bc[i]-st)<0){
        if(i+1<m){ pout[j]=o[i+1]; res[j]=1; xi[j]=i+1; }
        break; }
    }
  }
}
