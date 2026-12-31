#version 330
// Made by tools/sky/make.py from tools/sky/sky.glsl
#moj_import <minecraft:dynamictransforms.glsl>
#moj_import <minecraft:projection.glsl>

in vec3 Position;
in vec2 UV0;

out vec2 texCoord0;
out vec3 place;

void main() {
    place = Position + ModelOffset;
    gl_Position = ProjMat * ModelViewMat * vec4(place, 1.0);
    texCoord0 = (TextureMat * vec4(UV0, 0.0, 1.0)).xy;
}
