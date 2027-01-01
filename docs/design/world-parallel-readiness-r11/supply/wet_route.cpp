#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <string>
#include <vector>
struct Node{double z,area,fill;int seed,plateau;std::array<double,12> m;};
struct Edge{int a,b;double crest,width;int diagonal,prior_block;};
// Exact isolated pair transfer for piecewise-constant raster area & idealized weir:
// dV/dt = coefficient * head^1.5 while donor stage > max(receiver stage, crest).
// Crossing the crest into a wet receiver is solved as a separate analytic segment.
double decline(double head,double alpha,double K,double dt){
 if(!(head>0)||!(dt>0)||!(K>0))return 0;
 double w=.5*alpha*K*dt*std::sqrt(head);
 double frac=w*(2+w)/((1+w)*(1+w));
 return head*frac/alpha;
}
double pairflow(double va,double vb,double za,double zb,double aa,double ab,double crest,double K,double dt){
 double da=va/aa,db=vb/ab;double hd=za-zb+da-db;
 if(!(hd>0)||va<=0)return 0;
 double A=1./aa,B=1./ab;
 double d0=da-(crest-za),d1=db-(crest-zb);
 if(d0<=0)return 0;
 if(d1>=0)return std::min(va,decline(hd,A+B,K,dt));
 double q=std::min(va,decline(d0,A,K,dt));
 double cross=std::max(0.,-d1*ab);
 if(q<=cross)return q;
 if(cross>=va)return q;
 double hcross=d0-cross*A;
 if(hcross<=0)return q;
 double tc=2./(A*K)*(1/std::sqrt(hcross)-1/std::sqrt(d0));
 double rest=std::max(0.,dt-tc);
 return std::min(va,cross+decline(hcross,A+B,K,rest));
}
int main(int argc,char**argv){
 if(argc!=7)return 2;
 std::ifstream f(argv[1]);std::ofstream o(argv[2]),cellout;bool write_cells=std::string(argv[3])!="-";if(write_cells)cellout.open(argv[3]);
 int ns=std::stoi(argv[4]),full=std::stoi(argv[5]),years=std::stoi(argv[6]);int n,m;double boundaryK;f>>n>>m>>boundaryK;
 std::vector<Node>a(n);std::vector<Edge>e(m);std::vector<double>s(n);
 for(int i=0;i<n;i++){auto &x=a[i];f>>x.z>>x.area>>x.seed>>x.fill>>x.plateau;for(auto &p:x.m)f>>p;if(x.area<=0||x.fill<0)return 3;if(full)s[i]=x.fill*x.area;}
 for(int i=0;i<m;i++){auto &x=e[i];f>>x.a>>x.b>>x.crest>>x.width>>x.diagonal>>x.prior_block;if(x.a<0||x.b>=n||x.a>=x.b||x.width<=0||x.crest<std::max(a[x.a].z,a[x.b].z))return 4;}
 if(!f)return 5;
 double coeff=std::sqrt(2*9.81)*std::pow(2./3,1.5);double dt=86400./ns;double step=dt/2;
 auto storage=[&](){long double x=0;for(auto p:s)x+=p;return x;};
 const std::array<int,12>days={31,28,31,30,31,30,31,31,30,31,30,31};
 o<<"year\tmonth\tinput_m3\tboundary_m3\tstorage_begin_m3\tstorage_end_m3\tresidual_m3\tmax_step_relative_residual\tmin_volume_m3\twet_cells\twet_area_m2\twet_1mm_cells\twet_1mm_area_m2\tconnected_wet_components\tconnected_cross_plateau_edges\tabove_R10_level_cells\tmax_depth_m\tmax_stage_above_R10_m\tcross_plateau_transfer_m3\tprior_block_forward_m3\tprior_block_reverse_m3\tdiagonal_transfer_m3\n"<<std::setprecision(17);
 cellout<<"year\tmonth\tindex\tvolume_m3\tdepth_m\tstage_m\n"<<std::setprecision(17);
 for(int y=1;y<=years;y++)for(int mo=0;mo<12;mo++){
  auto ini=storage();long double P=0,Q=0,cross=0,forward=0,reverse=0,diag=0;double maxres=0,minv=0;
  for(int j=0;j<days[mo]*ns;j++){
   long double old=storage(),p=0,q=0;
   for(int i=0;i<n;i++){double v=a[i].m[mo]/(days[mo]*ns);s[i]+=v/2;p+=v;}
   auto drain=[&](){for(int i=0;i<n;i++)if(a[i].seed){double v=std::min(s[i],decline(s[i]/a[i].area,1./a[i].area,boundaryK*coeff,step));s[i]-=v;q+=v;}};
   auto move=[&](const Edge &x){
    int u=x.a,v=x.b;double h=a[u].z-a[v].z+s[u]/a[u].area-s[v]/a[v].area;if(h<0)std::swap(u,v);
    double amount=pairflow(s[u],s[v],a[u].z,a[v].z,a[u].area,a[v].area,x.crest,x.width*coeff,step);
    if(!std::isfinite(amount)||amount<0||amount>s[u]+1e-8){std::cerr<<"invalid transfer";std::exit(6);}
    s[u]-=amount;s[v]+=amount;minv=std::min({minv,s[u],s[v]});
    if(a[u].plateau!=a[v].plateau)cross+=amount;
    if(x.prior_block!=0){
     bool same=(u==x.a&&x.prior_block==1)||(u==x.b&&x.prior_block==-1);
     if(same)forward+=amount;else reverse+=amount;
    }
    if(x.diagonal)diag+=amount;
   };
   drain();for(auto &x:e)move(x);for(auto it=e.rbegin();it!=e.rend();++it)move(*it);drain();
   for(int i=0;i<n;i++)s[i]+=a[i].m[mo]/(days[mo]*ns)/2;
   auto end=storage();maxres=std::max(maxres,(double)(std::abs(end-old-p+q)/std::max(1.L,p+old)));P+=p;Q+=q;
  }
  long double area=0,area1=0;int wet=0,wet1=0,above=0,crosswet=0;double maxdepth=0,maxabove=0;
  std::vector<int>parent(n);std::iota(parent.begin(),parent.end(),0);
  auto root=[&](int i){while(parent[i]!=i){parent[i]=parent[parent[i]];i=parent[i];}return i;};
  for(int i=0;i<n;i++){
   double depth=s[i]/a[i].area;maxdepth=std::max(maxdepth,depth);maxabove=std::max(maxabove,depth-a[i].fill);
   if(depth>0){wet++;area+=a[i].area;} if(depth>=.001){wet1++;area1+=a[i].area;}
   if(depth>a[i].fill+1e-9)above++;
   if(write_cells&&y==years)cellout<<y<<'\t'<<mo+1<<'\t'<<i<<'\t'<<s[i]<<'\t'<<depth<<'\t'<<a[i].z+depth<<'\n';
  }
  for(auto &x:e)if(s[x.a]>0&&s[x.b]>0&&s[x.a]/a[x.a].area>=x.crest-a[x.a].z&&s[x.b]/a[x.b].area>=x.crest-a[x.b].z){
   int u=root(x.a),v=root(x.b);if(u!=v)parent[v]=u;if(a[x.a].plateau!=a[x.b].plateau)crosswet++;
  }
  int comps=0;for(int i=0;i<n;i++)if(s[i]>0&&root(i)==i)comps++;
  auto end=storage();o<<y<<'\t'<<mo+1<<'\t'<<(double)P<<'\t'<<(double)Q<<'\t'<<(double)ini<<'\t'<<(double)end<<'\t'<<(double)(end-ini-P+Q)<<'\t'<<maxres<<'\t'<<minv<<'\t'<<wet<<'\t'<<(double)area<<'\t'<<wet1<<'\t'<<(double)area1<<'\t'<<comps<<'\t'<<crosswet<<'\t'<<above<<'\t'<<maxdepth<<'\t'<<maxabove<<'\t'<<(double)cross<<'\t'<<(double)forward<<'\t'<<(double)reverse<<'\t'<<(double)diag<<'\n';
 }
}
