#include "live_route_r14.h"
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
constexpr uint32_t VERSION=14;
constexpr int RES=50,MAX_CELLS=100000,MAX_DIM=512;
constexpr int DIR[5][2]={{1,0},{-1,0},{0,1},{0,-1},{0,0}};
constexpr int INF=1000000000;
struct Map {int32_t w=0,d=0,ox=0,oz=0;std::vector<uint8_t> cells;};
struct Obs {uint64_t tick=0;int32_t start=-1,goal=-1,dir=4;};
struct Feedback {uint64_t tick=0;int32_t dir=4,commit=0,progress=0;};
struct FailedEdge {
 int32_t key=0;
 uint64_t failure_tick=0,clear_tick=0;
 uint8_t strikes=1,streak=0;
 bool eligible=false;
};
struct Task {
 uint64_t id=0,deadline=0,permission_rev=0,pause_tick=0;
 int32_t px=0,pz=0,fx=0,fz=0,ax=0,az=0;
 uint32_t max_explore=0,max_wait=0,explore=0,wait=0,fexplore=0,fwait=0;
 uint8_t mode=0,reason=0,pause_reason=0,pause_mem=2,resumes=0;
 bool initial_allow=false,allow=false,fallback_started=false,fallback_arrived=false,primary_completed=false;
};
struct State {
 Task task{};

 Map map; Obs pending_obs{}; Feedback last{};
 bool pending=false,haslast=false;
 uint64_t steps=0;
 std::array<uint64_t,6> stats{};
 // [observation revision, frontier plans, unknown proposals, direct goal plans, cached no-route hits]
 std::array<uint64_t,5> ostats{};
 std::vector<uint8_t> raw;
 bool no_route_cached=false;
 int32_t no_route_start=-1;
 int32_t route_kind=0; // 0 none, 1 known goal, 2 frontier

 int32_t route_goal=-1;
 std::vector<int32_t> path;
 size_t cursor=0;
 // Directed edges that actually failed, not inferred blocked cells.
 // Sorted canonical unique keys 4*cell+direction.
 std::vector<FailedEdge> failed;
 // [retry proposals, retry successes, retry denials, transition releases, eligibility changes, unobserved suppressions]
 std::array<uint64_t,6> tstats{};

};
int idx(const Map&m,int x,int z){int64_t dx=int64_t(x)-m.ox,dz=int64_t(z)-m.oz;if(dx<0||dz<0||dx%RES||dz%RES||dx/RES>=m.w||dz/RES>=m.d)return -1;return int(dz/RES*m.w+dx/RES);}
bool map_dims(int w,int d){return w>0&&d>0&&w<=MAX_DIM&&d<=MAX_DIM&&int64_t(w)*d<=MAX_CELLS;}
bool same_geometry(const Map&m,int w,int d,int ox,int oz){return m.w==w&&m.d==d&&m.ox==ox&&m.oz==oz;}
int adj(const Map&m,int a,int dir){if(a<0||a>=int(m.cells.size())||dir<0||dir>=4)return -1;int x=a%m.w+DIR[dir][0],z=a/m.w+DIR[dir][1];return x>=0&&x<m.w&&z>=0&&z<m.d?z*m.w+x:-1;}
int direction(const Map&m,int a,int b){for(int d=0;d<4;d++)if(adj(m,a,d)==b)return d;return -1;}
int dir_of(int dx,int dz){for(int d=0;d<5;d++)if(DIR[d][0]==dx&&DIR[d][1]==dz)return d;return -1;}
int h(const Map&m,int a,int b){return std::abs(a%m.w-b%m.w)+std::abs(a/m.w-b/m.w);}
const FailedEdge* edge(const State&s,int key){auto i=std::lower_bound(s.failed.begin(),s.failed.end(),key,[](const FailedEdge&e,int k){return e.key<k;});return i!=s.failed.end()&&i->key==key?&*i:nullptr;}
bool failed(const State&s,int a,int dir){auto e=edge(s,a*4+dir);return e&&!e->eligible;}
uint64_t retry_delay(const FailedEdge&e){return uint64_t(1)<<e.strikes;}

