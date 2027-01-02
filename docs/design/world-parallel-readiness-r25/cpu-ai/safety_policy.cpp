#include "r25_safety.h"
#include <vector>
#include <array>
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <new>
namespace {
using U=uint64_t;using I=int64_t;
struct Config{U o,s,b,a,g,l,a2,g2,l2,down,brake,impact;};
struct Obs{U tick,rev,route,c1,c2,h1,h2,g1,g2,tr1,tr2,pred,support,settled;};
struct Sample{U tick,rev,mode,work,brake,down,impact,sweep,stable;};
struct Session{Config cfg{};Obs obs{};Sample last{};U observed=0,sampled=0,mode=0,stoprev=0,moves=0,brakes=0,lowers=0,settles=0,failed=0,resumes=0,retired=0,last_error=0;};
using State=std::vector<Session>;
bool cfgok(const Config&c){return c.o&&c.s&&c.b&&c.a&&c.g&&c.l&&c.a2&&c.g2&&c.l2&&c.a!=c.a2&&c.down>0&&c.down<=1000&&c.brake>0&&c.brake<=1000000&&c.impact>0&&c.impact<=10000000;}
Session* find(State&s,U o,U id){for(auto&v:s)if(v.cfg.o==o&&v.cfg.s==id)return &v;return nullptr;}
Session* exact(State&s,U o,U id,U b){auto*v=find(s,o,id);return v&&v->cfg.b==b&&!v->retired?v:nullptr;}
bool actor(const Session&v,U a,U g,U l){auto&c=v.cfg;return (c.a==a&&c.g==g&&c.l==l)||(c.a2==a&&c.g2==g&&c.l2==l);}
bool flagsok(const Obs&o){return o.route<=2&&o.c1<=2&&o.c2<=2&&o.h1<=2&&o.h2<=2&&o.g1<=2&&o.g2<=2&&o.tr1<=2&&o.tr2<=2&&o.pred<=2&&o.support<=2&&o.settled<=2;}
bool consent(const Obs&o){return o.c1==1&&o.c2==1;}
bool ground(const Obs&o){return o.g1==1&&o.g2==1;}
bool contact(const Obs&o){return o.h1==1&&o.h2==1&&o.tr1==1&&o.tr2==1;}
bool ready(const Obs&o){return consent(o)&&ground(o)&&contact(o)&&o.pred==1&&o.support==1;}
bool current(Session*v,U t){return v&&v->observed&&v->obs.tick==t&&!v->retired;}
bool lift(const Session&v){auto&o=v.obs;return consent(o)&&ground(o)&&o.h1==1&&o.h2==1&&o.pred==1&&(v.mode==0||v.mode==1||(v.mode==4&&o.route==0&&o.rev>v.stoprev));}
bool move(const Session&v){auto&o=v.obs;return (v.mode==0||v.mode==1||(v.mode==4&&o.rev>v.stoprev))&&o.route==0&&o.rev&&ready(o);}
bool protect(const Session&v,int mode){auto&o=v.obs;return (v.mode==2||v.mode==3)&&consent(o)&&ground(o)&&o.h1==1&&o.h2==1&&(mode==3||contact(o))&&o.support==1;}
U enc(I x){U y;std::memcpy(&y,&x,8);return y;}
U mask(const Obs&o){return U(consent(o))|U(ground(o))*2|U(contact(o))*4|U(o.pred==1)*8|U(o.support==1)*16|U(o.settled==1)*32;}
void stop(Session&v){v.mode=2;v.stoprev=std::max(v.stoprev,v.obs.rev);}
void put(std::vector<unsigned char>&v,U x){for(int i=0;i<8;i++){v.push_back(static_cast<unsigned char>(x));x>>=8;}}
U hash(const unsigned char*p,size_t n){U h=14695981039346656037ULL;for(size_t i=0;i<n;i++){h^=p[i];h*=1099511628211ULL;}return h;}
template<typename T>void emit(std::vector<unsigned char>&v,const T&x){static_assert(sizeof(T)%8==0);auto*p=reinterpret_cast<const unsigned char*>(&x);for(size_t i=0;i<sizeof(T);i+=8){U z;std::memcpy(&z,p+i,8);put(v,z);}}
std::vector<unsigned char> encode(const State&s){std::vector<unsigned char>v;put(v,0x4c49565353414631ULL);put(v,s.size());for(auto&x:s)emit(v,x);put(v,hash(v.data(),v.size()));return v;}
bool decode(State&out,const char*p,size_t n){if(!p||n<24||n>10000000)return false;size_t off=0;bool ok=true;auto rd=[&](){U u=0;if(off+8>n){ok=false;return u;}for(int i=0;i<8;i++)u|=U(static_cast<unsigned char>(p[off++]))<<(i*8);return u;};if(rd()!=0x4c49565353414631ULL)return false;U count=rd();if(count>10000||n!=24+count*sizeof(Session))return false;State s;for(U i=0;i<count;i++){Session v{};auto*q=reinterpret_cast<unsigned char*>(&v);for(size_t j=0;j<sizeof(v);j+=8){U z=rd();std::memcpy(q+j,&z,8);}if(!cfgok(v.cfg)||find(s,v.cfg.o,v.cfg.s)||v.observed>1||v.sampled>1||v.retired>1||v.last_error>1||v.mode>5||!flagsok(v.obs)||v.stoprev>v.obs.rev||v.last.mode>3||v.last.sweep>2||v.last.stable>2||(v.sampled&&(!v.observed||v.last.tick>v.obs.tick||v.last.rev>v.obs.rev)))return false;for(auto&u:s)if(u.cfg.b==v.cfg.b||(!u.retired&&!v.retired&&u.cfg.o==v.cfg.o))return false;s.push_back(v);}U h=rd();if(!ok||off!=n||h!=hash(reinterpret_cast<const unsigned char*>(p),n-8))return false;out=std::move(s);return true;}
}
extern "C" void* livs_r25_safety_create(){return new(std::nothrow) State;}
extern "C" void livs_r25_safety_destroy(void*p){delete static_cast<State*>(p);}
extern "C" int livs_r25_safety_configure(void*p,U o,U s,U b,U a,U g,U l,U a2,U g2,U l2,U down,U brake,U impact){
 Config c{o,s,b,a,g,l,a2,g2,l2,down,brake,impact};if(!p||!cfgok(c))return -1;auto&v=*static_cast<State*>(p);if(auto*x=find(v,o,s))return !x->retired&&std::memcmp(&x->cfg,&c,sizeof(c))==0?0:-2;
 // A new configured session can only be admitted after native carry authority hands it off.
 // Its new baseline invalidates all prior safety tokens for that physical instance.
 if(v.size()>=10000)return -3;for(auto&x:v)if(x.cfg.b==b||actor(x,a,g,l)||actor(x,a2,g2,l2))return -3;
 for(auto&x:v)if(x.cfg.o==o)x.retired=1;
 Session x{};x.cfg=c;v.push_back(x);return 0;
}
extern "C" int livs_r25_safety_observe(void*p,U t,U o,U s,U b,U rev,int route,int c1,int c2,int h1,int h2,int g1,int g2,int tr1,int tr2,int pred,int support,int settled){
 if(!p)return -1;Obs n{t,rev,U(route),U(c1),U(c2),U(h1),U(h2),U(g1),U(g2),U(tr1),U(tr2),U(pred),U(support),U(settled)};if(!flagsok(n))return -1;auto*v=exact(*static_cast<State*>(p),o,s,b);if(!v)return -2;
 if(v->observed){if(t==v->obs.tick)return std::memcmp(&n,&v->obs,sizeof n)==0?0:-3;if(t<v->obs.tick||rev<v->obs.rev||rev-v->obs.rev>1||(!rev&&route!=2))return -3;if(rev==v->obs.rev&&U(route)!=v->obs.route)return -3;}
 if(v->mode==1&&v->observed&&t!=v->obs.tick+1)stop(*v);
 v->obs=n;v->observed=1;
 if(v->mode==0){if(n.support==1&&(n.route!=0||!ready(n)))stop(*v);}
 else if(v->mode==1){if(n.route!=0||!ready(n))stop(*v);}
 else if(v->mode==2||v->mode==3){v->stoprev=std::max(v->stoprev,n.route==0?v->stoprev:n.rev);if(v->lowers&&v->mode==3&&n.settled==1&&v->sampled&&v->last.mode==3&&!v->last_error&&v->last.tick+1==t){v->mode=4;v->settles++;}}
 
 return 0;
}
extern "C" int livs_r25_safety_can_lift(void*p,U t,U o,U s,U b,U a,U g,U l){if(!p)return -1;auto*v=exact(*static_cast<State*>(p),o,s,b);return current(v,t)&&actor(*v,a,g,l)&&lift(*v)?0:-2;}
extern "C" int livs_r25_safety_can_move(void*p,U t,U o,U s,U b,U rev,U a,U g,U l){if(!p)return -1;auto*v=exact(*static_cast<State*>(p),o,s,b);return current(v,t)&&actor(*v,a,g,l)&&move(*v)&&v->obs.rev==rev?0:-2;}
extern "C" int livs_r25_safety_can_protect(void*p,U t,U o,U s,U b,U a,U g,U l,int mode,U brake,U down){if(!p||(mode!=2&&mode!=3))return -1;auto*v=exact(*static_cast<State*>(p),o,s,b);return current(v,t)&&actor(*v,a,g,l)&&protect(*v,mode)&&brake<=v->cfg.brake&&down<=v->cfg.down&&(mode!=2||down==0)?0:-2;}
extern "C" int livs_r25_safety_sample(void*p,U t,U o,U s,U b,U rev,int mode,I work,U brake,U down,U impact,int sweep,int stable){
 if(!p||mode<0||mode>3||sweep<0||sweep>2||stable<0||stable>2)return -1;auto*v=exact(*static_cast<State*>(p),o,s,b);if(!current(v,t)||v->obs.rev!=rev)return -2;Sample x{t,rev,U(mode),enc(work),brake,down,impact,U(sweep),U(stable)};
 if(v->sampled&&v->last.tick==t)return std::memcmp(&v->last,&x,sizeof x)==0?(v->last_error?-5:0):-3;
 if((mode==1&&!move(*v))||((mode==2||mode==3)&&!protect(*v,mode)))return -4;
 v->sampled=1;v->last=x;v->last_error=0;
 if(mode==0){bool pending=v->mode==2||v->mode==3;if(work==0&&brake==0&&(!pending||(down<=v->cfg.down&&impact<=v->cfg.impact&&sweep==1)))return 0;v->failed++;v->last_error=1;v->mode=5;return -5;}
 if(mode==1){if(sweep==1){if(v->mode==4)v->resumes++;v->mode=1;v->moves++;return 0;}v->failed++;v->last_error=1;stop(*v);return -5;}
 if(work>0||brake>v->cfg.brake||down>v->cfg.down||impact>v->cfg.impact||sweep!=1){v->failed++;v->last_error=1;v->mode=5;return -5;}
 if(mode==2)v->brakes++;else {v->lowers++;v->mode=3;if(stable==1){v->mode=4;v->settles++;}}
 return 0;
}
extern "C" int livs_r25_safety_status(void*p,U o,U s,U out[16]){if(!p||!out)return -1;auto*v=find(*static_cast<State*>(p),o,s);if(!v)return -2;std::array<U,16>x{s,v->cfg.b,v->obs.tick,v->obs.rev,v->obs.route,v->mode,v->stoprev,v->moves,v->brakes,v->lowers,v->settles,v->failed,v->last.tick,v->resumes,v->last.mode,mask(v->obs)|(v->retired?64:0)};std::copy(x.begin(),x.end(),out);return 0;}
extern "C" size_t livs_r25_safety_save(void*p,char*b,size_t n){if(!p)return 0;try{auto v=encode(*static_cast<State*>(p));if(b&&n>=v.size())std::memcpy(b,v.data(),v.size());return v.size();}catch(...){return 0;}}
extern "C" int livs_r25_safety_load(void*p,const char*b,size_t n){if(!p)return -1;try{State v;if(!decode(v,b,n))return -2;*static_cast<State*>(p)=std::move(v);return 0;}catch(...){return -3;}}
