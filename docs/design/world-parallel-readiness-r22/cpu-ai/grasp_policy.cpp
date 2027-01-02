#include "live_route_r22.h"
#include <algorithm>
#include <array>
#include <cstring>
#include <tuple>
#include <vector>
#include <new>
namespace{
using U=uint64_t;using L=int64_t;
bool pos(int x){return x>=-1000000&&x<=1000000;}
struct Binding{U actor,object,session,grant,lease,point,deadline,tick,receipt=0,contact_tick=0,valid=0,released=0,release_tick=0;};
struct Contact{U actor,object,session,grant,lease,point,tick,receipt,actual;};
struct State{U bound=0,tick=0,q=0,ot=0,oq=0;std::vector<Binding>bindings;std::vector<Contact>contacts;};
U enc(int p){L v=p;U a;std::memcpy(&a,&v,8);return a;}
L dec(U p){L v;std::memcpy(&v,&p,8);return v;}
Binding* current(State&s,U a){for(auto it=s.bindings.rbegin();it!=s.bindings.rend();++it)if(it->actor==a&&!it->released)return &*it;return nullptr;}
Binding* find(State&s,U a,U o,U id,U g,U l){for(auto&x:s.bindings)if(std::tie(x.actor,x.object,x.session,x.grant,x.lease)==std::tie(a,o,id,g,l))return &x;return nullptr;}
bool now(State&s,U t){return s.bound&&s.tick==t;}
bool live(State&s,const Binding&b){return !b.deadline||s.q<b.deadline;}
bool valid(State&s,const Binding&b){return !b.released&&live(s,b)&&b.valid&&b.receipt&&b.contact_tick==s.tick;}
void put(std::vector<uint8_t>&v,U x){for(int i=0;i<8;i++){v.push_back(uint8_t(x));x>>=8;}}
U hash(const std::vector<uint8_t>&v,size_t n){U h=14695981039346656037ULL;for(size_t i=0;i<n;i++){h^=v[i];h*=1099511628211ULL;}return h;}
template<class T>void vals(std::vector<uint8_t>&v,const T&x){static_assert(sizeof(T)%8==0);auto*p=reinterpret_cast<const uint8_t*>(&x);for(size_t i=0;i<sizeof(T);i+=8){U a;std::memcpy(&a,p+i,8);put(v,a);}}
template<class T>void writevec(std::vector<uint8_t>&v,const std::vector<T>&x){put(v,x.size());for(auto&a:x)vals(v,a);}
std::vector<uint8_t> encode(const State&s){std::vector<uint8_t>v;for(U x:std::array<U,6>{0x4c49565347525031ULL,s.bound,s.tick,s.q,s.ot,s.oq})put(v,x);writevec(v,s.bindings);writevec(v,s.contacts);put(v,hash(v,v.size()));return v;}
struct Reader{const uint8_t*b;size_t n,pos=0;bool ok=true;U u(){if(n-pos<8){ok=false;return 0;}U v=0;for(int i=0;i<8;i++)v|=U(b[pos++])<<(8*i);return v;}template<class T>T read(){T x{};auto*p=reinterpret_cast<uint8_t*>(&x);for(size_t i=0;i<sizeof(T);i+=8){U a=u();std::memcpy(p+i,&a,8);}return x;}};
bool decode(State&out,const char*b,size_t n){if(!b||n<72||n>32000000)return false;auto p=reinterpret_cast<const uint8_t*>(b);Reader r{p,n};if(r.u()!=0x4c49565347525031ULL)return false;State s;s.bound=r.u();s.tick=r.u();s.q=r.u();s.ot=r.u();s.oq=r.u();if(s.bound>1||(s.bound&&(s.tick<s.ot||s.tick-s.ot>(UINT64_MAX-s.oq)/24||s.q!=s.oq+24*(s.tick-s.ot))))return false;
 U nb=r.u();if(nb>10000)return false;for(U i=0;i<nb;i++){auto x=r.read<Binding>();if(!x.actor||!x.object||!x.session||!x.grant||!x.lease||dec(x.point)<-1000000||dec(x.point)>1000000||x.valid>1||x.released>1||x.tick>s.tick||x.contact_tick>s.tick||x.release_tick>s.tick||(!x.released&&current(s,x.actor)))return false;for(auto&old:s.bindings)if(old.actor==x.actor&&old.grant==x.grant&&old.lease==x.lease)return false;s.bindings.push_back(x);}
 U nc=r.u();if(nc>300000)return false;std::vector<U>ids;ids.reserve(nc);for(U i=0;i<nc;i++){auto x=r.read<Contact>();auto*y=find(s,x.actor,x.object,x.session,x.grant,x.lease);if(!y||!x.receipt||x.tick>s.tick||x.tick<y->tick||x.actual>1||dec(x.point)<-1000000||dec(x.point)>1000000||(x.actual&&x.point!=y->point)||(y->released&&x.tick>y->release_tick))return false;ids.push_back(x.receipt);for(auto it=s.contacts.rbegin();it!=s.contacts.rend();++it)if(std::tie(it->actor,it->object,it->session,it->grant,it->lease)==std::tie(x.actor,x.object,x.session,x.grant,x.lease)){if(it->tick>=x.tick)return false;break;}s.contacts.push_back(x);}
 std::sort(ids.begin(),ids.end());if(std::adjacent_find(ids.begin(),ids.end())!=ids.end())return false;
 for(auto&b0:s.bindings){const Contact*last=nullptr;for(auto it=s.contacts.rbegin();it!=s.contacts.rend();++it)if(std::tie(it->actor,it->object,it->session,it->grant,it->lease)==std::tie(b0.actor,b0.object,b0.session,b0.grant,b0.lease)){last=&*it;break;}if(last){if(b0.receipt!=last->receipt||b0.contact_tick!=last->tick||b0.valid!=last->actual)return false;}else if(b0.receipt||b0.contact_tick||b0.valid)return false;}
 U h=r.u();if(!r.ok||r.pos!=n||hash(std::vector<uint8_t>(p,p+n),n-8)!=h||encode(s)!=std::vector<uint8_t>(p,p+n))return false;out=std::move(s);return true;}
}
extern "C" int livs_r22_grasp_choose(int com,U w,const int *points,size_t n,const U caps[2],const unsigned char *status,const U *cost,int out[2],U react[2]){
 if(!points||!caps||!status||!cost||!out||!react||!pos(com)||!w||w>1000000||n<2||n>16||caps[0]>1000000||caps[1]>1000000)return -1;
 for(size_t i=0;i<n;i++){if(!pos(points[i])||status[i]>2||status[n+i]>2||cost[i]>1000000000||cost[n+i]>1000000000)return -2;for(size_t j=0;j<i;j++)if(points[i]==points[j])return -2;}
 out[0]=out[1]=-1;react[0]=react[1]=0;U best=UINT64_MAX;
 for(size_t i=0;i<n;i++)for(size_t j=0;j<n;j++){
  if(i==j||status[i]||status[n+j])continue;
  // Positive reactions require COM strictly between the two support points.
  int lo=std::min(points[i],points[j]),hi=std::max(points[i],points[j]);if(com<=lo||com>=hi)continue;
  U gap=U(hi-lo),n1=w*U(points[i]<points[j]?hi-com:com-lo),n2=w*gap-n1;
  if(n1>caps[0]*gap||n2>caps[1]*gap)continue;
  U r1=(n1+gap/2)/gap,r2=w-r1;
  // Positive integer mN outputs, never over stated cap; exact rational gate above.
  if(!r1||!r2||r1>caps[0]||r2>caps[1])continue;
  U c=cost[i]+cost[n+j];
  if(out[0]<0||c<best||(c==best&&std::tie(points[i],points[j])<std::tie(points[out[0]],points[out[1]]))){best=c;out[0]=int(i);out[1]=int(j);react[0]=r1;react[1]=r2;}
 }
 return out[0]>=0?0:1;
}
extern "C" void* livs_r22_grasp_create(){return new(std::nothrow) State;}
extern "C" void livs_r22_grasp_destroy(void*p){delete static_cast<State*>(p);}
extern "C" int livs_r22_grasp_bind_clock(void*p,U t,U q){if(!p)return -1;auto&s=*static_cast<State*>(p);if(s.bound)return s.ot==t&&s.oq==q?0:-2;s.bound=1;s.tick=s.ot=t;s.q=s.oq=q;return 0;}
extern "C" int livs_r22_grasp_sync(void*p,U t){if(!p)return -1;auto&s=*static_cast<State*>(p);if(!s.bound)return -2;if(t==s.tick)return 0;if(s.tick==UINT64_MAX||t!=s.tick+1||s.q>UINT64_MAX-24)return -3;s.tick=t;s.q+=24;return 0;}
extern "C" int livs_r22_grasp_clock_status(void*p,U out[4]){if(!p||!out)return -1;auto&s=*static_cast<State*>(p);std::array<U,4>v{s.bound,s.tick,s.q,s.oq};std::copy(v.begin(),v.end(),out);return 0;}
extern "C" int livs_r22_grasp_bind(void*p,U t,U o,U id,U a,U g,U l,int point,U d){if(!p||!o||!id||!a||!g||!l||!pos(point))return -1;auto&s=*static_cast<State*>(p);if(!now(s,t)||(d&&s.q>=d))return -2;if(auto*b=current(s,a))return b->object==o&&b->session==id&&b->grant==g&&b->lease==l&&b->point==enc(point)&&b->deadline==d?0:-3;for(auto&b:s.bindings)if(b.actor==a&&b.grant==g&&b.lease==l)return -4;
 for(auto&b:s.bindings)if(!b.released&&b.object==o&&b.session==id&&b.point==enc(point))return -5;if(s.bindings.size()>=10000)return -6;s.bindings.push_back({a,o,id,g,l,enc(point),d,t});return 0;}
