#include "live_ai.h"
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <limits>
#include <new>
#include <vector>
namespace {
constexpr int N=64;
constexpr uint32_t VERSION=10;
constexpr uint64_t MAGIC=0x4c49565341493031ULL;
constexpr int D[5][2]={{1,0},{-1,0},{0,1},{0,-1},{0,0}};
// R09 surrogate ID1 documented priors q: craft55, walking81, reading35, garden98.
// They are weak activity preference offsets, NOT empirical movement skill.
constexpr int PRI[4]={5,8,3,9};
struct Obs {uint64_t tick=0;int32_t x=0,z=0,tx=0,tz=0,mask=0; int32_t dir=4;};
struct Reply {uint64_t tick=0;int32_t dir=4,commit=0,progress=0;};
struct Local {bool valid=false;int32_t x=0,z=0,tx=0,tz=0; std::array<int32_t,4> q{};};
struct State {
 bool learn=true,pending=false,hasLast=false;
 uint64_t steps=0,write=0;
 Obs o{};Reply last{};
 std::array<std::array<int32_t,4>,9> q{};
 std::array<Local,N> local{};
};
int sgn(int64_t v){return (v>0)-(v<0);}
int ctx(const Obs&o){return (sgn(int64_t(o.tx)-o.x)+1)*3+sgn(int64_t(o.tz)-o.z)+1;}
int dir_of(int dx,int dz){for(int i=0;i<5;i++)if(dx==D[i][0]&&dz==D[i][1]) return i;return -1;}
bool match(const Obs&a,const Obs&b){return a.tick==b.tick&&a.x==b.x&&a.z==b.z&&a.tx==b.tx&&a.tz==b.tz&&a.mask==b.mask;}
bool match(const Reply&a,const Reply&b){return a.tick==b.tick&&a.dir==b.dir&&a.commit==b.commit&&a.progress==b.progress;}
const Local* findlocal(const State&s,const Obs&o){for(auto& a:s.local)if(a.valid&&a.x==o.x&&a.z==o.z&&a.tx==o.tx&&a.tz==o.tz)return &a;return nullptr;}
Local* getlocal(State&s,const Obs&o){
 for(auto& a:s.local)if(a.valid&&a.x==o.x&&a.z==o.z&&a.tx==o.tx&&a.tz==o.tz)return &a;
 auto& a=s.local[s.write%N]; a=Local{};a.valid=true;a.x=o.x;a.z=o.z;a.tx=o.tx;a.tz=o.tz;s.write++;return &a;
}
int choose(const State&s,const Obs&o){
 if(o.x==o.tx&&o.z==o.tz)return 4;
 const Local* local=findlocal(s,o);
 int selected=4; int best=std::numeric_limits<int>::min();
 auto dx=int64_t(o.tx)-o.x,dz=int64_t(o.tz)-o.z;
 auto abs=[](int64_t v){return v<0?-v:v;};
 const int64_t before=abs(dx)+abs(dz);
 for(int i=0;i<4;i++){
  if(o.mask&(1<<i))continue;
  const auto after=abs(dx-int64_t(D[i][0])*50)+abs(dz-int64_t(D[i][1])*50);
  const int geometric=int(std::clamp<int64_t>(before-after,-50,50));
  const int score=geometric*2 + PRI[i] + s.q[ctx(o)][i]/4 + (local?local->q[i]:0);
  if(selected==4||score>best){selected=i;best=score;}
 }
 return selected;
}
int approach(int old,int target,int denom){
 int delta=target-old;return std::clamp(old+(delta>=0?(delta+denom-1)/denom:(delta-denom+1)/denom),-320,320);
}
uint64_t check(const std::vector<uint8_t>&v,size_t n){uint64_t a=14695981039346656037ULL;for(size_t i=0;i<n;i++){a^=v[i];a*=1099511628211ULL;}return a;}
void put(std::vector<uint8_t>&v,uint64_t x,int bytes){for(int i=0;i<bytes;i++){v.push_back(uint8_t(x&255));x>>=8;}}
void puti(std::vector<uint8_t>&v,int32_t x){put(v,uint32_t(x),4);}
void putobs(std::vector<uint8_t>&v,const Obs&o){put(v,o.tick,8);puti(v,o.x);puti(v,o.z);puti(v,o.tx);puti(v,o.tz);puti(v,o.mask);puti(v,o.dir);}
void putreply(std::vector<uint8_t>&v,const Reply&r){put(v,r.tick,8);puti(v,r.dir);puti(v,r.commit);puti(v,r.progress);}
std::vector<uint8_t> encode(const State&s){
 std::vector<uint8_t> v;v.reserve(4096);
 put(v,MAGIC,8);put(v,VERSION,4);put(v,s.learn,1);put(v,s.pending,1);put(v,s.hasLast,1);put(v,s.steps,8);put(v,s.write,8);
 putobs(v,s.o);putreply(v,s.last);
 for(auto& c:s.q)for(int x:c)puti(v,x);
 for(auto& a:s.local){put(v,a.valid,1);puti(v,a.x);puti(v,a.z);puti(v,a.tx);puti(v,a.tz);for(int x:a.q)puti(v,x);}
 put(v,check(v,v.size()),8);return v;
}
struct Reader{
 const uint8_t* p;size_t n,pos=0;bool ok=true;
 uint64_t u(int k){if(size_t(k)>n-pos){ok=false;return 0;}uint64_t r=0;for(int i=0;i<k;i++)r|=uint64_t(p[pos++])<<(8*i);return r;}
 int32_t i(){uint32_t bits=uint32_t(u(4));int32_t r;std::memcpy(&r,&bits,4);return r;}
 bool b(){auto r=u(1);if(r>1)ok=false;return r!=0;}
};
Obs readobs(Reader&r){Obs o;o.tick=r.u(8);o.x=r.i();o.z=r.i();o.tx=r.i();o.tz=r.i();o.mask=r.i();o.dir=r.i();return o;}
Reply readreply(Reader&r){Reply z;z.tick=r.u(8);z.dir=r.i();z.commit=r.i();z.progress=r.i();return z;}
bool obs_valid(const Obs&o){return o.mask>=0&&o.mask<=15&&o.dir>=0&&o.dir<5&&(o.dir==4||!(o.mask&(1<<o.dir)));}
bool feedback_valid(const Reply&r){return r.dir>=0&&r.dir<5&&(r.commit==0||r.commit==1)&&r.progress>=-50&&r.progress<=50&&(r.commit||r.progress==0)&&(r.dir!=4||r.progress==0);}
bool decode(State&out,const char* buf,size_t n){
 if(!buf||n!=encode(State{}).size())return false;
 auto p=reinterpret_cast<const uint8_t*>(buf);Reader r{p,n};
 if(r.u(8)!=MAGIC||r.u(4)!=VERSION)return false;
 State s;s.learn=r.b();s.pending=r.b();s.hasLast=r.b();s.steps=r.u(8);s.write=r.u(8);
 s.o=readobs(r);s.last=readreply(r);
 auto value=[&](){auto x=r.i();if(x<-320||x>320)r.ok=false;return x;};
 for(auto& c:s.q)for(auto& x:c)x=value();
 for(auto& a:s.local){a.valid=r.b();a.x=r.i();a.z=r.i();a.tx=r.i();a.tz=r.i();for(auto& x:a.q)x=value();}
 const uint64_t stored=r.u(8);if(!r.ok||r.pos!=n)return false;
 if(stored!=check(std::vector<uint8_t>(p,p+n),n-8)||!obs_valid(s.o)||!feedback_valid(s.last)||s.write>s.steps||
   (s.hasLast!=(s.steps>0))||(s.pending&&s.hasLast&&s.o.tick<=s.last.tick)||(!s.pending&&s.hasLast&&s.o.tick!=s.last.tick))return false;
 if(!s.learn){if(s.write)return false;for(auto& c:s.q)for(int v:c)if(v)return false;}
 if(s.pending&&choose(s,s.o)!=s.o.dir)return false;
 for(int i=0;i<N;i++)for(int j=i+1;j<N;j++){auto&a=s.local[i];auto&b=s.local[j];if(a.valid&&b.valid&&a.x==b.x&&a.z==b.z&&a.tx==b.tx&&a.tz==b.tz)return false;}
 out=s;return true;
}
}
extern "C" void* livs_ai_create_mode(int learning){if(learning!=0&&learning!=1)return nullptr;auto* s=new(std::nothrow) State;if(s)s->learn=learning;return s;}
extern "C" void* livs_ai_create(){return livs_ai_create_mode(1);}
extern "C" void livs_ai_destroy(void*p){delete static_cast<State*>(p);}
extern "C" int livs_ai_decide(void*p,uint64_t tick,int x,int z,int tx,int tz,int mask,int out[2]){
 if(!p||!out||mask<0||mask>15)return -1;
 auto&s=*static_cast<State*>(p);Obs o{tick,x,z,tx,tz,mask,4};
 if(s.pending){if(!match(s.o,o))return -2;out[0]=D[s.o.dir][0];out[1]=D[s.o.dir][1];return 0;}
 if(s.hasLast&&tick<=s.last.tick)return -3;
 o.dir=choose(s,o);s.o=o;s.pending=true;out[0]=D[o.dir][0];out[1]=D[o.dir][1];return 0;
}
extern "C" int livs_ai_feedback(void*p,uint64_t tick,int dx,int dz,int committed,int progress_mm){
 if(!p)return -1;
 const int dir=dir_of(dx,dz);Reply f{tick,dir,committed,progress_mm};
 if(!feedback_valid(f))return -1;
 auto&s=*static_cast<State*>(p);
 if(s.hasLast&&tick==s.last.tick)return match(s.last,f)?0:-2;
 if(!s.pending||tick!=s.o.tick||dir!=s.o.dir)return -3;
 if(s.steps==std::numeric_limits<uint64_t>::max())return -4;
 if(s.learn&&dir<4){
   // Actual native progress is the feedback. Denied action and no-progress action
   // are distinct; no claimed synthetic skill increment from a proposal.
   const int reward=committed?std::clamp(progress_mm*3+(progress_mm==0?-45:0),-160,150):-240;
   auto& l=*getlocal(s,s.o); l.q[dir]=approach(l.q[dir],reward,1);
   s.q[ctx(s.o)][dir]=approach(s.q[ctx(s.o)][dir],reward,4);
 }
 s.last=f;s.hasLast=true;s.pending=false;s.steps++;return 0;
}
extern "C" size_t livs_ai_save(void*p,char* buf,size_t n){
 if(!p)return 0;
 const auto v=encode(*static_cast<State*>(p));if(buf&&n>=v.size())std::memcpy(buf,v.data(),v.size());return v.size();
}
extern "C" int livs_ai_load(void*p,const char*buf,size_t n){if(!p)return -1;State candidate;if(!decode(candidate,buf,n))return -2;*static_cast<State*>(p)=candidate;return 0;}
extern "C" int livs_ai_identity(void*p,const char*actor,const char*world,const char*branch,const char*lease){
 if(!p||!actor||!world||!branch||!lease)return -1;
 // Identity names are bound by native caller and checked separately in its envelope.
 return std::strcmp(actor,"liv:w131-aya")==0&&std::strcmp(world,"r10-A-alt78")==0&&std::strcmp(branch,"candidate")==0&&std::strcmp(lease,"lease-r10-aya")==0?0:-2;
}
