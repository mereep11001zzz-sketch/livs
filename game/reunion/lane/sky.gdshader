shader_type sky;

float hashed(vec2 p) {
	vec3 v = fract(p.xyx * vec3(0.1031, 0.1030, 0.0973));
	v += dot(v, v.yzx + 33.33);
	return fract((v.x + v.y) * v.z);
}

float field(vec2 p) {
	vec2 i = floor(p);
	vec2 t = fract(p);
	t = t * t * (3.0 - 2.0 * t);
	return mix(mix(hashed(i), hashed(i + vec2(1,0)), t.x),
		mix(hashed(i + vec2(0,1)), hashed(i + vec2(1,1)), t.x), t.y);
}

void sky() {
	float up = max(EYEDIR.y, 0.0);
	vec3 blue = mix(vec3(0.86,0.92,0.93),vec3(0.23,0.54,0.76),pow(smoothstep(0.0,0.72,up),0.40));
	vec2 p = EYEDIR.xz / max(0.05,up + 0.06);
	float t = field(p) + 0.48*field(p*2.3) + 0.22*field(p * 6.4);
	float cloud = smoothstep(0.96,1.25,t) * smoothstep(0.025,0.22,up);
	COLOR = mix(blue, vec3(1.0,0.983,0.951),cloud*0.87);
}
