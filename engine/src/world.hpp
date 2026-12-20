#pragma once
#include <cstdint>
#include <string>
namespace livs {
struct Point {
    int x, z;
    bool operator==(Point b) const { return x == b.x && z == b.z; }
};
inline constexpr unsigned hz = 60;
inline constexpr unsigned errand_delay = 120;
inline constexpr int movement_step_mm = 50;
inline constexpr int world_limit_mm = 6000;
inline constexpr Point spawn_player{-2500, 0};
inline constexpr Point spawn_peer{-2000, 0};
inline constexpr Point destination{2500, 0};
inline constexpr int wall_min_x = -1600, wall_max_x = 1600;
inline constexpr int wall_min_z = 900, wall_max_z = 1050;
enum class Plan : int { idle, walking, arrived };
struct World {
    std::uint32_t tick = 0;
    Point player = spawn_player, peer = spawn_peer;
    Plan plan = Plan::idle;
    unsigned arrivals = 0;
    static constexpr unsigned peer_id = 2;
    void step(int x, int z);
    std::string save() const;
    static bool load(const std::string& input, World& out);
};
bool walkable(Point p);
bool scenario_passed();
}
