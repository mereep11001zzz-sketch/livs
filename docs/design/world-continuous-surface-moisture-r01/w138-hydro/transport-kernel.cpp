#include <cmath>
#include <cstddef>
extern "C" {
void advect5(const double* input, const double* f, const double* pf, double* out, double* work, int H, int W) {
 const int N=H*W;
 auto step=[&](const double* q,const double* c,double* a) {
  for(int y=0; y<H; ++y) {
   for(int x=0; x<W; ++x) {
    int i=y*W+x,west=y*W+((x+W-1)%W),east=y*W+((x+1)%W);
    double v=q[i]-q[i]*c[i]-q[i]*c[N+i]-q[i]*c[2*N+i]-q[i]*c[3*N+i];
    v+=q[west]*c[west]+q[east]*c[N+east];
    if(y<H-1) v+=q[i+W]*c[2*N+i+W];
    if(y>0) v+=q[i-W]*c[3*N+i-W];
    a[i]=v;
   }
  }
 };
 step(input,f,out);step(out,f,work);step(work,pf,out);step(out,pf,work);step(work,pf,out);
}
}
