#include "asset.hpp"
#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <memory>
#include <system_error>

#if defined(_MSC_VER)
#pragma warning(push, 0)
#elif defined(__GNUC__)
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wpedantic"
#endif
#define CGLTF_IMPLEMENTATION
#include "../third_party/cgltf.h"
#if defined(_MSC_VER)
#pragma warning(pop)
#elif defined(__GNUC__)
#pragma GCC diagnostic pop
#endif

namespace livs {
namespace {
Matrix4 identity() {
    Matrix4 m;
    m.values[0] = m.values[5] = m.values[10] = m.values[15] = 1.0f;
    return m;
}
bool finite(const Matrix4& m) {
    return std::all_of(m.values.begin(),m.values.end(),[](float x){return std::isfinite(x)&&std::abs(x)<100000.0f;});
}
Matrix4 multiply(const Matrix4& a, const Matrix4& b) {
    Matrix4 result;
    for (unsigned c=0;c<4;++c) for(unsigned r=0;r<4;++r)
        for(unsigned k=0;k<4;++k) result.values[4*c+r]+=a.values[4*k+r]*b.values[4*c+k];
    return result;
}
V3 point(const Matrix4& m,V3 p) {
    const auto& a=m.values;
    return {a[0]*p.x+a[4]*p.y+a[8]*p.z+a[12],
            a[1]*p.x+a[5]*p.y+a[9]*p.z+a[13],
            a[2]*p.x+a[6]*p.y+a[10]*p.z+a[14]};
}
Matrix4 rotate_local_x(double angle) {
    Matrix4 m=identity();
    const float s=static_cast<float>(std::sin(angle)), c=static_cast<float>(std::cos(angle));
    m.values[5]=c; m.values[10]=c; m.values[6]=s; m.values[9]=-s;
    return m;
}
double motion_scale(const std::string& name) {
    if(name=="Thigh.L") return .52;
    if(name=="Thigh.R") return -.52;
    if(name=="Shin.L") return -.27;
    if(name=="Shin.R") return .27;
    if(name=="UpperArm.L") return -.26;
    if(name=="UpperArm.R") return .26;
    if(name=="Forearm.L") return -.09;
    if(name=="Forearm.R") return .09;
    return 0;
}
std::uint32_t rgb(const cgltf_material* m) {
    const float fallback[4]={.42f,.56f,.53f,1.f};
    const auto* p=m&&m->has_pbr_metallic_roughness?m->pbr_metallic_roughness.base_color_factor:fallback;
    unsigned c=0;
    for(int i=0;i<3;++i){
        double linear=std::isfinite(p[i])?std::clamp(static_cast<double>(p[i]),0.0,1.0):0.0;
        double srgb=linear<=.0031308?12.92*linear:1.055*std::pow(linear,1.0/2.4)-.055;
        c=(c<<8u)|static_cast<unsigned>(std::lround(srgb*255));
    }
    return c;
}
const cgltf_accessor* attribute(const cgltf_primitive& p,cgltf_attribute_type type) {
    for (std::size_t i=0;i<p.attributes_count;++i)
        if (p.attributes[i].type==type && p.attributes[i].index==0) return p.attributes[i].data;
    return nullptr;
}
bool byte_ranges_ok(const cgltf_data& d) {
    for(std::size_t i=0;i<d.buffer_views_count;++i) {
        const auto& v=d.buffer_views[i];
        if(!v.buffer || v.offset>v.buffer->size || v.size>v.buffer->size-v.offset ||
           v.has_meshopt_compression) return false;
    }
    for(std::size_t i=0;i<d.accessors_count;++i) {
        const auto& a=d.accessors[i];
        const auto size=cgltf_calc_size(a.type,a.component_type);
        if(!a.buffer_view || a.is_sparse || !a.count || !size ||
           a.stride<size || a.offset>a.buffer_view->size) return false;
        const auto available=a.buffer_view->size-a.offset;
        if(size>available || a.count-1>(available-size)/a.stride) return false;
    }
    return true;
}
}
bool load_glb(const std::string& path,Figure& out,std::string& error) {
    error.clear();
    auto fail=[&](const char* msg){error=msg;return false;};
    std::ifstream in(path,std::ios::binary|std::ios::ate);
    const auto end=in.tellg();
    if(!in || end<20 || end>32*1024*1024) return fail("GLB size outside preview limits (20 B–32 MiB)");
    std::vector<char> bytes(static_cast<std::size_t>(end));
    in.seekg(0);
    if(!in.read(bytes.data(),static_cast<std::streamsize>(bytes.size()))) return fail("Cannot read GLB");
    cgltf_options opt{};
    opt.type=cgltf_file_type_glb;
    cgltf_data* raw=nullptr;
    if(cgltf_parse(&opt,bytes.data(),bytes.size(),&raw)!=cgltf_result_success) return fail("Not a glTF 2.0 GLB");
    const std::unique_ptr<cgltf_data,decltype(&cgltf_free)> doc(raw,cgltf_free);
    const auto& d=*doc;
    if(d.file_type!=cgltf_file_type_glb || !d.asset.version ||
       std::string(d.asset.version)!="2.0" || d.buffers_count!=1 ||
       d.buffers[0].uri || !d.bin || d.buffers[0].size>d.bin_size ||
       d.extensions_required_count || d.textures_count || d.images_count ||
       d.animations_count || d.nodes_count>256 || d.skins_count>8)
        return fail("Unsupported GLB: require embedded vertices and opaque untextured meshes; no clips or required extensions");
    if(cgltf_load_buffers(&opt,raw,nullptr)!=cgltf_result_success || !byte_ranges_ok(d) ||
       cgltf_validate(raw)!=cgltf_result_success) return fail("Invalid GLB structure or accessor range");
    const cgltf_scene* scene=d.scene?d.scene:(d.scenes_count==1?d.scenes:nullptr);
    if(!scene) return fail("GLB requires a default or sole scene");
    Figure f;
    f.nodes.resize(d.nodes_count);
    std::vector<bool> seen(d.nodes_count,false), joint_seen(d.nodes_count,false);
    for(std::size_t i=0;i<d.nodes_count;++i) {
        const auto& n=d.nodes[i];
        cgltf_node_transform_local(&n,f.nodes[i].bind.values.data());
        if(!finite(f.nodes[i].bind)) return fail("Invalid node transform");
        f.nodes[i].name=n.name?n.name:"";
        f.nodes[i].parent=n.parent?static_cast<int>(n.parent-d.nodes):-1;
        // A hand-written file with a cycle must not recurse forever.
        int steps=0;
        for(auto* p=n.parent;p;p=p->parent)
            if(++steps>static_cast<int>(d.nodes_count)) return fail("Cyclic GLB node hierarchy");
    }
    std::vector<const cgltf_node*> visit;
    for(std::size_t i=0;i<scene->nodes_count;++i) visit.push_back(scene->nodes[i]);
    std::size_t vertices=0;
    while(!visit.empty()) {
        const auto* n=visit.back(); visit.pop_back();
        const auto idx=static_cast<std::size_t>(n-d.nodes);
        if(seen[idx]) continue;
        seen[idx]=true;
        for(std::size_t i=0;i<n->children_count;++i) visit.push_back(n->children[i]);
        if(!n->mesh) continue;
        if(n->has_mesh_gpu_instancing || n->weights_count || n->mesh->weights_count)
            return fail("Instancing and morphing are outside the preview contract");
        for(std::size_t k=0;k<n->mesh->primitives_count;++k) {
            const auto& src=n->mesh->primitives[k];
            if(src.type!=cgltf_primitive_type_triangles || src.has_draco_mesh_compression ||
               src.targets_count || (src.material && src.material->alpha_mode!=cgltf_alpha_mode_opaque))
                return fail("Require opaque triangle primitives");
            const auto* pos=attribute(src,cgltf_attribute_type_position);
            const auto* joints=attribute(src,cgltf_attribute_type_joints);
            const auto* weights=attribute(src,cgltf_attribute_type_weights);
            if(!pos || pos->type!=cgltf_type_vec3 || !pos->count ||
               pos->component_type!=cgltf_component_type_r_32f || pos->count>60000-vertices ||
               ((joints!=nullptr)!=(n->skin!=nullptr)) || ((weights!=nullptr)!=(n->skin!=nullptr)))
                return fail("Invalid position or skin attributes");
            for(std::size_t a=0;a<src.attributes_count;++a)
                if((src.attributes[a].type==cgltf_attribute_type_joints ||
                    src.attributes[a].type==cgltf_attribute_type_weights) && src.attributes[a].index!=0)
                    return fail("Preview supports one set of four skin influences");
            Part dst; dst.node=idx;
            if(n->skin) {
                const auto& skin=*n->skin;
                if(skin.joints_count>64 || !skin.joints_count ||
                   joints->type!=cgltf_type_vec4 || weights->type!=cgltf_type_vec4 ||
                   joints->count!=pos->count || weights->count!=pos->count ||
                   (joints->component_type!=cgltf_component_type_r_8u &&
                    joints->component_type!=cgltf_component_type_r_16u) ||
                   (weights->component_type!=cgltf_component_type_r_32f && !weights->normalized))
                    return fail("Unsupported four-influence skin");
                const auto* bind=skin.inverse_bind_matrices;
                if(bind && (bind->type!=cgltf_type_mat4 || bind->count!=skin.joints_count ||
                            bind->component_type!=cgltf_component_type_r_32f))
                    return fail("Invalid inverse bind matrices");
                for(std::size_t j=0;j<skin.joints_count;++j) {
                    const auto node=static_cast<std::size_t>(skin.joints[j]-d.nodes);
                    Joint joint{node,identity()};
                    if(bind && !cgltf_accessor_read_float(bind,j,joint.inverse_bind.values.data(),16))
                        return fail("Could not read inverse bind matrix");
                    if(!finite(joint.inverse_bind)) return fail("Invalid joint transform");
                    dst.joints.push_back(joint);
                    if(!joint_seen[node]) {
                        joint_seen[node]=true;
                        ++f.joints;
                        if(motion_scale(f.nodes[node].name)!=0) ++f.motion_joints;
                    }
                }
            }
            for(std::size_t i=0;i<pos->count;++i) {
                float p[3]{};
                Vertex v;
                if(!cgltf_accessor_read_float(pos,i,p,3)) return fail("Could not decode vertex");
                for(float value:p) if(!std::isfinite(value)||std::abs(value)>100.f)
                    return fail("Invalid preview position");
                v.position={p[0],p[1],p[2]};
                if(n->skin) {
                    if(!cgltf_accessor_read_uint(joints,i,v.joints.data(),4) ||
                       !cgltf_accessor_read_float(weights,i,v.weights.data(),4))
                        return fail("Could not decode skin weights");
                    float sum=0;
                    for(unsigned j=0;j<4;++j) {
                        const auto w=v.weights[j];
                        if(v.joints[j]>=dst.joints.size() || !std::isfinite(w) || w<0 || w>1.001f)
                            return fail("Invalid skin influence");
                        sum+=w;
                    }
                    if(sum<.95f || sum>1.05f) return fail("Skin weights must sum to one");
                    for(auto& w:v.weights) w/=sum;
                    ++f.skin_vertices;
                }
                dst.vertices.push_back(v);
            }
            vertices+=pos->count;
            const auto count=src.indices?src.indices->count:pos->count;
            if(!count || count%3 || count/3>100000-f.triangles ||
               (src.indices && src.indices->type!=cgltf_type_scalar))
                return fail("Invalid triangle count");
            for(std::size_t i=0;i<count;i+=3) {
                Triangle t{{0,0,0},rgb(src.material)};
                for(unsigned j=0;j<3;++j) {
                    const auto index=src.indices?cgltf_accessor_read_index(src.indices,i+j):i+j;
                    if(index>=pos->count) return fail("Invalid triangle index");
                    t.corners[j]=index;
                }
                dst.triangles.push_back(t);
            }
            f.triangles+=dst.triangles.size();
            f.parts.push_back(std::move(dst));
        }
    }
    if(!f.triangles) return fail("No supported triangles in active scene");
    out=std::move(f);
    return true;
}
std::vector<std::vector<V3>> pose(const Figure& figure,double swing) {
    std::vector<Matrix4> global(figure.nodes.size());
    std::vector<bool> done(figure.nodes.size(),false);
    const auto evaluate=[&](auto&& self,std::size_t i)->const Matrix4& {
        if(done[i]) return global[i];
        const auto& n=figure.nodes[i];
        auto m=multiply(n.bind,rotate_local_x(swing*motion_scale(n.name)));
        global[i]=n.parent<0?m:multiply(self(self,static_cast<std::size_t>(n.parent)),m);
        done[i]=true;
        return global[i];
    };
    std::vector<std::vector<V3>> result;
    for(const auto& part:figure.parts) {
        auto& points=result.emplace_back();
        std::vector<Matrix4> skin;
        for(const auto& j:part.joints) skin.push_back(multiply(evaluate(evaluate,j.node),j.inverse_bind));
        for(const auto& v:part.vertices) {
            if(skin.empty()) {points.push_back(point(evaluate(evaluate,part.node),v.position));continue;}
            V3 total{};
            for(unsigned i=0;i<4;++i) if(v.weights[i]>0) {
                const auto p=point(skin[v.joints[i]],v.position);
                total.x+=p.x*v.weights[i]; total.y+=p.y*v.weights[i]; total.z+=p.z*v.weights[i];
            }
            points.push_back(total);
        }
    }
    return result;
}
}
