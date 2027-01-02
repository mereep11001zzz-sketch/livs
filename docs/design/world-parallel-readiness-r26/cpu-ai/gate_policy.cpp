#include "r26_gate.h"
#include <algorithm>
#include <array>
#include <vector>
#include <cstring>
#include <new>
namespace {
using U=uint64_t;using I=int64_t;
struct Cfg{U o,s,b,a1,g1,l1,a2,g2,l2,w,on,close,comp,peak1,peak2,required,bpeak,bon;};
struct Obs{U t,rev,route,c1,c2,h1,h2,g1,g2,pred,r25;};
struct Sample{U t,rev,mode,n[2],speed[2],imp[2],comp[2],peak[2],bimp[2],close[2],end[2],ready,lower,r25,bn[2],bs[2],bp,be[2],bend;};
struct Session{Cfg c{};Obs o{};Sample last{};U observed=0,sampled=0,stage=0,stoprev=0,streak=0,active=0,protective=0,epoch[2]{},onsets[2]{},ends[2]{},failures=0,resumes=0,onfail=0,bonsets[2]{},last_r25=0,retired=0,await_resume=0,last_rc=0,valid[2]{};};
using State=std::vector<Session>;
U en(I x){U z;std::memcpy(&z,&x,8);return z;}I de(U x){I z;std::memcpy(&z,&x,8);return z;}
bool config_ok(const Cfg&c){return c.o&&c.s&&c.b&&c.a1&&c.g1&&c.l1&&c.a2&&c.g2&&c.l2&&c.a1!=c.a2&&c.w&&c.w<=1000000&&c.on&&c.on<=10000000&&c.close&&c.close<=10000000&&c.comp&&c.comp<=1000000&&c.peak1&&c.peak1<=1000000&&c.peak2&&c.peak2<=1000000&&c.required&&c.required<=100000&&c.bpeak&&c.bpeak<=10000000&&c.bon&&c.bon<=10000000;}
Session* find(State&s,U o,U id){for(auto&v:s)if(v.c.o==o&&v.c.s==id)return &v;return nullptr;}
Session* exact(State&s,U o,U id,U b){auto*v=find(s,o,id);return v&&v->c.b==b&&!v->retired?v:nullptr;}
bool actor(const Session&v,U a,U g,U l){auto&c=v.c;return (a==c.a1&&g==c.g1&&l==c.l1)||(a==c.a2&&g==c.g2&&l==c.l2);}
bool flags(const Obs&o){return o.route<=2&&o.c1<=2&&o.c2<=2&&o.h1<=2&&o.h2<=2&&o.g1<=2&&o.g2<=2&&o.pred<=2&&o.r25<=5;}
bool common(const Obs&o){return o.c1==1&&o.c2==1&&o.h1==1&&o.h2==1&&o.g1==1&&o.g2==1;}
bool current(Session*v,U t){return v&&v->observed&&v->o.t==t&&!v->retired;}
bool fresh(const Session&v){return !v.await_resume||v.o.rev>v.stoprev;}
bool lift(const Session&v){auto&o=v.o;return v.stage!=7&&o.route==0&&o.rev&&common(o)&&o.pred==1&&fresh(v)&&(o.r25==0||o.r25==1||o.r25==4);}
bool move(const Session&v){return lift(v)&&v.streak>=v.c.required&&v.valid[0]&&v.valid[1]&&v.ends[0]&&v.ends[1]&&v.sampled&&v.last.t+1==v.o.t&&v.last.ready==1;}
bool protect(const Session&v,int mode){return (mode==2||mode==3)&&v.stage!=7&&(v.o.r25==2||v.o.r25==3)&&common(v.o);}
void fail(Session&v,bool onset){if(v.stage!=7){v.stage=7;v.failures++;}v.onfail+=onset;v.streak=0;v.valid[0]=v.valid[1]=0;}
bool sample_fields(const Sample&x){if(x.mode>3||x.ready>2||x.lower>2||x.r25>5||x.bp>100000000||x.bend>100000000)return false;for(int a=0;a<2;a++)if(x.n[a]>1024||x.bn[a]>1024||x.speed[a]>100000000||x.bs[a]>100000000||x.imp[a]>1000000000||x.bimp[a]>1000000000||x.comp[a]>10000000||x.peak[a]>100000000||x.end[a]>1||x.be[a]>1||de(x.close[a])< -100000000||de(x.close[a])>100000000)return false;return true;}
void put(std::vector<unsigned char>&v,U z){for(int i=0;i<8;i++){v.push_back(static_cast<unsigned char>(z));z>>=8;}}
U hash(const unsigned char*p,size_t n){U h=14695981039346656037ULL;for(size_t i=0;i<n;i++){h^=p[i];h*=1099511628211ULL;}return h;}
std::vector<unsigned char> encode(const State&s){std::vector<unsigned char>v;put(v,0x4c495653434f4e31ULL);put(v,s.size());for(auto&x:s){auto*p=reinterpret_cast<const unsigned char*>(&x);for(size_t i=0;i<sizeof x;i+=8){U z;std::memcpy(&z,p+i,8);put(v,z);}}put(v,hash(v.data(),v.size()));return v;}
bool decode(State&out,const char*p,size_t n){if(!p||n<24||n>10000000)return false;size_t off=0;bool ok=true;auto rd=[&](){U u=0;if(off+8>n){ok=false;return u;}for(int i=0;i<8;i++)u|=U(static_cast<unsigned char>(p[off++]))<<(i*8);return u;};if(rd()!=0x4c495653434f4e31ULL)return false;U count=rd();if(count>10000||n!=24+count*sizeof(Session))return false;State s;for(U i=0;i<count;i++){Session v{};auto*q=reinterpret_cast<unsigned char*>(&v);for(size_t j=0;j<sizeof v;j+=8){U z=rd();std::memcpy(q+j,&z,8);}if(!config_ok(v.c)||find(s,v.c.o,v.c.s)||v.observed>1||v.sampled>1||v.retired>1||v.await_resume>1||!flags(v.o)||!sample_fields(v.last)||v.stage>7||v.stoprev>v.o.rev||v.last_r25>5||v.last_rc>2||v.ends[0]>1||v.ends[1]>1||v.valid[0]>1||v.valid[1]>1||v.streak>1000000000||v.epoch[0]!=v.onsets[0]||v.epoch[1]!=v.onsets[1]||(v.stage==7&&!v.failures)||(v.sampled&&(!v.observed||v.last.t>v.o.t||v.last.rev>v.o.rev)))return false;for(auto&u:s)if(u.c.b==v.c.b||(!u.retired&&!v.retired&&u.c.o==v.c.o))return false;s.push_back(v);}U h=rd();if(!ok||off!=n||h!=hash(reinterpret_cast<const unsigned char*>(p),n-8))return false;out=std::move(s);return true;}
}
extern "C" void* livs_r26_gate_create(){return new(std::nothrow) State;}
extern "C" void livs_r26_gate_destroy(void*p){delete static_cast<State*>(p);}
extern "C" int livs_r26_gate_configure(void*p,U o,U s,U b,U a1,U g1,U l1,U a2,U g2,U l2,U w,U on,U close,U comp,U peak1,U peak2,U required,U bpeak,U bon){
 Cfg c{o,s,b,a1,g1,l1,a2,g2,l2,w,on,close,comp,peak1,peak2,required,bpeak,bon};if(!p||!config_ok(c))return -1;auto&v=*static_cast<State*>(p);if(auto*x=find(v,o,s))return !x->retired&&std::memcmp(&x->c,&c,sizeof c)==0?0:-2;
 if(v.size()>=10000)return -3;for(auto&x:v)if(x.c.b==b||actor(x,a1,g1,l1)||actor(x,a2,g2,l2))return -3;for(auto&x:v)if(x.c.o==o)x.retired=1;Session x{};x.c=c;v.push_back(x);return 0;
}
extern "C" int livs_r26_gate_observe(void*p,U t,U o,U id,U b,U rev,int route,int c1,int c2,int h1,int h2,int g1,int g2,int pred,int r25){
 if(!p)return -1;Obs x{t,rev,U(route),U(c1),U(c2),U(h1),U(h2),U(g1),U(g2),U(pred),U(r25)};if(!flags(x)||(!rev&&route!=2))return -1;auto*v=exact(*static_cast<State*>(p),o,id,b);if(!v)return -2;
 if(v->observed){if(t==v->o.t)return std::memcmp(&x,&v->o,sizeof x)==0?0:-3;if(t<v->o.t||rev<v->o.rev||rev-v->o.rev>1||(rev==v->o.rev&&x.route!=v->o.route))return -3;if(t!=v->o.t+1){v->streak=0;v->valid[0]=v->valid[1]=0;}}
 v->o=x;v->observed=1;v->last_r25=r25;
 if(r25==5)fail(*v,false);
 if(v->stage!=7&&(r25==2||r25==3)){v->stage=5;v->await_resume=1;v->streak=0;if(route!=0||!v->stoprev)v->stoprev=std::max(v->stoprev,rev);}
 if(v->stage!=7&&h1!=1){v->valid[0]=0;v->streak=0;}
 if(v->stage!=7&&h2!=1){v->valid[1]=0;v->streak=0;}
 if(v->stage!=7&&!common(x))v->streak=0;
 return 0;
}
extern "C" int livs_r26_gate_can_lift(void*p,U t,U o,U id,U b,U a,U g,U l){if(!p)return -1;auto*v=exact(*static_cast<State*>(p),o,id,b);return current(v,t)&&actor(*v,a,g,l)&&lift(*v)?0:-2;}
extern "C" int livs_r26_gate_can_move(void*p,U t,U o,U id,U b,U rev,U a,U g,U l){if(!p)return -1;auto*v=exact(*static_cast<State*>(p),o,id,b);return current(v,t)&&actor(*v,a,g,l)&&v->o.rev==rev&&move(*v)?0:-2;}
extern "C" int livs_r26_gate_can_protect(void*p,U t,U o,U id,U b,U a,U g,U l,int mode){if(!p)return -1;auto*v=exact(*static_cast<State*>(p),o,id,b);return current(v,t)&&actor(*v,a,g,l)&&protect(*v,mode)?0:-2;}
extern "C" int livs_r26_gate_sample(void*p,U t,U o,U id,U b,U rev,int mode,const U*n,const U*speed,const U*imp,const U*comp,const U*peak,const U*bimp,const I*close,const int*end,int ready,int lower,int r25,const U*bn,const U*bs,U bp,const int*be,U bend){
 if(!p||!n||!speed||!imp||!comp||!peak||!bimp||!close||!end||!bn||!bs||!be)return -1;auto*v=exact(*static_cast<State*>(p),o,id,b);if(!current(v,t)||v->o.rev!=rev)return -2;
 Sample x{};x.t=t;x.rev=rev;x.mode=mode;x.ready=ready;x.lower=lower;x.r25=r25;x.bp=bp;x.bend=bend;for(int a=0;a<2;a++){x.n[a]=n[a];x.speed[a]=speed[a];x.imp[a]=imp[a];x.comp[a]=comp[a];x.peak[a]=peak[a];x.bimp[a]=bimp[a];x.close[a]=en(close[a]);x.end[a]=end[a];x.bn[a]=bn[a];x.bs[a]=bs[a];x.be[a]=be[a];}if(!sample_fields(x))return -1;
 if(v->sampled&&v->last.t==t)return std::memcmp(&v->last,&x,sizeof x)==0?(v->last_rc==1?-5:v->last_rc==2?-6:0):-3;
 bool pre_move=move(*v),pre_protect=protect(*v,mode);
 if(v->sampled&&v->last.t+1!=t){v->valid[0]=v->valid[1]=0;v->streak=0;}
 bool invalid=false,onbad=false;bool changed=false;
 const U caps[2]={v->c.peak1,v->c.peak2};
 for(int a=0;a<2;a++){
  // Actual substep evidence. A positive contact without an observed onset/continuity cannot inherit a previous epoch.
  bool onsetbad=(n[a]&&speed[a]>v->c.on)||(!n[a]&&speed[a])||(end[a]&&!v->ends[a]&&!n[a]);onbad|=onsetbad;
  invalid|=onsetbad||comp[a]>v->c.comp||peak[a]>caps[a]||60*imp[a]>1000*caps[a]+60||(end[a]&&close[a]>I(v->c.close));
  if(n[a]){changed=true;v->epoch[a]+=n[a];v->onsets[a]+=n[a];v->valid[a]=!onsetbad;}
  if(!end[a])v->valid[a]=0;
  v->ends[a]=end[a];v->bonsets[a]+=bn[a];
 }
 bool protecting=v->await_resume&&(v->o.r25==2||v->o.r25==3||v->stage==5||mode==2||mode==3);
 if(protecting){for(int a=0;a<2;a++){onbad|=(bn[a]&&bs[a]>v->c.bon)||(!bn[a]&&bs[a]);}invalid|=onbad||bp>v->c.bpeak||bend>v->c.bpeak||60*(bimp[0]+bimp[1])>1000*v->c.bpeak+120;}
 bool new_lower=r25==4&&lower==1&&(mode==3||v->stage==5||(v->await_resume&&!fresh(*v)));
 // Lowered readiness is physical, not a flag alone. Require actual bench impulse and endpoint force.
 if(new_lower){U bav=60*(bimp[0]+bimp[1]),need=v->c.w*1000;invalid|=bav+100000<need||bav>need+1000000||bend+1000<v->c.w||bend>v->c.w+1000||!(be[0]||be[1]);}
 if(r25==5||(mode==1&&!pre_move)||((mode==2||mode==3)&&!pre_protect))invalid=true;
 v->sampled=1;v->last=x;v->last_r25=r25;
 if(invalid)fail(*v,onbad);
 if(v->stage==7){v->last_rc=1;return -5;}
 bool both=v->ends[0]&&v->ends[1]&&v->valid[0]&&v->valid[1];
 U handavg=60*(imp[0]+imp[1]),benchavg=60*(bimp[0]+bimp[1]),need=v->c.w*1000;bool full_load=handavg+1000000>=need&&handavg<=need+1000000&&benchavg<=100000;
 bool qualified=both&&full_load&&imp[0]>0&&imp[1]>0&&ready==1&&common(v->o)&&v->o.pred==1&&v->o.route==0&&r25!=2&&r25!=3&&fresh(*v);
 if(changed)v->streak=0;
 v->streak=qualified?v->streak+1:0;
 if(mode==2||mode==3)v->protective++;
 if(r25==2||r25==3||mode==2||mode==3){v->stage=5;v->streak=0;v->await_resume=1;}
 else if(new_lower){v->stage=6;v->streak=0;v->await_resume=1;v->valid[0]=v->valid[1]=0;}
 else if(v->await_resume&&!fresh(*v)){v->stage=6;v->streak=0;}
 else if(mode==1&&qualified&&v->streak>=v->c.required&&!changed){v->stage=4;v->active++;if(v->await_resume){v->resumes++;v->await_resume=0;}}
 else if(v->streak>=v->c.required&&qualified)v->stage=3;
 else if(both)v->stage=2;
 else if(v->ends[0]||v->ends[1])v->stage=1;
 else v->stage=0;
 if(new_lower){v->stage=6;v->streak=0;v->await_resume=1;v->valid[0]=v->valid[1]=0;}
 v->last_rc=mode==1&&v->stage!=4?2:0;return v->last_rc?-6:0;
}
extern "C" int livs_r26_gate_status(void*p,U o,U s,U out[24]){if(!p||!out)return -1;auto*v=find(*static_cast<State*>(p),o,s);if(!v)return -2;std::array<U,24>x{s,v->c.b,v->o.t,v->o.rev,v->o.route,v->stage,v->stoprev,v->streak,v->active,v->protective,v->epoch[0],v->epoch[1],v->onsets[0],v->onsets[1],v->ends[0],v->ends[1],v->failures,v->last.t,v->resumes,v->onfail,v->bonsets[0],v->bonsets[1],v->last_r25,v->retired};std::copy(x.begin(),x.end(),out);return 0;}
extern "C" size_t livs_r26_gate_save(void*p,char*b,size_t n){if(!p)return 0;try{auto v=encode(*static_cast<State*>(p));if(b&&n>=v.size())std::memcpy(b,v.data(),v.size());return v.size();}catch(...){return 0;}}
extern "C" int livs_r26_gate_load(void*p,const char*b,size_t n){if(!p)return -1;try{State v;if(!decode(v,b,n))return -2;*static_cast<State*>(p)=std::move(v);return 0;}catch(...){return -3;}}
