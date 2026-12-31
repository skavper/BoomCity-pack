#version 330

#moj_import <minecraft:fog.glsl>
#moj_import <minecraft:dynamictransforms.glsl>

in float sphericalVertexDistance;
in float cylindricalVertexDistance;
in vec4 vertexColor;

out vec4 fragColor;

void main() {
    // BoomJet: rendertype_lines.vsh makes the outlines near the pilot see-through. A see-through line still counts for the depth, and
    // whatever the game draws after it gets a cut there: a clean gap through the jet and the clouds. So such a line is not drawn at all.
    if (vertexColor.a < 0.02) discard;
    vec4 color = vertexColor * ColorModulator;
    fragColor = apply_fog(color, sphericalVertexDistance, cylindricalVertexDistance, FogEnvironmentalStart, FogEnvironmentalEnd, FogRenderDistanceStart, FogRenderDistanceEnd, FogColor);
}
