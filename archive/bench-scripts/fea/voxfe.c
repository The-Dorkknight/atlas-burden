/* Copyright (c) 2026 Matthew Armstrong (https://github.com/The-Dorkknight)
 * Required Notice: Copyright Matthew Armstrong (https://github.com/The-Dorkknight)
 * Licensed under the PolyForm Noncommercial License 1.0.0. No warranty.
 *
 * Small voxel finite-element solver for sliced parts: 8-node cubes, matrix-free multigrid-preconditioned CG,
 * linear stiffness + linear buckling.  Called from fea.py through ctypes.  Units: mm, MPa, N.            */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
#define ML 6
typedef float real;
typedef struct { int nx,ny,nz; long nn,na,ne; real *E; unsigned char *fix;      /* dense grid */
  int *id,*nd,(*en)[8]; real *ee; long *ks; unsigned char *cf;                    /* plastic only */
  real *dinv,*x,*b,*r,*d,*q; } Lev;
static Lev L[ML]; static int NL=0;
static double KE[24][24], BC[6][24];      /* unit cube, E=1; strain at the centre (per h) */
static double Bg[8][6][24], DN[8][8][3];  /* gauss-point strain matrices and shape gradients */
static double D[6][6]; static float KF[24][24]; static double H=0.2;
static const int NO[8][3]={{0,0,0},{1,0,0},{1,1,0},{0,1,0},{0,0,1},{1,0,1},{1,1,1},{0,1,1}};
static void bmat(double x,double y,double z,double B[6][24],double dn[8][3]){
  memset(B,0,sizeof(double)*144);
  for(int a=0;a<8;a++){double X=NO[a][0]?x:1-x,Y=NO[a][1]?y:1-y,Z=NO[a][2]?z:1-z;
    double gx=(NO[a][0]?1:-1)*Y*Z,gy=X*(NO[a][1]?1:-1)*Z,gz=X*Y*(NO[a][2]?1:-1);
    dn[a][0]=gx;dn[a][1]=gy;dn[a][2]=gz;
    B[0][3*a]=gx;B[1][3*a+1]=gy;B[2][3*a+2]=gz;
    B[3][3*a]=gy;B[3][3*a+1]=gx;B[4][3*a+1]=gz;B[4][3*a+2]=gy;B[5][3*a]=gz;B[5][3*a+2]=gx;}
}
static void setup_ke(double nu){
  double c=1/((1+nu)*(1-2*nu)); memset(D,0,sizeof D); memset(KE,0,sizeof KE);
  for(int i=0;i<3;i++)for(int j=0;j<3;j++)D[i][j]=c*(i==j?1-nu:nu);
  for(int i=3;i<6;i++)D[i][i]=0.5/(1+nu);
  double g[2]={0.5-0.5/sqrt(3),0.5+0.5/sqrt(3)}; int q=0; double t[8][3];
  for(int i=0;i<2;i++)for(int j=0;j<2;j++)for(int k=0;k<2;k++,q++){
    bmat(g[i],g[j],g[k],Bg[q],DN[q]);
    double DB[6][24]={{0}};
    for(int a=0;a<6;a++)for(int b=0;b<24;b++)for(int m=0;m<6;m++)DB[a][b]+=D[a][m]*Bg[q][m][b];
    for(int a=0;a<24;a++)for(int b=0;b<24;b++)for(int m=0;m<6;m++)KE[a][b]+=Bg[q][m][a]*DB[m][b]/8;}
  bmat(.5,.5,.5,BC,t);
  for(int a=0;a<24;a++)for(int b=0;b<24;b++)KF[a][b]=KE[a][b];
}
#define NID(l,i,j,k) (((long)(k)*((l)->ny+1)+(j))*((l)->nx+1)+(i))
static inline void nodes(Lev*l,int i,int j,int k,long n[8]){for(int a=0;a<8;a++)n[a]=NID(l,i+NO[a][0],j+NO[a][1],k+NO[a][2]);}
/* dense y = K x (reactions) */
static void apply_dense(Lev*l,double h,const double*x,double*y){
  memset(y,0,8*3*l->nn);
  for(int c=0;c<2;c++){
  #pragma omp parallel for schedule(dynamic,2)
  for(int k=c;k<l->nz;k+=2)for(long e=l->ks[k];e<l->ks[k+1];e++){double u[24],f[24]={0};long n[8];
    for(int a=0;a<8;a++){n[a]=l->nd[l->en[e][a]];for(int m=0;m<3;m++)u[3*a+m]=x[3*n[a]+m];}
    for(int b=0;b<24;b++){double s=u[b]*l->ee[e]*h;for(int a=0;a<24;a++)f[a]+=KE[b][a]*s;}
    for(int a=0;a<8;a++)for(int m=0;m<3;m++)y[3*n[a]+m]+=f[3*a+m];}}}
