#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>
struct CurvePt {double z,v,a;};
struct Node{int kind,down;double sill,cap,area,tau,gap,k;std::array<double,12> m;std::vector<CurvePt> c;};
double stage(const Node& n,double v){
 if(n.kind!=1)return n.sill; // dry-bed candidate only for non-reservoir reaches
 if(v>=n.cap)return n.sill+(v-n.cap)/n.area;
 auto it=std::upper_bound(n.c.begin(),n.c.end(),v,[](double val,const CurvePt &p){return val<p.v;});
 if(it==n.c.begin())return n.c.front().z;
 --it;return it->z+(v-it->v)/it->a;
}
int main(int argc,char**argv){
 if(argc!=5&&argc!=6)return 2;std::ifstream f(argv[1]);std::ofstream o(argv[2]);int ns=std::stoi(argv[3]);bool full=std::stoi(argv[4]);bool bounded=argc==6&&std::stoi(argv[5]);
 int n;f>>n;std::vector<Node> a(n);
 for(int i=0;i<n;i++){
  auto &x=a[i];int nc;f>>x.kind>>x.down>>x.sill>>x.cap>>x.area>>x.tau>>x.gap>>x.k>>nc;
  if(x.down>=0&&(x.down<=i||x.down>=n))return 3;
  if(x.kind==0&&(x.down<0||x.tau<=0))return 4;
  if(x.kind==1&&(x.area<=0||x.k<=0||nc<=0))return 5;
  for(int j=0;j<nc;j++){CurvePt p;f>>p.z>>p.v>>p.a;x.c.push_back(p);}
  for(auto &p:x.m)f>>p;
 }
 if(!f)return 6;
 std::vector<double>s(n),in(n),oldhead(n),ae(n),b(n);double dt=86400./ns;
 for(int i=0;i<n;i++){
  if(full&&a[i].kind==1)s[i]=a[i].cap;
  if(a[i].kind==0){ae[i]=std::exp(-dt/a[i].tau);b[i]=-std::expm1(-dt/a[i].tau)*a[i].tau/dt;}
 }
 const std::array<int,12> days={31,28,31,30,31,30,31,31,30,31,30,31};
 auto storage=[&](){long double x=0;for(auto p:s)x+=p;return x;};
 auto pond=[&](){long double x=0;for(int i=0;i<n;i++)if(a[i].kind==1)x+=s[i];return x;};
 auto routevol=[&](){long double x=0;for(int i=0;i<n;i++)if(a[i].kind==0)x+=s[i];return x;};
 o<<"year\tmonth\tinput_m3\tboundary_m3\tstorage_begin_m3\tstorage_end_m3\tpond_begin_m3\tpond_end_m3\treach_end_m3\tresidual_m3\tmax_step_relative_residual\tmax_weir_equation_relative_residual\tmax_excess_head_m\tbackwater_steps\textrapolation_steps\tunresolved_expansion_m3\texpansion_events\n"<<std::setprecision(17);
 for(int y=1;y<=2;y++)for(int m=0;m<12;m++){
  long double ini=storage(),pi=pond(),P=0,Q=0,U=0;double maxres=0,maxeq=0,maxhead=0;long long bw=0,extra=0,expansion=0;
  for(int j=0;j<days[m]*ns;j++){
   long double old=storage(),p=0,q=0,u=0;
   for(int i=0;i<n;i++){in[i]=a[i].m[m]/(days[m]*ns);p+=in[i];oldhead[i]=stage(a[i],s[i]);}
   for(int i=0;i<n;i++){
    auto &x=a[i];double v=in[i],out=0;
    if(!std::isfinite(v)||v<0)return 7;
    if(x.kind==2)out=v; // designated open boundary, no actual water source claim.
    if(x.kind==0){double now=s[i]*ae[i]+v*b[i];out=s[i]+v-now;s[i]=now;}
    if(x.kind==1){
     double sum=s[i]+v, threshold=x.sill;
     if(x.down>=0)threshold=std::max(threshold,oldhead[x.down]);
     if(threshold>x.sill+1e-12)bw++;
     double possible=x.cap+(threshold-x.sill)*x.area;
     double end=sum,unresolved=0;
     if(bounded&&x.gap>=0){
      double vmax=x.cap+x.gap*x.area,hmax=std::max(0.,(vmax-possible)/x.area);
      double maxthrough=vmax+dt*x.k*hmax*std::sqrt(hmax);
      if(sum>maxthrough){unresolved=sum-maxthrough;sum=maxthrough;u+=unresolved;expansion++;}
     }
     end=sum;
     if(sum>possible){
      // Monotone equation V+dt*k*(max(0,stage(V)-threshold))^1.5 = V_old + I.
      // Above sill area is constant for the diagnostic raster plateau; stable bisection.
      double lo=possible,hi=sum;
      for(int ii=0;ii<48;ii++){double mid=lo+(hi-lo)/2;double head=std::max(0.,(mid-possible)/x.area);
       double res=mid+dt*x.k*head*std::sqrt(head)-sum;
       if(res>0)hi=mid;else lo=mid;}
      end=lo+(hi-lo)/2;
      double h=std::max(0.,(end-possible)/x.area),law=dt*x.k*h*std::sqrt(h);
      maxeq=std::max(maxeq,std::abs(end+law-sum)/std::max(1.,sum));
     }
     out=sum-end;s[i]=end;
     double head=std::max(0.,stage(x,end)-x.sill);maxhead=std::max(maxhead,head);
     if(x.gap>=0&&head>x.gap+1e-12)extra++;
    }
    if(s[i]<0||out<-1e-10*std::max(1.,v+s[i])||!std::isfinite(out))return 8;
    out=std::max(0.,out);if(x.down<0)q+=out;else in[x.down]+=out;
   }
   auto end=storage();auto residual=end-old-p+q+u;
   maxres=std::max(maxres,(double)(std::abs(residual)/std::max(1.L,p+old)));P+=p;Q+=q;U+=u;
  }
  auto end=storage();o<<y<<'\t'<<m+1<<'\t'<<(double)P<<'\t'<<(double)Q<<'\t'<<(double)ini<<'\t'<<(double)end<<'\t'<<(double)pi<<'\t'<<(double)pond()<<'\t'<<(double)routevol()<<'\t'<<(double)(end-ini-P+Q+U)<<'\t'<<maxres<<'\t'<<maxeq<<'\t'<<maxhead<<'\t'<<bw<<'\t'<<extra<<'\t'<<(double)U<<'\t'<<expansion<<'\n';
 }
}
