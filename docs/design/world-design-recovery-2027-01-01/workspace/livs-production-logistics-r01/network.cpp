#include <bits/stdc++.h>
using namespace std; const int H=1500,W=3000,N=H*W;const double R=1250,PI=acos(-1);
struct Edge{int a=-1,b=-1,x=-1,y=-1,steps=INT_MAX,count=0; double grade=0,dist=1e100;};
vector<uint16_t> own(N);vector<int16_t> z(N);vector<uint8_t> land(N),sea(N);
vector<double> ew(H),ns(H);
vector<int> seat(256,-1),par(N,-2),dep(N,-1);
vector<string> country(256);
array<int,4> nb(int u){int y=u/W,x=u%W;return {y*W+(x+1)%W,y*W+(x+W-1)%W,y+1<H?u+W:-1,y?u-W:-1};}
double len(int u,int v){int a=u/W,b=v/W;return a==b?ew[a]:ns[min(a,b)];}
double grd(int u,int v){return abs(int(z[u])-int(z[v]))/(1000*len(u,v));}
template<class T> void load(string path,vector<T>&v){ifstream f(path,ios::binary);f.read((char*)v.data(),v.size()*sizeof(T));if(!f)throw runtime_error(path);}
bool valid(int c){return c<256&&!country[c].empty();}
vector<int> inland(int u){vector<int> r;while(u>=0){r.push_back(u);u=par[u];}reverse(r.begin(),r.end());return r;}
pair<double,double> shape(vector<int>&p){double d=0,g=0;for(int i=1;i<(int)p.size();i++){d+=len(p[i-1],p[i]);g=max(g,grd(p[i-1],p[i]));}return {d,g};}
int main(int argc,char**argv){if(argc!=5)return 2;string root=argv[1],anchors=argv[2],scope=argv[3],prefix=argv[4];
 load(root+"/own.bin",own);load(root+"/z.bin",z);load(root+"/land.bin",land);load(root+"/sea.bin",sea);
 ifstream in(anchors);int c,u;string id;while(in>>c>>id>>u){country[c]=id;seat[c]=u;}
 for(int y=0;y<H;y++){double lat=asin(1-2*(y+.5)/H);ew[y]=2*R*asin(cos(lat)*sin(PI/W));if(y+1<H)ns[y]=R*abs(lat-asin(1-2*(y+1.5)/H));}
 double gradecap=scope=="grade06"?.06:scope=="grade12"?.12:1e100;
 vector<int> reached(256,0),coastal(256,0);queue<int> work;
 for(int c=1;c<256;c++){if(!valid(c))continue;int u=seat[c];if(u<0||u>=N||!land[u]||own[u]!=c)continue;par[u]=-1;dep[u]=0;work.push(u);reached[c]++;
  while(!work.empty()){u=work.front();work.pop();for(int v:nb(u))if(v>=0&&land[v]&&own[v]==c&&dep[v]<0&&grd(u,v)<=gradecap){par[v]=u;dep[v]=dep[u]+1;work.push(v);reached[c]++;}}
 }
 map<pair<int,int>,Edge> borders;
 for(int u=0;u<N;u++)if(land[u]&&valid(own[u])){
  auto n=nb(u);for(int k:{0,2}){int v=n[k];if(v<0||!land[v]||!valid(own[v])||own[u]==own[v])continue;int a=own[u],b=own[v],aa=u,bb=v;if(a>b){swap(a,b);swap(aa,bb);}auto &e=borders[{a,b}];e.count++;
   if(dep[aa]<0||dep[bb]<0||grd(aa,bb)>gradecap)continue;int steps=dep[aa]+dep[bb]+1;if(steps<e.steps||(steps==e.steps&&tie(aa,bb)<tie(e.x,e.y))){e.a=a;e.b=b;e.x=aa;e.y=bb;e.steps=steps;e.grade=grd(aa,bb);}
  }
 }
 ofstream bf(prefix+"-borders.tsv"),pf(prefix+"-paths.tsv"),af(prefix+"-anchors.tsv");
 bf<<"country_a\tcountry_b\tcontact_faces\tpath_found\tborder_a\tborder_b\tdistance_km\tmax_grade\tpath_cells\n";
 pf<<"edge_id\tsegment\tsequence\tcell_id\n";
 af<<"country_id\tseat_reference\tseat_ok\treached_cells\taccessible_ocean_shore_cells\n";bf<<fixed<<setprecision(6);
 for(auto &[key,e]:borders){int a=key.first,b=key.second;bf<<country[a]<<'\t'<<country[b]<<'\t'<<e.count<<'\t'<<(e.x>=0);
  if(e.x<0){bf<<"\t\t\t\t\t\n";continue;}auto p=inland(e.x),q=inland(e.y);reverse(q.begin(),q.end());p.insert(p.end(),q.begin(),q.end());auto[d,g]=shape(p);bf<<'\t'<<e.x<<'\t'<<e.y<<'\t'<<d<<'\t'<<g<<'\t'<<p.size()<<'\n';string id="L-"+country[a]+"-"+country[b];for(int i=0;i<(int)p.size();i++)pf<<id<<"\tland\t"<<i<<'\t'<<p[i]<<'\n';
 }
 // multi-source nearest-neighbour search in the existing ocean mask.
 // At each coast keep source land-cell associated with the shortest sea Voronoi distance.
 // Parent chains retained, adjacency at meeting boundary gives valid water path.
 for(int u=0;u<N;u++)if(dep[u]>=0){for(int v:nb(u))if(v>=0&&sea[v]){coastal[own[u]]++;break;}}
 for(int c=1;c<256;c++)if(valid(c))af<<country[c]<<'\t'<<seat[c]<<'\t'<<(reached[c]>0)<<'\t'<<reached[c]<<'\t'<<coastal[c]<<'\n';
 for(int minDepth:{0,30}){
  auto wet=[&](int u){return u>=0&&sea[u]&&-int(z[u])>=minDepth;};
  vector<double> dist(N,1e100);vector<int> prev(N,-1),source(N,-1);vector<uint16_t> label(N,0);
  using Q=pair<double,int>;priority_queue<Q,vector<Q>,greater<Q>> heap;
  map<pair<int,int>,Edge> best;
  auto record=[&](int ua,int ub,int a,int b,double d,int sourcea=-1,int sourceb=-1){if(a==b||!a||!b)return;if(a>b){swap(a,b);swap(ua,ub);swap(sourcea,sourceb);}auto &e=best[{a,b}];if(d<e.dist-1e-10||(abs(d-e.dist)<1e-10&&tie(ua,ub)<tie(e.x,e.y))){e.a=a;e.b=b;e.x=ua;e.y=ub;e.dist=d;e.steps=(sourcea>=0&&sourceb>=0)?1:0;e.count=sourcea;e.grade=sourceb;}};
  // same-cell shared coast: retain alternative two source cells (not a crossing right)
  for(int u=0;u<N;u++)if(dep[u]>=0){for(int v:nb(u))if(wet(v)){
   int c=own[u];if(label[v]&&label[v]!=c)record(v,v,label[v],c,0,source[v],u);
   if(dist[v]>0||(dist[v]==0&&tie(c,u)<tie(label[v],source[v]))){dist[v]=0;prev[v]=-1;source[v]=u;label[v]=c;heap.push({0,v});}
  }}
  while(!heap.empty()){auto[d,u]=heap.top();heap.pop();if(d>dist[u]+1e-10)continue;for(int v:nb(u))if(wet(v)){
   double nd=d+len(u,v);if(nd<dist[v]-1e-10){dist[v]=nd;label[v]=label[u];source[v]=source[u];prev[v]=u;heap.push({nd,v});}
  }}
  // Derive meetings only after final labels (avoid stale route ownership).
  for(int u=0;u<N;u++)if(label[u]){auto n=nb(u);for(int k:{0,2}){int v=n[k];if(v>=0&&label[v]&&label[v]!=label[u])record(u,v,label[u],label[v],dist[u]+len(u,v)+dist[v]);}}
  ofstream sf(prefix+"-sea"+to_string(minDepth)+".tsv"),sp(prefix+"-sea"+to_string(minDepth)+"-paths.tsv");sf<<fixed<<setprecision(6);
  sf<<"country_a\tcountry_b\tland_a\tland_b\twater_a\twater_b\tsea_distance_km\tmin_depth_m\tland_feeder_a_km\tland_feeder_b_km\tcoast_interface_km\tsea_cells\n";
  sp<<"edge_id\tsegment\tsequence\tcell_id\n";
  for(auto &[key,e]:best){vector<int> p;int la,lb;if(e.steps==1){p={e.x};la=e.count;lb=(int)e.grade;}else{for(int u=e.x;u>=0;u=prev[u])p.push_back(u);reverse(p.begin(),p.end());for(int u=e.y;u>=0;u=prev[u])p.push_back(u);la=source[e.x];lb=source[e.y];}
   if(la<0||lb<0||own[la]!=e.a||own[lb]!=e.b||p.empty())throw runtime_error("bad endpoints");
   double dd=0;int depth=100000;for(int i=0;i<(int)p.size();i++){depth=min(depth,-int(z[p[i]]));if(i)dd+=len(p[i-1],p[i]);}
   if(abs(dd-e.dist)>1e-5||depth<minDepth)throw runtime_error("bad sea shape");
   auto a=inland(la),b=inland(lb);double fa=shape(a).first,fb=shape(b).first,inter=len(la,p.front())+len(lb,p.back());
   sf<<country[e.a]<<'\t'<<country[e.b]<<'\t'<<la<<'\t'<<lb<<'\t'<<p.front()<<'\t'<<p.back()<<'\t'<<dd<<'\t'<<depth<<'\t'<<fa<<'\t'<<fb<<'\t'<<inter<<'\t'<<p.size()<<'\n';
   string id="S"+to_string(minDepth)+"-"+country[e.a]+"-"+country[e.b];for(auto [seg,v]:vector<pair<string,vector<int>>>{{"land_a",a},{"ocean",p},{"land_b",b}})for(int i=0;i<(int)v.size();i++)sp<<id<<'\t'<<seg<<'\t'<<i<<'\t'<<v[i]<<'\n';
  }
 }
}
