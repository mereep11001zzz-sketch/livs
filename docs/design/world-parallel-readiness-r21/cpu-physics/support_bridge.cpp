#include "support_bridge.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <new>
namespace {
constexpr double g=9.81, W=120, m=W/g, I=m*(1./12.+.04);
constexpr double k=10000., c=240., kb=40000., cb=420.;
struct S {std::array<double,16> d{};};
struct F{double l,r,b0,b1;};
double force(double z,double t,double vz,double w,double x,double y,double cap,double stiff,double damping){
 const double r=x-.7;
 const double gap=z+r*std::sin(t)-y;
 const double vy=vz+r*std::cos(t)*w;
 // An unpenetrated point cannot receive force. No tension or impulse from a withdrawn support.
 if(gap>=0 || cap<=0) return 0;
 return std::clamp(-stiff*gap-damping*vy,0.,cap);
}
F forces(const S& s,double xl,double cl,double xr,double cr) {
 auto a=s.d; const double z=a[1],t=a[2],v=a[3],w=a[4];
 return {force(z,t,v,w,xl,1.,cl,k,c),force(z,t,v,w,xr,1.,cr,k,c),
 force(z,t,v,w,0,.4,100000.,kb,cb),force(z,t,v,w,1,.4,100000.,kb,cb)};
}
double energy(S const&s){return .5*m*s.d[3]*s.d[3]+.5*I*s.d[4]*s.d[4]+W*s.d[1];}
bool inputs(double xl,double cl,double xr,double cr,int n){
 return std::isfinite(xl)&&std::isfinite(xr)&&std::isfinite(cl)&&std::isfinite(cr)
 &&xl>=0&&xr<=1&&xl<xr&&cl>=0&&cr>=0&&cl<=10000&&cr<=10000&&n>=8&&n<=256;
}
}
extern "C" void* livs_r21_support_create(){auto s=new(std::nothrow) S; if(s){s->d[1]=1.;s->d[15]=energy(*s);}return s;}
extern "C" void livs_r21_support_destroy(void* p){delete static_cast<S*>(p);}
extern "C" int livs_r21_support_step_n(void* p,double xl,double cl,double xr,double cr,int n){
 if(!p||!inputs(xl,cl,xr,cr,n))return 0;
 auto s= *static_cast<S*>(p); const double dt=1./(60*n);
 std::array<double,6> a{};
 for(int j=0;j<n;j++){
  auto f=forces(s,xl,cl,xr,cr); const double sn=f.l+f.r+f.b0+f.b1;
  const double torque=std::cos(s.d[2]) *((xl-.7)*f.l+(xr-.7)*f.r-.7*f.b0+.3*f.b1);
  a[0]+=f.l;a[1]+=f.r;a[2]+=f.b0;a[3]+=f.b1;a[4]+=(f.l>0);a[5]+=(f.r>0);
  s.d[3]+=dt*(sn-W)/m;s.d[4]+=dt*torque/I;
  s.d[1]+=dt*s.d[3];s.d[2]+=dt*s.d[4];
 }
 s.d[0]++;
 for(int j=0;j<4;j++)s.d[5+j]=a[j]/n;
 auto f=forces(s,xl,cl,xr,cr);
 s.d[9]=f.l;s.d[10]=f.r;s.d[11]=f.b0;s.d[12]=f.b1;
 s.d[13]=a[4]/n;s.d[14]=a[5]/n;s.d[15]=energy(s);
 for(auto v:s.d)if(!std::isfinite(v))return 0;
 *static_cast<S*>(p)=s;return 1;
}
extern "C" int livs_r21_support_step(void* p,double xl,double cl,double xr,double cr){return livs_r21_support_step_n(p,xl,cl,xr,cr,32);}
extern "C" int livs_r21_support_state(void* p,double out[16]){if(!p||!out)return 0;std::memcpy(out,static_cast<S*>(p)->d.data(),16*sizeof(double));return 1;}
extern "C" size_t livs_r21_support_save(void* p,void* dest,size_t cap){
 if(!p)return 0;
 constexpr size_t n=16*sizeof(double);
 if(dest&&cap>=n)std::memcpy(dest,static_cast<S*>(p)->d.data(),n);
 return n;
}
extern "C" void* livs_r21_support_load(const void* src,size_t len){
 if(!src||len!=16*sizeof(double))return nullptr;
 S s;std::memcpy(s.d.data(),src,len);
 for(double v:s.d)if(!std::isfinite(v))return nullptr;
 if(s.d[0]<0||std::floor(s.d[0])!=s.d[0]||s.d[13]<0||s.d[13]>1||s.d[14]<0||s.d[14]>1)return nullptr;
 for(int j=5;j<=12;j++)if(s.d[j]<0)return nullptr;
 if(std::abs(s.d[15]-energy(s))>1.e-7*std::max(1.,std::abs(s.d[15])))return nullptr;
 return new(std::nothrow) S(s);
}
