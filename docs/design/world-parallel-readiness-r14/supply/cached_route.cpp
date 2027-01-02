#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>
#include <string>
#include <vector>
struct Node{double z,area,fill;int seed,plateau;std::vector<double> hz,vz;std::array<double,12> m;};
struct Edge{int a,b;double crest,width;int diagonal,prior_block;};
struct Seg{double h,slope,room;};
Seg seg(const Node &n,double v,bool decreasing){
 size_t N=n.vz.size();size_t k;
 if(N==1)return {n.hz[0]+v/n.area,1/n.area,decreasing?v:std::numeric_limits<double>::infinity()};
 if(decreasing){auto it=std::lower_bound(n.vz.begin(),n.vz.end(),v);k=it==n.vz.begin()?0:size_t(it-n.vz.begin()-1);}
 else {auto it=std::upper_bound(n.vz.begin(),n.vz.end(),v);k=it==n.vz.begin()?0:size_t(it-n.vz.begin()-1);}
 if(k>=N-1)return {n.hz.back()+(v-n.vz.back())/n.area,1/n.area,decreasing?v-n.vz.back():std::numeric_limits<double>::infinity()};
 double sl=(n.hz[k+1]-n.hz[k])/(n.vz[k+1]-n.vz[k]);
 return {n.hz[k]+sl*(v-n.vz[k]),sl,decreasing?v-n.vz[k]:n.vz[k+1]-v};
}
bool use_cache=true;
Seg cached(const Node&n,double v,bool decreasing,int &ki){
 if(!use_cache)return seg(n,v,decreasing);
 int N=int(n.vz.size());if(N==1){ki=0;return {n.hz[0]+v/n.area,1/n.area,decreasing?v:std::numeric_limits<double>::infinity()};}
 int k=std::min(std::max(0,ki),N-1);
 if(decreasing){
  while(k>0&&v<=n.vz[k])--k;
  while(k<N-1&&v>n.vz[k+1])++k;
 }else{
  while(k>0&&v<n.vz[k])--k;
  while(k<N-1&&v>=n.vz[k+1])++k;
 }
 ki=k;
 if(k>=N-1)return {n.hz.back()+(v-n.vz.back())/n.area,1/n.area,decreasing?v-n.vz.back():std::numeric_limits<double>::infinity()};
 double sl=(n.hz[k+1]-n.hz[k])/(n.vz[k+1]-n.vz[k]);
 return {n.hz[k]+sl*(v-n.vz[k]),sl,decreasing?v-n.vz[k]:n.vz[k+1]-v};
}
double h(const Node&n,double v){return seg(n,v,false).h;}
double decline(double head,double alpha,double K,double dt){
 if(!(head>0)||!(dt>0)||!(K>0))return 0;double w=.5*alpha*K*dt*std::sqrt(head);
 return head*(w*(2+w)/((1+w)*(1+w)))/alpha;
}
// Exact within each piecewise-linear storage segment; switch when either cell fills to a volume
// breakpoint or receiver reaches crest. No source creation and no stage inversion.
double pairflow(const Node &a,const Node &b,double va,double vb,double crest,double K,double dt,int kd,int kr){
 double moved=0;
 int event=0;for(;event<128&&dt>0&&va>0;event++){
  auto d=cached(a,va,true,kd),r=cached(b,vb,false,kr);double head=d.h-std::max(crest,r.h);
  if(!(head>1e-13))break;double tolH=1e-12;
  bool both=r.h>=crest-tolH;double alpha=d.slope+(both?r.slope:0.);
  double q=std::min(va,decline(head,alpha,K,dt));
  double lim=std::min({va,d.room,r.room});if(!both)lim=std::min(lim,(crest-r.h)/r.slope);
  if(q<=lim||q<=1e-11*std::max(1.,va)) {moved+=q;return moved;}
  if(lim<=0){ // at floating boundary, use one ulp into next segment conservatively
   double tiny=std::min({q,va,std::max(std::nextafter(vb,std::numeric_limits<double>::infinity())-vb,va-std::nextafter(va,0.))});
   if(!(tiny>0))break;va-=tiny;vb+=tiny;moved+=tiny;continue;
  }
  double next=head-alpha*lim;if(next<=0){moved+=q;return moved;}
  double elapsed=2./(alpha*K)*(1/std::sqrt(next)-1/std::sqrt(head));
  if(elapsed>=dt){moved+=q;return moved;}
  va-=lim;vb+=lim;moved+=lim;dt-=std::max(0.,elapsed);
 }
 if(event==128&&dt>0&&va>0){std::cerr<<"stage event limit";std::exit(8);}
 return moved;
}
double outlet(const Node& a,double va,double crest,double K,double dt,int kd){
 double moved=0;
 int event=0;for(;event<128&&dt>0&&va>0;event++){
  auto d=cached(a,va,true,kd);double head=d.h-crest;if(!(head>1e-13))break;
  double q=std::min(va,decline(head,d.slope,K,dt)),lim=std::min(va,d.room);
  if(q<=lim||q<=1e-11*std::max(1.,va)){moved+=q;return moved;}
  if(lim<=0){double tiny=std::min(q,va-std::nextafter(va,0.));if(!(tiny>0))break;va-=tiny;moved+=tiny;continue;}
  double next=head-d.slope*lim;if(next<=0){moved+=q;return moved;}
  double elapsed=2./(d.slope*K)*(1/std::sqrt(next)-1/std::sqrt(head));
  if(elapsed>=dt){moved+=q;return moved;}va-=lim;moved+=lim;dt-=std::max(0.,elapsed);
 }
 if(event==128&&dt>0&&va>0){std::cerr<<"stage event limit";std::exit(8);}
 return moved;
}
int main(int argc,char**argv){
 if(argc!=7)return 2;use_cache=std::getenv("R13_DISABLE_CACHE")==nullptr;std::ifstream f(argv[1]);std::ofstream o(argv[2]),cellout;bool write_cells=std::string(argv[3])!="-";if(write_cells)cellout.open(argv[3]);
 int ns=std::stoi(argv[4]),full=std::stoi(argv[5]),years=std::stoi(argv[6]);int n,m;double boundaryK;f>>n>>m>>boundaryK;
 std::vector<Node>a(n);std::vector<Edge>e(m);std::vector<double>s(n),stage(n);std::vector<int>cache(n);
 for(int i=0;i<n;i++){
  auto &x=a[i];int np;f>>x.z>>x.area>>x.seed>>x.fill>>x.plateau>>np;if(x.area<=0||x.fill<0||np<1)return 3;
  for(int j=0;j<np;j++){double hh,v;f>>hh>>v;if(j==0&&v!=0)return 4;if(j>0&&(hh<=x.hz.back()||v<=x.vz.back()))return 4;x.hz.push_back(hh);x.vz.push_back(v);}
  for(auto &p:x.m)f>>p;if(full)s[i]=x.fill*x.area;stage[i]=cached(x,s[i],false,cache[i]).h;
 }
 for(int i=0;i<m;i++){auto &x=e[i];f>>x.a>>x.b>>x.crest>>x.width>>x.diagonal>>x.prior_block;if(x.a<0||x.b>=n||x.a>=x.b||x.width<=0||x.crest<std::max(a[x.a].hz.front(),a[x.b].hz.front())-1e-10)return 5;}
 if(!f)return 6;
 double coeff=std::sqrt(2*9.81)*std::pow(2./3,1.5),dt=86400./ns,step=dt/2;
 auto storage=[&](){long double x=0;for(auto p:s)x+=p;return x;};
 const std::array<int,12>days={31,28,31,30,31,30,31,31,30,31,30,31};
 o<<"year\tmonth\tinput_m3\tboundary_m3\tstorage_begin_m3\tstorage_end_m3\tresidual_m3\tmax_step_relative_residual\twet_cells\tinterpolated_wet_area_m2\tmax_depth_m\tcross_plateau_transfer_m3\tprior_block_forward_m3\tprior_block_reverse_m3\tdiagonal_transfer_m3\tcache_monthly_checks\tcache_max_stage_difference_m\n"<<std::setprecision(17);
 cellout<<"year\tmonth\tindex\tvolume_m3\tstage_m\tinterpolated_wet_area_m2\n"<<std::setprecision(17);
 for(int y=1;y<=years;y++)for(int mo=0;mo<12;mo++){
  auto ini=storage();long double P=0,Q=0,cross=0,forward=0,reverse=0,diag=0;double maxres=0;
  for(int j=0;j<days[mo]*ns;j++){
   long double old=storage(),p=0,q=0;
   for(int i=0;i<n;i++){double v=a[i].m[mo]/(days[mo]*ns);s[i]+=v/2;stage[i]=cached(a[i],s[i],false,cache[i]).h;p+=v;}
   auto drain=[&](){for(int i=0;i<n;i++)if(a[i].seed){double v=std::min(s[i],outlet(a[i],s[i],a[i].z,boundaryK*coeff,step,cache[i]));s[i]-=v;stage[i]=cached(a[i],s[i],false,cache[i]).h;q+=v;}};
   auto move=[&](const Edge &x){
    int u=x.a,v=x.b;if(stage[u]<stage[v])std::swap(u,v);
    if(s[u]<=0||stage[u]-std::max(stage[v],x.crest)<=1e-13)return;
    double amount=pairflow(a[u],a[v],s[u],s[v],x.crest,x.width*coeff,step,cache[u],cache[v]);
    if(!std::isfinite(amount)||amount<0||amount>s[u]+1e-8){std::cerr<<"invalid transfer";std::exit(7);}
    amount=std::min(amount,s[u]);s[u]-=amount;s[v]+=amount;stage[u]=cached(a[u],s[u],false,cache[u]).h;stage[v]=cached(a[v],s[v],false,cache[v]).h;
    if(a[u].plateau!=a[v].plateau)cross+=amount;
    if(x.prior_block!=0){bool same=(u==x.a&&x.prior_block==1)||(u==x.b&&x.prior_block==-1);if(same)forward+=amount;else reverse+=amount;}
    if(x.diagonal)diag+=amount;
   };
   drain();for(auto &x:e)move(x);for(auto it=e.rbegin();it!=e.rend();++it)move(*it);drain();
   for(int i=0;i<n;i++)s[i]+=a[i].m[mo]/(days[mo]*ns)/2;
   auto end=storage();maxres=std::max(maxres,(double)(std::abs(end-old-p+q)/std::max(1.L,p+old)));P+=p;Q+=q;
  }
  long double area=0;int wet=0;double maxdepth=0,cacheerr=0;
  for(int i=0;i<n;i++){auto sg=cached(a[i],s[i],false,cache[i]);auto ref=seg(a[i],s[i],false);cacheerr=std::max(cacheerr,std::abs(sg.h-ref.h));if(sg.h!=ref.h||sg.slope!=ref.slope){std::cerr<<"cache mismatch";return 9;}double wa=s[i]>0?1./sg.slope:0.;maxdepth=std::max(maxdepth,sg.h-a[i].hz.front());if(s[i]>0){wet++;area+=wa;}
   if(write_cells&&y==years)cellout<<y<<'\t'<<mo+1<<'\t'<<i<<'\t'<<s[i]<<'\t'<<sg.h<<'\t'<<wa<<'\n';}
  auto end=storage();o<<y<<'\t'<<mo+1<<'\t'<<(double)P<<'\t'<<(double)Q<<'\t'<<(double)ini<<'\t'<<(double)end<<'\t'<<(double)(end-ini-P+Q)<<'\t'<<maxres<<'\t'<<wet<<'\t'<<(double)area<<'\t'<<maxdepth<<'\t'<<(double)cross<<'\t'<<(double)forward<<'\t'<<(double)reverse<<'\t'<<(double)diag<<'\t'<<n<<'\t'<<cacheerr<<'\n';
 }
}