extern "C" int livs_r22_grasp_contact(void*p,U t,U o,U id,U a,U g,U l,int point,int actual,U r){if(!p||!r||!pos(point)||actual<0||actual>1)return -1;auto&s=*static_cast<State*>(p);auto*b=find(s,a,o,id,g,l);if(!now(s,t)||!b||b->released||!live(s,*b)||(actual&&b->point!=enc(point)))return -2;Contact x{a,o,id,g,l,enc(point),t,r,U(actual)};if(b->receipt&&b->contact_tick==t){for(auto it=s.contacts.rbegin();it!=s.contacts.rend();++it)if(it->receipt==b->receipt)return std::memcmp(&*it,&x,sizeof(x))==0?0:-3;return -3;}for(auto&old:s.contacts)if(old.receipt==r)return -4;if(s.contacts.size()>=300000)return -5;b->receipt=r;b->contact_tick=t;b->valid=actual;s.contacts.push_back(x);return 0;}
extern "C" int livs_r22_grasp_can_support(void*p,U t,U o,U id,U a,U g,U l,U r){if(!p||!r)return -1;auto&s=*static_cast<State*>(p);auto*b=find(s,a,o,id,g,l);return now(s,t)&&b&&valid(s,*b)&&b->receipt==r?0:-2;}
extern "C" int livs_r22_grasp_release(void*p,U t,U o,U id,U a,U g,U l){if(!p)return -1;auto&s=*static_cast<State*>(p);auto*b=find(s,a,o,id,g,l);if(!b)return -2;if(b->released)return b->release_tick==t?0:-3;if(!now(s,t))return -4;b->released=1;b->release_tick=t;return 0;}
extern "C" int livs_r22_grasp_status(void*p,U a,U out[10]){if(!p||!out)return -1;auto&s=*static_cast<State*>(p);auto*b=current(s,a);if(!b)return -2;std::array<U,10>v{a,b->object,b->session,b->grant,b->lease,b->point,b->deadline,b->contact_tick,b->receipt,U(valid(s,*b))};std::copy(v.begin(),v.end(),out);return 0;}
extern "C" size_t livs_r22_grasp_save(void*p,char*b,size_t n){if(!p)return 0;try{auto v=encode(*static_cast<State*>(p));if(b&&n>=v.size())std::memcpy(b,v.data(),v.size());return v.size();}catch(...){return 0;}}
extern "C" int livs_r22_grasp_load(void*p,const char*b,size_t n){if(!p)return -1;try{State s;if(!decode(s,b,n))return -2;*static_cast<State*>(p)=std::move(s);return 0;}catch(...){return -3;}}
