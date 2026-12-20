#include "renderer.hpp"
#include "world.hpp"
#include <fstream>
#include <iostream>
#include <iterator>
#include <string>
int main(int argc, char** argv) {
    using namespace livs;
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
    std::cout << "LIVS Native preview\n  --self-test\n  --render <preview.ppm>\n"
                 "  --save-roundtrip <new-scratch-file>\n"
#ifdef _WIN32
                 "  no args: Win32 preview; WASD/arrow keys move, Esc exits.\n"
#endif
        ;
    return argc == 1 || (argc == 2 && std::string(argv[1]) == "--help") ? 0 : 2;
}
