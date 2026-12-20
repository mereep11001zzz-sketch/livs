#pragma once
#include "world.hpp"
#include <cstdint>
#include <string>
#include <vector>
namespace livs {
inline constexpr int frame_width = 640, frame_height = 400;
using Pixels = std::vector<std::uint32_t>;
Pixels render(const World& world);
bool write_ppm(const Pixels& pixels, const std::string& path);
#ifdef _WIN32
int play_win32();
#endif
}
