#version 330
#extension GL_ARB_separate_shader_objects : require
// Made by tools/sky/make.py from tools/sky/sky.glsl
#include <minecraft:dynamictransforms.glsl>
#include <minecraft:oit.glsl>

uniform sampler2D Sampler0;

layout(location = 0) in vec2 texCoord0;
layout(location = 1) in vec3 place;

#ifndef OIT_ALPHA_ONLY
layout(location = 0) out vec4 fragColor;
#endif

void main() {
    float near = 1.0 - smoothstep(4.0, 16.0, length(place));
    if (near <= 0.0) discard;
    vec4 color = texture(Sampler0, texCoord0);
    color.a *= near;
    if (color.a == 0.0) discard;
    #ifdef OIT_ALPHA_ONLY
    executeAlphaOnlyPhase(gl_FragCoord.z, color.a);
    #else
    color *= ColorModulator;
    #ifdef OIT_ACCUMULATE
    color = sampleColorForAccumulation(color);
    #endif
    fragColor = color;
    #endif
}
