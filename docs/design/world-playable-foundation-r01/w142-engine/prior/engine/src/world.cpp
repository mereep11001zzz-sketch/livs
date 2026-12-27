#include "world.hpp"
#include <algorithm>
#include <limits>
#include <locale>
#include <sstream>
namespace livs {
bool walkable(Point p) {
    if (p.x < -world_limit_mm || p.x > world_limit_mm ||
        p.z < -world_limit_mm || p.z > world_limit_mm) return false;
    return !(p.x >= wall_min_x && p.x <= wall_max_x &&
             p.z >= wall_min_z && p.z <= wall_max_z);
}
static int sign(int n) { return (n > 0) - (n < 0); }
static void move_on_floor(Point& p, int x, int z) {
    // This is point contact for the preview, not full character collision.
    const Point px{p.x + x, p.z};
    if (walkable(px)) p = px;
    const Point pz{p.x, p.z + z};
    if (walkable(pz)) p = pz;
}
void World::step(int x, int z) {
    if (tick == std::numeric_limits<std::uint32_t>::max()) return;
    ++tick;
    const int sx = sign(x), sz = sign(z);
    const int movement = sx && sz ? 35 : movement_step_mm;
    move_on_floor(player, movement * sx, movement * sz);
    if (tick >= errand_delay && plan == Plan::idle) plan = Plan::walking;
    if (plan == Plan::walking) {
        move_on_floor(peer, movement_step_mm, 0);
        if (peer == destination) {
            plan = Plan::arrived;
            ++arrivals;
        }
    }
}
std::string World::save() const {
    std::ostringstream out;
    out.imbue(std::locale::classic());
    out << "LIVS-NATIVE 1\n" << tick << ' ' << player.x << ' ' << player.z << ' '
        << peer_id << ' ' << peer.x << ' ' << peer.z << ' '
        << static_cast<int>(plan) << ' ' << arrivals << '\n';
    return out.str();
}
bool World::load(const std::string& input, World& out) {
    std::istringstream it(input);
    it.imbue(std::locale::classic());
    World next;
    std::string magic, rest;
    int version = 0, state = -1;
    unsigned id = 0;
    if (!(it >> magic >> version >> next.tick >> next.player.x >> next.player.z
             >> id >> next.peer.x >> next.peer.z >> state >> next.arrivals)
        || magic != "LIVS-NATIVE" || version != 1 || id != peer_id ||
        state < 0 || state > 2 || (it >> rest) || !walkable(next.player)) return false;
    const unsigned travel = static_cast<unsigned>(destination.x - spawn_peer.x) /
                            static_cast<unsigned>(movement_step_mm);
    const unsigned elapsed = next.tick < errand_delay ? 0u :
                             std::min(travel, next.tick - errand_delay + 1u);
    const auto want_plan = elapsed == 0 ? Plan::idle :
                           (elapsed == travel ? Plan::arrived : Plan::walking);
    if (state != static_cast<int>(want_plan) ||
        next.arrivals != (want_plan == Plan::arrived ? 1u : 0u) ||
        !(next.peer == Point{spawn_peer.x + static_cast<int>(elapsed) * movement_step_mm,
                            spawn_peer.z})) return false;
    next.plan = want_plan;
    out = next;
    return true;
}
bool scenario_passed() {
    World base;
    // The player walks to the north edge and remains outside the peer's area.
    for (unsigned i = 0; i < 160; ++i) base.step(0, -1);
    if (base.peer == spawn_peer || base.arrivals != 0 || base.player.z != -world_limit_mm)
        return false;
    World restored;
    if (!World::load(base.save(), restored) || restored.save() != base.save()) return false;
    for (unsigned i = 0; i < 180; ++i) { base.step(0, 1); restored.step(0, 1); }
    if (restored.save() != base.save() || restored.arrivals != 1 ||
        !(restored.peer == destination)) return false;
    World wall;
    for (unsigned i = 0; i < 50; ++i) wall.step(1, 0);
    for (unsigned i = 0; i < 40; ++i) wall.step(0, 1);
    if (!(wall.player == Point{0, 850})) return false;
    const std::string before = restored.save();
    return !World::load(before + "garbage", restored) && restored.save() == before;
}
}
