#include <bits/stdc++.h>
using namespace std;
const int H=1500,W=3000,N=H*W,INF=1000000000;const double R=1250000;
vector<int16_t>D,T,Lower,Upper; unordered_map<uint64_t,int> road;vector<uint8_t>L,A;
vector<array<int,8>> budgetrow(H);
const int dr[8]={0,0,1,-1,1,1,-1,-1};const int dc[8]={1,-1,0,0,1,-1,1,-1};
int nbr(int i,int k){int r=i/W,c=i%W,rr=r+dr[k],cc=(c+dc[k]+W)%W;if(rr<0||rr>=H)return -1;int j=rr*W+cc;if(!L[j])return -1;if(dr[k]&&dc[k]&&(!L[rr*W+c]||!L[r*W+cc]))return -1;return j;}
int edge(int i,int j,int k){auto it=road.find(uint64_t(min(i,j))*N+max(i,j));if(it!=road.end())return it->second;return max(abs(int(D[i])-int(D[j])),budgetrow[i/W][k]);}
template<class X> vector<X> load(string p){ifstream f(p,ios::binary);if(!f)throw runtime_error(p);vector<X>a(N);f.read((char*)a.data(),N*sizeof(X));if(f.gcount()!=N*sizeof(X))throw runtime_error("bad length "+p);return a;}
template<class X>void save(string p,const vector<X>&a){ofstream f(p,ios::binary);f.write((char*)a.data(),N*sizeof(X));}
vector<int> envelope(int sign,bool anchors){
 vector<int> a(N,INF);vector<pair<int,int>>init;init.reserve(N);
 for(int i=0;i<N;i++)if(L[i]){a[i]=sign*(anchors?(sign>0?int(Upper[i]):int(Lower[i])):int(T[i]));init.push_back({a[i],i});}
 priority_queue<pair<int,int>,vector<pair<int,int>>,greater<pair<int,int>>> q(greater<pair<int,int>>(),move(init));
 while(!q.empty()){auto [v,i]=q.top();q.pop();if(v!=a[i])continue;for(int k=0;k<8;k++){int j=nbr(i,k);if(j<0)continue;int u=v+edge(i,j,k);if(u<a[j]){a[j]=u;q.push({u,j});}}}
 return a;
}
int main(int argc,char**argv){
 if(argc!=2)return 2;string p=argv[1];D=load<int16_t>(p+"/D.bin");T=load<int16_t>(p+"/target.bin");L=load<uint8_t>(p+"/land.bin");A=load<uint8_t>(p+"/anchor.bin");
 Lower=load<int16_t>(p+"/lower.bin");Upper=load<int16_t>(p+"/upper.bin");
 ifstream af(p+"/road_a.bin",ios::binary),bf(p+"/road_b.bin",ios::binary),cf(p+"/road_cap.bin",ios::binary);
 int32_t ai,bi;int16_t ci;while(af.read((char*)&ai,4)){bf.read((char*)&bi,4);cf.read((char*)&ci,2);road[uint64_t(ai)*N+bi]=ci;}
 for(int r=0;r<H;r++){double lat=asin(1.-2.*(r+.5)/H);for(int k=0;k<8;k++){int rr=r+dr[k];if(rr<0||rr>=H){budgetrow[r][k]=0;continue;}double lt=asin(1.-2.*(rr+.5)/H),dl=dc[k]*2*M_PI/W;double c=sin(lat)*sin(lt)+cos(lat)*cos(lt)*cos(dl);double d=R*acos(clamp(c,-1.,1.));budgetrow[r][k]=floor(.25*d+1e-8);}}
 auto up=envelope(1,false);cerr<<"target upper done\n";auto dn=envelope(-1,false);cerr<<"target lower done\n";auto au=envelope(1,true);cerr<<"anchor upper done\n";auto ad=envelope(-1,true);cerr<<"anchor lower done\n";
 vector<int16_t>F=D;long long changed=0,violations=0,anchorbad=0,edgeN=0,above25=0,above25D=0,worse=0;int maxdiff=0;
 for(int i=0;i<N;i++)if(L[i]){int x=(up[i]-dn[i])/2;int lo=max(1,-ad[i]),hi=min(8500,au[i]);if(lo>hi){cerr<<"infeasible "<<i<<" "<<lo<<" "<<hi<<"\n";return 3;}x=clamp(x,lo,hi);F[i]=x;changed+=(F[i]!=D[i]);anchorbad+=(A[i]&&F[i]!=D[i]);}
 for(int i=0;i<N;i++)if(L[i])for(int k=0;k<8;k++){int j=nbr(i,k);if(j<i||j<0)continue;edgeN++;int a=abs(int(F[i])-int(F[j])),b=abs(int(D[i])-int(D[j]));int m=budgetrow[i/W][k];violations+=(a>edge(i,j,k));above25+=(a>m);above25D+=(b>m);worse+=(a>m&&a>b);maxdiff=max(maxdiff,a);}
 save(p+"/K.bin",F);
 cout<<"{\"changed\":"<<changed<<",\"edges\":"<<edgeN<<",\"slope_budget_violations\":"<<violations<<",\"anchor_violations\":"<<anchorbad<<",\"D_edges_above25_integer_budget\":"<<above25D<<",\"F_edges_above25_integer_budget\":"<<above25<<",\"worsened_above25\":"<<worse<<"}\n";
 return (violations||anchorbad||worse)?4:0;
}
