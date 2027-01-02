#include <algorithm>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <iomanip>
#include <vector>
#include <cstring>
using u64=uint64_t; using Clock=std::chrono::steady_clock;
static inline u64 update(u64 x, u64 t){x ^= (t+0x9e3779b97f4a7c15ULL);x ^= x>>12;x ^= x<<25;x ^= x>>27;return x*2685821657736338717ULL;}
static inline u64 seed(u64 i){return update(0x243f6a8885a308d3ULL,i);}
int main(){
 std::cout<<"population,activity_fraction,ticks,trial,full_scan_ms,active_index_ms,full_state_exact,checksum\n"<<std::setprecision(12);
 for(size_t n:{100000u,1000000u,5000000u})for(size_t denominator:{1000u,100u,10u,1u}) {
  size_t k=n/denominator; std::vector<u64>a(n),b(n);
  for(int q=0;q<3;q++){
   for(size_t i=0;i<n;i++)a[i]=b[i]=seed(i);
   auto scan=[&](){for(size_t t=1;t<=30;t++){size_t s=(t*104729)%n,e=(s+k)%n;for(size_t i=0;i<n;i++){bool active=k==n||(s<e?(i>=s&&i<e):(i>=s||i<e));if(active)a[i]=update(a[i],t);}}};
   auto index=[&](){for(size_t t=1;t<=30;t++){size_t s=(t*104729)%n,j=std::min(n,s+k);for(size_t i=s;i<j;i++)b[i]=update(b[i],t);for(size_t i=0;i<k-(j-s);i++)b[i]=update(b[i],t);}};
   double ts,ti;auto timed=[](auto fn){auto s=Clock::now();fn();return std::chrono::duration<double,std::milli>(Clock::now()-s).count();};
   if(q%2){ti=timed(index);ts=timed(scan);}else{ts=timed(scan);ti=timed(index);}
   bool exact=a==b;u64 hash=0;for(auto x:a)hash=update(hash^x,0);
   std::cout<<n<<','<<double(k)/n<<",30,"<<q<<','<<ts<<','<<ti<<','<<exact<<','<<hash<<'\n'<<std::flush;
   if(!exact)return 2;
  }
 }
}
