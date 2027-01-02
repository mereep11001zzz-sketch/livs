#include "live_route_r21.h"
#include <algorithm>
#include <array>
#include <cstring>
#include <tuple>
#include <vector>
#include <new>
namespace{
using U=uint64_t;using R=livs_r21_slot_request;using Res=livs_r21_slot_result;
struct Intent{U task=0,i=0,j=0,g=0,l=0,d=0;};
struct Plan{U actor=0;Intent a{},b{};U important=0,epoch=0,count=0,res=0,rev=1;};
struct Slot{U i=0,j=0,actor=0,task=0,g=0,l=0,token=0,claim=0,release=0,last=0,deadline=0;};
struct Rec{U tick,batch;R req;U code,token;};
struct Released{U tick,actor,task,i,j,g,l;};
struct S{U bound=0,tick=0,q=0,ot=0,oq=0,next=1;std::vector<Slot>slots;std::vector<Plan>plans;std::vector<Rec>rec;std::vector<Released>rel;};
Slot* slot(S&s,U i,U j){for(auto&x:s.slots)if(x.i==i&&x.j==j)return &x;return nullptr;}
Plan* plan(S&s,U a){for(auto&x:s.plans)if(x.actor==a)return &x;return nullptr;}
bool same(const Intent&a,const Intent&b){return std::tie(a.task,a.i,a.j,a.g,a.l,a.d)==std::tie(b.task,b.i,b.j,b.g,b.l,b.d);}
Intent intent(const R&r){return {r.task,r.instance,r.slot,r.grant,r.lease,r.deadline_q};}
bool reqeq(const R&a,const R&b){return a.actor==b.actor&&same(intent(a),intent(b))&&a.ready==b.ready&&a.request_id==b.request_id;}
bool ok(S&s,U t){return s.bound&&s.tick==t;}
bool live(U q,U d){return !d||q<d;}
bool busy(S&s,U a){for(auto&x:s.slots)if(x.actor==a)return true;return false;}
bool holder(Slot&x,U a,U t,U g,U l){return a&&x.actor==a&&x.task==t&&x.g==g&&x.l==l;}
bool valid(S&s,const Intent&i){return i.task&&i.g&&i.l&&slot(s,i.i,i.j);}
bool valid_req(const R&r){return r.actor&&r.task&&r.instance&&r.slot&&r.grant&&r.lease&&r.request_id&&r.ready<=1;}
Res decide(S&s,U t,const R&r){auto*x=slot(s,r.instance,r.slot);auto*p=plan(s,r.actor);if(!x||!p||!same(p->a,intent(r)))return {2,0};if(!live(s.q,r.deadline_q))return {3,0};for(auto&old:s.rel)if(std::tie(old.actor,old.task,old.i,old.j,old.g,old.l)==std::tie(r.actor,r.task,r.instance,r.slot,r.grant,r.lease))return {2,0};if(!r.ready||x->actor||busy(s,r.actor)||s.next==UINT64_MAX)return {1,0};x->actor=r.actor;x->task=r.task;x->g=r.grant;x->l=r.lease;x->token=s.next++;x->claim=t;x->deadline=r.deadline_q;x->last=r.actor;return {0,x->token};}
int transact(S&s,U t,U batch,const R*r,size_t n,Res*out){
 if(!r||!out||!n||n>256||s.rec.size()+n>100000)return -1;for(size_t i=0;i<n;i++){if(!valid_req(r[i]))return -1;for(size_t j=0;j<i;j++)if(r[i].request_id==r[j].request_id)return -1;}
 size_t f=0;for(size_t i=0;i<n;i++)for(auto&x:s.rec)if(x.req.request_id==r[i].request_id){if(x.tick!=t||x.batch!=batch||!reqeq(x.req,r[i]))return -2;out[i]={int(x.code),x.token};f++;}
 if(f){if(f!=n)return -2;if(batch){size_t old=0;for(auto&x:s.rec)old+=x.batch==batch;if(old!=n)return -2;}return 0;}if(!ok(s,t))return -3;if(batch)for(auto&x:s.rec)if(x.batch==batch)return -2;
 std::vector<size_t>ix(n);for(size_t i=0;i<n;i++)ix[i]=i;
 if(batch)std::sort(ix.begin(),ix.end(),[&](size_t i,size_t j){auto&a=r[i];auto&b=r[j];auto*sa=slot(s,a.instance,a.slot);auto*sb=slot(s,b.instance,b.slot);U wa=sa?sa->last:0,wb=sb?sb->last:0;return std::make_tuple(a.instance,a.slot,a.actor<=wa,a.actor,a.request_id)<std::make_tuple(b.instance,b.slot,b.actor<=wb,b.actor,b.request_id);});
 for(auto i:ix){out[i]=decide(s,t,r[i]);s.rec.push_back({t,batch,r[i],U(out[i].code),out[i].token});}return 0;
}
void put(std::vector<uint8_t>&b,U u){for(int k=0;k<8;k++){b.push_back(uint8_t(u));u>>=8;}}
U hash(const std::vector<uint8_t>&v,size_t n){U h=14695981039346656037ULL;for(size_t i=0;i<n;i++){h^=v[i];h*=1099511628211ULL;}return h;}
template<class T>void vals(std::vector<uint8_t>&v,const T&x){static_assert(sizeof(T)%8==0);const uint8_t*p=reinterpret_cast<const uint8_t*>(&x);for(size_t i=0;i<sizeof(T);i+=8){U a;std::memcpy(&a,p+i,8);put(v,a);}}
std::vector<uint8_t> encode(const S&s){std::vector<uint8_t>v;for(U x:std::array<U,8>{0x4c4956534c4f5431ULL,s.bound,s.tick,s.q,s.ot,s.oq,s.next,s.slots.size()})put(v,x);for(auto&x:s.slots)vals(v,x);put(v,s.plans.size());for(auto&x:s.plans)vals(v,x);put(v,s.rec.size());for(auto&x:s.rec)vals(v,x);put(v,s.rel.size());for(auto&x:s.rel)vals(v,x);put(v,hash(v,v.size()));return v;}
struct Reader{const uint8_t*b;size_t n,pos=0;bool ok=true;U u(){if(n-pos<8){ok=false;return 0;}U v=0;for(int i=0;i<8;i++)v|=U(b[pos++])<<(8*i);return v;}template<class T>T read(){T x{};uint8_t*p=reinterpret_cast<uint8_t*>(&x);for(size_t i=0;i<sizeof(T);i+=8){U a=u();std::memcpy(p+i,&a,8);}return x;}};
bool decode(S&out,const char*b,size_t n){if(!b||n<96||n>16000000)return false;auto p=reinterpret_cast<const uint8_t*>(b);Reader r{p,n};if(r.u()!=0x4c4956534c4f5431ULL)return false;S s;s.bound=r.u();s.tick=r.u();s.q=r.u();s.ot=r.u();s.oq=r.u();s.next=r.u();if(s.bound>1||!s.next||(s.bound&&(s.tick<s.ot||s.tick-s.ot>(UINT64_MAX-s.oq)/24||s.q!=s.oq+24*(s.tick-s.ot))))return false;
 U nslots=r.u();if(nslots>256)return false;for(U i=0;i<nslots;i++){auto x=r.read<Slot>();if(!x.i||!x.j||slot(s,x.i,x.j)||(x.actor&&(!x.task||!x.g||!x.l||!x.token||busy(s,x.actor)))||x.token>=s.next)return false;s.slots.push_back(x);}
 U np=r.u();if(np>256)return false;for(U i=0;i<np;i++){auto x=r.read<Plan>();if(!x.actor||plan(s,x.actor)||!valid(s,x.a)||x.important>1||x.epoch!=x.count||x.res>3||!x.rev||(x.b.task&&(!x.important||!valid(s,x.b))))return false;s.plans.push_back(x);}
 U nr=r.u();if(nr>100000)return false;for(U i=0;i<nr;i++){auto x=r.read<Rec>();if(!valid_req(x.req)||x.code>3||x.token>=s.next||(x.code==0)!=bool(x.token))return false;for(auto&z:s.rec)if(z.req.request_id==x.req.request_id)return false;s.rec.push_back(x);}
 U nl=r.u();if(nl>100000)return false;for(U i=0;i<nl;i++){auto x=r.read<Released>();if(!x.actor||!x.task||!x.g||!x.l||!slot(s,x.i,x.j))return false;s.rel.push_back(x);}
 U h=r.u();if(!r.ok||r.pos!=n||hash(std::vector<uint8_t>(p,p+n),n-8)!=h||encode(s)!=std::vector<uint8_t>(p,p+n))return false;out=std::move(s);return true;}
}
extern "C" void* livs_r21_slot_create(){return new(std::nothrow) S;}
extern "C" void livs_r21_slot_destroy(void*p){delete static_cast<S*>(p);}
extern "C" int livs_r21_slot_bind_clock(void*p,U t,U q){if(!p)return -1;auto&s=*static_cast<S*>(p);if(s.bound)return s.ot==t&&s.oq==q?0:-2;s.bound=1;s.tick=s.ot=t;s.q=s.oq=q;return 0;}
extern "C" int livs_r21_slot_sync(void*p,U t){if(!p)return -1;auto&s=*static_cast<S*>(p);if(!s.bound)return -2;if(t==s.tick)return 0;if(s.tick==UINT64_MAX||t!=s.tick+1||s.q>UINT64_MAX-24)return -3;s.tick=t;s.q+=24;for(auto&x:s.plans)if(x.b.task&&!live(s.q,x.b.d)){x.b={};x.res=3;}return 0;}
extern "C" int livs_r21_slot_clock_status(void*p,U out[4]){if(!p||!out)return -1;auto&s=*static_cast<S*>(p);std::array<U,4>v{s.bound,s.tick,s.q,s.oq};std::copy(v.begin(),v.end(),out);return 0;}
extern "C" int livs_r21_slot_register(void*p,U i,U j){if(!p||!i||!j)return -1;auto&s=*static_cast<S*>(p);if(slot(s,i,j))return 0;if(s.slots.size()>=256)return -2;Slot x;x.i=i;x.j=j;s.slots.push_back(x);std::sort(s.slots.begin(),s.slots.end(),[](auto&a,auto&b){return std::tie(a.i,a.j)<std::tie(b.i,b.j);});return 0;}
extern "C" int livs_r21_slot_plan(void*p,U actor,U task,U i,U j,U g,U l,int imp,U d){if(!p||!actor||(imp!=0&&imp!=1))return -1;auto&s=*static_cast<S*>(p);Intent in{task,i,j,g,l,d};if(!valid(s,in))return -2;if(auto*x=plan(s,actor))return same(x->a,in)&&x->important==U(imp)?0:-3;if(s.plans.size()>=256)return -4;Plan x;x.actor=actor;x.a=in;x.important=imp;s.plans.push_back(x);std::sort(s.plans.begin(),s.plans.end(),[](auto&a,auto&b){return a.actor<b.actor;});return 0;}
extern "C" int livs_r21_slot_alternative(void*p,U t,U actor,U task,U i,U j,U g,U l,U d){if(!p)return -1;auto&s=*static_cast<S*>(p);auto*x=plan(s,actor);Intent in{task,i,j,g,l,d};if(!x||!valid(s,in)||!ok(s,t)||!live(s.q,d))return -2;if(same(x->a,in))return 0;if(busy(s,actor))return -3;if(!x->important){x->a=in;x->rev++;x->res=1;return 0;}if(x->b.task)return same(x->b,in)?1:-4;if(x->count)return -5;x->b=in;x->epoch=++x->count;x->res=0;return 1;}
extern "C" int livs_r21_slot_resolve(void*p,U t,U actor,U epoch,int approve){if(!p||(approve!=0&&approve!=1))return -1;auto&s=*static_cast<S*>(p);auto*x=plan(s,actor);if(!x||!epoch||x->epoch!=epoch||!ok(s,t))return -2;if(!x->b.task)return x->res==U(approve?1:2)?0:-3;if(!live(s.q,x->b.d)||busy(s,actor))return -4;if(approve){x->a=x->b;x->rev++;x->res=1;}else x->res=2;x->b={};return 0;}
extern "C" int livs_r21_slot_plan_status(void*p,U actor,U out[12]){if(!p||!out)return -1;auto*x=plan(*static_cast<S*>(p),actor);if(!x)return -2;auto&i=x->a;std::array<U,12>v{i.task,i.i,i.j,i.g,i.l,x->important,i.d,x->b.task?x->epoch:0,x->b.task,x->count,x->res,x->rev};std::copy(v.begin(),v.end(),out);return 0;}
extern "C" int livs_r21_slot_claim(void*p,U t,const R*r,Res*out){return p?transact(*static_cast<S*>(p),t,0,r,1,out):-1;}
extern "C" int livs_r21_slot_batch(void*p,U t,U id,const R*r,size_t n,Res*out){return p&&id?transact(*static_cast<S*>(p),t,id,r,n,out):-1;}
extern "C" int livs_r21_slot_can_use(void*p,U t,U a,U task,U i,U j,U g,U l){if(!p)return -1;auto&s=*static_cast<S*>(p);auto*x=slot(s,i,j);return ok(s,t)&&x&&holder(*x,a,task,g,l)&&live(s.q,x->deadline)?0:-2;}
extern "C" int livs_r21_slot_release(void*p,U t,U a,U task,U i,U j,U g,U l){if(!p)return -1;auto&s=*static_cast<S*>(p);for(auto&r:s.rel)if(std::tie(r.tick,r.actor,r.task,r.i,r.j,r.g,r.l)==std::tie(t,a,task,i,j,g,l))return 0;auto*x=slot(s,i,j);if(!ok(s,t)||!x||!holder(*x,a,task,g,l)||s.rel.size()>=100000)return -2;s.rel.push_back({t,a,task,i,j,g,l});x->actor=x->task=x->g=x->l=x->token=x->deadline=0;x->release=t;return 0;}
extern "C" int livs_r21_slot_status(void*p,U i,U j,U out[8]){if(!p||!out)return -1;auto*x=slot(*static_cast<S*>(p),i,j);if(!x)return -2;std::array<U,8>v{x->actor,x->task,x->g,x->l,x->token,x->claim,x->release,x->last};std::copy(v.begin(),v.end(),out);return 0;}
extern "C" int livs_r21_slot_observe(void*p,U actor,U i,U j,int visible,int b,U out[2]){if(!p||!actor||!out||(visible!=0&&visible!=1)||(b!=0&&b!=1))return -1;auto&s=*static_cast<S*>(p);if(!slot(s,i,j))return -2;out[0]=visible;out[1]=visible?b:0;return 0;}
extern "C" size_t livs_r21_slot_save(void*p,char*b,size_t n){if(!p)return 0;try{auto v=encode(*static_cast<S*>(p));if(b&&n>=v.size())std::memcpy(b,v.data(),v.size());return v.size();}catch(...){return 0;}}
extern "C" int livs_r21_slot_load(void*p,const char*b,size_t n){if(!p)return -1;try{S s;if(!decode(s,b,n))return -2;*static_cast<S*>(p)=std::move(s);return 0;}catch(...){return -3;}}
