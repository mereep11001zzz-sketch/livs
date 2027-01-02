#include "live_route_r24.h"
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
constexpr uint32_t VERSION=19;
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
 if(t.mode==2&&t.allow&&(!t.fallback_started||(t.reason==9&&!t.fallback_arrived))&&fallback!=primary){
  t.mode=3;if(!t.fallback_started){t.fexplore=0;t.fwait=0;}t.fallback_started=true;t.reason=t.pause_reason;reset_path(s);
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
extern "C" void* core_r24_route_create(){return new(std::nothrow) State;}
extern "C" void core_r24_route_destroy(void*p){delete static_cast<State*>(p);}
extern "C" int core_r24_route_decide(void*p,uint64_t tick,int x,int z,int tx,int tz,int w,int d,const unsigned char* occupancy,int ox,int oz,int res,int out[2]){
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
extern "C" int core_r24_route_feedback(void*p,uint64_t t,int dx,int dz,int commit,int progress){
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
extern "C" size_t core_r24_route_save(void*p,char*b,size_t n){if(!p)return 0;try{auto v=encode(*static_cast<State*>(p));if(b&&n>=v.size())std::memcpy(b,v.data(),v.size());return v.size();}catch(...){return 0;}}
extern "C" int core_r24_route_load(void*p,const char*b,size_t n){if(!p)return -1;try{State s;if(!decode(s,b,n))return -2;*static_cast<State*>(p)=std::move(s);return 0;}catch(...){return -3;}}
extern "C" int core_r24_route_identity(void*p,const char*a,const char*w,const char*b,const char*l){
 if(!p||!a||!w||!b||!l)return -1;
 return ((std::strcmp(a,"liv:w131-aya")==0&&std::strcmp(l,"lease-r24-aya")==0)||(std::strcmp(a,"liv:w131-ren")==0&&std::strcmp(l,"lease-r24-ren")==0))&&std::strcmp(w,"r24-A-alt78")==0&&std::strcmp(b,"candidate")==0?0:-2;
}
extern "C" int core_r24_route_stats(void*p,uint64_t out[6]){if(!p||!out)return -1;auto&s=*static_cast<State*>(p);std::copy(s.stats.begin(),s.stats.end(),out);return 0;}

extern "C" int core_r24_route_observation_stats(void*p,uint64_t out[8]){if(!p||!out)return -1;const auto&s=*static_cast<State*>(p);uint64_t known=0,visible=0;for(auto x:s.map.cells)known+=x!=2;for(auto x:s.raw)visible+=x!=2;out[0]=s.ostats[0];out[1]=known;out[2]=s.map.cells.size()-known;out[3]=s.ostats[1];out[4]=s.ostats[2];out[5]=s.ostats[3];out[6]=s.ostats[4];out[7]=visible;return 0;}

extern "C" int core_r24_route_temporal_stats(void*p,uint64_t out[8]){if(!p||!out)return -1;const auto&s=*static_cast<State*>(p);out[0]=s.failed.size();out[1]=0;for(auto&e:s.failed)out[1]+=e.eligible;std::copy(s.tstats.begin(),s.tstats.end(),out+2);return 0;}

extern "C" int core_r24_route_set_task(void*p,uint64_t id,int px,int pz,int fx,int fz,int allow,uint64_t deadline,unsigned me,unsigned mw){
 if(!p||!id||(allow!=0&&allow!=1)||!me||!mw)return -1;
 auto&s=*static_cast<State*>(p);auto&t=s.task;
 if(t.id){return t.id==id&&t.px==px&&t.pz==pz&&t.fx==fx&&t.fz==fz&&t.initial_allow==(allow!=0)&&t.deadline==deadline&&t.max_explore==me&&t.max_wait==mw?0:-2;}
 if(s.pending||s.haslast)return -3;
 t.id=id;t.px=px;t.pz=pz;t.fx=fx;t.fz=fz;t.ax=px;t.az=pz;t.initial_allow=t.allow=allow!=0;t.deadline=deadline;t.max_explore=me;t.max_wait=mw;t.mode=1;return 0;
}
extern "C" int core_r24_route_set_permission(void*p,uint64_t id,uint64_t revision,int allow){
 if(!p||(allow!=0&&allow!=1))return -1;
 auto&s=*static_cast<State*>(p);auto&t=s.task;if(!id||t.id!=id)return -2;
 if(revision==t.permission_rev)return t.allow==(allow!=0)?0:-3;
 if(revision<t.permission_rev||s.pending||t.mode==4||t.mode==5)return -4;
 t.permission_rev=revision;t.allow=allow!=0;return 0;
}
extern "C" int core_r24_route_active_goal(void*p,int out[2]){if(!p||!out)return -1;const auto&t=static_cast<State*>(p)->task;out[0]=t.ax;out[1]=t.az;return 0;}
extern "C" int core_r24_route_task_status(void*p,uint64_t out[12]){if(!p||!out)return -1;const auto&t=static_cast<State*>(p)->task;
 std::array<uint64_t,12> v{t.id,t.mode,t.reason,t.explore,t.wait,t.resumes,t.fallback_started,t.fallback_arrived,t.primary_completed,t.permission_rev,t.deadline,t.pause_tick};std::copy(v.begin(),v.end(),out);return 0;}
namespace {
struct Entry { Task t; uint64_t rev=0; int priority=0; bool important=false;
 bool effect=false, effect_set=false, effect_allow=false, effect_done=false;
 uint64_t effect_rev=0, receipt=0, commit_tick=0;
 bool window_set=false,reserved=false,has_effect_step=false;
 uint64_t open_q=0,close_q=0,duration_q=0,resource=0,reservation_q=0,accrued_q=0,last_effect_tick=0;
 int last_effect_commit=0;
 uint64_t occurrence=0,calendar_rev=0,zone_rev=0,grace_q=0;
 int venue_offset=0,policy=0;bool admitted=false;
 std::array<int,6> open_local{},close_local{};
 uint64_t object=0,grant=0,lease_epoch=0,baseline=0,begin_tick=0,booking_tick=0,release_tick=0;
 bool booked=false,hold=false,released=false;
 std::array<int64_t,3> pose{};
};
struct Scheduler {
 State core;
 std::vector<Entry> entries;
 // resolved consultation pairs never reissue; no mutation of task promise.
 std::vector<std::pair<uint64_t,uint64_t>> considered;
 uint64_t tick=0, consult_old=0, consult_new=0, epoch=0;
 bool selected=false, resolved=false; int approval=0;
 bool clock_bound=false; uint64_t physical_tick=0,world_q=0,origin_tick=0,origin_q=0;
};
Entry* get(Scheduler&s,uint64_t id){for(auto&e:s.entries)if(e.t.id==id)return &e;return nullptr;}
void sync(Scheduler&s){if(auto*e=get(s,s.core.task.id))e->t=s.core.task;}
bool done(const Entry&e){return e.t.mode==4&&(!e.effect||e.effect_done);}
bool admission_open(const Entry&e,uint64_t q){return !e.window_set||(q>=e.open_q&&(!e.close_q||q<e.close_q));}
uint64_t finish_limit(const Entry&e){return e.close_q+(e.occurrence&&e.policy==1?e.grace_q:0);}
bool open(const Entry&e,uint64_t q){return admission_open(e,q)||(e.occurrence&&e.policy==1&&e.admitted&&e.reserved&&q>=e.close_q&&q<finish_limit(e));}
bool expired(const Entry&e,uint64_t tick,uint64_t q=0){return !done(e)&&((e.t.deadline&&tick>=e.t.deadline)||(e.window_set&&e.close_q&&q>=e.close_q&&!open(e,q)));}
constexpr int MONTHS[12]={31,28,31,30,31,30,31,31,30,31,30,31};
constexpr uint64_t DAYQ=86400ULL*185;
bool civil_q(const int*d,int offset,uint64_t&out){
 if(!d||d[0]<1||d[1]<1||d[1]>12||d[2]<1||d[2]>MONTHS[d[1]-1]||d[3]<0||d[3]>23||d[4]<0||d[4]>59||d[5]<0||d[5]>59||offset< -720||offset>840)return false;
 int64_t day=int64_t(d[0]-2301)*365+d[2]-1;for(int i=0;i<d[1]-1;i++)day+=MONTHS[i];
 __int128 sec=__int128(day)*86400+d[3]*3600+d[4]*60+d[5]-offset*60;
 __int128 q=sec*185;if(q<0||q>UINT64_MAX)return false;out=uint64_t(q);return true;
}
bool civil_date(uint64_t q,int offset,int*out){
 if(!out||offset< -720||offset>840)return false;
 __int128 local=__int128(q)+__int128(offset)*60*185,day=local/DAYQ,within=local%DAYQ;
 if(within<0){within+=DAYQ;day--;}
 __int128 yr=day/365,ordinal=day%365;if(ordinal<0){ordinal+=365;yr--;}
 yr+=2301;if(yr<1||yr>std::numeric_limits<int>::max())return false;
 int m=0,j=int(ordinal);while(j>=MONTHS[m])j-=MONTHS[m++];
 int sec=int(within/185);out[0]=int(yr);out[1]=m+1;out[2]=j+1;out[3]=sec/3600;out[4]=(sec/60)%60;out[5]=sec%60;out[6]=int(within%185);return true;
}
bool clock_ok(const Scheduler&s,uint64_t tick){return !s.clock_bound||tick==s.physical_tick;}
bool available(const Scheduler&s,const Entry&e){for(auto&x:s.entries)if(x.t.id!=e.t.id&&x.reserved&&x.resource&&x.resource==e.resource)return false;return true;}
bool runnable(const Entry&e){return e.t.mode!=5&&!done(e);}
bool eligible(const Entry&e,uint64_t q=0){return runnable(e)&&open(e,q)&&!(e.t.mode==4&&e.effect&&!e.effect_allow);}
bool better(const Entry&a,const Entry&b){if(a.priority!=b.priority)return a.priority>b.priority;auto aw=a.close_q?a.close_q:UINT64_MAX,bw=b.close_q?b.close_q:UINT64_MAX;if(aw!=bw)return aw<bw;auto ad=a.t.deadline?a.t.deadline:UINT64_MAX,bd=b.t.deadline?b.t.deadline:UINT64_MAX;return ad!=bd?ad<bd:a.t.id<b.t.id;}
void switch_to(Scheduler&s,Entry&e){if(s.core.task.id!=e.t.id){if(auto*old=get(s,s.core.task.id))old->reserved=false;reset_path(s.core);}s.core.task=e.t;}
void task_info(const Task&t,uint64_t*out){std::array<uint64_t,12>v{t.id,t.mode,t.reason,t.explore,t.wait,t.resumes,t.fallback_started,t.fallback_arrived,t.primary_completed,t.permission_rev,t.deadline,t.pause_tick};std::copy(v.begin(),v.end(),out);}
std::vector<uint8_t> serialize(const Scheduler&s){
 std::vector<uint8_t>v;put(v,0x4c49565343483139ULL,8);put(v,s.tick,8);put(v,s.selected,1);put(v,s.consult_old,8);put(v,s.consult_new,8);put(v,s.epoch,8);put(v,s.resolved,1);pi(v,s.approval);put(v,s.clock_bound,1);put(v,s.physical_tick,8);put(v,s.world_q,8);put(v,s.origin_tick,8);put(v,s.origin_q,8);
 auto core=encode(s.core);put(v,core.size(),4);v.insert(v.end(),core.begin(),core.end());put(v,s.entries.size(),4);
 for(auto&e:s.entries){State b;b.task=e.t;auto one=encode(b);put(v,one.size(),4);v.insert(v.end(),one.begin(),one.end());put(v,e.rev,8);pi(v,e.priority);put(v,e.important,1);put(v,e.effect,1);put(v,e.effect_set,1);put(v,e.effect_allow,1);put(v,e.effect_done,1);put(v,e.effect_rev,8);put(v,e.receipt,8);put(v,e.commit_tick,8);put(v,e.window_set,1);put(v,e.reserved,1);put(v,e.has_effect_step,1);put(v,e.open_q,8);put(v,e.close_q,8);put(v,e.duration_q,8);put(v,e.resource,8);put(v,e.reservation_q,8);put(v,e.accrued_q,8);put(v,e.last_effect_tick,8);pi(v,e.last_effect_commit);put(v,e.occurrence,8);put(v,e.calendar_rev,8);put(v,e.zone_rev,8);put(v,e.grace_q,8);pi(v,e.venue_offset);pi(v,e.policy);put(v,e.admitted,1);for(auto x:e.open_local)pi(v,x);for(auto x:e.close_local)pi(v,x);put(v,e.object,8);put(v,e.grant,8);put(v,e.lease_epoch,8);put(v,e.baseline,8);put(v,e.begin_tick,8);put(v,e.booking_tick,8);put(v,e.release_tick,8);put(v,e.booked,1);put(v,e.hold,1);put(v,e.released,1);for(auto x:e.pose)put(v,uint64_t(x),8);}
 put(v,s.considered.size(),4);for(auto [a,b]:s.considered){put(v,a,8);put(v,b,8);}put(v,checksum(v,v.size()),8);return v;
}
bool deserialize(Scheduler&out,const char*b,size_t n){
 if(!b||n<50||n>16000000)return false;auto p=reinterpret_cast<const uint8_t*>(b);Reader r{p,n};if(r.u(8)!=0x4c49565343483139ULL)return false;
 Scheduler s;s.tick=r.u(8);s.selected=r.b();s.consult_old=r.u(8);s.consult_new=r.u(8);s.epoch=r.u(8);s.resolved=r.b();s.approval=r.i();s.clock_bound=r.b();s.physical_tick=r.u(8);s.world_q=r.u(8);s.origin_tick=r.u(8);s.origin_q=r.u(8);if(s.clock_bound&&(s.physical_tick<s.origin_tick||s.physical_tick-s.origin_tick>(UINT64_MAX-s.origin_q)/24||s.world_q!=s.origin_q+24*(s.physical_tick-s.origin_tick)))return false;
 auto readstate=[&](State&st){size_t len=r.u(4);if(!r.ok||len>r.n-r.pos)return false;bool ok=decode(st,reinterpret_cast<const char*>(p+r.pos),len);r.pos+=len;return ok;};
 if(!readstate(s.core))return false;size_t count=r.u(4);if(count>128)return false;
 uint64_t prev=0;for(size_t i=0;i<count;i++){Entry e;State st;if(!readstate(st))return false;e.t=st.task;if(!e.t.id||e.t.id<=prev)return false;prev=e.t.id;e.rev=r.u(8);e.priority=r.i();e.important=r.b();e.effect=r.b();e.effect_set=r.b();e.effect_allow=r.b();e.effect_done=r.b();e.effect_rev=r.u(8);e.receipt=r.u(8);e.commit_tick=r.u(8);e.window_set=r.b();e.reserved=r.b();e.has_effect_step=r.b();e.open_q=r.u(8);e.close_q=r.u(8);e.duration_q=r.u(8);e.resource=r.u(8);e.reservation_q=r.u(8);e.accrued_q=r.u(8);e.last_effect_tick=r.u(8);e.last_effect_commit=r.i();e.occurrence=r.u(8);e.calendar_rev=r.u(8);e.zone_rev=r.u(8);e.grace_q=r.u(8);e.venue_offset=r.i();e.policy=r.i();e.admitted=r.b();for(auto&x:e.open_local)x=r.i();for(auto&x:e.close_local)x=r.i();e.object=r.u(8);e.grant=r.u(8);e.lease_epoch=r.u(8);e.baseline=r.u(8);e.begin_tick=r.u(8);e.booking_tick=r.u(8);e.release_tick=r.u(8);e.booked=r.b();e.hold=r.b();e.released=r.b();for(auto&x:e.pose){auto bits=r.u(8);std::memcpy(&x,&bits,8);}
 if(e.object){if(!e.grant||!e.lease_epoch||!e.effect||!e.occurrence||(e.hold&&(!e.booked||!e.baseline||e.released))||(e.released&&(!e.baseline||e.hold))||(e.effect_done&&!e.baseline)||(e.baseline&&!e.booked))return false;for(auto&x:s.entries)if(x.grant==e.grant||(e.baseline&&x.baseline==e.baseline)||(e.hold&&x.hold))return false;}
 else if(e.grant||e.lease_epoch||e.baseline||e.booked||e.hold||e.released)return false;
 if(e.occurrence){uint64_t op=0,cl=0;if(!e.calendar_rev||!e.zone_rev||!e.window_set||!civil_q(e.open_local.data(),e.venue_offset,op)||!civil_q(e.close_local.data(),e.venue_offset,cl)||op!=e.open_q||cl!=e.close_q||e.policy<0||e.policy>1||(!e.policy&&e.grace_q)||e.grace_q>UINT64_MAX-e.close_q||(e.reserved&&!e.admitted)||(e.admitted&&!e.effect))return false;for(auto&x:s.entries)if(x.occurrence==e.occurrence)return false;}
 else if(e.admitted||e.calendar_rev||e.zone_rev||e.grace_q||e.venue_offset||e.policy)return false;
 if((e.window_set&&!s.clock_bound)||(e.close_q&&e.open_q>=e.close_q)||(e.accrued_q%24)||e.last_effect_commit<0||e.last_effect_commit>1||(e.reserved&&(!e.window_set||!e.effect||!e.effect_allow||e.effect_done)))return false;
 if(e.effect_done&&(!e.effect||!e.receipt||e.t.mode!=4))return false;s.entries.push_back(e);}
 size_t pairs=r.u(4);if(pairs>16384)return false;for(size_t i=0;i<pairs;i++){auto a=r.u(8),c=r.u(8);if(!get(s,a)||!get(s,c)||a==c)return false;s.considered.emplace_back(a,c);}
 auto sum=r.u(8);if(!r.ok||r.pos!=n||sum!=checksum(std::vector<uint8_t>(p,p+n),n-8)||s.epoch!=pairs||s.approval<0||s.approval>1)return false;
 if(s.core.task.id){auto*e=get(s,s.core.task.id);if(!e)return false;State k,m;k.task=e->t;m.task=s.core.task;if(encode(k)!=encode(m))return false;}
 if(serialize(s)!=std::vector<uint8_t>(p,p+n))return false;out=std::move(s);return true;
}
}
extern "C" void* livs_r24_route_create(){return new(std::nothrow) Scheduler;}
extern "C" void livs_r24_route_destroy(void*p){delete static_cast<Scheduler*>(p);}
extern "C" int livs_r24_route_identity(void*p,const char*a,const char*w,const char*b,const char*l){return p?core_r24_route_identity(&static_cast<Scheduler*>(p)->core,a,w,b,l):-1;}
extern "C" int livs_r24_route_set_task(void*p,uint64_t id,int px,int pz,int fx,int fz,int allow,uint64_t deadline,unsigned me,unsigned mw){
 if(!p)return -1;auto&s=*static_cast<Scheduler*>(p);State tmp;if(auto*e=get(s,id))tmp.task=e->t;
 int rc=core_r24_route_set_task(&tmp,id,px,pz,fx,fz,allow,deadline,me,mw);if(rc||get(s,id))return rc;
 if(s.core.pending||s.entries.size()>=128)return -3;Entry e;e.t=tmp.task;s.entries.push_back(e);std::sort(s.entries.begin(),s.entries.end(),[](auto&a,auto&b){return a.t.id<b.t.id;});return 0;
}
extern "C" int livs_r24_route_set_priority(void*p,uint64_t id,uint64_t rev,int priority,int important){
 if(!p||(important!=0&&important!=1)||priority<0||priority>100)return -1;auto&s=*static_cast<Scheduler*>(p);auto*e=get(s,id);if(!e)return -2;
 if(rev==e->rev)return e->priority==priority&&e->important==bool(important)?0:-3;
 if(rev<e->rev||s.core.pending||e->t.mode>=4)return -4;
 // Important promise cannot be silently demoted after declaring it.
 if(e->important&&!important)return -5;e->rev=rev;e->priority=priority;e->important=important;return 0;
}
extern "C" int livs_r24_route_set_permission(void*p,uint64_t id,uint64_t rev,int allow){
 if(!p)return -1;auto&s=*static_cast<Scheduler*>(p);auto*e=get(s,id);if(!e||s.core.pending)return -2;
 State tmp;tmp.task=e->t;int rc=core_r24_route_set_permission(&tmp,id,rev,allow);if(!rc){e->t=tmp.task;if(s.core.task.id==id)s.core.task=e->t;}return rc;
}
extern "C" int livs_r24_route_select(void*p,uint64_t tick){
 if(!p)return -1;auto&s=*static_cast<Scheduler*>(p);if(!clock_ok(s,tick))return -6;if(s.selected&&tick==s.tick)return 0;if(s.core.pending||(s.selected&&tick<s.tick)||(s.core.haslast&&tick<=s.core.last.tick))return -2;
 s.tick=tick;s.selected=true;sync(s);auto*cur=get(s,s.core.task.id);
 for(auto&e:s.entries)if(e.hold){if(s.core.task.id!=e.t.id)switch_to(s,e);return 0;}
 for(auto&e:s.entries)if(expired(e,tick,s.world_q)&&e.t.mode!=5){if(e.t.mode!=4){e.t.mode=5;e.t.reason=7;} /* arrived/effect pending expires at scheduler boundary */}
 Entry*best=nullptr;for(auto&e:s.entries)if(eligible(e,s.world_q)&&!expired(e,tick,s.world_q)&&(!best||better(e,*best)))best=&e;
 if(s.consult_old&&!s.resolved){auto*proposed=get(s,s.consult_new);if(!proposed||expired(*proposed,tick,s.world_q)||!eligible(*proposed,s.world_q)){s.consult_old=s.consult_new=0;s.resolved=true;s.approval=0;}}

 if(s.consult_old&&s.resolved){
  auto*other=get(s,s.consult_new);if(s.approval&&cur&&cur->t.id==s.consult_old&&other&&eligible(*other,s.world_q)&&!expired(*other,tick,s.world_q))best=other;
  else if(cur&&runnable(*cur)&&open(*cur,s.world_q)&&!expired(*cur,tick,s.world_q))best=cur;
  // approved switch only on the resolution tick; pair retained to avoid duplicate question
  if(best&&cur&&best!=cur&&s.approval){switch_to(s,*best);s.consult_old=s.consult_new=0;return 0;}
  s.consult_old=s.consult_new=0;
 }
 if(cur&&runnable(*cur)&&open(*cur,s.world_q)&&!expired(*cur,tick,s.world_q)&&cur->important&&best&&best!=cur){
  auto pair=std::make_pair(cur->t.id,best->t.id);
  if(!s.consult_old&&std::find(s.considered.begin(),s.considered.end(),pair)==s.considered.end()){
   s.considered.push_back(pair);s.consult_old=pair.first;s.consult_new=pair.second;s.epoch++;s.resolved=false;s.approval=0;
  }
  best=cur;
 }
 if(s.consult_old&&!s.resolved&&(!cur||!runnable(*cur)||expired(*cur,tick,s.world_q))){s.consult_old=s.consult_new=0;s.resolved=true;s.approval=0;}
 if(best)switch_to(s,*best);else if(cur){s.core.task=cur->t;reset_path(s.core);}return best||cur||!s.entries.empty()?0:-3;
}
extern "C" int livs_r24_route_resolve_consult(void*p,uint64_t epoch,int approve){
 if(!p||(approve!=0&&approve!=1))return -1;auto&s=*static_cast<Scheduler*>(p);if(!epoch||epoch!=s.epoch||s.core.pending)return -2;
 if(s.resolved)return s.approval==approve?0:-3;if(!s.consult_old)return -2;s.resolved=true;s.approval=approve;return 0;
}
extern "C" int livs_r24_route_active_primary(void*p,int out[2]){if(!p||!out)return -1;auto&t=static_cast<Scheduler*>(p)->core.task;out[0]=t.px;out[1]=t.pz;return 0;}
extern "C" int livs_r24_route_decide(void*p,uint64_t tick,int x,int z,int tx,int tz,int w,int d,const unsigned char* raw,int ox,int oz,int res,int out[2]){
 if(!p)return -1;auto&s=*static_cast<Scheduler*>(p);
 // no-task compatibility, otherwise caller must select explicitly before deciding
 if((!clock_ok(s,tick)&&!(s.core.pending&&tick==s.core.pending_obs.tick))||(!s.entries.empty()&&(!s.selected||tick!=s.tick)))return -6;
 auto*e=get(s,s.core.task.id);
 if(e&&e->hold)return -7;
 if(e&&e->effect&&!e->effect_done&&!expired(*e,tick,s.world_q)&&open(*e,s.world_q)&&s.core.task.mode==4&&(x!=e->t.px||z!=e->t.pz)&&!s.core.pending&&tick>=s.tick&&tx==e->t.px&&tz==e->t.pz&&raw&&out&&res==RES&&map_dims(w,d)){
  Map g;g.w=w;g.d=d;g.ox=ox;g.oz=oz;bool valid=idx(g,x,z)>=0&&idx(g,tx,tz)>=0&&idx(g,e->t.fx,e->t.fz)>=0;
  for(int i=0;valid&&i<w*d;i++)valid=raw[i]<=2;
  if(valid){s.core.task.mode=1;s.core.task.reason=0;s.core.task.primary_completed=false;reset_path(s.core);}
 }
 auto rc=core_r24_route_decide(&s.core,tick,x,z,tx,tz,w,d,raw,ox,oz,res,out);sync(s);return rc;
}
extern "C" int livs_r24_route_feedback(void*p,uint64_t tick,int dx,int dz,int committed,int progress){if(!p)return -1;auto&s=*static_cast<Scheduler*>(p);bool fresh=s.core.pending;auto*prior=get(s,s.core.task.id);bool already_done=prior&&done(*prior);int rc=core_r24_route_feedback(&s.core,tick,dx,dz,committed,progress);
 if(!rc&&fresh&&s.clock_bound&&!already_done){auto*e=get(s,s.core.task.id);if(e&&((e->window_set&&e->close_q&&s.world_q>=e->close_q)||(e->t.deadline&&s.physical_tick>=e->t.deadline))){s.core.task.mode=5;s.core.task.reason=7;s.core.task.primary_completed=false;e->reserved=false;reset_path(s.core);}}
 sync(s);return rc;}
extern "C" int livs_r24_route_active_goal(void*p,int out[2]){return p?core_r24_route_active_goal(&static_cast<Scheduler*>(p)->core,out):-1;}
extern "C" int livs_r24_route_stats(void*p,uint64_t out[6]){return p?core_r24_route_stats(&static_cast<Scheduler*>(p)->core,out):-1;}
extern "C" int livs_r24_route_observation_stats(void*p,uint64_t out[8]){return p?core_r24_route_observation_stats(&static_cast<Scheduler*>(p)->core,out):-1;}
extern "C" int livs_r24_route_temporal_stats(void*p,uint64_t out[8]){return p?core_r24_route_temporal_stats(&static_cast<Scheduler*>(p)->core,out):-1;}
extern "C" int livs_r24_route_task_status(void*p,uint64_t out[12]){return p?core_r24_route_task_status(&static_cast<Scheduler*>(p)->core,out):-1;}
extern "C" int livs_r24_route_task_status_id(void*p,uint64_t id,uint64_t out[12]){if(!p||!out)return -1;auto*e=get(*static_cast<Scheduler*>(p),id);if(!e)return -2;task_info(e->t,out);return 0;}
extern "C" int livs_r24_route_schedule_status(void*p,uint64_t out[8]){
 if(!p||!out)return -1;auto&s=*static_cast<Scheduler*>(p);uint64_t fin=0,exp=0;for(auto&e:s.entries){fin+=done(e);exp+=expired(e,s.clock_bound?s.physical_tick:s.tick,s.world_q)||e.t.mode==5;}
 std::array<uint64_t,8>v{s.core.task.id,s.entries.size(),s.consult_old,s.consult_new,s.epoch,s.considered.size(),fin,exp};std::copy(v.begin(),v.end(),out);return 0;
}
extern "C" int livs_r24_route_set_effect(void*p,uint64_t id,int required){if(!p||(required!=0&&required!=1))return -1;auto&s=*static_cast<Scheduler*>(p);auto*e=get(s,id);if(!e)return -2;if(e->effect_set)return e->effect==bool(required)?0:-3;if(s.core.pending||e->t.mode>=4)return -4;e->effect=required;e->effect_set=true;return 0;}
extern "C" int livs_r24_route_set_effect_permission(void*p,uint64_t id,uint64_t rev,int allow){if(!p||(allow!=0&&allow!=1))return -1;auto&s=*static_cast<Scheduler*>(p);auto*e=get(s,id);if(!e||!e->effect)return -2;if(rev==e->effect_rev)return e->effect_allow==bool(allow)?0:-3;if(rev<e->effect_rev||s.core.pending||e->effect_done||expired(*e,s.clock_bound?s.physical_tick:s.tick,s.world_q))return -4;e->effect_rev=rev;e->effect_allow=allow;if(!allow)e->reserved=false;return 0;}
extern "C" int core_r24_route_can_effect(void*p,uint64_t id,uint64_t tick){if(!p)return -1;auto&s=*static_cast<Scheduler*>(p);auto*e=get(s,id);int pos=s.core.pending_obs.start;if(s.core.haslast&&s.core.last.commit&&s.core.last.dir<4)pos=adj(s.core.map,pos,s.core.last.dir);
 return e&&clock_ok(s,tick)&&open(*e,s.world_q)&&available(s,*e)&&s.core.haslast&&pos>=0&&pos==idx(s.core.map,e->t.px,e->t.pz)&&e->effect&&e->effect_allow&&!e->effect_done&&e->t.mode==4&&!expired(*e,tick,s.world_q)&&!s.core.pending&&(!s.core.haslast||tick>=s.core.last.tick)&&tick>=s.tick&&s.core.task.id==id?0:-2;}
extern "C" int core_r24_route_commit_effect(void*p,uint64_t id,uint64_t tick,uint64_t receipt){if(!p||!receipt)return -1;auto&s=*static_cast<Scheduler*>(p);auto*e=get(s,id);if(!e)return -2;if(e->effect_done)return e->receipt==receipt&&e->commit_tick==tick?0:-3;int rc=core_r24_route_can_effect(p,id,tick);if(rc)return rc;if(e->window_set&&(!e->reserved||e->accrued_q<e->duration_q))return -5;for(auto&other:s.entries)if(other.receipt==receipt)return -4;e->effect_done=true;e->receipt=receipt;e->commit_tick=tick;e->reserved=false;return 0;}
extern "C" int livs_r24_route_effect_status(void*p,uint64_t id,uint64_t out[6]){if(!p||!out)return -1;auto*e=get(*static_cast<Scheduler*>(p),id);if(!e)return -2;std::array<uint64_t,6>v{e->effect,e->effect_allow,e->effect_rev,e->effect_done,e->receipt,e->commit_tick};std::copy(v.begin(),v.end(),out);return 0;}
extern "C" size_t livs_r24_route_save(void*p,char*b,size_t n){if(!p)return 0;try{auto v=serialize(*static_cast<Scheduler*>(p));if(b&&n>=v.size())std::memcpy(b,v.data(),v.size());return v.size();}catch(...){return 0;}}
extern "C" int livs_r24_route_load(void*p,const char*b,size_t n){if(!p)return -1;try{Scheduler s;if(!deserialize(s,b,n))return -2;*static_cast<Scheduler*>(p)=std::move(s);return 0;}catch(...){return -3;}}
extern "C" int livs_r24_route_clock_bind(void*p,uint64_t tick,uint64_t q){
 if(!p)return -1;auto&s=*static_cast<Scheduler*>(p);
 if(s.clock_bound)return s.origin_tick==tick&&s.origin_q==q?0:-2;
 if(s.selected||s.core.pending||s.core.haslast)return -3;s.clock_bound=true;s.physical_tick=s.origin_tick=tick;s.world_q=s.origin_q=q;return 0;
}
extern "C" int livs_r24_route_clock_sync(void*p,uint64_t tick){
 if(!p)return -1;auto&s=*static_cast<Scheduler*>(p);if(!s.clock_bound)return -2;
 if(tick==s.physical_tick)return 0;
 if(s.physical_tick==UINT64_MAX||tick!=s.physical_tick+1||s.world_q>UINT64_MAX-24)return -3;
 s.physical_tick=tick;s.world_q+=24;
 for(auto&e:s.entries)if(e.reserved&&(expired(e,tick,s.world_q)||!e.effect_allow))e.reserved=false;
 return 0;
}
extern "C" int livs_r24_route_clock_status(void*p,uint64_t out[4]){if(!p||!out)return -1;auto&s=*static_cast<Scheduler*>(p);std::array<uint64_t,4>v{s.clock_bound,s.physical_tick,s.world_q,s.origin_q};std::copy(v.begin(),v.end(),out);return 0;}
extern "C" int livs_r24_route_set_window(void*p,uint64_t id,uint64_t open_q,uint64_t close_q,uint64_t duration_q,uint64_t resource){
 if(!p||(close_q&&open_q>=close_q)||(close_q&&duration_q>close_q-open_q))return -1;auto&s=*static_cast<Scheduler*>(p);auto*e=get(s,id);if(!e||!s.clock_bound||s.core.pending)return -2;
 if(e->window_set)return e->open_q==open_q&&e->close_q==close_q&&e->duration_q==duration_q&&e->resource==resource?0:-3;
 if(e->t.mode>=4||s.core.task.id==id||(duration_q&&(!e->effect||!resource)))return -4;
 e->window_set=true;e->open_q=open_q;e->close_q=close_q;e->duration_q=duration_q;e->resource=resource;return 0;
}
extern "C" int core_r24_route_begin_effect(void*p,uint64_t id,uint64_t tick){
 if(!p)return -1;auto&s=*static_cast<Scheduler*>(p);auto*e=get(s,id);if(!e||!e->window_set)return -2;
 if(!admission_open(*e,s.world_q)||core_r24_route_can_effect(p,id,tick))return -3;
 if(e->reserved)return 0;
 if(e->close_q&&e->duration_q>e->accrued_q&&e->duration_q-e->accrued_q>finish_limit(*e)-s.world_q)return -4;
 e->reserved=true;e->reservation_q=s.world_q;if(e->occurrence)e->admitted=true;return 0;
}
extern "C" int core_r24_route_effect_step(void*p,uint64_t id,uint64_t tick,int committed){
 if(!p||(committed!=0&&committed!=1))return -1;auto&s=*static_cast<Scheduler*>(p);auto*e=get(s,id);if(!e||!e->window_set)return -2;
 if(e->has_effect_step&&tick==e->last_effect_tick)return committed==e->last_effect_commit?0:-3;
 if(!e->reserved||core_r24_route_can_effect(p,id,tick)||(e->has_effect_step&&tick<e->last_effect_tick))return -4;
 if(committed&&(e->accrued_q>UINT64_MAX-24||(e->close_q&&finish_limit(*e)-s.world_q<24)))return -5;
 e->has_effect_step=true;e->last_effect_tick=tick;e->last_effect_commit=committed;if(committed)e->accrued_q+=24;return 0;
}
extern "C" int livs_r24_route_window_status(void*p,uint64_t id,uint64_t out[8]){
 if(!p||!out)return -1;auto*e=get(*static_cast<Scheduler*>(p),id);if(!e)return -2;std::array<uint64_t,8>v{e->open_q,e->close_q,e->duration_q,e->resource,e->reserved,e->reservation_q,e->accrued_q,e->last_effect_tick};std::copy(v.begin(),v.end(),out);return 0;
}
extern "C" int livs_r24_route_civil_to_q(int y,int m,int d,int h,int min,int sec,int offset,uint64_t*out){
 int dt[6]={y,m,d,h,min,sec};uint64_t q;if(!out||!civil_q(dt,offset,q))return -1;*out=q;return 0;
}
extern "C" int livs_r24_route_civil_from_q(uint64_t q,int offset,int out[7]){return civil_date(q,offset,out)?0:-1;}
extern "C" int livs_r24_route_set_occurrence(void*p,uint64_t id,uint64_t occurrence,uint64_t cal,uint64_t zone,int offset,const int op[6],const int cl[6],uint64_t duration,uint64_t resource,int policy,uint64_t grace){
 if(!p||!occurrence||!cal||!zone||!op||!cl||(policy!=0&&policy!=1)||(!policy&&grace))return -1;
 uint64_t o=0,c=0;if(!civil_q(op,offset,o)||!civil_q(cl,offset,c)||c<=o||grace>UINT64_MAX-c||duration>c+grace-o)return -1;
 auto&s=*static_cast<Scheduler*>(p);auto*e=get(s,id);if(!e||!s.clock_bound||s.core.pending)return -2;
 if(e->occurrence)return e->occurrence==occurrence&&e->calendar_rev==cal&&e->zone_rev==zone&&e->venue_offset==offset&&e->open_q==o&&e->close_q==c&&e->duration_q==duration&&e->resource==resource&&e->policy==policy&&e->grace_q==grace&&std::equal(op,op+6,e->open_local.begin())&&std::equal(cl,cl+6,e->close_local.begin())?0:-3;
 if(e->window_set||e->t.mode>=4||s.core.task.id==id||(duration&&(!e->effect||!resource))||(policy&&!e->effect))return -4;
 for(auto&x:s.entries)if(x.occurrence==occurrence)return -5;
 e->window_set=true;e->open_q=o;e->close_q=c;e->duration_q=duration;e->resource=resource;e->occurrence=occurrence;e->calendar_rev=cal;e->zone_rev=zone;e->venue_offset=offset;e->policy=policy;e->grace_q=grace;
 std::copy(op,op+6,e->open_local.begin());std::copy(cl,cl+6,e->close_local.begin());return 0;
}
extern "C" int livs_r24_route_occurrence_status(void*p,uint64_t id,uint64_t out[8]){
 if(!p||!out)return -1;auto*e=get(*static_cast<Scheduler*>(p),id);if(!e)return -2;
 std::array<uint64_t,8>v{e->occurrence,e->calendar_rev,e->zone_rev,e->open_q,e->close_q,uint64_t(e->policy),e->grace_q,e->admitted};std::copy(v.begin(),v.end(),out);return 0;
}
namespace{
bool tuple_ok(const Entry*e,uint64_t object,uint64_t grant,uint64_t lease){return e&&e->object&&e->object==object&&e->grant==grant&&e->lease_epoch==lease;}
bool any_hold(const Scheduler&s){for(auto&e:s.entries)if(e.hold)return true;return false;}
bool bound_id(void*p,uint64_t id){return p&&get(*static_cast<Scheduler*>(p),id)&&get(*static_cast<Scheduler*>(p),id)->object;}
}
extern "C" int livs_r24_route_can_effect(void*p,uint64_t id,uint64_t tick){return bound_id(p,id)?-8:core_r24_route_can_effect(p,id,tick);}
extern "C" int livs_r24_route_begin_effect(void*p,uint64_t id,uint64_t tick){return bound_id(p,id)?-8:core_r24_route_begin_effect(p,id,tick);}
extern "C" int livs_r24_route_effect_step(void*p,uint64_t id,uint64_t tick,int committed){return bound_id(p,id)?-8:core_r24_route_effect_step(p,id,tick,committed);}
extern "C" int livs_r24_route_commit_effect(void*p,uint64_t id,uint64_t tick,uint64_t receipt){return bound_id(p,id)?-8:core_r24_route_commit_effect(p,id,tick,receipt);}
extern "C" int livs_r24_route_set_binding(void*p,uint64_t id,uint64_t object,uint64_t grant,uint64_t lease){
 if(!p||!object||!grant||!lease)return -1;auto&s=*static_cast<Scheduler*>(p);auto*e=get(s,id);if(!e)return -2;
 if(e->object)return tuple_ok(e,object,grant,lease)?0:-3;
 if(s.core.pending||s.core.task.id==id||e->t.mode>=4||!e->effect||!e->occurrence)return -4;
 for(auto&other:s.entries)if(other.grant==grant)return -5;
 e->object=object;e->grant=grant;e->lease_epoch=lease;return 0;
}
extern "C" int livs_r24_route_book_bound(void*p,uint64_t id,uint64_t tick,uint64_t object,uint64_t grant,uint64_t lease){
 if(!p)return -1;auto&s=*static_cast<Scheduler*>(p);auto*e=get(s,id);if(!tuple_ok(e,object,grant,lease))return -2;
 if(e->booked)return e->booking_tick==tick?0:-3;
 if(!clock_ok(s,tick)||!e->effect_allow||expired(*e,tick,s.world_q)||!admission_open(*e,s.world_q))return -4;
 e->booked=true;e->booking_tick=tick;return 0;
}
extern "C" int livs_r24_route_begin_bound(void*p,uint64_t id,uint64_t tick,uint64_t object,uint64_t grant,uint64_t lease,const int64_t pose[3],uint64_t baseline){
 if(!p||!pose||!baseline)return -1;auto&s=*static_cast<Scheduler*>(p);auto*e=get(s,id);if(!tuple_ok(e,object,grant,lease))return -2;
 if(e->baseline)return e->hold&&e->baseline==baseline&&e->begin_tick==tick&&std::equal(pose,pose+3,e->pose.begin())?0:-3;
 if(!e->booked||e->released||any_hold(s)||!clock_ok(s,tick))return -4;
 for(auto&x:s.entries)if(x.baseline==baseline)return -5;
 int rc=core_r24_route_begin_effect(p,id,tick);if(rc)return rc;
 e->hold=true;e->baseline=baseline;e->begin_tick=tick;std::copy(pose,pose+3,e->pose.begin());return 0;
}
extern "C" int livs_r24_route_can_bound(void*p,uint64_t id,uint64_t tick,uint64_t object,uint64_t grant,uint64_t lease){
 if(!p)return -1;auto&s=*static_cast<Scheduler*>(p);auto*e=get(s,id);if(!tuple_ok(e,object,grant,lease)||!e->hold||!e->booked||!e->baseline||s.core.task.id!=id)return -2;
 return core_r24_route_can_effect(p,id,tick);
}
extern "C" int livs_r24_route_bound_step(void*p,uint64_t id,uint64_t tick,uint64_t object,uint64_t grant,uint64_t lease,int committed){
 if(!p)return -1;auto&s=*static_cast<Scheduler*>(p);auto*e=get(s,id);if(!tuple_ok(e,object,grant,lease)||!e->hold)return -2;
 if(e->has_effect_step&&tick==e->last_effect_tick)return committed==e->last_effect_commit?0:-3;
 if(livs_r24_route_can_bound(p,id,tick,object,grant,lease))return -4;
 return core_r24_route_effect_step(p,id,tick,committed);
}
extern "C" int livs_r24_route_commit_bound(void*p,uint64_t id,uint64_t tick,uint64_t object,uint64_t grant,uint64_t lease,uint64_t baseline,uint64_t receipt){
 if(!p||!baseline||!receipt)return -1;auto&s=*static_cast<Scheduler*>(p);auto*e=get(s,id);if(!tuple_ok(e,object,grant,lease)||e->baseline!=baseline)return -2;
 if(e->effect_done)return e->receipt==receipt&&e->commit_tick==tick?0:-3;
 if(livs_r24_route_can_bound(p,id,tick,object,grant,lease))return -4;
 return core_r24_route_commit_effect(p,id,tick,receipt);
}
extern "C" int livs_r24_route_release_bound(void*p,uint64_t id,uint64_t tick,uint64_t object,uint64_t grant,uint64_t lease){
 if(!p)return -1;auto&s=*static_cast<Scheduler*>(p);auto*e=get(s,id);if(!tuple_ok(e,object,grant,lease))return -2;
 if(e->released)return e->release_tick==tick?0:-3;
 if(!clock_ok(s,tick)||!e->hold||s.core.pending||s.core.task.id!=id)return -4;
 e->hold=false;e->released=true;e->release_tick=tick;e->reserved=false;return 0;
}
extern "C" int livs_r24_route_binding_status(void*p,uint64_t id,uint64_t out[10],int64_t pose[3]){
 if(!p||!out||!pose)return -1;auto*e=get(*static_cast<Scheduler*>(p),id);if(!e)return -2;
 std::array<uint64_t,10> v{e->object,e->grant,e->lease_epoch,e->baseline,e->hold,e->effect_done,e->receipt,e->begin_tick,e->booked,e->booking_tick};std::copy(v.begin(),v.end(),out);std::copy(e->pose.begin(),e->pose.end(),pose);return 0;
}
