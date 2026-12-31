#version 330
// Made by tools/sky/make.py from tools/sky/sky.glsl
#moj_import <minecraft:dynamictransforms.glsl>

uniform sampler2D Sampler0;

in vec2 texCoord0;
in vec3 place;

out vec4 fragColor;

void main() {
    float near = 1.0 - smoothstep(4.0, 16.0, length(place));
    if (near <= 0.0) discard;
    vec4 color = texture(Sampler0, texCoord0);
    color.a *= near;
    if (color.a == 0.0) discard;
    fragColor = color * ColorModulator;
}
