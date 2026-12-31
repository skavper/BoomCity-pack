#version 330
#extension GL_ARB_separate_shader_objects : require

#include <minecraft:fog.glsl>
#include <minecraft:globals.glsl>
#include <minecraft:dynamictransforms.glsl>
#include <minecraft:projection.glsl>

layout(location = 0) in vec3 Position;
layout(location = 1) in vec4 Color;
layout(location = 2) in vec3 Normal;
layout(location = 3) in float LineWidth;

layout(location = 0) out float sphericalVertexDistance;
layout(location = 1) out float cylindricalVertexDistance;
layout(location = 2) out vec4 vertexColor;

const float VIEW_SHRINK = 1.0 - (1.0 / 256.0);
const mat4 VIEW_SCALE = mat4(
    VIEW_SHRINK, 0.0, 0.0, 0.0,
    0.0, VIEW_SHRINK, 0.0, 0.0,
    0.0, 0.0, VIEW_SHRINK, 0.0,
    0.0, 0.0, 0.0, 1.0
);

void main() {
    vec4 linePosStart = ProjMat * VIEW_SCALE * ModelViewMat * vec4(Position, 1.0);
    vec4 linePosEnd = ProjMat * VIEW_SCALE * ModelViewMat * vec4(Position + Normal, 1.0);

    vec3 ndc1 = linePosStart.xyz / linePosStart.w;
    vec3 ndc2 = linePosEnd.xyz / linePosEnd.w;

    vec2 lineScreenDirection = normalize((ndc2.xy - ndc1.xy) * ScreenSize);
    vec2 lineOffset = vec2(-lineScreenDirection.y, lineScreenDirection.x) * LineWidth / ScreenSize;

    if (lineOffset.x < 0.0) {
        lineOffset *= -1.0;
    }

    if (gl_VertexIndex % 2 == 0) {
        gl_Position = vec4((ndc1 + vec3(lineOffset, 0.0)) * linePosStart.w, linePosStart.w);
    } else {
        gl_Position = vec4((ndc1 - vec3(lineOffset, 0.0)) * linePosStart.w, linePosStart.w);
    }

    sphericalVertexDistance = fog_spherical_distance(Position);
    cylindricalVertexDistance = fog_cylindrical_distance(Position);
    vertexColor = Color;

    // BoomJet: outlines of the unseen blocks around the pilot's eye, see Grip in the plugin. The jet is fast, so the outlined
    // block can be up to two blocks behind. Someone who stands or sneaks on a block or slab keeps every outline but that of
    // the block the eye is in: their eye is always at one of these four heights in its block.
    // Both ends of an edge must agree, or the edge is pulled across the screen from the end that stays. So each end looks at the other one
    // too: a whole block further. For smaller blocks they may not agree, so the line becomes see-through and never moves.
    vec3 corner = Position - CameraOffset;
    vec3 other = corner + Normal * (gl_VertexIndex % 4 < 2 ? 1.0 : -1.0);
    vec4 stand = abs(vec4(fract(-CameraOffset.y)) - vec4(0.62, 0.27, 0.12, 0.77));
    float reach = min(min(stand.x, stand.y), min(stand.z, stand.w)) < 0.003 ? 0.02 : 2.02;
    bool near = all(greaterThan(corner, vec3(-reach))) && all(lessThan(corner, vec3(1.0 + reach)));
    near = near || (all(greaterThan(other, vec3(-reach))) && all(lessThan(other, vec3(1.0 + reach))));
    if (near && dot(Color.rgb, vec3(1.0)) < 0.01 && Color.a < 0.9) vertexColor.a = 0.0;
}
