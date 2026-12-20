shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// GL Compatibility receives linear glTF vertex colors in COLOR.
uniform float response = 0.69;
uniform float surface_roughness = 0.58;
uniform float sheen = 0.27;
uniform sampler2D grain : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool fiber = false;

vec3 display_color(vec3 c) {
    return mix(12.92 * c, 1.055 * pow(max(c,vec3(0.0)), vec3(1.0/2.4)) - 0.055,
               step(vec3(0.0031308), c));
}

void fragment() {
    vec3 tint = COLOR.rgb;
    if (fiber) {
        tint *= mix(vec3(0.36), texture(grain, UV).rgb, 0.86);
    }
    ALBEDO = mix(tint, display_color(tint), OUTPUT_IS_SRGB ? response : 0.0) * vec3(0.94,0.95,0.97);
    ROUGHNESS = surface_roughness;
    SPECULAR = sheen;
}
