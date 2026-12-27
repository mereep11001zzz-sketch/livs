#include <algorithm>
#include <cmath>
#include <cstdint>
extern "C" void raster(const double*p,const int64_t*f,const double*s,long count,int W,int H,double*zz,uint8_t*out){
 for(long i=0;i<count;++i){
 const double *a=p+3*f[3*i],*b=p+3*f[3*i+1],*c=p+3*f[3*i+2];
 int x0=std::max(0,(int)std::floor(std::min({a[0],b[0],c[0]}))),x1=std::min(W-1,(int)std::ceil(std::max({a[0],b[0],c[0]})));
 int y0=std::max(0,(int)std::floor(std::min({a[1],b[1],c[1]}))),y1=std::min(H-1,(int)std::ceil(std::max({a[1],b[1],c[1]})));
 double d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);
 if(std::abs(d)<1e-10)continue;
 for(int y=y0;y<=y1;++y)for(int x=x0;x<=x1;++x){
 double xx=x+.5,yy=y+.5;
 double w0=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/d;
 double w1=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/d;
 double w2=1-w0-w1,z=w0*a[2]+w1*b[2]+w2*c[2]; long q=y*W+x;
 if(w0>=-1e-9&&w1>=-1e-9&&w2>=-1e-9&&z>zz[q]){
 zz[q]=z;double sh=w0*s[f[3*i]]+w1*s[f[3*i+1]]+w2*s[f[3*i+2]];
 out[3*q]=out[3*q+1]=(uint8_t)std::clamp(sh*208.,0.,255.);out[3*q+2]=(uint8_t)std::clamp(sh*205.,0.,255.);
 }
 }
 }
}