#define APPLY(NAME,T,KK) \
static void NAME(Lev*l,double h,const T*restrict x,T*restrict y){ \
  _Pragma("omp parallel for") for(long d=0;d<3*l->na;d++)y[d]=0; \
  for(int c=0;c<2;c++){ _Pragma("omp parallel for schedule(dynamic,2)") \
  for(int k=c;k<l->nz;k+=2)for(long e=l->ks[k];e<l->ks[k+1];e++){const int*n=l->en[e];T u[24],f[24]={0}; \
    for(int a=0;a<8;a++)for(int m=0;m<3;m++)u[3*a+m]=x[3L*n[a]+m]; \
    T g=l->ee[e]*h; for(int b=0;b<24;b++){T s=u[b]*g;for(int a=0;a<24;a++)f[a]+=(T)KK[b][a]*s;} \
    for(int a=0;a<8;a++)for(int m=0;m<3;m++)y[3L*n[a]+m]+=f[3*a+m];}} \
  _Pragma("omp parallel for") for(long d=0;d<3*l->na;d++)if(l->cf[d])y[d]=0;}
APPLY(applyd,double,KE)
APPLY(applyf,float,KF)
static double HL(int lv){return H*(1<<lv);}
/* number the nodes that touch plastic, list the elements slab by slab, build the diagonal */
static void compact(int lv){Lev*l=&L[lv];long ne=0;l->id=malloc(4*l->nn);for(long i=0;i<l->nn;i++)l->id[i]=-1;
  l->ks=calloc(l->nz+1,sizeof(long));
  for(int k=0;k<l->nz;k++){l->ks[k]=ne;for(int j=0;j<l->ny;j++)for(int i=0;i<l->nx;i++)if(l->E[((long)k*l->ny+j)*l->nx+i]>0){ne++;long n[8];nodes(l,i,j,k,n);for(int a=0;a<8;a++)l->id[n[a]]=0;}}
  l->ks[l->nz]=l->ne=ne;long na=0;for(long i=0;i<l->nn;i++)if(!l->id[i])l->id[i]=na++;l->na=na;
  l->nd=malloc(4*na);for(long i=0;i<l->nn;i++)if(l->id[i]>=0)l->nd[l->id[i]]=i;
  l->en=malloc(32*ne);l->ee=malloc(4*ne);l->cf=malloc(3*na);
  real**v[6]={&l->dinv,&l->x,&l->b,&l->r,&l->d,&l->q};for(int t=0;t<6;t++)*v[t]=calloc(3*na,sizeof(real));
  long e=0;for(int k=0;k<l->nz;k++)for(int j=0;j<l->ny;j++)for(int i=0;i<l->nx;i++){real E=l->E[((long)k*l->ny+j)*l->nx+i];if(E<=0)continue;
    long n[8];nodes(l,i,j,k,n);l->ee[e]=E;for(int a=0;a<8;a++){int q=l->id[n[a]];l->en[e][a]=q;for(int m=0;m<3;m++)l->dinv[3L*q+m]+=E*HL(lv)*KE[3*a+m][3*a+m];}e++;}
  for(long i=0;i<na;i++)for(int m=0;m<3;m++){long d=3*i+m;l->cf[d]=l->fix[3L*l->nd[i]+m];l->dinv[d]=l->cf[d]?0:1/l->dinv[d];}
}
void fe_free(void){for(int i=0;i<NL;i++){Lev*l=&L[i];void*p[]={l->E,l->fix,l->id,l->nd,l->en,l->ee,l->ks,l->cf,l->dinv,l->x,l->b,l->r,l->d,l->q};for(int t=0;t<14;t++)free(p[t]);}NL=0;}
static void alloc_lev(Lev*l,int nx,int ny,int nz){memset(l,0,sizeof*l);l->nx=nx;l->ny=ny;l->nz=nz;l->nn=(long)(nx+1)*(ny+1)*(nz+1);
  l->E=calloc((long)nx*ny*nz,sizeof(real));l->fix=calloc(3*l->nn,1);}
