#include "renderer.hpp"
#include "world.hpp"
#include <algorithm>
#include <chrono>
#include <fstream>
#include <filesystem>
#include <iomanip>
#include <locale>
#include <iostream>
#include <iterator>
#include <string>
namespace {
void benchmark() {
    using Clock = std::chrono::steady_clock;
    using namespace livs;
    constexpr int warmup = 12, samples = 60, batch_ticks = 600;
    std::vector<double> world_samples, render_samples;
    world_samples.reserve(samples);
    render_samples.reserve(samples);
    std::uint64_t sink = 0;
    for (int i = -warmup; i < samples; ++i) {
        World world;
        const auto a = Clock::now();
        for (int tick = 0; tick < batch_ticks; ++tick)
            world.step((tick % 120 < 60) ? 1 : -1, (i+warmup)%3 == 0 ? -1 : 0);
        const auto b = Clock::now();
        const auto frame = render(world);
        const auto c = Clock::now();
        // Observe output without timing checksum or diagnostic I/O.
        for (const auto pixel : frame) sink += pixel;
        sink += static_cast<std::uint64_t>(world.tick);
        if (i >= 0) {
            world_samples.push_back(std::chrono::duration<double, std::micro>(b-a).count()/batch_ticks);
            render_samples.push_back(std::chrono::duration<double, std::milli>(c-b).count());
        }
    }
    auto summary = [](auto& values) {
        std::sort(values.begin(), values.end());
        auto p = [&](std::size_t n) { return values[(n*values.size()+99)/100-1]; };
        std::cout << "{\"p50\":" << p(50) << ",\"p95\":" << p(95)
                  << ",\"p99\":" << p(99) << '}';
    };
    std::cout.imbue(std::locale::classic());
    std::cout << std::fixed << std::setprecision(6)
              << "{\"workload\":\"synthetic-2-actor-cpu-preview-v1\","
              << "\"samples\":" << samples << ",\"warmup\":" << warmup
              << ",\"ticks_per_sample\":" << batch_ticks
              << ",\"width\":" << frame_width << ",\"height\":" << frame_height
              << ",\"world_us_per_tick\":";
    summary(world_samples);
    std::cout << ",\"software_render_ms_per_frame\":";
    summary(render_samples);
    std::cout << ",\"observation\":" << sink << "}\n";
}
}
int main(int argc, char** argv) {
    using namespace livs;
    if (argc == 3 && std::string(argv[1]) == "--inspect-glb") {
        Figure model;
        std::string error;
        if (!load_glb(argv[2], model, error)) {
            std::cerr << error << '\n'; return 1;
        }
        std::cout << "GLB: triangles=" << model.triangles << " joints=" << model.joints
                  << " skin_vertices=" << model.skin_vertices << " motion_joints=" << model.motion_joints << '\n';
        return 0;
    }
    if ((argc == 4 && (std::string(argv[1]) == "--play-glb" || std::string(argv[1]) == "--window-test"))
        || (argc == 5 && std::string(argv[1]) == "--render-glb")) {
        Figure a, b;
        std::string error;
        if (!load_glb(argv[2],a,error) || !load_glb(argv[3],b,error)) {
            std::cerr << error << '\n'; return 1;
        }
        if (a.motion_joints < 4 || b.motion_joints < 4 || !a.skin_vertices || !b.skin_vertices) {
            std::cerr << "Need two skinned GLBs with named limbs.\n"; return 1;
        }
        const World trial;
        const auto neutral=render(trial,&a,&b);
        if (render(trial,&a,&b,0.75,0)==neutral ||
            render(trial,&a,&b,0,-0.75)==neutral ||
            render(trial,&b,&a)==neutral) {
            std::cerr << "Expected visible pose and model identity differences.\n"; return 1;
        }
        if (argc==5) {
            World st; st.player={-900,-1200}; st.peer={900,-1200};
            if (!write_ppm(render(st,&a,&b,.72,-.72,0,0,1.8),argv[4])) return 1;
            std::cout << "LIVS Native GLB PASS | both skins visible, identities and poses differ\n";
            return 0;
        }
#ifdef _WIN32
        return play_win32(&a,&b,std::string(argv[1])=="--window-test");
#else
        std::cerr << "This preview only provides an interactive window on Windows.\n"; return 2;
#endif
    }
    if (argc == 2 && std::string(argv[1]) == "--benchmark") {
        benchmark();
        return 0;
    }
    if (argc == 2 && std::string(argv[1]) == "--self-test") {
        World initial, final;
        for (unsigned i=0; i<240; ++i) final.step(1,0);
        const auto a=render(initial), b=render(final);
        const bool ok = scenario_passed() && !a.empty() && a != b;
        std::cout << "LIVS Native " << (ok ? "PASS" : "FAIL")
                  << " | world, wall, persistent ID, save/reload, arrival once, frame diff\n";
        return ok ? 0 : 1;
    }
    if (argc == 3 && std::string(argv[1]) == "--render") {
        World w;
        for (unsigned i=0; i<140; ++i) w.step(1,0);
        return write_ppm(render(w),argv[2]) ? 0 : 1;
    }
    if (argc == 3 && std::string(argv[1]) == "--save-roundtrip") {
        // Explicit caller-supplied throwaway path; never use a Reunion profile.
        World original, resumed;
        for (unsigned i=0; i<160; ++i) original.step(0,-1);
        if (std::ifstream(argv[2],std::ios::binary)) {
            std::cerr << "Refusing to overwrite an existing file.\n"; return 1;
        }
        {
            std::ofstream out(argv[2],std::ios::binary);
            out << original.save(); out.flush();
            if (!out) return 1;
        }
        std::ifstream in(argv[2],std::ios::binary);
        const std::string bytes{std::istreambuf_iterator<char>(in),{}};
        if (!in || !World::load(bytes,resumed) || resumed.save()!=original.save()) return 1;
        for (unsigned i=0; i<180; ++i) { original.step(0,1); resumed.step(0,1); }
        const bool ok=resumed.save()==original.save() && resumed.arrivals==1;
        std::cout << "LIVS Native disk save " << (ok ? "PASS" : "FAIL") << '\n';
        return ok ? 0 : 1;
    }
#ifdef _WIN32
    if (argc == 1) {
        const auto dir=std::filesystem::absolute(argv[0]).parent_path();
        const auto a_path=dir/"fixtures"/"NativeSyntheticM-M01.glb";
        const auto b_path=dir/"fixtures"/"NativeSyntheticF-F01.glb";
        Figure a,b;
        std::string error;
        if (std::filesystem::exists(a_path) || std::filesystem::exists(b_path)) {
            if (!load_glb(a_path.string(),a,error) || !load_glb(b_path.string(),b,error)) {
                std::cerr << error << '\n'; return 1;
            }
            return play_win32(&a,&b);
        }
        return play_win32();
    }
#endif
    std::cout << "LIVS Native preview\n  --self-test\n  --benchmark\n  --render <preview.ppm>\n"
                 "  --save-roundtrip <new-scratch-file>\n"
                 "  --inspect-glb <asset.glb>\n  --render-glb <a.glb> <b.glb> <out.ppm>\n"
#ifdef _WIN32
                 "  --play-glb <a.glb> <b.glb> or no args: Win32 preview; 1/2 select, WASD/arrow keys move.\n"
#endif
        ;
    return argc == 1 || (argc == 2 && std::string(argv[1]) == "--help") ? 0 : 2;
}