void reset_path(State&s){if(!s.path.empty()||s.no_route_cached)s.stats[3]++;s.path.clear();s.cursor=0;s.route_goal=-1;s.route_kind=0;s.no_route_cached=false;s.no_route_start=-1;}
bool same_raw(const State&s,int w,int d,int ox,int oz,const uint8_t*p){
 return same_geometry(s.map,w,d,ox,oz)&&s.raw.size()==size_t(w*d)&&std::memcmp(s.raw.data(),p,s.raw.size())==0;
}
void set_map(State&s,int w,int d,int ox,int oz,const uint8_t*p){
 // Only 0/1 are observations. A 2 does not reveal or erase prior memory.
 const bool same=same_geometry(s.map,w,d,ox,oz);
 std::vector<uint8_t> next= same?s.map.cells:std::vector<uint8_t>(size_t(w*d),2);
 for(size_t i=0;i<next.size();i++)if(p[i]!=2)next[i]=p[i];
 s.raw.assign(p,p+size_t(w*d));
 if(same&&next==s.map.cells)return;
 if(same){
   auto& f=s.failed;
   f.erase(std::remove_if(f.begin(),f.end(),[&](const FailedEdge&e){int a=e.key/4,b=adj(s.map,a,e.key%4);bool changed=b<0||s.map.cells[a]!=next[a]||s.map.cells[b]!=next[b];if(changed)s.tstats[3]++;return changed;}),f.end());
 }else s.failed.clear();
 reset_path(s);s.ostats[0]++;
 s.map.w=w;s.map.d=d;s.map.ox=ox;s.map.oz=oz;s.map.cells=std::move(next);
}
void advance_temporal(State&s,uint64_t tick){
 bool changed=false;
 for(auto& e:s.failed){
  const int a=e.key/4,b=adj(s.map,a,e.key%4);
  const bool fresh=b>=0&&s.raw[a]==0&&s.raw[b]==0&&tick>e.failure_tick;
  if(fresh){
   const bool consecutive=e.streak&&tick>e.clear_tick&&tick-e.clear_tick==1;
   e.streak=uint8_t(consecutive?std::min(2,int(e.streak)+1):1);e.clear_tick=tick;
  }else{e.streak=0;e.clear_tick=0;s.tstats[5]++;}
  const bool eligible=fresh&&e.streak>=2&&tick-e.failure_tick>=retry_delay(e);
  if(eligible!=e.eligible){e.eligible=eligible;s.tstats[4]++;changed=true;}
 }
 if(changed)reset_path(s);
}
struct Node {int f,heur,g,v;};
struct Greater {bool operator()(const Node&a,const Node&b)const{return std::array<int,4>{a.f,a.heur,a.v,a.g}>std::array<int,4>{b.f,b.heur,b.v,b.g};}};
bool known_goal(State&s,int start,int goal){
 if(start==goal){s.path={start};return true;}
 if(s.map.cells[goal]!=0)return false;
 const int n=int(s.map.cells.size());
 std::vector<int> cost(size_t(n),INF),parent(size_t(n),-1);
 std::priority_queue<Node,std::vector<Node>,Greater> open;
 cost[start]=0;open.push({h(s.map,start,goal),h(s.map,start,goal),0,start});
 bool found=false;
 while(!open.empty()){
  Node a=open.top();open.pop();if(a.g!=cost[a.v])continue;s.stats[2]++;
  if(a.v==goal){found=true;break;}
  for(int d=0;d<4;d++){
   int b=adj(s.map,a.v,d);if(b<0||s.map.cells[b]!=0||failed(s,a.v,d))continue;
   const int c=a.g+1;if(c>=cost[b])continue;
   cost[b]=c;parent[b]=a.v;const int e=h(s.map,b,goal);open.push({c+e,e,c,b});
  }
 }
 if(!found)return false;
 for(int i=goal;i!=-1;i=parent[i]){s.path.push_back(i);if(i==start)break;}
 std::reverse(s.path.begin(),s.path.end());return !s.path.empty()&&s.path.front()==start;
}
bool frontier(State&s,int start,int goal){
 const int n=int(s.map.cells.size());std::vector<int> dist(size_t(n),INF),parent(size_t(n),-1),queue;
 dist[start]=0;queue.push_back(start);
 int best=-1,best_unknown=-1;
 std::array<int,5> bestkey{INF,INF,INF,INF,INF};
 for(size_t j=0;j<queue.size();j++){
   int a=queue[j];s.stats[2]++;
   for(int d=0;d<4;d++){
    int b=adj(s.map,a,d);if(b<0||failed(s,a,d))continue;
    if(s.map.cells[b]==2){
      // Frontier boundary: score known travel + optimistic straight-line remainder.
      const int heuristic=h(s.map,b,goal);
      std::array<int,5> key{dist[a]+1+heuristic,heuristic,dist[a],a,b};
      if(key<bestkey){bestkey=key;best=a;best_unknown=b;}
      continue;
    }
    if(s.map.cells[b]==0&&dist[b]==INF){dist[b]=dist[a]+1;parent[b]=a;queue.push_back(b);}
   }
 }
 if(best<0)return false;
 for(int i=best;i!=-1;i=parent[i]){s.path.push_back(i);if(i==start)break;}
 std::reverse(s.path.begin(),s.path.end());
 // At a frontier, propose at most ONE unknown edge. No multi-step hidden-map route.
 if(best==start)s.path.push_back(best_unknown);
 return !s.path.empty()&&s.path.front()==start&&s.path.size()>1;
}
bool plan(State&s,int start,int goal){
 reset_path(s);s.stats[0]++;s.route_goal=goal;
 if(s.map.cells[goal]==1){s.no_route_cached=true;s.no_route_start=start;return false;}
 if(known_goal(s,start,goal)){s.route_kind=1;s.ostats[3]++;return true;}
 if(frontier(s,start,goal)){s.route_kind=2;s.ostats[1]++;return true;}
 s.path.clear();s.no_route_cached=true;s.no_route_start=start;return false;
}
void pause_primary(State&s,uint64_t tick,int goal,int reason){
 auto&t=s.task;t.mode=2;t.reason=t.pause_reason=uint8_t(reason);t.pause_tick=tick;t.pause_mem=s.map.cells[goal];reset_path(s);
}
void complete_primary(State&s){auto&t=s.task;t.mode=4;t.reason=1;t.primary_completed=true;reset_path(s);}
void complete_fallback(State&s){auto&t=s.task;t.mode=2;t.reason=8;t.fallback_arrived=true;reset_path(s);}
int blocked_reason(const State&s,int goal){if(s.raw[goal]==1)return 2;if(s.raw[goal]==2&&s.map.cells[goal]==1)return 3;return 4;}
int select_active(State&s,uint64_t tick,int start,int primary,int fallback){
 auto&t=s.task;
 if(!t.id)return primary;
 if(t.mode==4){t.ax=t.px;t.az=t.pz;return primary;}
 if(t.deadline&&tick>=t.deadline){if(t.mode!=5){t.mode=5;t.reason=7;reset_path(s);}t.ax=t.px;t.az=t.pz;return primary;}
 if(t.mode==5){t.ax=t.px;t.az=t.pz;return primary;}
 if(t.mode==1&&start==primary)complete_primary(s);
 if(t.mode==3&&start==fallback)complete_fallback(s);
 if((t.mode==2||t.mode==3)&&t.resumes==0&&tick>t.pause_tick&&t.pause_mem!=0&&s.raw[primary]==0){
  // Direct new clear observation, not hidden truth or repeated stale memory.
  t.mode=1;t.reason=0;t.resumes++;t.explore=0;t.wait=0;reset_path(s);
  if(start==primary)complete_primary(s);
 }
 if(t.mode==3&&!t.allow){t.mode=2;t.reason=9;reset_path(s);}
 if(t.mode==2&&t.allow&&!t.fallback_started&&fallback!=primary){
  t.mode=3;t.fallback_started=true;t.fexplore=0;t.fwait=0;t.reason=t.pause_reason;reset_path(s);
  if(start==fallback)complete_fallback(s);
 }
 if(t.mode==3){t.ax=t.fx;t.az=t.fz;return fallback;}
 t.ax=t.px;t.az=t.pz;return primary;
}
int route_direction(State&s,int start,int goal){
 bool reusable=s.route_goal==goal&&!s.path.empty()&&s.cursor<s.path.size()&&s.path[s.cursor]==start&&(s.cursor+1<s.path.size()||(start==goal&&s.route_kind==1));
 bool cached_no=s.no_route_cached&&s.route_goal==goal&&s.no_route_start==start;
 if(reusable)s.stats[1]++;
 else if(cached_no){s.stats[1]++;s.ostats[4]++;}
 else plan(s,start,goal);
 int dir=4;if(start!=goal&&!s.path.empty()&&s.cursor+1<s.path.size())dir=direction(s.map,s.path[s.cursor],s.path[s.cursor+1]);return dir;
}
bool feedback_valid(const Feedback&r){return r.dir>=0&&r.dir<5&&(r.commit==0||r.commit==1)&&r.progress>=-RES&&r.progress<=RES&&(r.commit||r.progress==0)&&(r.dir!=4||r.progress==0);}
bool same_feedback(const Feedback&a,const Feedback&b){return a.tick==b.tick&&a.dir==b.dir&&a.commit==b.commit&&a.progress==b.progress;}
void remember_failure(State&s,int start,int dir,uint64_t tick){
 int k=start*4+dir;auto it=std::lower_bound(s.failed.begin(),s.failed.end(),k,[](const FailedEdge&e,int key){return e.key<key;});
 if(it==s.failed.end()||it->key!=k){FailedEdge e;e.key=k;e.failure_tick=tick;s.failed.insert(it,e);}
 else{
  if(it->eligible)s.tstats[2]++;
  it->failure_tick=tick;it->clear_tick=0;it->streak=0;it->eligible=false;
  it->strikes=uint8_t(std::min(6,int(it->strikes)+1));
 }
}
void successful_edge(State&s,int start,int dir){
 int k=start*4+dir;auto it=std::lower_bound(s.failed.begin(),s.failed.end(),k,[](const FailedEdge&e,int key){return e.key<key;});
 if(it!=s.failed.end()&&it->key==k){if(it->eligible)s.tstats[1]++;s.failed.erase(it);}
}
uint64_t checksum(const std::vector<uint8_t>&v,size_t n){uint64_t h=14695981039346656037ULL;for(size_t i=0;i<n;i++){h^=v[i];h*=1099511628211ULL;}return h;}
void put(std::vector<uint8_t>&v,uint64_t x,int n){for(int i=0;i<n;i++){v.push_back(uint8_t(x&255));x>>=8;}}
void pi(std::vector<uint8_t>&v,int32_t x){put(v,uint32_t(x),4);}
std::vector<uint8_t> encode(const State&s){
 std::vector<uint8_t>v;v.reserve(180+s.map.cells.size()+4*(s.path.size()+s.failed.size()));
 put(v,MAGIC,8);put(v,VERSION,4);put(v,s.pending,1);put(v,s.haslast,1);put(v,s.steps,8);
 const auto&t=s.task;put(v,t.id,8);put(v,t.deadline,8);put(v,t.permission_rev,8);put(v,t.pause_tick,8);
 pi(v,t.px);pi(v,t.pz);pi(v,t.fx);pi(v,t.fz);pi(v,t.ax);pi(v,t.az);
 put(v,t.max_explore,4);put(v,t.max_wait,4);put(v,t.explore,4);put(v,t.wait,4);put(v,t.fexplore,4);put(v,t.fwait,4);
 put(v,t.mode,1);put(v,t.reason,1);put(v,t.pause_reason,1);put(v,t.pause_mem,1);put(v,t.resumes,1);
 put(v,t.initial_allow,1);put(v,t.allow,1);put(v,t.fallback_started,1);put(v,t.fallback_arrived,1);put(v,t.primary_completed,1);
 for(auto x:s.stats){put(v,x,8);}for(auto x:s.ostats){put(v,x,8);}for(auto x:s.tstats){put(v,x,8);}
 pi(v,s.map.w);pi(v,s.map.d);pi(v,s.map.ox);pi(v,s.map.oz);put(v,s.map.cells.size(),4);v.insert(v.end(),s.map.cells.begin(),s.map.cells.end());put(v,s.raw.size(),4);v.insert(v.end(),s.raw.begin(),s.raw.end());
 put(v,s.pending_obs.tick,8);pi(v,s.pending_obs.start);pi(v,s.pending_obs.goal);pi(v,s.pending_obs.dir);
 put(v,s.last.tick,8);pi(v,s.last.dir);pi(v,s.last.commit);pi(v,s.last.progress);
 pi(v,s.route_goal);pi(v,s.route_kind);put(v,s.no_route_cached,1);pi(v,s.no_route_start);put(v,s.cursor,4);put(v,s.path.size(),4);for(int x:s.path)pi(v,x);
 put(v,s.failed.size(),4);for(const auto&e:s.failed){pi(v,e.key);put(v,e.failure_tick,8);put(v,e.clear_tick,8);put(v,e.strikes,1);put(v,e.streak,1);put(v,e.eligible,1);}
 put(v,checksum(v,v.size()),8);return v;
}
struct Reader{const uint8_t*p;size_t n,pos=0;bool ok=true;uint64_t u(int k){if(size_t(k)>n-pos){ok=false;return 0;}uint64_t x=0;for(int i=0;i<k;i++)x|=uint64_t(p[pos++])<<(8*i);return x;}
 int32_t i(){const uint32_t b=uint32_t(u(4));int32_t x;std::memcpy(&x,&b,4);return x;}
 bool b(){auto x=u(1);if(x>1)ok=false;return x!=0;}
};
bool decode(State&out,const char*buf,size_t n){
 if(!buf||n<120||n>12000000)return false;
 auto p=reinterpret_cast<const uint8_t*>(buf);Reader r{p,n};if(r.u(8)!=MAGIC||r.u(4)!=VERSION)return false;
 State s;s.pending=r.b();s.haslast=r.b();s.steps=r.u(8);
 auto&t=s.task;t.id=r.u(8);t.deadline=r.u(8);t.permission_rev=r.u(8);t.pause_tick=r.u(8);
 t.px=r.i();t.pz=r.i();t.fx=r.i();t.fz=r.i();t.ax=r.i();t.az=r.i();
 t.max_explore=uint32_t(r.u(4));t.max_wait=uint32_t(r.u(4));t.explore=uint32_t(r.u(4));t.wait=uint32_t(r.u(4));t.fexplore=uint32_t(r.u(4));t.fwait=uint32_t(r.u(4));
 t.mode=uint8_t(r.u(1));t.reason=uint8_t(r.u(1));t.pause_reason=uint8_t(r.u(1));t.pause_mem=uint8_t(r.u(1));t.resumes=uint8_t(r.u(1));
 t.initial_allow=r.b();t.allow=r.b();t.fallback_started=r.b();t.fallback_arrived=r.b();t.primary_completed=r.b();
 if(t.mode>5||t.reason>10||t.pause_reason>10||t.pause_mem>2||t.resumes>1||(t.id&&(t.mode==0||!t.max_explore||!t.max_wait))||(!t.id&&t.mode)||(t.primary_completed!=(t.mode==4))||(t.fallback_arrived&&!t.fallback_started))return false;
 for(auto&x:s.stats){x=r.u(8);}for(auto&x:s.ostats){x=r.u(8);}for(auto&x:s.tstats){x=r.u(8);}
 s.map.w=r.i();s.map.d=r.i();s.map.ox=r.i();s.map.oz=r.i();size_t cells=r.u(4);
 if(cells>MAX_CELLS||(cells&&(!map_dims(s.map.w,s.map.d)||cells!=size_t(s.map.w*s.map.d)))||(!cells&&(s.map.w||s.map.d)))return false;
 s.map.cells.resize(cells);for(auto&x:s.map.cells){x=uint8_t(r.u(1));if(x>2)return false;}
 size_t rawsize=r.u(4);if(rawsize!=cells)return false;s.raw.resize(rawsize);for(size_t i=0;i<rawsize;i++){s.raw[i]=uint8_t(r.u(1));if(s.raw[i]>2||(s.raw[i]!=2&&s.raw[i]!=s.map.cells[i]))return false;}
 s.pending_obs.tick=r.u(8);s.pending_obs.start=r.i();s.pending_obs.goal=r.i();s.pending_obs.dir=r.i();
 s.last.tick=r.u(8);s.last.dir=r.i();s.last.commit=r.i();s.last.progress=r.i();
 s.route_goal=r.i();s.route_kind=r.i();s.no_route_cached=r.b();s.no_route_start=r.i();s.cursor=r.u(4);size_t paths=r.u(4);if(paths>cells)return false;s.path.resize(paths);
 for(auto&x:s.path){x=r.i();if(x<0||x>=int(cells))return false;}
 size_t f=r.u(4);if(f>cells*4)return false;s.failed.resize(f);int prev=-1;for(auto&e:s.failed){e.key=r.i();e.failure_tick=r.u(8);e.clear_tick=r.u(8);e.strikes=uint8_t(r.u(1));e.streak=uint8_t(r.u(1));e.eligible=r.b();
  if(e.key<=prev||e.key<0||e.key>=int(cells*4)||adj(s.map,e.key/4,e.key%4)<0||e.strikes<1||e.strikes>6||e.streak>2||(!e.streak&&e.clear_tick)||
     (e.streak&&e.clear_tick<=e.failure_tick)||(e.eligible&&(e.streak<2||e.clear_tick-e.failure_tick<retry_delay(e))))return false;
  prev=e.key;}
 auto sum=r.u(8);if(!r.ok||r.pos!=n||sum!=checksum(std::vector<uint8_t>(p,p+n),n-8))return false;
 if(s.haslast!=(s.steps>0)||!feedback_valid(s.last)||(s.pending&&s.haslast&&s.pending_obs.tick<=s.last.tick)||(!s.pending&&s.haslast&&s.pending_obs.tick!=s.last.tick))return false;
 
 if(!s.path.empty()){if(s.cursor>=s.path.size()||s.route_kind<1||s.route_kind>2||s.no_route_cached||(s.route_kind==1&&s.path.back()!=s.route_goal))return false;
  for(size_t j=1;j<s.path.size();j++)if(direction(s.map,s.path[j-1],s.path[j])<0||s.map.cells[s.path[j]]==1||(s.map.cells[s.path[j]]==2&&(s.route_kind!=2||j+1!=s.path.size())))return false;
 }else if(s.cursor!=0||s.route_kind||(s.no_route_cached&&(s.no_route_start<0||s.no_route_start>=int(cells))))return false;
 if(s.pending&&(s.pending_obs.start<0||s.pending_obs.start>=int(cells)||s.pending_obs.goal<0||s.pending_obs.goal>=int(cells)||s.pending_obs.dir<0||s.pending_obs.dir>4))return false;
 if(s.pending&&s.pending_obs.dir!=4&&(s.path.empty()||s.cursor+1>=s.path.size()||s.path[s.cursor]!=s.pending_obs.start||direction(s.map,s.path[s.cursor],s.path[s.cursor+1])!=s.pending_obs.dir))return false;
 if(encode(s)!=std::vector<uint8_t>(p,p+n))return false;
 out=std::move(s);return true;
}
}
extern "C" void* livs_r14_route_create(){return new(std::nothrow) State;}
extern "C" void livs_r14_route_destroy(void*p){delete static_cast<State*>(p);}
extern "C" int livs_r14_route_decide(void*p,uint64_t tick,int x,int z,int tx,int tz,int w,int d,const unsigned char* occupancy,int ox,int oz,int res,int out[2]){
 if(!p||!occupancy||!out||res!=RES||!map_dims(w,d))return -1;
 for(int i=0;i<w*d;i++)if(occupancy[i]>2)return -1;
 Map g;g.w=w;g.d=d;g.ox=ox;g.oz=oz;int start=idx(g,x,z),primary=idx(g,tx,tz);if(start<0||primary<0)return -1;
 auto&s=*static_cast<State*>(p);auto&t=s.task;
 int fallback=t.id?idx(g,t.fx,t.fz):primary;
 if(t.id&&(tx!=t.px||tz!=t.pz||fallback<0))return -1;
 if(s.pending){if(tick!=s.pending_obs.tick||start!=s.pending_obs.start||(!t.id&&primary!=s.pending_obs.goal)||!same_raw(s,w,d,ox,oz,occupancy))return -2;out[0]=DIR[s.pending_obs.dir][0];out[1]=DIR[s.pending_obs.dir][1];return 0;}
 if(s.haslast&&tick<=s.last.tick)return -3;
 try{
  set_map(s,w,d,ox,oz,occupancy);advance_temporal(s,tick);
  int goal=select_active(s,tick,start,primary,fallback),dir=4;
  if(!t.id||t.mode==1||t.mode==3){
   dir=route_direction(s,start,goal);
   if(t.id&&s.route_kind==2&&dir<4&&((t.mode==1&&t.explore>=t.max_explore)||(t.mode==3&&t.fexplore>=t.max_explore))){
    if(t.mode==1){pause_primary(s,tick,primary,5);goal=select_active(s,tick,start,primary,fallback);dir=t.mode==3?route_direction(s,start,goal):4;}
    else{t.mode=2;t.reason=10;reset_path(s);t.ax=t.px;t.az=t.pz;goal=primary;dir=4;}
   }
   if(t.id&&t.mode==1)t.reason=uint8_t(dir==4&&start!=goal?blocked_reason(s,goal):0);
  }
  if(dir<0||dir>=5)return -4;
  if(dir==4&&start!=goal)s.stats[5]++;
  if(dir<4&&s.map.cells[adj(s.map,start,dir)]==2)s.ostats[2]++;
  if(dir<4){auto e=edge(s,start*4+dir);if(e&&e->eligible)s.tstats[0]++;}
  if(!t.id){t.ax=tx;t.az=tz;}
  s.pending_obs={tick,start,goal,dir};s.pending=true;out[0]=DIR[dir][0];out[1]=DIR[dir][1];return 0;
 }catch(...){return -5;}
}
extern "C" int livs_r14_route_feedback(void*p,uint64_t t,int dx,int dz,int commit,int progress){
 if(!p)return -1;
 Feedback f{t,dir_of(dx,dz),commit,progress};if(!feedback_valid(f))return -1;
 auto&s=*static_cast<State*>(p);
 if(s.haslast&&t==s.last.tick)return same_feedback(s.last,f)?0:-2;
 if(!s.pending||t!=s.pending_obs.tick||f.dir!=s.pending_obs.dir)return -3;
 if(s.steps==std::numeric_limits<uint64_t>::max())return -4;
 try{
 const int rk=s.route_kind;
 if(f.dir<4){
   if(commit){successful_edge(s,s.pending_obs.start,f.dir);if(s.cursor+1<s.path.size())s.cursor++;}
   else {remember_failure(s,s.pending_obs.start,f.dir,t);s.stats[4]++;reset_path(s);}
 }
 auto& task=s.task;
 if(task.id&&(task.mode==1||task.mode==3)){
  const bool isprimary=task.mode==1;
  auto& explore=isprimary?task.explore:task.fexplore;
  auto& waits=isprimary?task.wait:task.fwait;
  const bool moved=f.dir<4&&commit;
  if(moved){waits=0;if(rk==2&&explore<std::numeric_limits<uint32_t>::max())explore++;
   if(adj(s.map,s.pending_obs.start,f.dir)==s.pending_obs.goal&&progress==50){if(isprimary)complete_primary(s);else complete_fallback(s);}
  }else if(s.pending_obs.start!=s.pending_obs.goal){
   if(waits<std::numeric_limits<uint32_t>::max())waits++;
   if(waits>=task.max_wait){
    if(isprimary){int reason=blocked_reason(s,s.pending_obs.goal);if(reason==4)reason=6;pause_primary(s,t,s.pending_obs.goal,reason);}
    else{task.mode=2;task.reason=10;reset_path(s);}
   }
  }
 }
 s.last=f;s.haslast=true;s.pending=false;s.steps++;return 0;
 }catch(...){return -5;}
}
extern "C" size_t livs_r14_route_save(void*p,char*b,size_t n){if(!p)return 0;try{auto v=encode(*static_cast<State*>(p));if(b&&n>=v.size())std::memcpy(b,v.data(),v.size());return v.size();}catch(...){return 0;}}
extern "C" int livs_r14_route_load(void*p,const char*b,size_t n){if(!p)return -1;try{State s;if(!decode(s,b,n))return -2;*static_cast<State*>(p)=std::move(s);return 0;}catch(...){return -3;}}
extern "C" int livs_r14_route_identity(void*p,const char*a,const char*w,const char*b,const char*l){
 if(!p||!a||!w||!b||!l)return -1;
 return std::strcmp(a,"liv:w131-aya")==0&&std::strcmp(w,"r14-A-alt78")==0&&std::strcmp(b,"candidate")==0&&std::strcmp(l,"lease-r14-aya")==0?0:-2;
}
extern "C" int livs_r14_route_stats(void*p,uint64_t out[6]){if(!p||!out)return -1;auto&s=*static_cast<State*>(p);std::copy(s.stats.begin(),s.stats.end(),out);return 0;}