/* E: modulus per voxel [z][y][x]; fix: per dof */
void fe_setup(int nx,int ny,int nz,double h,double nu,const float*E,const unsigned char*fix){
  fe_free();setup_ke(nu);H=h;alloc_lev(&L[0],nx,ny,nz);memcpy(L[0].E,E,sizeof(real)*(long)nx*ny*nz);memcpy(L[0].fix,fix,3*L[0].nn);NL=1;
  while(NL<ML&&L[NL-1].nx%2==0&&L[NL-1].ny%2==0&&L[NL-1].nz%2==0&&L[NL-1].nx>8){
    Lev*f=&L[NL-1],*c=&L[NL];alloc_lev(c,f->nx/2,f->ny/2,f->nz/2);
    for(int k=0;k<f->nz;k++)for(int j=0;j<f->ny;j++)for(int i=0;i<f->nx;i++)
      c->E[((long)(k/2)*c->ny+j/2)*c->nx+i/2]+=f->E[((long)k*f->ny+j)*f->nx+i]/8;
    for(int k=0;k<=c->nz;k++)for(int j=0;j<=c->ny;j++)for(int i=0;i<=c->nx;i++)for(int m=0;m<3;m++)
      c->fix[3*NID(c,i,j,k)+m]=f->fix[3*NID(f,2*i,2*j,2*k)+m];
    NL++;}
  for(int i=0;i<NL;i++)compact(i);
}
static void ijk(Lev*l,long n,int*i,int*j,int*k){long a=(long)(l->nx+1)*(l->ny+1);*k=n/a;n%=a;*j=n/(l->nx+1);*i=n%(l->nx+1);}
static void restrict_(Lev*f,Lev*c){
  #pragma omp parallel for schedule(static)
  for(long C=0;C<c->na;C++){int I,J,K;ijk(c,c->nd[C],&I,&J,&K);double s[3]={0};
    for(int dk=-1;dk<=1;dk++)for(int dj=-1;dj<=1;dj++)for(int di=-1;di<=1;di++){int i=2*I+di,j=2*J+dj,k=2*K+dk;
      if(i<0||j<0||k<0||i>f->nx||j>f->ny||k>f->nz)continue;long F=f->id[NID(f,i,j,k)];if(F<0)continue;double w=(di?.5:1)*(dj?.5:1)*(dk?.5:1);
      for(int m=0;m<3;m++)s[m]+=w*f->r[3*F+m];}
    for(int m=0;m<3;m++)c->b[3*C+m]=c->cf[3*C+m]?0:s[m];}}
static void prolong_(Lev*c,Lev*f){
  #pragma omp parallel for schedule(static)
  for(long F=0;F<f->na;F++){int i,j,k;ijk(f,f->nd[F],&i,&j,&k);double s[3]={0},w=((i&1)?.5:1)*((j&1)?.5:1)*((k&1)?.5:1);
    for(int a=0;a<=(i&1);a++)for(int b=0;b<=(j&1);b++)for(int g=0;g<=(k&1);g++){long C=c->id[NID(c,i/2+a,j/2+b,k/2+g)];if(C<0)continue;for(int m=0;m<3;m++)s[m]+=w*c->x[3*C+m];}
    for(int m=0;m<3;m++)if(!f->cf[3*F+m])f->x[3*F+m]+=s[m];}}
/* Chebyshev on D^-1 K; the largest eigenvalue of the unit cube scaled by its diagonal is bounded element-wise */
static double LMAX=0;
static void lmax(void){double v[24];for(int i=0;i<24;i++)v[i]=sin(3.7*i+1);double l=0;
  for(int t=0;t<300;t++){double w[24]={0},s=0;for(int a=0;a<24;a++)for(int b=0;b<24;b++)w[a]+=KE[a][b]*v[b]/KE[a][a];for(int a=0;a<24;a++)s+=w[a]*w[a];l=sqrt(s);for(int a=0;a<24;a++)v[a]=w[a]/l;}LMAX=l*1.02;}
