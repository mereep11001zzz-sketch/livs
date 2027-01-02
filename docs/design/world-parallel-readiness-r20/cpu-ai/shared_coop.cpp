#include "live_route_r20.h"
#include <algorithm>
#include <array>
#include <cstring>
#include <tuple>
#include <vector>
#include <new>
namespace {
using U=uint64_t; using I=int64_t;
struct Policy{U i,j,cap,min;};
struct Session{U i,j,s,baseline=0,bx=0,bz=0,outcome=0,ox=0,oz=0,commit_tick=0,aborted=0,sealed=0;};
struct Actor{U i,j,s,a,g,l,d,consent=0,begun=0,begin_tick=0,steps=0,receipt=0,receipt_tick=0,last_tick=0,last_contact=0,last_drive=0,seen_step=0,released=0,release_tick=0;};
struct State{U bound=0,tick=0,q=0,ot=0,oq=0;std::vector<Policy> policies;std::vector<Session> sessions;std::vector<Actor> actors;};
Policy* policy(State&s,U i,U j){for(auto&p:s.policies)if(p.i==i&&p.j==j)return &p;return nullptr;}
Session* session(State&s,U i,U j,U id){for(auto&p:s.sessions)if(p.i==i&&p.j==j&&p.s==id)return &p;return nullptr;}
Actor* actor(State&s,U i,U j,U id,U a){for(auto&p:s.actors)if(p.i==i&&p.j==j&&p.s==id&&p.a==a)return &p;return nullptr;}
bool in(const Actor&a,const Session&s){return a.i==s.i&&a.j==s.j&&a.s==s.s;}
bool exact(const Actor*a,U g,U l){return a&&a->g==g&&a->l==l;}
bool live(State&s,const Actor&a){return !a.d||s.q<a.d;}
bool now(State&s,U t){return s.bound&&s.tick==t;}
bool pose(I x,I z){return x>=-1000000000&&x<=1000000000&&z>=-1000000000&&z<=1000000000;}
U enc(I x){U b;std::memcpy(&b,&x,8);return b;}
I dec(U x){I b;std::memcpy(&b,&x,8);return b;}
bool receipt_used(State&s,U r){if(!r)return true;for(auto&v:s.sessions)if(v.outcome==r||v.baseline==r)return true;for(auto&a:s.actors)if(a.receipt==r)return true;return false;}
U count(State&s,Session&v){U n=0;for(auto&a:s.actors)n+=in(a,v);return n;}
bool all_ready(State&s,Session&v){auto*p=policy(s,v.i,v.j);if(!p||v.aborted||v.outcome)return false;U n=0;for(auto&a:s.actors)if(in(a,v)){if(a.released||a.consent!=1||!a.begun||!live(s,a))return false;n++;}return n>=p->min;}
bool slot_pending(State&s,U i,U j,U id){for(auto&a:s.actors)if(a.i==i&&a.j==j&&a.s!=id&&!a.released)return true;return false;}
bool actor_pending(State&s,U a,U i,U j,U id){for(auto&v:s.actors)if(v.a==a&&!v.released&&std::tie(v.i,v.j,v.s)!=std::tie(i,j,id))return true;return false;}
void put(std::vector<uint8_t>&v,U x){for(int i=0;i<8;i++){v.push_back(uint8_t(x));x>>=8;}}
U hash(const std::vector<uint8_t>&v,size_t n){U h=14695981039346656037ULL;for(size_t i=0;i<n;i++){h^=v[i];h*=1099511628211ULL;}return h;}
template<class T>void vals(std::vector<uint8_t>&v,const T&x){static_assert(sizeof(T)%8==0);auto*p=reinterpret_cast<const uint8_t*>(&x);for(size_t i=0;i<sizeof(T);i+=8){U a;std::memcpy(&a,p+i,8);put(v,a);}}
std::vector<uint8_t> encode(const State&s){std::vector<uint8_t>v;for(U x:std::array<U,7>{0x4c495653434f5031ULL,s.bound,s.tick,s.q,s.ot,s.oq,s.policies.size()})put(v,x);for(auto&p:s.policies)vals(v,p);put(v,s.sessions.size());for(auto&p:s.sessions)vals(v,p);put(v,s.actors.size());for(auto&p:s.actors)vals(v,p);put(v,hash(v,v.size()));return v;}
struct Reader{const uint8_t*b;size_t n,pos=0;bool ok=true;U u(){if(n-pos<8){ok=false;return 0;}U v=0;for(int i=0;i<8;i++)v|=U(b[pos++])<<(8*i);return v;}template<class T>T read(){T x{};auto*p=reinterpret_cast<uint8_t*>(&x);for(size_t i=0;i<sizeof(T);i+=8){U a=u();std::memcpy(p+i,&a,8);}return x;}};
bool decode(State&out,const char*b,size_t n){if(!b||n<80||n>16000000)return false;auto p=reinterpret_cast<const uint8_t*>(b);Reader r{p,n};if(r.u()!=0x4c495653434f5031ULL)return false;State s;s.bound=r.u();s.tick=r.u();s.q=r.u();s.ot=r.u();s.oq=r.u();if(s.bound>1||(s.bound&&(s.tick<s.ot||s.tick-s.ot>(UINT64_MAX-s.oq)/24||s.q!=s.oq+24*(s.tick-s.ot))))return false;
 U np=r.u();if(np>256)return false;for(U i=0;i<np;i++){auto x=r.read<Policy>();if(!x.i||!x.j||x.cap<2||x.cap>16||x.min<2||x.min>x.cap||policy(s,x.i,x.j))return false;s.policies.push_back(x);}
 U ns=r.u();if(ns>10000)return false;for(U i=0;i<ns;i++){auto x=r.read<Session>();if(!x.s||!policy(s,x.i,x.j)||session(s,x.i,x.j,x.s)||x.aborted>1||x.sealed>1||(x.baseline&&receipt_used(s,x.baseline))||(x.outcome&&receipt_used(s,x.outcome))||(x.outcome&&(!x.baseline||x.aborted||x.outcome==x.baseline||x.commit_tick>s.tick))||!pose(dec(x.bx),dec(x.bz))||!pose(dec(x.ox),dec(x.oz)))return false;s.sessions.push_back(x);}
 U na=r.u();if(na>100000)return false;for(U i=0;i<na;i++){auto x=r.read<Actor>();auto*v=session(s,x.i,x.j,x.s);auto*pp=policy(s,x.i,x.j);if(!v||!pp||!x.a||!x.g||!x.l||actor(s,x.i,x.j,x.s,x.a)||count(s,*v)>=pp->cap||x.consent>2||x.begun>1||x.released>1||x.seen_step>1||x.last_contact>1||x.last_drive>1||x.begin_tick>s.tick||x.last_tick>s.tick||x.receipt_tick>s.tick||x.release_tick>s.tick||(x.begun&&(!v->baseline||!x.consent))||(x.steps&&(!x.begun||!x.seen_step))||(x.receipt&&(!x.steps||receipt_used(s,x.receipt))))return false;for(auto&old:s.actors)if(old.a==x.a&&old.g==x.g&&old.l==x.l)return false;s.actors.push_back(x);}
 for(auto&v:s.sessions){U receipts=0;for(auto&a:s.actors)if(in(a,v)&&a.receipt)receipts++;if(v.outcome&&receipts<policy(s,v.i,v.j)->min)return false;}
 U h=r.u();if(!r.ok||r.pos!=n||hash(std::vector<uint8_t>(p,p+n),n-8)!=h||encode(s)!=std::vector<uint8_t>(p,p+n))return false;out=std::move(s);return true;}
}
extern "C" void* livs_r20_coop_create(){return new(std::nothrow) State;}
extern "C" void livs_r20_coop_destroy(void*p){delete static_cast<State*>(p);}
extern "C" int livs_r20_coop_bind_clock(void*p,U t,U q){if(!p)return -1;auto&s=*static_cast<State*>(p);if(s.bound)return s.ot==t&&s.oq==q?0:-2;s.bound=1;s.tick=s.ot=t;s.q=s.oq=q;return 0;}
extern "C" int livs_r20_coop_sync(void*p,U t){if(!p)return -1;auto&s=*static_cast<State*>(p);if(!s.bound)return -2;if(t==s.tick)return 0;if(s.tick==UINT64_MAX||t!=s.tick+1||s.q>UINT64_MAX-24)return -3;s.tick=t;s.q+=24;return 0;}
extern "C" int livs_r20_coop_clock_status(void*p,U out[4]){if(!p||!out)return -1;auto&s=*static_cast<State*>(p);std::array<U,4>v{s.bound,s.tick,s.q,s.oq};std::copy(v.begin(),v.end(),out);return 0;}
extern "C" int livs_r20_coop_register(void*p,U i,U j,U cap,U min){if(!p||!i||!j||cap<2||cap>16||min<2||min>cap)return -1;auto&s=*static_cast<State*>(p);if(auto*x=policy(s,i,j))return x->cap==cap&&x->min==min?0:-2;if(s.policies.size()>=256)return -3;s.policies.push_back({i,j,cap,min});return 0;}
extern "C" int livs_r20_coop_invite(void*p,U t,U i,U j,U id,U a,U g,U l,U d){if(!p||!id||!a||!g||!l)return -1;auto&s=*static_cast<State*>(p);auto*pp=policy(s,i,j);if(!pp)return -2;if(auto*x=actor(s,i,j,id,a))return now(s,t)&&exact(x,g,l)&&x->d==d&&!x->released?0:-3;if(!now(s,t)||(d&&s.q>=d)||slot_pending(s,i,j,id)||actor_pending(s,a,i,j,id)||s.actors.size()>=100000)return -4;for(auto&old:s.actors)if(old.a==a&&old.g==g&&old.l==l)return -5;auto*v=session(s,i,j,id);if(v&&(v->sealed||v->aborted||v->outcome||count(s,*v)>=pp->cap))return -6;if(!v){if(s.sessions.size()>=10000)return -7;s.sessions.push_back({i,j,id});}s.actors.push_back({i,j,id,a,g,l,d});return 0;}
extern "C" int livs_r20_coop_consent(void*p,U t,U i,U j,U id,U a,U g,U l,int yes){if(!p||(yes!=0&&yes!=1))return -1;auto&s=*static_cast<State*>(p);auto*x=actor(s,i,j,id,a);auto*v=session(s,i,j,id);if(!now(s,t)||!exact(x,g,l)||!v||x->released)return -2;U c=yes?1:2;if(x->consent==c)return 0;if(v->outcome||v->aborted||!live(s,*x)||x->consent==2)return -3;x->consent=c;if(!yes)v->aborted=1;return 0;}
extern "C" int livs_r20_coop_begin(void*p,U t,U i,U j,U id,U a,U g,U l,U b,I x,I z){if(!p||!b||!pose(x,z))return -1;auto&s=*static_cast<State*>(p);auto*v=session(s,i,j,id);auto*u=actor(s,i,j,id,a);if(!exact(u,g,l)||!v||!now(s,t)||u->released||u->consent!=1||v->aborted||v->outcome||!live(s,*u))return -2;if(u->begun)return v->baseline==b&&v->bx==enc(x)&&v->bz==enc(z)&&u->begin_tick==t?0:-3;auto*pp=policy(s,i,j);if(!pp||count(s,*v)<pp->min)return -4;for(auto&k:s.actors)if(in(k,*v)&&(k.consent!=1||k.released||!live(s,k)))return -5;if(v->baseline&&(v->baseline!=b||v->bx!=enc(x)||v->bz!=enc(z)))return -6;if(!v->baseline){if(receipt_used(s,b))return -7;v->baseline=b;v->bx=enc(x);v->bz=enc(z);v->sealed=1;}u->begun=1;u->begin_tick=t;return 0;}
extern "C" int livs_r20_coop_can_use(void*p,U t,U i,U j,U id,U a,U g,U l){if(!p)return -1;auto&s=*static_cast<State*>(p);auto*v=session(s,i,j,id);auto*u=actor(s,i,j,id,a);return now(s,t)&&v&&exact(u,g,l)&&all_ready(s,*v)&&!u->receipt?0:-2;}
extern "C" int livs_r20_coop_step(void*p,U t,U i,U j,U id,U a,U g,U l,int contact,int drive){if(!p||(contact!=0&&contact!=1)||(drive!=0&&drive!=1))return -1;auto&s=*static_cast<State*>(p);auto*v=session(s,i,j,id);auto*u=actor(s,i,j,id,a);if(!exact(u,g,l)||!v||!now(s,t)||!u->begun||t<=u->begin_tick)return -2;if(u->seen_step&&u->last_tick==t)return u->last_contact==U(contact)&&u->last_drive==U(drive)?0:-3;if(!all_ready(s,*v)||u->receipt||u->released)return -4;for(auto&k:s.actors)if(in(k,*v)&&t<=k.begin_tick)return -5;u->seen_step=1;u->last_tick=t;u->last_contact=contact;u->last_drive=drive;if(contact&&drive)u->steps++;return 0;}
extern "C" int livs_r20_coop_contribute(void*p,U t,U i,U j,U id,U a,U g,U l,U b,U r){if(!p||!r)return -1;auto&s=*static_cast<State*>(p);auto*v=session(s,i,j,id);auto*u=actor(s,i,j,id,a);if(!exact(u,g,l)||!v||v->baseline!=b||!b||!now(s,t))return -2;if(u->receipt)return u->receipt==r&&u->receipt_tick==t?0:-3;if(!all_ready(s,*v)||!u->steps||receipt_used(s,r))return -4;u->receipt=r;u->receipt_tick=t;return 0;}
extern "C" int livs_r20_coop_commit(void*p,U t,U i,U j,U id,U b,U r,I x,I z){if(!p||!r||!b||!pose(x,z))return -1;auto&s=*static_cast<State*>(p);auto*v=session(s,i,j,id);if(!v||v->baseline!=b||!now(s,t))return -2;if(v->outcome)return v->outcome==r&&v->ox==enc(x)&&v->oz==enc(z)&&v->commit_tick==t?0:-3;if(!all_ready(s,*v)||receipt_used(s,r))return -4;U n=0;for(auto&a:s.actors)if(in(a,*v)&&a.receipt)n++;if(n<policy(s,i,j)->min)return -5;I dx=x-dec(v->bx),dz=z-dec(v->bz);if(dx*dx+dz*dz<10000)return -6;v->outcome=r;v->ox=enc(x);v->oz=enc(z);v->commit_tick=t;return 0;}
extern "C" int livs_r20_coop_release(void*p,U t,U i,U j,U id,U a,U g,U l){if(!p)return -1;auto&s=*static_cast<State*>(p);auto*v=session(s,i,j,id);auto*u=actor(s,i,j,id,a);if(!v||!exact(u,g,l))return -2;if(u->released)return u->release_tick==t?0:-3;if(!now(s,t))return -4;u->released=1;u->release_tick=t;if(!v->outcome)v->aborted=1;return 0;}
extern "C" int livs_r20_coop_status(void*p,U i,U j,U id,U out[12]){if(!p||!out)return -1;auto&s=*static_cast<State*>(p);auto*v=session(s,i,j,id);auto*pp=policy(s,i,j);if(!v||!pp)return -2;std::array<U,12>x{id,pp->cap,pp->min,0,0,0,0,0,v->baseline,v->outcome,v->aborted,0};for(auto&a:s.actors)if(in(a,*v)){x[3]++;x[4]+=a.consent==1;x[5]+=a.begun;x[6]+=a.begun&&!a.released;x[7]+=a.receipt!=0;x[11]+=a.released;}std::copy(x.begin(),x.end(),out);return 0;}
extern "C" int livs_r20_coop_actor_status(void*p,U i,U j,U id,U a,U out[12]){if(!p||!out)return -1;auto&s=*static_cast<State*>(p);auto*v=session(s,i,j,id);auto*u=actor(s,i,j,id,a);if(!v||!u)return -2;std::array<U,12>x{a,u->g,u->l,u->d,u->consent,u->begun,u->begun&&!u->released,u->steps,u->receipt,u->begun?v->baseline:0,u->last_tick,u->released};std::copy(x.begin(),x.end(),out);return 0;}
extern "C" int livs_r20_coop_observe(void*p,U a,U i,U j,int visible,int busy,U out[2]){if(!p||!a||!out||(visible!=0&&visible!=1)||(busy!=0&&busy!=1)||!policy(*static_cast<State*>(p),i,j))return -1;out[0]=visible;out[1]=visible?busy:0;return 0;}
extern "C" size_t livs_r20_coop_save(void*p,char*b,size_t n){if(!p)return 0;try{auto v=encode(*static_cast<State*>(p));if(b&&n>=v.size())std::memcpy(b,v.data(),v.size());return v.size();}catch(...){return 0;}}
extern "C" int livs_r20_coop_load(void*p,const char*b,size_t n){if(!p)return -1;try{State s;if(!decode(s,b,n))return -2;*static_cast<State*>(p)=std::move(s);return 0;}catch(...){return -3;}}
