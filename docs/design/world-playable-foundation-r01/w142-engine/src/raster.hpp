#pragma once
#include "renderer.hpp"
#include <cmath>
#include <algorithm>
#include <limits>
namespace block {
using namespace livs;
struct S2 { double x, y, depth; };
struct Raster {
    Pixels pixels = Pixels(static_cast<std::size_t>(frame_width) * frame_height, 0x20313c);
    std::vector<double> depth = std::vector<double>(pixels.size(),
                                  std::numeric_limits<double>::infinity());
    double zoom=1.0;
    S2 project(V3 p) const {
        // Fixed isometric-style camera: same replay/scene from every host.
        return {320.0 + zoom * 34.0 * (p.x - p.z),
                218.0 + zoom * (13.0 * (p.x + p.z) - 33.0 * p.y),
                -0.5 * (p.x + p.z) - p.y};
    }
    static double orient(S2 a, S2 b, double x, double y) {
        return (b.x - a.x) * (y - a.y) - (b.y - a.y) * (x - a.x);
    }
    void tri(V3 a3, V3 b3, V3 c3, std::uint32_t color) {
        const S2 a = project(a3), b = project(b3), c = project(c3);
        const double area = orient(a, b, c.x, c.y);
        if (!std::isfinite(area) || std::abs(area) < 1e-8) return;

        const double xmin=std::min({a.x,b.x,c.x}), xmax=std::max({a.x,b.x,c.x});
        const double ymin=std::min({a.y,b.y,c.y}), ymax=std::max({a.y,b.y,c.y});
        if (xmax<0 || ymax<0 || xmin>=frame_width || ymin>=frame_height) return;
        const int x0=static_cast<int>(std::floor(std::max(0.0,xmin)));
        const int y0=static_cast<int>(std::floor(std::max(0.0,ymin)));
        const int x1=static_cast<int>(std::ceil(std::min(frame_width-1.0,xmax)));
        const int y1=static_cast<int>(std::ceil(std::min(frame_height-1.0,ymax)));
        for (int y = y0; y <= y1; ++y) for (int x = x0; x <= x1; ++x) {
            const double w0 = orient(b,c,x+0.5,y+0.5)/area;
            const double w1 = orient(c,a,x+0.5,y+0.5)/area;
            const double w2 = 1.0 - w0 - w1;
            if (std::min({w0,w1,w2}) < -1e-10) continue;
            const auto i = static_cast<std::size_t>(y) * frame_width + x;
            const double d = a.depth*w0 + b.depth*w1 + c.depth*w2;
            if (d < depth[i]) { depth[i]=d; pixels[i]=color; }
        }
    }
    void quad(V3 a, V3 b, V3 c, V3 d, std::uint32_t color) {
        tri(a,b,c,color); tri(a,c,d,color);
    }
    void box(double x,double z,double y,double w,double d,double h,std::uint32_t color) {
        const V3 a{x,y,z}, b{x+w,y,z}, c{x+w,y,z+d}, e{x,y,z+d};
        const V3 A{x,y+h,z}, B{x+w,y+h,z}, C{x+w,y+h,z+d}, E{x,y+h,z+d};
        const auto half = (color >> 1u) & 0x7f7f7fu;
        const auto shade = half + ((color >> 2u) & 0x3f3f3fu);
        quad(A,B,C,E,color);
        quad(a,b,B,A,shade); quad(b,c,C,B,half);
        quad(c,e,E,C,shade); quad(e,a,A,E,half);
    }
};
}
