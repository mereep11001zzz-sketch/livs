#include "live_route_r12.h"
#include <cassert>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <vector>
#include <algorithm>
constexpr int W=255,H=98,R=50;
using Grid=std::vector<unsigned char>;
void reveal(const Grid&t,Grid&g,int sx,int sz,int tx,int tz){
 int x=sx,z=sz,dx=std::abs(tx-x),dz=-std::abs(tz-z),cx=x<tx?1:-1,cz=z<tz?1:-1,e=dx+dz;
 while(x!=tx||z!=tz){int e2=2*e;if(e2>=dz){e+=dz;x+=cx;}if(e2<=dx){e+=dx;z+=cz;}
  g[z*W+x]=t[z*W+x];if(t[z*W+x])break;}
}
Grid observe(const Grid&t,int x,int z){
 Grid g(W*H,2);g[z*W+x]=0;constexpr int RAD=24;
 for(int zz=std::max(0,z-RAD);zz<=std::min(H-1,z+RAD);zz++)
   for(int xx=std::max(0,x-RAD);xx<=std::min(W-1,x+RAD);xx++)
     if((xx-x)*(xx-x)+(zz-z)*(zz-z)<=RAD*RAD)reveal(t,g,x,z,xx,zz);
 return g;
}
int main(){
 Grid truth(W*H,0);for(int z=20;z<81;z++)truth[z*W+143]=1;
 for(bool known:{true,false}){
 auto*p=livs_r12_route_create();assert(p);int x=10,z=62,tx=206,tz=54;uint64_t t=0;int moves=0,blocks=0;
 double observe_s=0,route_s=0;std::vector<char> bytes;
 for(;t<1000&&(x!=tx||z!=tz);t++){
  auto start=std::chrono::steady_clock::now();Grid raw=known?truth:observe(truth,x,z);auto mid=std::chrono::steady_clock::now();
  int d[2];assert(!livs_r12_route_decide(p,t,x*R,z*R,tx*R,tz*R,W,H,raw.data(),0,0,R,d));
  int nx=x+d[0],nz=z+d[1],comm=(nx>=0&&nx<W&&nz>=0&&nz<H&&!truth[nz*W+nx]);if(!comm){nx=x;nz=z;blocks++;}else if(d[0]||d[1])moves++;
  int progress=R*(std::abs(tx-x)+std::abs(tz-z)-std::abs(tx-nx)-std::abs(tz-nz));assert(!livs_r12_route_feedback(p,t,d[0],d[1],comm,progress));x=nx;z=nz;
  auto end=std::chrono::steady_clock::now();observe_s+=std::chrono::duration<double>(mid-start).count();route_s+=std::chrono::duration<double>(end-mid).count();
 }
 uint64_t s[6],o[8];assert(!livs_r12_route_stats(p,s)&&!livs_r12_route_observation_stats(p,o));assert(x==tx&&z==tz);
 bytes.resize(livs_r12_route_save(p,nullptr,0));assert(livs_r12_route_save(p,bytes.data(),bytes.size())==bytes.size());void*q=livs_r12_route_create();assert(!livs_r12_route_load(q,bytes.data(),bytes.size()));std::vector<char> ret(bytes.size());assert(livs_r12_route_save(q,ret.data(),ret.size())==ret.size()&&ret==bytes);livs_r12_route_destroy(q);
 std::cout<<(known?"known":"visibility")<<" ticks="<<t<<" moves="<<moves<<" blocked="<<blocks<<" plans="<<s[0]<<" cache_hits="<<s[1]<<" expanded="<<s[2]<<" revisions="<<o[0]<<" known="<<o[1]<<" unknown="<<o[2]<<" frontiers="<<o[3]<<" unknown_probes="<<o[4]<<" snapshot_bytes="<<bytes.size()<<" observe_s="<<observe_s<<" decision_feedback_s="<<route_s<<"\n";
 livs_r12_route_destroy(p);
 }
}
