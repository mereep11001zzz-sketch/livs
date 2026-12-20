shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// UVs are measured in metres, with the first coordinate along the grain.
// UV2.x identifies the finish. UV2.y stores fixed recess shading per corner.
varying vec3 world_position;

float hash(vec2 p) {
	vec3 v = fract(p.xyx * vec3(0.1031, 0.1030, 0.0973));
	v += dot(v, v.yzx + 33.33);
	return fract((v.x + v.y) * v.z);
}

float grain(vec2 p) {
	vec2 i = floor(p);
	vec2 t = fract(p);
	t = t * t * (3.0 - 2.0 * t);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), t.x),
			   mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), t.x), t.y);
}

void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float type = UV2.x;
	vec2 p = UV;
	float width = length(fwidth(p));
	float fine = 1.0 - smoothstep(0.003, 0.024, width);
	float light = UV2.y;
	float rough = 0.89;
	vec3 tint = COLOR.rgb;
	if (type < 1.5) {
		// Limestone and plaster share mineral mottling at different scales.
		vec2 q = p * (type < 0.5 ? 1.0 : 0.52);
		float strata = grain(q * vec2(1.8, 3.4) + vec2(3.4, 2.8));
		float patches = grain(q * 10.0 + 1.1 * strata) - 0.5;
		float pores = grain(q * 47.0) - 0.5;
		float grit = grain(q * 234.0) - 0.5;
		float mineral = clamp((strata - 0.5)*0.16 + patches*0.095 + pores*0.11 + grit*fine*0.16, -0.19, 0.18);
		light *= 1.0 + mineral * (type < 0.5 ? 1.0 : 0.58);
		tint += vec3(0.016, 0.004, -0.009)*patches;
		rough = 0.82 + pores*0.13;
		// Use a darker, cooler stone where the noon light reaches the road.
		if (world_position.y < 0.0) {
			vec2 qxz = world_position.xz;
			float edge = min(abs(abs(qxz.x)-2.7),min(abs(qxz.y + 8.7),abs(qxz.y - 10.7)));
			if (qxz.x > 2.05 && qxz.y < -3.3) {
				edge = min(abs(qxz.y + 3.3),min(abs(qxz.y + 8.7),abs(qxz.x - 14.7)));
			}
			float variation = grain(qxz*0.74)*0.10 + grain(qxz*1.74)*0.045;
			light *= 0.716 + variation - (1.0-smoothstep(0.0,0.92,edge))*0.11;
			tint *= vec3(0.975,0.994,1.026);
		}
	} else if (type < 2.5) {
		// Timber. The fine ridges follow broad knots rather than the box axes.
		float bend = 0.009 * grain(p * vec2(2.2, 9.0)) + 0.0035 * sin(p.x * 3.4 + p.y * 7.0);
		vec2 q = vec2(p.x, p.y + bend);
		float figure = grain(q * vec2(1.5, 25.0));
		float ring = sin((q.y + 0.006 * figure) * 420.0);
		float fibres = grain(q * vec2(6.0, 335.0));
		light *= 0.86 + 0.22*figure + fine*(0.055*ring + 0.17*(fibres - 0.5));
		light += (grain(q * vec2(2.2, 79.0)) - 0.5)*0.12;
		rough = 0.71 + 0.10*ring*fine;
	} else if (type < 3.5) {
		// Stretched, sewn fabric. The weave fades out at a distance.
		float threads = sin(714.0*p.y)*sin(713.0*p.x);
		light *= 0.98 + 0.07*(grain(p*13.0) - 0.5) + 0.066*fine*threads;
		rough = 0.94;
	} else if (type < 4.5) {
		// Cool lower foliage and sunlit tips.
		light *= 0.93 + 0.16*grain(world_position.xz*3.0 + world_position.y);
		rough = 0.9;
	} else if (type < 5.5) {
		rough = 0.49;
		METALLIC = 0.46;
	}
	ALBEDO = clamp(tint * light, 0.0, 1.0);
	ROUGHNESS = rough;
	SPECULAR = 0.28;
}
