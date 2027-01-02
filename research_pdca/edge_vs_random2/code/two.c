/* two-sided stop orders on 1-minute bid/ask. side out: 0 no fill, +1 buy, -1 sell. pnl in price. */
void two(long n, const long *i0, const long *i1, const double *buy, const double *sell,
         const double *sl_long, const double *sl_short, const double *tp_long, const double *tp_short,
         const double *ao, const double *ah, const double *al, const double *ac,
         const double *bo, const double *bh, const double *bl, const double *bc,
         signed char *side, double *pnl){
  for(long j=0;j<n;j++){
    side[j]=0; pnl[j]=0;
    long i=i0[j], end=i1[j];
    if(end<0 || !(buy[j]>sell[j])) continue;
    int s=0; double e=0; long f=0;
    for(;i<end;i++){
      int b = ah[i]>=buy[j]-1e-9, a = bl[i]<=sell[j]+1e-9;
      if(b&&a){ s=1; e=ao[i]>buy[j]?ao[i]:buy[j]; side[j]=1; pnl[j]=sl_long[j]-e; s=2; break; }
      if(b){ s=1; e=ao[i]>buy[j]?ao[i]:buy[j]; f=i; break; }
      if(a){ s=-1; e=bo[i]<sell[j]?bo[i]:sell[j]; f=i; break; }
    }
    if(s==0 || s==2) continue;
    side[j]=s;
    double x=0; int done=0;
    for(i=f;i<end;i++){
      if(s>0){
        if(bl[i]<=sl_long[j]+1e-9){ x=(i>f && bo[i]<sl_long[j])?bo[i]:sl_long[j]; done=1; break; }
        if(i>f && bh[i]>=tp_long[j]-1e-9){ x=tp_long[j]; done=1; break; }
      } else {
        if(ah[i]>=sl_short[j]-1e-9){ x=(i>f && ao[i]>sl_short[j])?ao[i]:sl_short[j]; done=1; break; }
        if(i>f && al[i]<=tp_short[j]+1e-9){ x=tp_short[j]; done=1; break; }
      }
    }
    if(!done) x = s>0 ? bc[end-1] : ac[end-1];
    pnl[j] = s*(x-e);
  }
}
