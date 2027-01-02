/* symmetric barrier test on 1-minute bid/ask. out: 1 win, 0 loss, -1 unresolved */
void sym(long n, long m, const long *start, const double *dist, int side,
         const double *entry_open, const double *h, const double *l, signed char *out){
  for(long j=0;j<n;j++){
    long i=start[j]; out[j]=-1;
    if(i>=m || !(dist[j]>0)) continue;
    double e=entry_open[i], t=e+side*dist[j], s=e-side*dist[j];
    for(;i<m;i++){
      if(side>0 ? l[i]<=s+1e-9 : h[i]>=s-1e-9){out[j]=0;break;}
      if(side>0 ? h[i]>=t-1e-9 : l[i]<=t+1e-9){out[j]=1;break;}
    }
  }
}