static void smooth(int lv,int its,int zero){Lev*l=&L[lv];double hi=LMAX,lo=hi/(lv==NL-1?400:12),th=(hi+lo)/2,de=(hi-lo)/2,rho=de/th;long N=3*l->na;
  if(zero)memset(l->x,0,sizeof(real)*N);
  for(int t=0;t<its;t++){
    if(zero&&t==0)memcpy(l->r,l->b,sizeof(real)*N);else{applyf(l,HL(lv),l->x,l->q);
      #pragma omp parallel for
      for(long d=0;d<N;d++)l->r[d]=l->b[d]-l->q[d];}
    double a,b;if(t==0){a=1/th;b=0;}else{double rn=1/(2*th/de-rho);a=2*rn/de;b=rn*rho;rho=rn;}
    #pragma omp parallel for
    for(long d=0;d<N;d++){l->d[d]=a*l->dinv[d]*l->r[d]+b*l->d[d]*(t>0);l->x[d]+=l->d[d];}}}
static void vcycle(int lv){Lev*l=&L[lv];
  if(lv==NL-1){smooth(lv,60,1);return;}
  smooth(lv,3,1);applyf(l,HL(lv),l->x,l->q);long N=3*l->na;
  #pragma omp parallel for
  for(long d=0;d<N;d++)l->r[d]=l->cf[d]?0:l->b[d]-l->q[d];
  restrict_(l,&L[lv+1]);vcycle(lv+1);prolong_(&L[lv+1],l);smooth(lv,3,0);}
static double dot(const double*a,const double*b,long n){double s=0;
  #pragma omp parallel for reduction(+:s)
  for(long i=0;i<n;i++)s+=a[i]*b[i];return s;}
/* solve K u = f with u given on fixed dofs; returns iterations (negative if not converged) */
int fe_solve(double*u,const double*f,double tol,int maxit,double*res){
  Lev*l=&L[0];long N=3*l->na;if(LMAX==0)lmax();
  double*R=malloc(8*N),*P=calloc(N,8),*Q=malloc(8*N),*Rp=malloc(8*N),*U=calloc(N,8),*T=malloc(8*3*l->nn);
  apply_dense(l,H,u,T);
  for(long i=0;i<l->na;i++)for(int m=0;m<3;m++){long d=3*i+m,g=3L*l->nd[i]+m;R[d]=l->cf[d]?0:(f?f[g]:0)-T[g];}
  double r0=sqrt(dot(R,R,N)),rz=0,rr=r0;int it=0;
  if(r0>0)for(it=1;it<=maxit;it++){
    double sc=1/rr;
    #pragma omp parallel for
    for(long d=0;d<N;d++)l->b[d]=R[d]*sc;
    vcycle(0);double rzn=0,rzo=0;
    #pragma omp parallel for reduction(+:rzn,rzo)
    for(long d=0;d<N;d++){double z=l->x[d]/sc;rzn+=R[d]*z;if(it>1)rzo+=Rp[d]*z;}
    double be=it>1?(rzn-rzo)/rz:0;rz=rzn;if(be<0)be=0;
    #pragma omp parallel for
    for(long d=0;d<N;d++)P[d]=l->x[d]/sc+be*P[d];
    applyd(l,H,P,Q);double al=rz/dot(P,Q,N);
    #pragma omp parallel for
    for(long d=0;d<N;d++){Rp[d]=R[d];U[d]+=al*P[d];R[d]-=al*Q[d];}
    rr=sqrt(dot(R,R,N));if(rr<tol*r0)break;}
  for(long i=0;i<l->na;i++)for(int m=0;m<3;m++)u[3L*l->nd[i]+m]+=U[3*i+m];
  *res=r0>0?rr/r0:0;free(R);free(P);free(Q);free(Rp);free(U);free(T);return it>maxit?-maxit:it;}
