#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace livs {
struct V3 { double x = 0, y = 0, z = 0; };
struct Matrix4 { std::array<float,16> values{}; };
struct Vertex {
    V3 position;
    std::array<unsigned,4> joints{};
    std::array<float,4> weights{};
};
struct Triangle { std::array<std::size_t,3> corners; std::uint32_t color; };
struct Node { Matrix4 bind; int parent; std::string name; };
struct Joint { std::size_t node; Matrix4 inverse_bind; };
struct Part {
    std::size_t node;
    std::vector<Vertex> vertices;
    std::vector<Triangle> triangles;
    std::vector<Joint> joints;
};
struct Figure {
    std::vector<Node> nodes;
    std::vector<Part> parts;
    std::size_t skin_vertices = 0;
    std::size_t triangles = 0;
    std::size_t joints = 0;
    std::size_t motion_joints = 0;
};
bool load_glb(const std::string& path, Figure& out, std::string& error);
std::vector<std::vector<V3>> pose(const Figure& figure, double swing);
}
