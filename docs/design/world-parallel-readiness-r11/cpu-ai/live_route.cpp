#include "live_route.h"
#include <algorithm>
#include <array>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <limits>
#include <new>
#include <queue>
#include <utility>
#include <vector>
namespace {
constexpr uint64_t MAGIC=0x4c4956524f555431ULL;
constexpr uint32_t VERSION=11;
constexpr int RES=50,MAX_CELLS=100000,MAX_DIM=512;
constexpr int DIR[5][2]={{1,0},{-1,0},{0,1},{0,-1},{0,0}};
constexpr int UNKNOWN_COST=4,INF=1000000000;
struct Map {int32_t w=0,d=0,ox=0,oz=0;std::vector<uint8_t> cells;};
struct Obs {uint64_t tick=0;int32_t start=-1,goal=-1,dir=4;};
struct Feedback {uint64_t tick=0;int32_t dir=4,commit=0,progress=0;};
struct State {
 Map map; Obs pending_obs{}; Feedback last{};
 bool pending=false,haslast=false;
 uint64_t steps=0;
 std::array<uint64_t,6> stats{};
 int32_t route_goal=-1;
 std::vector<int32_t> path;
 size_t cursor=0;
 // Directed edges that actually failed, not inferred blocked cells.
 // Sorted canonical unique keys 4*cell+direction.
 std::vector<int32_t> failed;
};
int idx(const Map&m,int x,int z){int64_t dx=int64_t(x)-m.ox,dz=int64_t(z)-m.oz;if(dx<0||dz<0||dx%RES||dz%RES||dx/RES>=m.w||dz/RES>=m.d)return -1;return int(dz/RES*m.w+dx/RES);}
bool map_dims(int w,int d){return w>0&&d>0&&w<=MAX_DIM&&d<=MAX_DIM&&int64_t(w)*d<=MAX_CELLS;}
bool same_geometry(const Map&m,int w,int d,int ox,int oz){return m.w==w&&m.d==d&&m.ox==ox&&m.oz==oz;}
bool same_map(const Map&m,int w,int d,int ox,int oz,const uint8_t*p){return same_geometry(m,w,d,ox,oz)&&m.cells.size()==size_t(w*d)&&std::memcmp(m.cells.data(),p,m.cells.size())==0;}
int adj(const Map&m,int a,int dir){if(a<0||a>=int(m.cells.size())||dir<0||dir>=4)return -1;int x=a%m.w+DIR[dir][0],z=a/m.w+DIR[dir][1];return x>=0&&x<m.w&&z>=0&&z<m.d?z*m.w+x:-1;}
int direction(const Map&m,int a,int b){for(int d=0;d<4;d++)if(adj(m,a,d)==b)return d;return -1;}
int dir_of(int dx,int dz){for(int d=0;d<5;d++)if(DIR[d][0]==dx&&DIR[d][1]==dz)return d;return -1;}
int h(const Map&m,int a,int b){return std::abs(a%m.w-b%m.w)+std::abs(a/m.w-b/m.w);}
bool failed(const State&s,int a,int dir){return std::binary_search(s.failed.begin(),s.failed.end(),a*4+dir);}
void reset_path(State&s){if(!s.path.empty())s.stats[3]++;s.path.clear();s.cursor=0;s.route_goal=-1;}
void set_map(State&s,int w,int d,int ox,int oz,const uint8_t*p){
 if(same_map(s.map,w,d,ox,oz,p))return;
 if(same_geometry(s.map,w,d,ox,oz)){
   // New observational evidence at an endpoint permits reconsideration. Unrelated
   // changes do not erase observed failures, even if overall map bytes differ.
   auto& f=s.failed;
   f.erase(std::remove_if(f.begin(),f.end(),[&](int key){
    int a=key/4,b=adj(s.map,a,key%4);
    return b<0||s.map.cells[a]!=p[a]||s.map.cells[b]!=p[b];
   }),f.end());
 }else s.failed.clear();
 reset_path(s);
 s.map.w=w;s.map.d=d;s.map.ox=ox;s.map.oz=oz;s.map.cells.assign(p,p+size_t(w*d));
}
struct Node {int f,heur,g,v;};
struct Greater {bool operator()(const Node&a,const Node&b)const{return std::array<int,4>{a.f,a.heur,a.v,a.g}>std::array<int,4>{b.f,b.heur,b.v,b.g};}};
bool plan(State&s,int start,int goal){
 reset_path(s);s.stats[0]++;s.route_goal=goal;
 if(start==goal){s.path={start};return true;}
 if(s.map.cells[goal]==1)return false;
 const int n=int(s.map.cells.size());
 std::vector<int> cost(size_t(n),INF),parent(size_t(n),-1);
 std::priority_queue<Node,std::vector<Node>,Greater> open;
 cost[start]=0;open.push({h(s.map,start,goal),h(s.map,start,goal),0,start});
 bool found=false;
 while(!open.empty()){
  Node a=open.top();open.pop();if(a.g!=cost[a.v])continue;s.stats[2]++;
  if(a.v==goal){found=true;break;}
  for(int d=0;d<4;d++){
   int b=adj(s.map,a.v,d);if(b<0||s.map.cells[b]==1||failed(s,a.v,d))continue;
   const int c=a.g+(s.map.cells[b]==2?UNKNOWN_COST:1);
   if(c>=cost[b])continue;
   cost[b]=c;parent[b]=a.v;const int e=h(s.map,b,goal);open.push({c+e,e,c,b});
  }
 }
 if(!found)return false;
 for(int i=goal;i!=-1;i=parent[i]){s.path.push_back(i);if(i==start)break;}
 std::reverse(s.path.begin(),s.path.end());return !s.path.empty()&&s.path.front()==start;
}
bool feedback_valid(const Feedback&r){return r.dir>=0&&r.dir<5&&(r.commit==0||r.commit==1)&&r.progress>=-RES&&r.progress<=RES&&(r.commit||r.progress==0)&&(r.dir!=4||r.progress==0);}
bool same_feedback(const Feedback&a,const Feedback&b){return a.tick==b.tick&&a.dir==b.dir&&a.commit==b.commit&&a.progress==b.progress;}
void remember_failure(State&s,int start,int dir){
 int k=start*4+dir;auto it=std::lower_bound(s.failed.begin(),s.failed.end(),k);if(it==s.failed.end()||*it!=k)s.failed.insert(it,k);
}
uint64_t checksum(const std::vector<uint8_t>&v,size_t n){uint64_t h=14695981039346656037ULL;for(size_t i=0;i<n;i++){h^=v[i];h*=1099511628211ULL;}return h;}
void put(std::vector<uint8_t>&v,uint64_t x,int n){for(int i=0;i<n;i++){v.push_back(uint8_t(x&255));x>>=8;}}
void pi(std::vector<uint8_t>&v,int32_t x){put(v,uint32_t(x),4);}
std::vector<uint8_t> encode(const State&s){
 std::vector<uint8_t>v;v.reserve(180+s.map.cells.size()+4*(s.path.size()+s.failed.size()));
 put(v,MAGIC,8);put(v,VERSION,4);put(v,s.pending,1);put(v,s.haslast,1);put(v,s.steps,8);
 for(auto x:s.stats)put(v,x,8);
 pi(v,s.map.w);pi(v,s.map.d);pi(v,s.map.ox);pi(v,s.map.oz);put(v,s.map.cells.size(),4);v.insert(v.end(),s.map.cells.begin(),s.map.cells.end());
 put(v,s.pending_obs.tick,8);pi(v,s.pending_obs.start);pi(v,s.pending_obs.goal);pi(v,s.pending_obs.dir);
 put(v,s.last.tick,8);pi(v,s.last.dir);pi(v,s.last.commit);pi(v,s.last.progress);
 pi(v,s.route_goal);put(v,s.cursor,4);put(v,s.path.size(),4);for(int x:s.path)pi(v,x);
 put(v,s.failed.size(),4);for(int x:s.failed)pi(v,x);
 put(v,checksum(v,v.size()),8);return v;
}
struct Reader{const uint8_t*p;size_t n,pos=0;bool ok=true;uint64_t u(int k){if(size_t(k)>n-pos){ok=false;return 0;}uint64_t x=0;for(int i=0;i<k;i++)x|=uint64_t(p[pos++])<<(8*i);return x;}
 int32_t i(){const uint32_t b=uint32_t(u(4));int32_t x;std::memcpy(&x,&b,4);return x;}
 bool b(){auto x=u(1);if(x>1)ok=false;return x!=0;}
};
bool decode(State&out,const char*buf,size_t n){
 if(!buf||n<120||n>3000000)return false;
 auto p=reinterpret_cast<const uint8_t*>(buf);Reader r{p,n};if(r.u(8)!=MAGIC||r.u(4)!=VERSION)return false;
 State s;s.pending=r.b();s.haslast=r.b();s.steps=r.u(8);for(auto&x:s.stats)x=r.u(8);
 s.map.w=r.i();s.map.d=r.i();s.map.ox=r.i();s.map.oz=r.i();size_t cells=r.u(4);
 if(cells>MAX_CELLS||(cells&&(!map_dims(s.map.w,s.map.d)||cells!=size_t(s.map.w*s.map.d)))||(!cells&&(s.map.w||s.map.d)))return false;
 s.map.cells.resize(cells);for(auto&x:s.map.cells){x=uint8_t(r.u(1));if(x>2)return false;}
 s.pending_obs.tick=r.u(8);s.pending_obs.start=r.i();s.pending_obs.goal=r.i();s.pending_obs.dir=r.i();
 s.last.tick=r.u(8);s.last.dir=r.i();s.last.commit=r.i();s.last.progress=r.i();
 s.route_goal=r.i();s.cursor=r.u(4);size_t paths=r.u(4);if(paths>cells)return false;s.path.resize(paths);
 for(auto&x:s.path){x=r.i();if(x<0||x>=int(cells))return false;}
 size_t f=r.u(4);if(f>cells*4)return false;s.failed.resize(f);for(auto&x:s.failed){x=r.i();if(x<0||x>=int(cells*4)||adj(s.map,x/4,x%4)<0)return false;}
 auto sum=r.u(8);if(!r.ok||r.pos!=n||sum!=checksum(std::vector<uint8_t>(p,p+n),n-8))return false;
 if(s.haslast!=(s.steps>0)||!feedback_valid(s.last)||(s.pending&&s.haslast&&s.pending_obs.tick<=s.last.tick)||(!s.pending&&s.haslast&&s.pending_obs.tick!=s.last.tick))return false;
 if(!std::is_sorted(s.failed.begin(),s.failed.end())||std::adjacent_find(s.failed.begin(),s.failed.end())!=s.failed.end())return false;
 if(!s.path.empty()){if(s.cursor>=s.path.size()||s.path.back()!=s.route_goal)return false;
  for(size_t j=1;j<s.path.size();j++)if(direction(s.map,s.path[j-1],s.path[j])<0||s.map.cells[s.path[j]]==1)return false;
 }else if(s.cursor!=0)return false;
 if(s.pending&&(s.pending_obs.start<0||s.pending_obs.start>=int(cells)||s.pending_obs.goal<0||s.pending_obs.goal>=int(cells)||s.pending_obs.dir<0||s.pending_obs.dir>4))return false;
 if(s.pending&&s.pending_obs.dir!=4&&(s.path.empty()||s.cursor+1>=s.path.size()||s.path[s.cursor]!=s.pending_obs.start||direction(s.map,s.path[s.cursor],s.path[s.cursor+1])!=s.pending_obs.dir))return false;
 if(encode(s)!=std::vector<uint8_t>(p,p+n))return false;
 out=std::move(s);return true;
}
}
extern "C" void* livs_route_create(){return new(std::nothrow) State;}
extern "C" void livs_route_destroy(void*p){delete static_cast<State*>(p);}
extern "C" int livs_route_decide(void*p,uint64_t tick,int x,int z,int tx,int tz,int w,int d,const unsigned char* occupancy,int ox,int oz,int res,int out[2]){
 if(!p||!occupancy||!out||res!=RES||!map_dims(w,d))return -1;
 for(int i=0;i<w*d;i++)if(occupancy[i]>2)return -1;
 Map g;g.w=w;g.d=d;g.ox=ox;g.oz=oz;int start=idx(g,x,z),goal=idx(g,tx,tz);if(start<0||goal<0)return -1;
 auto&s=*static_cast<State*>(p);
 if(s.pending){if(tick!=s.pending_obs.tick||start!=s.pending_obs.start||goal!=s.pending_obs.goal||!same_map(s.map,w,d,ox,oz,occupancy))return -2;out[0]=DIR[s.pending_obs.dir][0];out[1]=DIR[s.pending_obs.dir][1];return 0;}
 if(s.haslast&&tick<=s.last.tick)return -3;
 try{
   set_map(s,w,d,ox,oz,occupancy);
   bool reusable=s.route_goal==goal&&!s.path.empty()&&s.cursor<s.path.size()&&s.path[s.cursor]==start;
   if(reusable)s.stats[1]++;
   else plan(s,start,goal);
   int dir=4;if(start!=goal&&!s.path.empty()&&s.cursor+1<s.path.size())dir=direction(s.map,s.path[s.cursor],s.path[s.cursor+1]);
   if(dir<0||dir>=5)return -4;
   if(dir==4&&start!=goal)s.stats[5]++;
   s.pending_obs={tick,start,goal,dir};s.pending=true;out[0]=DIR[dir][0];out[1]=DIR[dir][1];return 0;
 }catch(...){return -5;}
}
extern "C" int livs_route_feedback(void*p,uint64_t t,int dx,int dz,int commit,int progress){
 if(!p)return -1;
 Feedback f{t,dir_of(dx,dz),commit,progress};if(!feedback_valid(f))return -1;
 auto&s=*static_cast<State*>(p);
 if(s.haslast&&t==s.last.tick)return same_feedback(s.last,f)?0:-2;
 if(!s.pending||t!=s.pending_obs.tick||f.dir!=s.pending_obs.dir)return -3;
 if(s.steps==std::numeric_limits<uint64_t>::max())return -4;
 try{
 if(f.dir<4){
   if(commit){if(s.cursor+1<s.path.size())s.cursor++;}
   else {remember_failure(s,s.pending_obs.start,f.dir);s.stats[4]++;reset_path(s);}
 }
 s.last=f;s.haslast=true;s.pending=false;s.steps++;return 0;
 }catch(...){return -5;}
}
extern "C" size_t livs_route_save(void*p,char*b,size_t n){if(!p)return 0;try{auto v=encode(*static_cast<State*>(p));if(b&&n>=v.size())std::memcpy(b,v.data(),v.size());return v.size();}catch(...){return 0;}}
extern "C" int livs_route_load(void*p,const char*b,size_t n){if(!p)return -1;try{State s;if(!decode(s,b,n))return -2;*static_cast<State*>(p)=std::move(s);return 0;}catch(...){return -3;}}
extern "C" int livs_route_identity(void*p,const char*a,const char*w,const char*b,const char*l){
 if(!p||!a||!w||!b||!l)return -1;
 return std::strcmp(a,"liv:w131-aya")==0&&std::strcmp(w,"r11-A-alt78")==0&&std::strcmp(b,"candidate")==0&&std::strcmp(l,"lease-r11-aya")==0?0:-2;
}
extern "C" int livs_route_stats(void*p,uint64_t out[6]){if(!p||!out)return -1;auto&s=*static_cast<State*>(p);std::copy(s.stats.begin(),s.stats.end(),out);return 0;}