void fe_force(const double*u,double*f){apply_dense(&L[0],H,u,f);}
/* von Mises stress of the plastic itself at every voxel centre (E0 = modulus of solid plastic), and sigma_zz etc */
void fe_stress(const double*u,double E0,float*vm,float*sig){Lev*l=&L[0];
  #pragma omp parallel for
  for(int k=0;k<l->nz;k++)for(int j=0;j<l->ny;j++)for(int i=0;i<l->nx;i++){long e=((long)k*l->ny+j)*l->nx+i;vm[e]=0;if(sig)memset(sig+6*e,0,24);if(l->E[e]<=0)continue;
    long n[8];nodes(l,i,j,k,n);double s[6]={0},g[6]={0};
    for(int a=0;a<8;a++)for(int m=0;m<3;m++)for(int q=0;q<6;q++)g[q]+=BC[q][3*a+m]*u[3*n[a]+m]/H;
    for(int a=0;a<6;a++)for(int b=0;b<6;b++)s[a]+=E0*D[a][b]*g[b];
    vm[e]=sqrt(.5*((s[0]-s[1])*(s[0]-s[1])+(s[1]-s[2])*(s[1]-s[2])+(s[2]-s[0])*(s[2]-s[0]))+3*(s[3]*s[3]+s[4]*s[4]+s[5]*s[5]));
    if(sig)for(int q=0;q<6;q++)sig[6*e+q]=s[q];}}
/* y = Kg x, geometric stiffness from element stress (stress of the plastic x density) */
void fe_kg(const float*sig,double E0,const double*x,double*y){Lev*l=&L[0];memset(y,0,8*3*l->nn);
  for(int c=0;c<2;c++){
  #pragma omp parallel for schedule(dynamic,2)
  for(int k=c;k<l->nz;k+=2)for(int j=0;j<l->ny;j++)for(int i=0;i<l->nx;i++){long e=((long)k*l->ny+j)*l->nx+i;double r=l->E[e]/E0;if(r<=0)continue;
    long n[8];nodes(l,i,j,k,n);const float*s=sig+6*e;double S[3][3]={{s[0],s[3],s[5]},{s[3],s[1],s[4]},{s[5],s[4],s[2]}};
    double w=r*H/8;
    for(int q=0;q<8;q++)for(int m=0;m<3;m++){double g[3]={0};for(int a=0;a<8;a++){double v=l->fix[3*n[a]+m]?0:x[3*n[a]+m];for(int t=0;t<3;t++)g[t]+=DN[q][a][t]*v;}
      double t[3];for(int p=0;p<3;p++)t[p]=S[p][0]*g[0]+S[p][1]*g[1]+S[p][2]*g[2];
      for(int a=0;a<8;a++)y[3*n[a]+m]+=w*(DN[q][a][0]*t[0]+DN[q][a][1]*t[1]+DN[q][a][2]*t[2]);}}}
  for(long d=0;d<3*l->nn;d++)if(l->fix[d])y[d]=0;}

/* ---- G-code beads -> solid fraction per voxel.  segs: x0,y0,x1,y1,width ; one layer per voxel in z ---- */
void raster(const float*seg,const int*lay,long n,int nx,int ny,int nz,double h,int ss,float*out){
  int W=nx*ss,Hh=ny*ss;double p=h/ss;memset(out,0,sizeof(float)*(long)nx*ny*nz);
  long*start=calloc(nz+1,sizeof(long));long c=0;for(int k=0;k<nz;k++){start[k]=c;while(c<n&&lay[c]==k)c++;}start[nz]=c;
  #pragma omp parallel
  {unsigned char*m=malloc((long)W*Hh);
  #pragma omp for schedule(dynamic,4)
  for(int k=0;k<nz;k++){memset(m,0,(long)W*Hh);
    for(long s=start[k];s<start[k+1];s++){const float*g=seg+5*s;double x0=g[0],y0=g[1],dx=g[2]-x0,dy=g[3]-y0,r=g[4]/2,L2=dx*dx+dy*dy;
      int i0=floor((fmin(x0,g[2])-r)/p),i1=ceil((fmax(x0,g[2])+r)/p),j0=floor((fmin(y0,g[3])-r)/p),j1=ceil((fmax(y0,g[3])+r)/p);
      if(i0<0)i0=0;if(j0<0)j0=0;if(i1>W-1)i1=W-1;if(j1>Hh-1)j1=Hh-1;
      for(int j=j0;j<=j1;j++){double y=(j+.5)*p-y0;for(int i=i0;i<=i1;i++){double x=(i+.5)*p-x0,t=L2>0?(x*dx+y*dy)/L2:0;t=t<0?0:t>1?1:t;double a=x-t*dx,b=y-t*dy;if(a*a+b*b<=r*r)m[(long)j*W+i]=1;}}}
    for(int j=0;j<Hh;j++)for(int i=0;i<W;i++)if(m[(long)j*W+i])out[((long)k*ny+j/ss)*nx+i/ss]+=1.f/(ss*ss);}
  free(m);}
  free(start);}
