#include "live_route.h"
#include <cassert>
#include <chrono>
#include <cstdlib>
#include <iostream>
#include <vector>
#include <cstdint>
#include <string>
struct Result{uint64_t steps=0,plans=0,hits=0,expanded=0;size_t state=0;};
static Result run(bool cold){
 constexpr int W=255,D=98,OX=-1500,OZ=-2000,R=50;
 std::vector<unsigned char> map(W*D,0);
 for(int z=20;z<81;z++)map[z*W+143]=1;
 int x=-1000,z=1100,tx=8800,tz=700;auto*p=livs_route_create();assert(p);
 Result a;
 for(uint64_t t=0;t<1000&&(x!=tx||z!=tz);t++){
   int d[2];assert(!livs_route_decide(p,t,x,z,tx,tz,W,D,map.data(),OX,OZ,R,d));
   assert(d[0]||d[1]);int nx=x+d[0]*50,nz=z+d[1]*50;
   assert(nx>=OX&&nz>=OZ&&map[((nz-OZ)/R)*W+(nx-OX)/R]==0);
   int progress=std::abs(tx-x)+std::abs(tz-z)-std::abs(tx-nx)-std::abs(tz-nz);
   assert(!livs_route_feedback(p,t,d[0],d[1],1,progress));x=nx;z=nz;a.steps++;
   if(cold){uint64_t s[6];assert(!livs_route_stats(p,s));a.plans+=s[0];a.hits+=s[1];a.expanded+=s[2];a.state=livs_route_save(p,nullptr,0);livs_route_destroy(p);p=livs_route_create();}
 }
 assert(x==tx&&z==tz);
 if(!cold){uint64_t s[6];assert(!livs_route_stats(p,s));a.plans=s[0];a.hits=s[1];a.expanded=s[2];a.state=livs_route_save(p,nullptr,0);}
 livs_route_destroy(p);return a;
}
int main(){
 for(auto cold:{false,true}){
  constexpr int repeats=8;auto t0=std::chrono::steady_clock::now();Result r;
  for(int i=0;i<repeats;i++)r=run(cold);
  auto dt=std::chrono::duration<double>(std::chrono::steady_clock::now()-t0).count();
  std::cout<<(cold?"cold":"cache")<<" repeats="<<repeats<<" steps="<<r.steps<<" plans="<<r.plans<<" hits="<<r.hits<<" expanded="<<r.expanded<<" snapshot_bytes="<<r.state<<" wall_seconds="<<dt<<"\n";
 }
}
