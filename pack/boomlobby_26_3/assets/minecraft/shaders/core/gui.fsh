#version 330
#extension GL_ARB_separate_shader_objects : require

// Can't moj_import in things used during startup, when resource packs don't exist.
// This is a copy of dynamicimports.glsl
layout(std140) uniform DynamicTransforms {
    mat4 ModelViewMat;
    mat4 TextureMat;
    vec4 ColorModulator;
    vec3 ModelOffset;
};

layout(location = 0) in vec4 vertexColor;
layout(location = 1) in vec2 boxAt;

layout(location = 0) out vec4 fragColor;

void main() {
    vec4 color = vertexColor;
    if (color.a == 0.0) {
        discard;
    }
    // BoomCity: after a click the game draws a white line around the text of a dialog, which is the whole page of our menus. Leave it out.
    // It is made of four long boxes, one pixel of the menu wide. Nothing else here is white and that thin.
    vec2 perPixel = vec2(length(vec2(dFdx(boxAt.x), dFdy(boxAt.x))), length(vec2(dFdx(boxAt.y), dFdy(boxAt.y))));
    if (color.r > 0.99 && color.g > 0.99 && color.b > 0.99 && max(perPixel.x, perPixel.y) > 100.0 * min(perPixel.x, perPixel.y)) {
        discard;
    }
    fragColor = color * ColorModulator;
}
