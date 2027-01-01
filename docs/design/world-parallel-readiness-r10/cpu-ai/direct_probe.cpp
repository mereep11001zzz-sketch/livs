#include "live_ai.h"
#include <cassert>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <vector>
#include <cstring>
static std::vector<char> save(void* p){
 std::vector<char> b(livs_ai_save(p,nullptr,0));assert(livs_ai_save(p,b.data(),b.size())==b.size());return b;
}
int main(int argc,char**){
 auto*p=livs_ai_create();int d[2];assert(p);
 assert(livs_ai_identity(p,"liv:w131-aya","r10-A-alt78","candidate","lease-r10-aya")==0);
 assert(!livs_ai_decide(p,0,0,0,150,0,0,d));assert(d[0]==1&&d[1]==0);
 auto pending=save(p);auto*q=livs_ai_create();assert(!livs_ai_load(q,pending.data(),pending.size()));assert(save(q)==pending);
 assert(livs_ai_feedback(p,0,1,0,0,0)==0);assert(livs_ai_feedback(q,0,1,0,0,0)==0);assert(save(p)==save(q));
 assert(livs_ai_decide(p,1,0,0,150,0,0,d)==0); assert(d[0]!=1||d[1]!=0);assert(livs_ai_feedback(p,1,d[0],d[1],1,-50)==0);
 const auto final=save(p);assert(final.size()==pending.size());
 std::cout<<"direct_static pass snapshot_bytes="<<final.size()<<"\n";
 livs_ai_destroy(p);livs_ai_destroy(q);
 if(argc>1){
    constexpr int N=100000;std::vector<void*> s(N);
    auto init0=std::chrono::steady_clock::now();for(auto&x:s){x=livs_ai_create();assert(x);}
    auto init1=std::chrono::steady_clock::now();auto t0=std::chrono::steady_clock::now();
    std::uint64_t accepted=0;for(int i=0;i<N;i++){
      int x=(i%100)*50,z=(i/100)%100*50;
      for(std::uint64_t t=0;t<8;t++){
        int d[2];int tx=x+150,tz=z;assert(!livs_ai_decide(s[i],t,x,z,tx,tz,0,d));
        assert(!livs_ai_feedback(s[i],t,d[0],d[1],1,d[0]*50));accepted++;
      }
    }
    auto t1=std::chrono::steady_clock::now();double sec=std::chrono::duration<double>(t1-t0).count();
    std::cout<<"benchmark_actors="<<N<<" decisions_feedback_pairs="<<accepted<<" init_s="<<std::chrono::duration<double>(init1-init0).count()<<" wall_s="<<sec<<" pairs_per_s="<<accepted/sec<<" snapshot_bytes_each="<<final.size()<<"\n";
    for(auto&x:s)livs_ai_destroy(x);
 }
}
