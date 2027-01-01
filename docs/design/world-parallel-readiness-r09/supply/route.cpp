#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
struct Node{int down,kind;double tau;std::array<double,12> m;};
int main(int argc,char**argv){
 if(argc!=4)return 2;
 std::ifstream f(argv[1]);std::ofstream o(argv[2]);int ns=std::stoi(argv[3]);
 int n;f>>n;std::vector<Node> a(n);
 for(int i=0;i<n;i++){f>>a[i].down>>a[i].kind>>a[i].tau;for(auto &x:a[i].m)f>>x;if(a[i].kind==0 && (a[i].down<=i||a[i].down>=n||!(a[i].tau>0)))return 3;}
 if(!f)return 4; std::vector<double> s(n),in(n),aa(n),b(n);
 double dt=86400.0/ns;
 for(int i=0;i<n;i++)if(a[i].kind==0){aa[i]=std::exp(-dt/a[i].tau);b[i]=-std::expm1(-dt/a[i].tau)*a[i].tau/dt;}
 const std::array<int,12> days={31,28,31,30,31,30,31,31,30,31,30,31};
 auto storage=[&](){long double x=0;for(auto p:s)x+=p;return x;};
 o<<"year\tmonth\tinput_m3\tboundary_m3\tblocked_m3\tstorage_begin_m3\tstorage_end_m3\tresidual_m3\tmax_step_relative_residual\tmin_storage_m3\n"<<std::setprecision(17);
 for(int year=1;year<=2;year++)for(int m=0;m<12;m++){
  long double ini=storage(),P=0,Q=0,B=0;double maxres=0,minstorage=0;
  for(int j=0;j<days[m]*ns;j++){
   long double old=storage(),p=0,q=0,bk=0;
   for(int i=0;i<n;i++){in[i]=a[i].m[m]/(days[m]*ns);p+=in[i];}
   for(int i=0;i<n;i++){
    double x=in[i];if(x<0||!std::isfinite(x))return 5;
    if(a[i].kind==1){q+=x;continue;} if(a[i].kind==2){bk+=x;continue;}
    double e=s[i]*aa[i]+x*b[i],out=s[i]+x-e;
    if(e<0||out<(-1e-10*std::max(1.,x+s[i]))||!std::isfinite(e))return 6;
    minstorage=std::min(minstorage,e);
    s[i]=e;in[a[i].down]+=std::max(0.,out);
   }
   long double residual=storage()-old-p+q+bk;
   maxres=std::max(maxres,(double)(std::abs(residual)/std::max(1.L,p+old)));P+=p;Q+=q;B+=bk;
  }
  auto end=storage();o<<year<<'\t'<<m+1<<'\t'<<(double)P<<'\t'<<(double)Q<<'\t'<<(double)B<<'\t'<<(double)ini<<'\t'<<(double)end<<'\t'<<(double)(end-ini-P+Q+B)<<'\t'<<maxres<<'\t'<<minstorage<<'\n';
 }
}
