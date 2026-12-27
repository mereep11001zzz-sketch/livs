#pragma once
#include "world.hpp"
#include "asset.hpp"
#include <cstdint>
#include <string>
#include <vector>
namespace livs {
inline constexpr int frame_width = 640, frame_height = 400;
using Pixels = std::vector<std::uint32_t>;
Pixels render(const World& world,
              const Figure* model_player = nullptr, const Figure* model_peer = nullptr,
              double player_swing = 0.0, double peer_swing = 0.0,
              double player_yaw = 0.0, double peer_yaw = 0.0, double zoom = 1.0);
bool write_ppm(const Pixels& pixels, const std::string& path);
#ifdef _WIN32
int play_win32(const Figure* model_player = nullptr, const Figure* model_peer = nullptr, bool automatic = false);
#endif
}