extern "C" int livs_r14_route_observation_stats(void*p,uint64_t out[8]){if(!p||!out)return -1;const auto&s=*static_cast<State*>(p);uint64_t known=0,visible=0;for(auto x:s.map.cells)known+=x!=2;for(auto x:s.raw)visible+=x!=2;out[0]=s.ostats[0];out[1]=known;out[2]=s.map.cells.size()-known;out[3]=s.ostats[1];out[4]=s.ostats[2];out[5]=s.ostats[3];out[6]=s.ostats[4];out[7]=visible;return 0;}

extern "C" int livs_r14_route_temporal_stats(void*p,uint64_t out[8]){if(!p||!out)return -1;const auto&s=*static_cast<State*>(p);out[0]=s.failed.size();out[1]=0;for(auto&e:s.failed)out[1]+=e.eligible;std::copy(s.tstats.begin(),s.tstats.end(),out+2);return 0;}

extern "C" int livs_r14_route_set_task(void*p,uint64_t id,int px,int pz,int fx,int fz,int allow,uint64_t deadline,unsigned me,unsigned mw){
 if(!p||!id||(allow!=0&&allow!=1)||!me||!mw)return -1;
 auto&s=*static_cast<State*>(p);auto&t=s.task;
 if(t.id){return t.id==id&&t.px==px&&t.pz==pz&&t.fx==fx&&t.fz==fz&&t.initial_allow==(allow!=0)&&t.deadline==deadline&&t.max_explore==me&&t.max_wait==mw?0:-2;}
 if(s.pending||s.haslast)return -3;
 t.id=id;t.px=px;t.pz=pz;t.fx=fx;t.fz=fz;t.ax=px;t.az=pz;t.initial_allow=t.allow=allow!=0;t.deadline=deadline;t.max_explore=me;t.max_wait=mw;t.mode=1;return 0;
}
extern "C" int livs_r14_route_set_permission(void*p,uint64_t id,uint64_t revision,int allow){
 if(!p||(allow!=0&&allow!=1))return -1;
 auto&s=*static_cast<State*>(p);auto&t=s.task;if(!id||t.id!=id)return -2;
 if(revision==t.permission_rev)return t.allow==(allow!=0)?0:-3;
 if(revision<t.permission_rev||s.pending||t.mode==4||t.mode==5)return -4;
 t.permission_rev=revision;t.allow=allow!=0;return 0;
}
extern "C" int livs_r14_route_active_goal(void*p,int out[2]){if(!p||!out)return -1;const auto&t=static_cast<State*>(p)->task;out[0]=t.ax;out[1]=t.az;return 0;}
extern "C" int livs_r14_route_task_status(void*p,uint64_t out[12]){if(!p||!out)return -1;const auto&t=static_cast<State*>(p)->task;
 std::array<uint64_t,12> v{t.id,t.mode,t.reason,t.explore,t.wait,t.resumes,t.fallback_started,t.fallback_arrived,t.primary_completed,t.permission_rev,t.deadline,t.pause_tick};std::copy(v.begin(),v.end(),out);return 0;}
