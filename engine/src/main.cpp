#include "renderer.hpp"
#include "world.hpp"
#include <algorithm>
#include <chrono>
#include <fstream>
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
    if (argc == 1) return play_win32();
#endif
    std::cout << "LIVS Native preview\n  --self-test\n  --benchmark\n  --render <preview.ppm>\n"
                 "  --save-roundtrip <new-scratch-file>\n"
#ifdef _WIN32
                 "  no args: Win32 preview; WASD/arrow keys move, Esc exits.\n"
#endif
        ;
    return argc == 1 || (argc == 2 && std::string(argv[1]) == "--help") ? 0 : 2;
}
