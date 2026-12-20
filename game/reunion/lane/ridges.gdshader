shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;

varying vec3 ridge_pos;
varying vec3 normal_world;

float hash(vec2 p) {
	vec3 v = fract(p.xyx * vec3(0.1031, 0.1030, 0.0973));
	v += dot(v, v.yzx + 33.33);
	return fract((v.x + v.y) * v.z);
}

float texture_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 t = fract(p);
	t = t * t * (3.0 - 2.0 * t);
	return mix(mix(hash(i), hash(i + vec2(1,0)), t.x),
		mix(hash(i + vec2(0,1)), hash(i + vec2(1,1)), t.x), t.y);
}

void vertex() {
	ridge_pos = VERTEX;
	normal_world = NORMAL;
}

void fragment() {
	float hill = UV.x;
	float mottling = texture_noise(ridge_pos.xz*0.19) + texture_noise(ridge_pos.xz*0.71)*0.38;
	float fine = texture_noise(ridge_pos.xz*2.3);
	float sun = dot(normal_world, normalize(vec3(-0.7,0.75,0.62)));
	vec3 soil = COLOR.rgb + vec3(0.084,0.050,-0.023)*mottling*(hill/2.0);
	float light = (0.865 + 0.156*sun + 0.057*mottling + 0.038*fine);
	float haze = 0.38 - 0.117*hill + (0.14 - 0.087*hill) * smoothstep(-3.0,8.0,ridge_pos.y);
	ALBEDO = mix(soil*light,vec3(0.79,0.86,0.87),haze);
}
