// DV01 static mesh checks. World-space millimetres, float64, signed int32 indices.
// No changes to Blender data. Use through audit.py with validated, live arrays.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <limits>
#include <numeric>
#include <sstream>
#include <stdexcept>
#include <vector>

namespace {
constexpr double eps = 1e-7;
constexpr double area_min = 1e-10;
constexpr double inf = std::numeric_limits<double>::infinity();

struct V {
    double x, y, z;
    double operator[](int i) const { return i == 0 ? x : i == 1 ? y : z; }
    V operator+(V b) const { return {x+b.x, y+b.y, z+b.z}; }
    V operator-(V b) const { return {x-b.x, y-b.y, z-b.z}; }
    V operator*(double s) const { return {x*s, y*s, z*s}; }
};
V read3(const double* p) { return {p[0], p[1], p[2]}; }
double dot(V a, V b) { return a.x*b.x + a.y*b.y + a.z*b.z; }
double sq(V a) { return dot(a, a); }
V cross(V a, V b) { return {a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x}; }

struct Box {
    V lo{inf,inf,inf}, hi{-inf,-inf,-inf};
    void add(V q) {
        lo = {std::min(lo.x,q.x), std::min(lo.y,q.y), std::min(lo.z,q.z)};
        hi = {std::max(hi.x,q.x), std::max(hi.y,q.y), std::max(hi.z,q.z)};
    }
    bool meets(const Box& b) const {
        for (int i=0; i<3; ++i)
            if (lo[i] > b.hi[i]+eps || b.lo[i] > hi[i]+eps) return false;
        return true;
    }
    double d2(V q) const {
        double d = 0;
        for (int i=0; i<3; ++i) {
            double a = std::max({lo[i]-q[i], q[i]-hi[i], 0.});
            d += a*a;
        }
        return d;
    }
    bool ray(V q, V inv) const {
        double near = 0, far = inf;
        for (int i=0; i<3; ++i) {
            double a = (lo[i]-q[i])*inv[i], b = (hi[i]-q[i])*inv[i];
            near = std::max(near, std::min(a,b));
            far = std::min(far, std::max(a,b));
        }
        return far >= near;
    }
};
struct Tri {
    V p[3];
    V normal() const { return cross(p[1]-p[0],p[2]-p[0]); }
    Box box() const { Box b; for (V v:p) b.add(v); return b; }
    double dist2(V q) const {
        V n = normal();
        bool inside = true;
        double best = inf;
        for (int i=0; i<3; ++i) {
            V d = q-p[i], edge = p[(i+1)%3]-p[i];
            inside &= dot(n,cross(edge,d)) >= 0;
            double t = std::clamp(dot(d,edge)/sq(edge),0.,1.);
            best = std::min(best, sq(d-edge*t));
        }
        double h = dot(q-p[0],n);
        return inside ? h*h/sq(n) : best;
    }
    // Count positive, strictly interior hits only. Ambiguous edges force a new ray.
    int hit(V q, V dir) const {
        V u=p[1]-p[0], v=p[2]-p[0], w=q-p[0], r=cross(dir,v);
        double det=dot(u,r);
        if (std::abs(det) <= 1e-14*std::sqrt(sq(u)*sq(v))) return 0;
        double s=dot(w,r)/det;
        if (s < -1e-9 || s > 1+1e-9) return 0;
        V h=cross(w,u);
        double t=dot(dir,h)/det;
        if (t < -1e-9 || s+t > 1+1e-9 || dot(v,h)/det <= 0) return 0;
        return std::min({s,t,1-s-t}) <= 1e-9 ? -1 : 1;
    }
};

struct Range {
    double lo=inf, hi=-inf;
    void add(double x) { lo=std::min(lo,x); hi=std::max(hi,x); }
    double width(const Range& b) const { return std::min(hi,b.hi)-std::max(lo,b.lo); }
    bool spans() const { return hi > eps && lo < -eps; }
};
struct Cut : Range {
    double d[3];
    Cut(const Tri& a, V origin, V n) {
        for (int i=0; i<3; ++i) { d[i]=dot(a.p[i]-origin,n); add(d[i]); }
    }
    bool misses() const { return lo > eps || hi < -eps; }
    bool in_plane() const { return lo >= -eps && hi <= eps; }
    Range along(const Tri& a, V origin, V axis) const {
        Range r;
        for (int i=0; i<3; ++i) {
            int j=(i+1)%3;
            if (std::abs(d[i]) <= eps) r.add(dot(axis,a.p[i]-origin));
            if (d[i]*d[j] < 0) {
                V v = a.p[i] + (a.p[j]-a.p[i])*(d[i]/(d[i]-d[j]));
                r.add(dot(axis,v-origin));
            }
        }
        return r;
    }
};
enum Kind { NONE, CROSS, COPLANAR, TOUCH, DUPLICATE, KINDS };

// Project onto the six in-plane edge normals. An ordinary shared point/edge
// is legal, but positive-area overlap between incident faces is still counted.
Kind planar(const Tri& a,const Tri& b,V n,int shared) {
    bool touch=false;
    for (const Tri* t : {&a,&b}) for (int i=0; i<3; ++i) {
        V axis=cross(t->p[(i+1)%3]-t->p[i],n);
        double len=std::sqrt(sq(axis));
        if (len==0) continue;
        Range ar,br;
        for (V p:a.p) ar.add(dot(p-a.p[0],axis));
        for (V p:b.p) br.add(dot(p-a.p[0],axis));
        double w=ar.width(br);
        if (w < -eps*len) return NONE;
        touch |= w <= eps*len;
    }
    return touch ? (shared ? NONE : TOUCH) : COPLANAR;
}
Kind intersect(const Tri& a,const Tri& b,int shared) {
    if (shared==3) return DUPLICATE;
    V n=a.normal(), m=b.normal();
    n=n*(1/std::sqrt(sq(n)));
    Cut bc(b,a.p[0],n);
    if (bc.misses()) return NONE;
    if (shared==2 && !bc.in_plane()) return NONE;
    m=m*(1/std::sqrt(sq(m)));
    Cut ac(a,b.p[0],m);
    // Non-coplanar edge neighbors can intersect only along the legal edge.
    // Check both plane distances, which need not round to the same side of eps.
    if (ac.misses() || (shared==2 && !ac.in_plane())) return NONE;
    if (ac.in_plane() && bc.in_plane()) return planar(a,b,n,shared);
    V line=cross(n,m);
    if (sq(line) == 0) return NONE;
    line=line*(1/std::sqrt(sq(line)));
    double w=ac.along(a,a.p[0],line).width(bc.along(b,a.p[0],line));
    if (w < -eps || (shared && w <= eps)) return NONE;
    if (w > eps && ac.spans() && bc.spans()) return CROSS;
    // At grazing angles, treating nearly on-plane vertices as endpoints can
    // extend the projected cut. A separating axis still proves a gap. Pass
    // shared=0 so this filter removes only strictly separated projections.
    if (planar(a,b,n,0)==NONE || planar(a,b,m,0)==NONE) return NONE;
    return TOUCH;
}

struct Node : Box {
    int start=0, end=0, left=-1, right=-1;
};
struct Tree {
    int nv, nt;
    const double* coords;
    const int* index;
    std::vector<int> order;
    std::vector<Node> nodes;
    V point(int i) const { return read3(coords+3*i); }
    Tri tri(int i) const {
        const int* t=index+3*i;
        return {{point(t[0]),point(t[1]),point(t[2])}};
    }
    Tree(int v,int t,const double* xyz,const int* ids) : nv(v),nt(t),coords(xyz),index(ids) {
        std::vector<V> centers(nt);
        order.reserve(nt);
        for (int i=0; i<nt; ++i) {
            Tri t=tri(i);
            if (sq(t.normal()) <= 4*area_min*area_min) continue;
            order.push_back(i);
            centers[i]=(t.p[0]+t.p[1]+t.p[2])*(1./3.);
        }
        if (!order.empty()) {
            nodes.reserve(order.size()/2+2);
            build(centers,0,int(order.size()));
        }
    }
    int build(const std::vector<V>& c,int a,int b) {
        int id=int(nodes.size());
        nodes.emplace_back();
        Node current;
        if (b-a <= 6) {
            for (int i=a; i<b; ++i) {
                Tri t=tri(order[i]);
                for (V p:t.p) current.add(p);
            }
            current.start=a; current.end=b;
        } else {
            Box span;
            for (int i=a; i<b; ++i) span.add(c[order[i]]);
            V d=span.hi-span.lo;
            int k=d.y>d.x ? 1 : 0;
            if (d.z>d[k]) k=2;
            int mid=a+(b-a)/2;
            std::nth_element(order.begin()+a,order.begin()+mid,order.begin()+b,
                             [&](int i,int j){return c[i][k]==c[j][k] ? i<j : c[i][k]<c[j][k];});
            current.left=build(c,a,mid); current.right=build(c,mid,b);
            for (int child:{current.left,current.right}) {
                current.add(nodes[child].lo);
                current.add(nodes[child].hi);
            }
        }
        nodes[id]=current;
        return id;
    }
    void nearest(int id,V p,double& d,int& index_out) const {
        const Node& node=nodes[id];
        if (node.d2(p)>d) return;
        if (node.left>=0) {
            int l=node.left, r=node.right;
            if (nodes[l].d2(p)>nodes[r].d2(p)) std::swap(l,r);
            nearest(l,p,d,index_out); nearest(r,p,d,index_out);
        } else for (int i=node.start; i<node.end; ++i) {
            int j=order[i];
            double f=tri(j).dist2(p);
            if (f<d || (f==d && j<index_out)) { d=f; index_out=j; }
        }
    }
    int count(int id,V p,V dir,V inv) const {
        const Node& node=nodes[id];
        if (!node.ray(p,inv)) return 0;
        int hits=0;
        if (node.left>=0) {
            int a=count(node.left,p,dir,inv), b=count(node.right,p,dir,inv);
            return a<0 || b<0 ? -1 : a+b;
        }
        for (int i=node.start; i<node.end; ++i) {
            int h=tri(order[i]).hit(p,dir);
            if (h<0) return -1;
            hits+=h;
        }
        return hits;
    }
    int sign(V p) const {
        for (V d:{V{1,.323198,-.221477},V{-.186397,1,.513397},V{.117657,-.348129,1}}) {
            int hits=count(0,p,d,{1/d.x,1/d.y,1/d.z});
            if (hits>=0) return hits%2==0 ? 1 : -1;
        }
        return 0;
    }
};

struct PairLog {
    int64_t total=0;
    std::vector<std::pair<int,int>> first;
    Box extent;
    void add(int a,int b,const Box& s,const Box& t) {
        ++total;
        extent.add({std::max(s.lo.x,t.lo.x),std::max(s.lo.y,t.lo.y),std::max(s.lo.z,t.lo.z)});
        extent.add({std::min(s.hi.x,t.hi.x),std::min(s.hi.y,t.hi.y),std::min(s.hi.z,t.hi.z)});
        if (first.size()==6 && first.back()<std::make_pair(a,b)) return;
        first.emplace_back(a,b);
        std::sort(first.begin(),first.end());
        if (first.size()>6) first.pop_back();
    }
};
struct Compare {
    const Tree& a;
    const Tree& b;
    PairLog logs[KINDS]{};
    int64_t checked=0, incident=0;
    void walk(int id,int i,const Tri& tri,const Box& box) {
        const Node& node=b.nodes[id];
        if (!node.meets(box)) return;
        if (node.left>=0) {
            walk(node.left,i,tri,box); walk(node.right,i,tri,box);
            return;
        }
        for (int q=node.start; q<node.end; ++q) {
            int j=b.order[q];
            if (&a==&b && i>=j) continue;
            Tri other=b.tri(j);
            Box bounds=other.box();
            if (!box.meets(bounds)) continue;
            ++checked;
            int shared=0;
            if (&a==&b) {
                for (int x=0; x<3; ++x) for (int y=0; y<3; ++y)
                    shared+=a.index[i*3+x]==a.index[j*3+y];
                if (shared) ++incident;
            }
            Kind result=intersect(tri,other,shared);
            if (result!=NONE) logs[result].add(i,j,box,bounds);
        }
    }
    void write(std::ostream& out) {
        if (!b.nodes.empty()) for (int i:a.order) {
            Tri t=a.tri(i);
            walk(0,i,t,t.box());
        }
        const char* names[]={"none","cross","coplanar","touch","duplicate"};
        out << "{\"aabb_pairs\":" << checked << ",\"incident_pairs\":" << incident;
        for (int k=1; k<KINDS; ++k) {
            auto& log=logs[k];
            out << ",\"" << names[k] << "\":{\"pairs\":" << log.total;
            if (log.total) {
                out << ",\"sample_triangle_ids\":[";
                int n=0;
                for (auto p:log.first)
                    out << (n++ ? "," : "") << '[' << p.first << ',' << p.second << ']';
                out << "],\"aabb_overlap_extent_mm\":[";
                V lo=log.extent.lo, hi=log.extent.hi;
                out << '[' << lo.x << ',' << lo.y << ',' << lo.z << "],["
                    << hi.x << ',' << hi.y << ',' << hi.z << "]]";
            }
            out << '}';
        }
        out << '}';
    }
};

struct Groups {
    std::vector<int> p;
    explicit Groups(int n):p(n,-1){}
    int root(int i) { return p[i]<0 ? i : p[i]=root(p[i]); }
    void join(int i,int j) {
        int a=root(i), b=root(j);
        if (a==b) return;
        if (p[a]>p[b]) std::swap(a,b);
        p[a]+=p[b]; p[b]=a;
    }
    int count() const { return int(std::count_if(p.begin(),p.end(),[](int i){return i<0;})); }
};
struct Edge {
    uint64_t key; int c;
    static uint64_t id(int a,int b) {
        return uint64_t(std::min(a,b))<<32 | uint32_t(std::max(a,b));
    }
    int next() const { return c%3==2 ? c-2 : c+1; }
};
struct Examples {
    int count=0;
    std::vector<int> first;
    void add(int id) { if (++count<=6) first.push_back(id); }
    void write(std::ostream& o,const char* name) const {
        o << ",\"" << name << "\":" << count;
        if (count) {
            o << ",\"" << name << "_examples\":[";
            for (size_t i=0; i<first.size(); ++i) o << (i ? "," : "") << first[i];
            o << ']';
        }
    }
};
void topology(const Tree& t,std::ostream& out) {
    std::vector<Edge> edges;
    edges.reserve(3*t.nt);
    Groups vertices(t.nv),boundary(t.nv),faces(t.nt),corners(3*t.nt);
    std::vector<unsigned char> on_boundary(t.nv,0);
    std::vector<int> fan(t.nv,-1);
    Examples degenerate,loose,split,border,nonmanifold,winding,sharp;
    int unique=0;
    double area=0;
    for (int i=0; i<t.nt; ++i) {
        Tri tri=t.tri(i);
        double f=.5*std::sqrt(sq(tri.normal()));
        area+=f;
        if (f<=area_min) degenerate.add(i);
        for (int j=0; j<3; ++j) {
            int a=t.index[3*i+j],b=t.index[3*i+(j+1)%3];
            vertices.join(a,b);
            edges.push_back({Edge::id(a,b),3*i+j});
        }
    }
    std::sort(edges.begin(),edges.end(),[](Edge a,Edge b){
        return a.key==b.key ? a.c<b.c : a.key<b.key;
    });
    for (size_t i=0,end; i<edges.size(); i=end) {
        ++unique;
        Edge e=edges[i];
        int a=t.index[e.c],b=t.index[e.next()];
        end=i+1;
        while (end<edges.size() && edges[end].key==e.key) {
            Edge other=edges[end++];
            bool same=a==t.index[other.c];
            corners.join(e.c,same ? other.c : other.next());
            corners.join(e.next(),same ? other.next() : other.c);
            faces.join(e.c/3,other.c/3);
        }
        if (end-i==1) {
            border.add(e.c/3);
            on_boundary[a]=on_boundary[b]=1;
            boundary.join(a,b);
        } else if (end-i>2) nonmanifold.add(e.c/3);
        else {
            if (a==t.index[edges[i+1].c]) winding.add(e.c/3);
            if (dot(t.tri(e.c/3).normal(),t.tri(edges[i+1].c/3).normal())<0) sharp.add(e.c/3);
        }
    }
    for (int j=0; j<3*t.nt; ++j) {
        int& id=fan[t.index[j]];
        int group=corners.root(j);
        if (id==-1) id=group;
        if (id!=group) id=-2;
    }
    int boundary_groups=0;
    for (int i=0; i<t.nv; ++i) {
        if (fan[i]==-1) loose.add(i);
        if (fan[i]==-2) split.add(i);
        if (on_boundary[i] && boundary.root(i)==i) ++boundary_groups;
    }
    std::vector<double> volumes(t.nt);
    double volume=0;
    for (int i=0; i<t.nt; ++i) {
        Tri tri=t.tri(i);
        int root=faces.root(i);
        V origin=t.point(t.index[3*root]);
        double x=dot(tri.p[0]-origin,tri.normal())/6.;
        volumes[root]+=x;
        volume+=x;
    }
    int nonpositive=0;
    for (int i=0; i<t.nt; ++i) if (faces.p[i]<0 && volumes[i]<=0) ++nonpositive;
    out << "{\"edges\":" << unique << ",\"vertex_components\":" << vertices.count()
        << ",\"face_components\":" << faces.count() << ",\"boundary_components\":" << boundary_groups
        << ",\"euler\":" << t.nv-unique+t.nt << ",\"area_mm2\":" << area
        << ",\"signed_volume_mm3\":" << volume << ",\"nonpositive_components\":" << nonpositive;
    loose.write(out,"isolated_vertices");
    split.write(out,"split_fan_vertices");
    degenerate.write(out,"degenerate_triangles");
    border.write(out,"boundary_edges");
    nonmanifold.write(out,"edges_over_two_faces");
    winding.write(out,"winding_conflicts");
    sharp.write(out,"dihedral_over_90_deg");
    out << '}';
}
} // namespace

extern "C" {
Tree* make_tree(int nv,int nt,const double* coords,const int* index) noexcept {
    try { return new Tree(nv,nt,coords,index); } catch (...) { return nullptr; }
}
void release_tree(Tree* tree) { delete tree; }
int inspect_mesh(const Tree* a,const Tree* b,char* target,size_t capacity) noexcept {
    try {
        std::ostringstream out;
        out << std::setprecision(13);
        if (b) Compare{*a,*b}.write(out);
        else topology(*a,out);
        std::string result=out.str();
        if (result.size()>=capacity) return 1;
        std::memcpy(target,result.c_str(),result.size()+1);
        return 0;
    } catch (...) { return 2; }
}
int distances(const Tree* mesh,int n,const double* points,double* result,int* closest) {
    if (mesh->nodes.empty()) return 1;
    for (int i=0; i<n; ++i) {
        V p=read3(points+3*i);
        double d2=inf;
        int id=-1;
        mesh->nearest(0,p,d2,id);
        closest[i]=id;
        double d=std::sqrt(d2);
        int sign=(d<=eps) ? 1 : mesh->sign(p);
        result[i]=sign ? sign*d : std::numeric_limits<double>::quiet_NaN();
    }
    return 0;
}
}
