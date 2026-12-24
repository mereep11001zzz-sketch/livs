// Oriented normals and visible differential bending. CPU only. Units are millimetres.
// No mesh modification, raster inversion, background completion or normals from colour.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace {
struct V {double x=0,y=0,z=0;};
V operator+(V a,V b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
V operator-(V a,V b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
V operator*(V a,double w){return {a.x*w,a.y*w,a.z*w};}
double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
V unit(V a){double length=std::sqrt(dot(a,a));return length>1.e-16?a*(1./length):V{};}
V read(const double *p){return {p[0],p[1],p[2]};}
void write(double *p,V a){p[0]=a.x;p[1]=a.y;p[2]=a.z;}
}

extern "C" int vertex_normals(int nv,const double *v,int nf,const int *f,double *out) {
    // Accumulate outward area vectors in the Blender evaluation's original winding.
    for(int i=0;i<nf;i++){
        const int *t=f+3*i;
        for(int j=0;j<3;j++) if(t[j]<0||t[j]>=nv)return 1;
        V a=read(v+3*t[0]),b=read(v+3*t[1]),c=read(v+3*t[2]);
        V n=cross(b-a,c-a);
        for(int j=0;j<3;j++) {
            double *q=out+3*t[j];write(q,read(q)+n);
        }
    }
    for(int i=0;i<nv;i++)write(out+3*i,unit(read(out+3*i)));
    return 0;
}

extern "C" int project_triangles(int nv,const double *v,const double *normals,int nf,const int *f,
        const double *cam,int n,int id,double *pixels) {
    // Camera: origin of orthographic measurement plane, U/V/W, width, eye distance, clip interval.
    const V o=read(cam),u=read(cam+3),h=read(cam+6),w=read(cam+9);
    auto local=[&](V a){return V{dot(u,a),dot(h,a),dot(w,a)};};
    const double scale=n/cam[12],center=(n-1)*.5;
    std::vector<V> p(nv);
    for(int i=0;i<nv;i++) {
        V q=local(read(v+3*i)-o);
        p[i]=V{center+q.x*scale,center-q.y*scale,cam[13]-q.z};
    }
    for(int k=0;k<nf;k++) {
        const int *t=f+3*k;
        for(int j=0;j<3;j++)if(t[j]<0||t[j]>=nv)return 1;
        V a=p[t[0]],b=p[t[1]],c=p[t[2]];
        if(std::max({a.x,b.x,c.x})<0||std::min({a.x,b.x,c.x})>n-1||
           std::max({a.y,b.y,c.y})<0||std::min({a.y,b.y,c.y})>n-1)continue;
        if(std::max({a.z,b.z,c.z})<cam[14]||std::min({a.z,b.z,c.z})>cam[15])continue;
        V d=b-a,e=c-a;
        const double det=d.x*e.y-e.x*d.y;
        if(std::abs(det)<1.e-13)continue;
        const int x0=std::max(0,(int)std::ceil(std::min({a.x,b.x,c.x})));
        const int x1=std::min(n-1,(int)std::floor(std::max({a.x,b.x,c.x})));
        const int y0=std::max(0,(int)std::ceil(std::min({a.y,b.y,c.y})));
        const int y1=std::min(n-1,(int)std::floor(std::max({a.y,b.y,c.y})));
        for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++) {
            double i=((x-a.x)*e.y-(y-a.y)*e.x)/det;
            double j=((y-a.y)*d.x-(x-a.x)*d.y)/det;
            if(i< -1.e-10||j< -1.e-10||i+j>1.+1.e-10)continue;
            double z=a.z+i*d.z+j*e.z;
            if(z<cam[14]||z>cam[15])continue;
            double *q=pixels+5*(y*n+x);
            if(q[0]>0 && z>=q[1])continue;
            q[0]=id;q[1]=z;
            V m=read(normals+3*t[0])*(1-i-j)+read(normals+3*t[1])*i+read(normals+3*t[2])*j;
            write(q+2,unit(local(m)));
        }
    }
    return 0;
}

extern "C" void bend(int n,const double *pixels,double mpp,int stride,double *out) {
    // Estimate H = 1/2 trace(I^-1 II) with signed II = dP . dN; convex exterior positive.
    // Two centred differences over a finite window, not an intrinsic vertex curvature.
    for(int y=stride;y<n-stride;y++)for(int x=stride;x<n-stride;x++) {
        const double *p=pixels+5*(y*n+x);
        if(p[0]==0||p[4]<.36)continue;
        const int sx=5*stride,sy=5*stride*n;
        const double r=mpp*stride;
        // Discontinuities, occlusion, different objects or an edge-on neighbour are left blank.
        bool keep=true;
        for(int inc:{-5,5,-5*n,5*n}){
            for(int j=1;j<=stride;j++){
                const double *z=p+inc*j;
                if(z[0]!=p[0]||z[4]<.22||std::abs(z[1]-(z-inc)[1])>3.5*mpp||
                    dot(read(p+2),read(z+2))<.5){keep=false;break;}
            }
            if(!keep)break;
        }
        if(!keep)continue;
        V a={2*r,0,p[1-sx]-p[1+sx]},b={0,2*r,p[1+sy]-p[1-sy]};
        V na=read(p+sx+2)-read(p-sx+2),nb=read(p-sy+2)-read(p+sy+2);
        double E=dot(a,a),F=dot(a,b),G=dot(b,b);
        double e=dot(a,na),f=.5*(dot(a,nb)+dot(b,na)),g=dot(b,nb);
        out[y*n+x]=.5*(e*G-2*f*F+g*E)/(E*G-F*F);
    }
}
