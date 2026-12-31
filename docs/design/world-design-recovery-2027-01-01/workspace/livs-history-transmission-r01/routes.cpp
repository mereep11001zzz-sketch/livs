// Deterministic coarse modern geography only; 4-neighbour within same candidate country.
#include <bits/stdc++.h>
using namespace std; const int H=1500,W=3000,N=H*W; const double R=1250,PI=acos(-1.);
template<class T> vector<T> rd(string p){vector<T> a(N);ifstream f(p,ios::binary);f.read((char*)a.data(),N*sizeof(T));if(!f)throw runtime_error(p);return a;}
struct Query{string id;int code,s,t;};
int main(int argc,char**argv){
 if(argc!=6)return 2;auto z=rd<int16_t>(argv[1]);auto owner=rd<uint16_t>(argv[2]);ifstream qf(argv[3]);ofstream res(argv[4]),paths(argv[5]);string id;int code,s,t;
 map<pair<int,int>,vector<Query>> groups;
 while(qf>>id>>code>>s>>t){if(s<0||s>=N||t<0||t>=N||owner[s]!=code||owner[t]!=code)throw runtime_error("owner");groups[{code,t}].push_back({id,code,s,t});}
 double lat[H],ew[H],ns[H];for(int y=0;y<H;y++){lat[y]=asin(1.-2.*(y+.5)/H);ew[y]=2*R*asin(cos(lat[y])*sin(PI/W));}for(int y=0;y<H-1;y++)ns[y]=R*abs(lat[y]-lat[y+1]);
 auto edge=[&](int a,int b){return a/W==b/W?ew[a/W]:ns[min(a/W,b/W)];};
 auto adjacent=[&](int i){int y=i/W,x=i%W;return array<int,4>{y*W+(x+W-1)%W,y*W+(x+1)%W,y?i-W:-1,y<H-1?i+W:-1};};
 vector<double> dist(N,INFINITY);vector<int> prev(N,-1),touched;res<<"query_id\tprofile\tstatus\tpath_cells\tdistance_km\tmax_grade\n";paths<<"query_id\tprofile\tsequence\tcell_id\n";res<<setprecision(9)<<fixed;
 for(auto &g:groups){code=g.first.first;t=g.first.second;
  for(int k=0;k<3;k++){string profile=k==0?"land_only":k==1?"grade12":"grade06";double limit=k==0?1e100:k==1?.12:.06;
   for(int i:touched){dist[i]=INFINITY;prev[i]=-1;}touched.clear();
   set<int> needed;for(auto &r:g.second)needed.insert(r.s);
   priority_queue<pair<double,int>,vector<pair<double,int>>,greater<pair<double,int>>> heap;dist[t]=0;prev[t]=t;heap.push({0,t});touched.push_back(t);
   while(!heap.empty()&&!needed.empty()){auto [d,i]=heap.top();heap.pop();if(d!=dist[i])continue;needed.erase(i);
    for(int j:adjacent(i)){if(j<0||owner[j]!=code)continue;double e=edge(i,j),gr=abs(int(z[i])-int(z[j]))/(e*1000.);if(gr>limit)continue;double nd=d+e;if(nd<dist[j]){if(!isfinite(dist[j]))touched.push_back(j);dist[j]=nd;prev[j]=i;heap.push({nd,j});}}}
   for(auto &r:g.second){if(needed.count(r.s)){res<<r.id<<"\t"<<profile<<"\tno_own_land_shape\t0\t\t\n";continue;}
    int i=r.s,n=0;double gr=0;while(true){paths<<r.id<<"\t"<<profile<<"\t"<<n++<<"\t"<<i<<"\n";if(i==t)break;int j=prev[i];if(j<0||n>N)throw runtime_error("path");gr=max(gr,abs(int(z[i])-int(z[j]))/(edge(i,j)*1000.));i=j;}
    res<<r.id<<"\t"<<profile<<"\t"<<(r.s==t?"same_reference_cell":"geometric_shape")<<"\t"<<n<<"\t"<<dist[r.s]<<"\t"<<gr<<"\n";
   }
  }
 }
}
