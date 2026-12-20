#include "renderer.hpp"
#include <algorithm>
#include <cmath>
#include <fstream>
#include <limits>
namespace livs {
namespace {
struct V3 { double x, y, z; };
struct S2 { double x, y, depth; };
struct Raster {
    Pixels pixels = Pixels(static_cast<std::size_t>(frame_width) * frame_height, 0x20313c);
    std::vector<double> depth = std::vector<double>(pixels.size(),
                                  std::numeric_limits<double>::infinity());
    static S2 project(V3 p) {
        // Fixed isometric-style camera: same replay/scene from every host.
        return {320.0 + 34.0 * (p.x - p.z),
                218.0 + 13.0 * (p.x + p.z) - 33.0 * p.y,
                -0.5 * (p.x + p.z) - p.y};
    }
    static double orient(S2 a, S2 b, double x, double y) {
        return (b.x - a.x) * (y - a.y) - (b.y - a.y) * (x - a.x);
    }
    void tri(V3 a3, V3 b3, V3 c3, std::uint32_t color) {
        const S2 a = project(a3), b = project(b3), c = project(c3);
        const double area = orient(a, b, c.x, c.y);
        if (std::abs(area) < 1e-8) return;
        const int x0 = std::max(0, static_cast<int>(std::floor(std::min({a.x, b.x, c.x}))));
        const int y0 = std::max(0, static_cast<int>(std::floor(std::min({a.y, b.y, c.y}))));
        const int x1 = std::min(frame_width - 1, static_cast<int>(std::ceil(std::max({a.x,b.x,c.x}))));
        const int y1 = std::min(frame_height - 1, static_cast<int>(std::ceil(std::max({a.y,b.y,c.y}))));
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
Pixels render(const World& world) {
    Raster r;
    for (int z=-6; z<6; ++z) for (int x=-6; x<6; ++x) {
        const std::uint32_t tone = ((x+z)%2==0) ? 0x637b65u : 0x5c715eu;
        const double X=x, Z=z;
        r.quad({X,0,Z},{X+1,0,Z},{X+1,0,Z+1},{X,0,Z+1},tone);
    }
    r.box(wall_min_x/1000.0,wall_min_z/1000.0,0.0,
          (wall_max_x-wall_min_x)/1000.0,(wall_max_z-wall_min_z)/1000.0,1.20,0xddd4ae);
    const auto draw_liv = [&](Point p,std::uint32_t color) {
        const double x=p.x/1000.0,z=p.z/1000.0;
        r.box(x-.22,z-.17,.25,.44,.34,.95,color);
        r.box(x-.17,z-.14,1.20,.34,.28,.34,0xe3ac85);
        r.box(x-.19,z-.14,0,.15,.24,.25,0x354351);
        r.box(x+.04,z-.14,0,.15,.24,.25,0x354351);
    };
    draw_liv(world.player,0x69c6c2);
    draw_liv(world.peer,0xe6a453);
    return r.pixels;
}
bool write_ppm(const Pixels& pixels, const std::string& path) {
    if (pixels.size() != static_cast<std::size_t>(frame_width) * frame_height) return false;
    std::ofstream out(path,std::ios::binary);
    out << "P6\n" << frame_width << ' ' << frame_height << "\n255\n";
    for (auto p : pixels) {
        const unsigned char rgb[]{static_cast<unsigned char>(p >> 16),
                                  static_cast<unsigned char>(p >> 8),
                                  static_cast<unsigned char>(p)};
        out.write(reinterpret_cast<const char*>(rgb),3);
    }
    out.flush();
    return static_cast<bool>(out);
}
}
