// ===== CITY MENU: 48 pictures of a turning city lie on top of each other. The ones that are not seen now are thrown away here, before they cost anything.
// tools/citymenu/menu.glsl in BoomCity-pack draws the other ones and explains the numbers. =====
#if !defined(AFFECTED_BY_FOG_AND_LIGHT) && !defined(IS_GRAYSCALE) && !defined(IS_SEE_THROUGH)
void menuCull(vec3 mark) {
    ivec3 data = ivec3(round(mark * 255.0));
    if (data.g >= 25 || textureSize(Sampler0, 0) != ivec2(256) || ivec4(round(texelFetch(Sampler0, ivec2(255), 0) * 255.0)) != ivec4(78, 29, 176, 255)) return;
    ivec3 what = ivec3(round(texelFetch(Sampler0, ivec2(254, 255), 0).rgb * 255.0));
    if (what.r != 5) return;
    float ticks = GameTime * 24000.0, turn = mod(ticks, 240.0) / 5.0 - float(what.b), age = mod(ticks - float(data.r + 240 * (data.b >> 4)), 2400.0);
    if (turn < -24.0) turn += 48.0;
    if (turn < -1.0 || turn >= 1.0 || (what.g != data.g % 5 && (what.g != data.g / 5 || (age > 6.5 && age < 2300.0)))) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
}
#endif
