#include "safety_bridge.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <cstdint>
#include <new>
#include <vector>
namespace {
constexpr double g=9.81,bench=.72,bodyR=.15,handR=.035,reach=.60,shoulder=1.05;
struct R{double x0,z0,x1,z1;};
struct V{double x,y,z;};
struct S{std::array<double,136> a{};std::array<double,10> cfg{};std::vector<R> rects;};
double norm(V a){return std::sqrt(a.x*a.x+a.y*a.y+a.z*a.z);}
V add(V a,V b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
V sub(V a,V b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
V mul(V a,double b){return {a.x*b,a.y*b,a.z*b};}
bool slab(double a,double b,double lo,double hi,double& t0,double& t1){
 double d=b-a;if(std::abs(d)<1e-15)return a>=lo&&a<=hi;
 double l=(lo-a)/d,h=(hi-a)/d;if(l>h)std::swap(l,h);t0=std::max(t0,l);t1=std::min(t1,h);return t0<=t1;
}
bool hit(V a,V b,R r,double rad){double lo=0,hi=1;return slab(a.x,b.x,r.x0-rad,r.x1+rad,lo,hi)&&slab(a.z,b.z,r.z0-rad,r.z1+rad,lo,hi);}
bool clear(S const&s,V a,V b,double rad,bool feet=false){
 for(auto r:s.rects)if(hit(a,b,r,rad))return false;
 if(feet&&hit(a,b,{s.a[64],s.a[65]-s.a[41],s.a[64]+s.a[40],s.a[65]+s.a[41]},rad))return false;
 return true;
}
bool arm_clear(S const&s,V s0,V s1,V h0,V h1){
 // Conservative AABB of swept shoulder-to-hand segment. Detect intermediate contacts, may reject safe corner near miss.
 for(auto r:s.rects){
  double x0=std::min({s0.x,s1.x,h0.x,h1.x})-handR,x1=std::max({s0.x,s1.x,h0.x,h1.x})+handR;
  double z0=std::min({s0.z,s1.z,h0.z,h1.z})-handR,z1=std::max({s0.z,s1.z,h0.z,h1.z})+handR;
  if(x0<=r.x1&&x1>=r.x0&&z0<=r.z1&&z1>=r.z0)return false;
 }
 return true;
}
int ix(int actor){return actor?25:16;}
V feet(S const&s,int i){int j=ix(i);return {s.a[j],0,s.a[j+1]};}
V hand(S const&s,int i){int j=ix(i);return {s.a[j+2],s.a[j+3],s.a[j+4]};}
int bi(int i){return i?53:43;}
V sh(S const&s,int i,V f){int j=bi(i);f.y=shoulder+s.a[j];f.z+=shoulder*std::sin(s.a[j+5]);return f;}
void setfeet(S&s,int i,V v){int j=ix(i);s.a[j]=v.x;s.a[j+1]=v.z;}
void sethand(S&s,int i,V v){int j=ix(i);s.a[j+2]=v.x;s.a[j+3]=v.y;s.a[j+4]=v.z;}
double inertia(S const&s){double L=s.a[40],d=.5*L-s.a[34];return s.a[42]/g*(L*L/12.+d*d);}
V point(S const&s,double x){double r=x-s.a[34];return {s.a[64]+s.a[34]+r*std::cos(s.a[2]),s.a[1]+r*std::sin(s.a[2]),s.a[65]};}
double hdist(S const&s,int i,double x){auto p=point(s,x),h=hand(s,i);return std::hypot(p.x-h.x,p.z-h.z);}
bool geom(S const&s,int actor,double x){
 auto p=point(s,x),h=hand(s,actor);
 return hdist(s,actor,x)<=.0200000001&&h.y>=p.y-.015&&h.y<=p.y+.025&&norm(sub(h,sh(s,actor,feet(s,actor))))<=reach+1e-10&&clear(s,h,h,handR);
}
struct Contact {double f{}, compression{}, closing{}, dissipation{};};
Contact contact(S const&s,int i,double x,double cap,double vy){
 auto p=point(s,x),h=hand(s,i);
 double r=x-s.a[34],v=s.a[3]+r*std::cos(s.a[2])*s.a[4];
 double closing=vy-v;
 if(cap<=0||!geom(s,i,x)||h.y<=p.y)return {0,0,closing,0};
 double d=h.y-p.y, elastic=std::clamp(10000*d,0.,cap);
 double f=std::clamp(10000*d+240*closing,0.,cap);
 // With limiting, the additional damping force always opposes relative motion.
 return {f,d,closing,std::max(0.,(f-elastic)*closing)};
}
double support(S const&s,int i,double x,double cap){
 return contact(s,i,x,cap,s.a[126+i]+s.a[3]+(x-s.a[34])*std::cos(s.a[2])*s.a[4]).f;
}
double benchforce(S const&s,double x){
 auto p=point(s,x);double d=bench-p.y;if(d<=0)return 0;
 return std::clamp(40000*d-420*(s.a[3]+(x-s.a[34])*std::cos(s.a[2])*s.a[4]),0.,100000.);
}
std::array<double,4> forces(S const&s,const double*c){return {support(s,0,c[2],c[5]),support(s,1,c[8],c[11]),benchforce(s,0),benchforce(s,s.a[40])};}
double energy(S const&s){return .5*(s.a[42]/g)*s.a[3]*s.a[3]+.5*inertia(s)*s.a[4]*s.a[4]+s.a[42]*s.a[1];}
double segdist(V a,V b){V v=sub(b,a);double q=v.x*v.x+v.z*v.z;double t=q?std::clamp(-(a.x*v.x+a.z*v.z)/q,0.,1.):0;auto p=add(a,mul(v,t));return std::hypot(p.x,p.z);}
bool beam_cross(S const&s,V h0,V h1){
 // Do not move from above to below through the beam span in its narrow z band.
 // Conservative sampled endpoint plus intersection with z-band, using linear interpolation.
 double l=0,u=1;auto p0=point(s,0),p1=point(s,s.a[40]);if(!slab(h0.x,h1.x,std::min(p0.x,p1.x),std::max(p0.x,p1.x),l,u)||!slab(h0.z,h1.z,s.a[65]-s.a[41],s.a[65]+s.a[41],l,u))return false;
 auto a=add(h0,mul(sub(h1,h0),l)),b=add(h0,mul(sub(h1,h0),u));
 auto by=[&](double x){double dx=p1.x-p0.x;return std::abs(dx)<1e-8?s.a[1]:p0.y+(x-p0.x)*(p1.y-p0.y)/dx;};
 return a.y>=by(a.x)&&b.y<by(b.x);
}
bool valid(S const&s){for(double a:s.a)if(!std::isfinite(a))return false;return s.a[34]>=0&&s.a[34]<=s.a[40]&&s.a[0]>=0&&s.a[35]==bench;}
}
extern "C" void* livs_r26_create(const double*cfg,const double*starts,const double*rects,size_t n){
 if(!cfg||!starts||n>64||(n&&!rects))return nullptr;
 for(int i=0;i<10;i++)if(!std::isfinite(cfg[i]))return nullptr;
 for(int i=0;i<4;i++)if(!std::isfinite(starts[i]))return nullptr;
 if(cfg[0]<.4||cfg[0]>3||cfg[1]<.02||cfg[1]>.5||cfg[2]<=0||cfg[2]>=cfg[0]||cfg[3]<20||cfg[3]>500)return nullptr;
 for(int i=0;i<2;i++)if(cfg[4+i]<20||cfg[4+i]>150||cfg[6+i]<0||cfg[6+i]>500||cfg[8+i]<5000||cfg[8+i]>30000)return nullptr;
 auto s=new(std::nothrow) S;if(!s)return nullptr;std::copy(cfg,cfg+10,s->cfg.begin());
 s->a[1]=bench;s->a[34]=cfg[2];s->a[35]=bench;s->a[36]=0;s->a[37]=cfg[0];s->a[40]=cfg[0];s->a[41]=cfg[1];s->a[42]=cfg[3];s->a[15]=energy(*s);s->a[63]=1;
 for(size_t i=0;i<n;i++){R r{rects[4*i],rects[4*i+1],rects[4*i+2],rects[4*i+3]};if(!(r.x0<r.x1&&r.z0<r.z1)||!std::isfinite(r.x0+r.x1+r.z0+r.z1)){delete s;return nullptr;}s->rects.push_back(r);}
 setfeet(*s,0,{starts[0],0,starts[1]});setfeet(*s,1,{starts[2],0,starts[3]});sethand(*s,0,{starts[0],.85,starts[1]});sethand(*s,1,{starts[2],.85,starts[3]});
 if(!valid(*s)||!clear(*s,feet(*s,0),feet(*s,0),bodyR,true)||!clear(*s,feet(*s,1),feet(*s,1),bodyR,true)||std::hypot(starts[0]-starts[2],starts[1]-starts[3])<2*bodyR){delete s;return nullptr;}
 for(int i=0;i<2;i++){s->a[ix(i)+7]=hdist(*s,i,i?cfg[0]:0);s->a[ix(i)+8]=norm(sub(hand(*s,i),sh(*s,i,feet(*s,i))));s->a[bi(i)+2]=cfg[4+i]*g;s->a[bi(i)+9]=sh(*s,i,feet(*s,i)).z;}
 return s;
}
extern "C" int livs_r26_step_n(void*p,const double*c,int n){
 if(!p||!c||n<8||n>256)return 0;
 for(int i=0;i<17;i++)if(!std::isfinite(c[i]))return 0;
 for(int i=0;i<2;i++){int j=6*i;if(c[j+2]<0||c[j+2]>static_cast<S*>(p)->a[40]||c[j+3]<.3||c[j+3]>1.5||std::abs(c[j+4])>3||c[j+5]<0||c[j+5]>10000)return 0;}if(c[16]<0||c[16]>3||c[16]!=std::floor(c[16])||c[2]>=c[8]||std::abs(c[12])>.02||std::abs(c[13])>.02||c[14]<0||c[14]>1000||c[15]<0||c[15]>1000)return 0;
 S s=*static_cast<S*>(p);double dt=1./(60*n);std::array<double,6> accum{};double load[2][5]{};double hf[2][2]{},gr[2][2]{},ob[2]{},active[2]{};s.a[86]=0;
 const int mode=int(c[16]);double mass=s.a[42]/g;
 const double predR=s.a[42]*(s.a[34]-c[2])/(c[8]-c[2]),predL=s.a[42]-predR;
 double predicted[2]={predL,predR};double work[2]{},envwork=0,initialke=.5*mass*(s.a[66]*s.a[66]+s.a[67]*s.a[67]),maxvy=std::abs(s.a[3]),miny=s.a[1],activeSteps=0,protectSteps=0,bothSteps=0;
 bool plive=false;
 double onset[2]{},counts[2]{},imp[2]{},actwork[2]{},diss[2]{},peak[2]{},bimp[2]{};
 bool previous[2]={s.a[124]>0,s.a[125]>0};
 double lastBodyV[2]={s.a[43+1],s.a[53+1]};
 double handV[2]{};
 double bPeak=0,bOnset[2]{},bCounts[2]{};
 bool bPrev[2]={s.a[133]>0,s.a[134]>0};
 Contact end[2]{};
 for(int i=0;i<2;i++){s.a[ix(i)+5]=0;s.a[ix(i)+6]=0;}s.a[36]=c[2];s.a[37]=c[8];
 for(int k=0;k<n;k++){
  V oldf[2]={feet(s,0),feet(s,1)},nf[2],oldh[2]={hand(s,0),hand(s,1)},nh[2];
  for(int i=0;i<2;i++){int j=6*i;V vel{c[j],0,c[j+1]};double speed=norm(vel);if(speed>1)vel=mul(vel,1/speed);V prior{s.a[78+2*i],0,s.a[79+2*i]};V dv=sub(vel,prior);double amax=.8*dt;if((s.a[1]>.80||c[14]+c[15]>0||std::hypot(s.a[66],s.a[67])>1e-5)&&norm(dv)>amax)vel=add(prior,mul(dv,amax/norm(dv)));nf[i]=add(oldf[i],mul(vel,dt));V moved=add(oldh[i],sub(nf[i],oldf[i]));if(!clear(s,oldf[i],nf[i],bodyR,true)||!clear(s,oldh[i],moved,handR)||!arm_clear(s,sh(s,i,oldf[i]),sh(s,i,nf[i]),oldh[i],moved)){nf[i]=oldf[i];s.a[ix(i)+5]=1;}}
  if(segdist(sub(oldf[0],oldf[1]),sub(nf[0],nf[1]))<2*bodyR){nf[0]=oldf[0];nf[1]=oldf[1];s.a[21]=s.a[30]=1;}
  for(int i=0;i<2;i++){
   int j=6*i;setfeet(s,i,nf[i]);V moved=add(oldh[i],sub(nf[i],oldf[i]));auto pt=point(s,c[j+2]);V target{pt.x+c[12+i],c[j+3],c[j+4]};
   // Reach ball and slow upward loading (not a teleport). Clip command target, not the current state.
   V d=sub(target,sh(s,i,nf[i]));if(norm(d)>reach)target=add(sh(s,i,nf[i]),mul(d,reach/norm(d)));
   if(std::hypot(moved.x-pt.x,moved.z-pt.z)<.02&&moved.y<=pt.y+.025)target.y=std::min(target.y,pt.y+.018);
   d=sub(target,moved);double len=norm(d);if(len>.45*dt)d=mul(d,.45*dt/len);
   if(d.y>0.10*dt)d.y=.10*dt;
   if(mode==2&&d.y<0)d.y=0;
   if(mode==3){if(std::hypot(s.a[66],s.a[67])>.002&&d.y<0)d.y=0;else if(d.y<-.10*dt)d.y=-.10*dt;}
   nh[i]=add(moved,d);
   if(norm(sub(nh[i],sh(s,i,nf[i])))>reach+1e-9||!clear(s,moved,nh[i],handR)||!arm_clear(s,sh(s,i,nf[i]),sh(s,i,nf[i]),moved,nh[i])||beam_cross(s,moved,nh[i])){nh[i]=moved;s.a[ix(i)+6]=1;}
   sethand(s,i,nh[i]);
  }
  std::array<double,4> f{};
  for(int i=0;i<2;i++){
   handV[i]=(nh[i].y-oldh[i].y)/dt+lastBodyV[i];
   auto q=contact(s,i,c[6*i+2],c[6*i+5],handV[i]);
   f[i]=q.f;
   if(q.f>0&&!previous[i]){counts[i]++;onset[i]=std::max(onset[i],std::max(0.,q.closing));}
   previous[i]=q.f>0;imp[i]+=q.f*dt;diss[i]+=q.dissipation*dt;peak[i]=std::max(peak[i],q.f);
  }
  f[2]=benchforce(s,0); f[3]=benchforce(s,s.a[40]);bimp[0]+=f[2]*dt;bimp[1]+=f[3]*dt;
  bPeak=std::max(bPeak,f[2]+f[3]);
  for(int i=0;i<2;i++){
   double x=i?s.a[40]:0, v=s.a[3]+(x-s.a[34])*std::cos(s.a[2])*s.a[4];
   if(f[2+i]>0&&!bPrev[i]){bCounts[i]++;bOnset[i]=std::max(bOnset[i],std::max(0.,-v));}
   bPrev[i]=f[2+i]>0;
  }
  double all=f[0]+f[1]+f[2]+f[3],cx=s.a[34];
  double tau=std::cos(s.a[2])*((c[2]-cx)*f[0]+(c[8]-cx)*f[1]-cx*f[2]+(s.a[40]-cx)*f[3]);
  for(int j=0;j<4;j++)accum[j]+=f[j];
  accum[4]+=(f[0]>0);accum[5]+=(f[1]>0);
  // Horizontal hand force on the beam from actual point slip and relative hand velocity.
  // Friction-like bounded compliant coupling; hands and feet are kinematic actuators, not human muscles.
  double F[2][2]{},hcap[2]{};
  bool live=true;
  for(int i=0;i<2;i++){
   int j=bi(i);double extra=s.cfg[6+i];
   bool actual=geom(s,i,c[6*i+2])&&f[i]>0;
   hcap[i]=actual?std::min(.6*f[i],c[14+i]):0;
   // Predict static support from the actual material points and COM; reject insufficient headroom BEFORE active propulsion.
   live &= actual&&predicted[i]>=0&&predicted[i]<=std::min(extra,c[6*i+5])+1e-10&&f[i]<=extra+.1&&s.a[j]>-.06&&std::abs(s.a[j+5])<.12&&s.a[ix(i)+5]==0;
  }
  plive=live;
  bothSteps+=geom(s,0,c[2])&&geom(s,1,c[8])&&f[0]>0&&f[1]>0;
  if(mode==1&&live){
   for(int i=0;i<2;i++){
    auto p=point(s,c[6*i+2]),h=hand(s,i);
    if(hcap[i]>0){
     F[i][0]=3500*(h.x-p.x)+45*((h.x-oldh[i].x)/dt-s.a[66]);
     F[i][1]=3500*(h.z-p.z)+45*((h.z-oldh[i].z)/dt-s.a[67]);
     double q=std::hypot(F[i][0],F[i][1]);if(q>hcap[i]){F[i][0]*=hcap[i]/q;F[i][1]*=hcap[i]/q;}
    }
   }
   // Verify the instantaneous prescribed-feet reaction against available ground force before granting active effort.
   for(int i=0;i<2;i++){
    double M=s.cfg[4+i],mg=M*g;int j=bi(i);
    double leg=std::clamp(mg-s.cfg[8+i]*s.a[j]-650*s.a[j+1],0.,mg+s.cfg[6+i]);
    double vx=(nf[i].x-oldf[i].x)/dt,vz=(nf[i].z-oldf[i].z)/dt;
    live &= std::hypot(M*(vx-s.a[78+2*i])/dt+F[i][0],M*(vz-s.a[79+2*i])/dt+F[i][1])<=.6*leg+1e-10;
   }
   if(live)activeSteps++;
   else for(auto &v:F)v[0]=v[1]=0;
   plive=live;
  }else if(mode==2||mode==3){
   // Protective braking is not a route-following command. Bound the total impulse by current measured velocity and available actual hand support.
   double speed=std::hypot(s.a[66],s.a[67]),sumcap=hcap[0]+hcap[1];
   if(speed>0&&sumcap>0){
    double decel_force=std::min({mass*speed/dt,mass*1.2,sumcap});
    for(int i=0;i<2;i++){
     double q=decel_force*hcap[i]/sumcap;
     F[i][0]=-q*s.a[66]/speed;F[i][1]=-q*s.a[67]/speed;
    }
    protectSteps++;
   }
  }
  for(int i=0;i<2;i++){
   if(hcap[i]>0&&(mode==2||mode==3||(mode==1&&live)))active[i]++;
   for(int j=0;j<2;j++)hf[i][j]+=F[i][j];
   double vx=(nf[i].x-oldf[i].x)/dt,vz=(nf[i].z-oldf[i].z)/dt;
   gr[i][0]+=s.cfg[4+i]*(vx-s.a[78+2*i])/dt+F[i][0];
   gr[i][1]+=s.cfg[4+i]*(vz-s.a[79+2*i])/dt+F[i][1];
   s.a[78+2*i]=vx;s.a[79+2*i]=vz;
  }
  double oldvx=s.a[66],oldvz=s.a[67];
  double vx=oldvx+dt*(F[0][0]+F[1][0])/mass,vz=oldvz+dt*(F[0][1]+F[1][1])/mass;
  for(int i=0;i<2;i++)work[i]+=dt*(F[i][0]*(oldvx+vx)*.5+F[i][1]*(oldvz+vz)*.5);
  double posthandke=.5*mass*(vx*vx+vz*vz);
  double x=s.a[64]+dt*vx,z=s.a[65]+dt*vz;
  // Conservative swept translated rectangular footprint: closed-edge obstacle and body exclusion.
  auto coll=[&](double x,double z){
   R swept{std::min(s.a[64],x),std::min(s.a[65],z)-s.a[41],std::max(s.a[64],x)+s.a[40],std::max(s.a[65],z)+s.a[41]};
   for(auto r:s.rects)if(swept.x0<=r.x1&&swept.x1>=r.x0&&swept.z0<=r.z1&&swept.z1>=r.z0)return true;
   for(int i=0;i<2;i++){auto f=feet(s,i);if(f.x>=swept.x0-bodyR&&f.x<=swept.x1+bodyR&&f.z>=swept.z0-bodyR&&f.z<=swept.z1+bodyR)return true;}
   return false;
  };
  if(coll(x,z)){s.a[86]=1;ob[0]+=-mass*vx/dt;ob[1]+=-mass*vz/dt;vx=vz=0;x=s.a[64];z=s.a[65];}
  // When supported on the lower plane, bounded horizontal drag prevents an unpowered perpetual glide.
  // Count the plane reaction explicitly in the same external horizontal reaction ledger.
  if(f[2]+f[3]>0){double speed=std::hypot(vx,vz),dv=std::min(speed,dt*.35*(f[2]+f[3])/mass);if(speed>0){double bx=-dv*vx/speed,bz=-dv*vz/speed;ob[0]+=mass*bx/dt;ob[1]+=mass*bz/dt;vx+=bx;vz+=bz;x=s.a[64]+dt*vx;z=s.a[65]+dt*vz;}}
  envwork+=.5*mass*(vx*vx+vz*vz)-posthandke;
  s.a[64]=x;s.a[65]=z;s.a[66]=vx;s.a[67]=vz;
  s.a[3]+=dt*(all-s.a[42])/mass;s.a[4]+=dt*tau/inertia(s);s.a[1]+=dt*s.a[3];s.a[2]+=dt*s.a[4];maxvy=std::max(maxvy,std::abs(s.a[3]));miny=std::min(miny,s.a[1]);
  // Same measured upward beam force is equal downward force at each hand; actual reduced body transfers it to leg/ground.
  for(int i=0;i<2;i++){
   int j=bi(i);double M=s.cfg[4+i],extra=s.cfg[6+i],K=s.cfg[8+i],mg=M*g;
   auto oldsh=sh(s,i,feet(s,i));
   double leg=std::clamp(mg-K*s.a[j]-650*s.a[j+1],0.,mg+extra);
   double bumper=std::max(0.,35000*(-.10-s.a[j])-500*s.a[j+1]);if(s.a[j]>=-.10)bumper=0;
   double moment=f[i]*(hand(s,i).z-feet(s,i).z)-hand(s,i).y*F[i][1];
   double rest=std::clamp(-1500*s.a[j+5]-200*s.a[j+6],-100.,100.);
   load[i][0]+=leg;load[i][1]+=bumper;load[i][2]+=f[i];load[i][3]+=rest;load[i][4]+=moment;
   s.a[j+1]+=dt*(leg+bumper-mg-f[i])/M;s.a[j]+=dt*s.a[j+1];
   s.a[j+6]+=dt*(rest+moment)/(M*.20);s.a[j+5]+=dt*s.a[j+6];
   // Carry hand with continuous shoulder displacement. No fabricated contact: next substep rechecks geometry.
   auto nsh=sh(s,i,feet(s,i));auto h0=hand(s,i),h1=add(h0,sub(nsh,oldsh));
   if(clear(s,h0,h1,handR)&&arm_clear(s,oldsh,nsh,h0,h1)){sethand(s,i,h1);lastBodyV[i]=(h1.y-h0.y)/dt;}else {s.a[ix(i)+6]=1;lastBodyV[i]=0;}
   actwork[i]+=f[i]*((nh[i].y-oldh[i].y)+lastBodyV[i]*dt);
   end[i]=contact(s,i,c[6*i+2],c[6*i+5],(nh[i].y-oldh[i].y)/dt+lastBodyV[i]);
  }

 }
 s.a[0]++;for(int j=0;j<4;j++)s.a[5+j]=accum[j]/n;for(int i=0;i<2;i++){s.a[108+i]=onset[i];s.a[110+i]=counts[i];s.a[112+i]=imp[i];s.a[114+i]=actwork[i];s.a[116+i]=diss[i];s.a[118+i]=end[i].compression;s.a[120+i]=peak[i];s.a[122+i]=bimp[i];s.a[124+i]=previous[i];s.a[126+i]=end[i].closing;}
 auto f=forces(s,c);for(int j=0;j<4;j++)s.a[9+j]=f[j];
 s.a[128]=bPeak;for(int i=0;i<2;i++){s.a[129+i]=bOnset[i];s.a[131+i]=bCounts[i];s.a[133+i]=bPrev[i];}s.a[135]=f[2]+f[3];s.a[13]=accum[4]/n;s.a[14]=accum[5]/n;s.a[15]=energy(s);
 for(int i=0;i<2;i++){int j=ix(i);s.a[j+7]=hdist(s,i,c[6*i+2]);s.a[j+8]=norm(sub(hand(s,i),sh(s,i,feet(s,i))));s.a[38+i]=geom(s,i,c[6*i+2]);}
 bool ready=true;
 for(int i=0;i<2;i++){int j=bi(i);double mg=s.cfg[4+i]*g;s.a[j+2]=load[i][0]/n;s.a[j+3]=load[i][1]/n;s.a[j+4]=load[i][2]/n;s.a[j+7]=load[i][3]/n;s.a[j+8]=load[i][4]/n;s.a[j+9]=sh(s,i,feet(s,i)).z;
  ready &= s.a[j]>-.06 && std::abs(s.a[j+1])<.001 && s.a[j+2]>0 && s.a[j+3]<.01 && std::abs(s.a[j+2]-mg-s.a[j+4])<.1 && std::abs(s.a[j+5])<.12 && std::abs(s.a[j+6])<.005 && std::abs(s.a[j+7]+s.a[j+8])<.1;
 }
 s.a[63]=ready;
 for(int i=0;i<2;i++){
  s.a[68+i*2]=hf[i][0]/n;s.a[69+i*2]=hf[i][1]/n;s.a[72+i*2]=gr[i][0]/n;s.a[73+i*2]=gr[i][1]/n;
  auto p=point(s,c[6*i+2]),h=hand(s,i);s.a[82+i*2]=h.x-p.x;s.a[83+i*2]=h.z-p.z;s.a[88+i]=active[i]/n;
 }
 s.a[76]=ob[0]/n;s.a[77]=ob[1]/n;s.a[87]=.5*(s.a[42]/g)*(s.a[66]*s.a[66]+s.a[67]*s.a[67]);
 s.a[90]=std::hypot(s.a[64],s.a[65]);bool traction=std::hypot(s.a[72],s.a[73])<=.6*s.a[45]&&std::hypot(s.a[74],s.a[75])<=.6*s.a[55];
 s.a[91]=ready&&traction&&!s.a[21]&&!s.a[30]&&s.a[38]&&s.a[39]&&s.a[5]>0&&s.a[6]>0&&s.a[7]+s.a[8]<.01&&s.a[86]==0;
 s.a[92]=mode;s.a[93]=activeSteps/n;s.a[94]=predL;s.a[95]=predR;s.a[96]=work[0];s.a[97]=work[1];s.a[98]=envwork;s.a[99]=s.a[87]-initialke;s.a[100]=bothSteps/n;
 s.a[101]=s.a[7]+s.a[8]>=s.a[42]-.1&&std::hypot(s.a[66],s.a[67])<.001&&std::abs(s.a[3])<.001;
 s.a[102]=maxvy;s.a[103]=miny;s.a[104]=protectSteps/n;s.a[105]=work[0]+work[1]+envwork;s.a[106]=plive;s.a[107]=s.a[99]-s.a[105];
 if(!valid(s))return 0;
 *static_cast<S*>(p)=std::move(s);return 1;
}
extern "C" int livs_r26_step(void*p,const double*c){return livs_r26_step_n(p,c,32);}
extern "C" int livs_r26_state(void*p,double*out){if(!p||!out)return 0;std::memcpy(out,static_cast<S*>(p)->a.data(),136*sizeof(double));return 1;}
extern "C" size_t livs_r26_save(void*p,void*dst,size_t cap){if(!p)return 0;auto&s=*static_cast<S*>(p);size_t n=136*sizeof(double)+10*sizeof(double)+sizeof(uint64_t)+s.rects.size()*4*sizeof(double);if(dst&&cap>=n){auto b=static_cast<unsigned char*>(dst);std::memcpy(b,s.a.data(),1088);std::memcpy(b+1088,s.cfg.data(),80);uint64_t k=s.rects.size();std::memcpy(b+1168,&k,8);for(size_t i=0;i<k;i++)std::memcpy(b+1176+i*32,&s.rects[i],32);}return n;}
extern "C" void* livs_r26_load(const void*src,size_t len){if(!src||len<1176)return nullptr;auto b=static_cast<const unsigned char*>(src);uint64_t k;std::memcpy(&k,b+1168,8);if(k>64||len!=1176+k*32)return nullptr;auto s=new(std::nothrow) S;if(!s)return nullptr;std::memcpy(s->a.data(),b,1088);std::memcpy(s->cfg.data(),b+1088,80);for(size_t i=0;i<k;i++){R r;std::memcpy(&r,b+1176+i*32,32);if(!(r.x0<r.x1&&r.z0<r.z1)||!std::isfinite(r.x0+r.x1+r.z0+r.z1)){delete s;return nullptr;}s->rects.push_back(r);}if(!valid(*s)){delete s;return nullptr;}return s;}
extern "C" void livs_r26_destroy(void*p){delete static_cast<S*>(p);}
