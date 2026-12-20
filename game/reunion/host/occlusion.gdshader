shader_type spatial;
render_mode unshaded, depth_draw_never, cull_disabled;

// A broad ambient occlusion footprint also works in areas with no direct sun.
void fragment() {
	vec2 q = (UV-vec2(0.5))*2.0;
	float m = max(0.0, 1.0-dot(q,q));
	ALBEDO = vec3(0.044,0.025,0.014);
	ALPHA = 0.18*m*m*m;
}
