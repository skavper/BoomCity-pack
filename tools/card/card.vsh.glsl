// ===== CARD: "WELL DONE!", when the building of the objective is gone. Card.java of BoomVoxels sends it once, tools/card in BoomCity-pack makes it =====
// side 20 = the picture, card.fsh.glsl draws it.  21 and 22 = a letter of the name or the money, 1 and 2 times as big
// red = start, world game time modulo 240.  Picture: green = which one.  Letter: green = which one * 64 + ticks later, blue = its colour + 8 * (1 + pixels to the right) + 32 * (1 + pixels lower)
const float CARD_TICKS = 72.0, CARD_OUT = 8.0;      // how long all of it is there, and how long it takes to go
const vec2 CARD_HALF = vec2(170.0, 92.0);           // the picture reaches this far from its middle
const vec2 CARD_ROWS[3] = vec2[3](vec2(25.0, 40.0), vec2(42.0, 56.0), vec2(28.0, 44.0));   // how far under the middle the name and the money are
const vec3 CARD_LOOK[5] = vec3[5](vec3(0.06, 0.03, 0.03), vec3(1.0), vec3(1.0, 0.82, 0.29), vec3(0.61, 0.91, 0.42), vec3(1.0, 0.62, 0.30));

void card(int side, inout vec3 pos, inout vec2 uv, inout vec4 color) {
    vec2 window = 2.0 / abs(vec2(ProjMat[0][0], ProjMat[1][1])), corner = step(0.5, fract(UV0 * 256.0));
    float scale = floor(ScreenSize.y / window.y + 0.5), half1 = floor(window.x * 0.5 + 0.01);
    vec2 middle = vec2(half1, floor(max(window.y * 0.34, 118.0)));
    ivec3 c = ivec3(round(color.rgb * 255.0));
    float age = mod(GameTime * 24000.0 - float(c.r), 240.0);
    if (age > 200.0) age = 0.0;                     // the clock of the player is a little behind
    if (side == 20) {
        uv = (corner * 2.0 - 1.0) * CARD_HALF;
        pos.xy = middle + uv;
        color = vec4(age, float(c.g), scale, 22.0);
        if (age > CARD_TICKS) pos.x -= 100000.0;
        return;
    }
    float k = side == 22 ? 2.0 : 1.0, t = age - float(c.g & 63), left = pos.x - corner.x * 8.0 * k;
    vec2 at = vec2(left + 3.0 * k, middle.y + CARD_ROWS[clamp(c.g >> 6, 0, 2)][side - 21]), off = vec2(corner.x * 8.0 * k - 3.0 * k, (corner.y - 0.5) * 8.0 * k);
    float p = clamp(t / 6.0, 0.0, 1.0), q = 1.0 - p, big = 1.0 - 2.7 * q * q * q + 1.7 * q * q;
    if (side == 22) big += 0.35 * exp(-max(t - 5.0, 0.0) * 0.45) * step(5.0, t);
    vec3 look = CARD_LOOK[clamp(c.b & 7, 0, 4)];
    pos.xy = at + off * big + (vec2(float((c.b >> 3) & 3), float((c.b >> 5) & 3)) - 1.0) * k + vec2(0.0, 10.0 * q * q);
    if (t < 0.0 || age > CARD_TICKS) pos.x -= 100000.0;
    color = vec4(look, min(p * 2.0, 1.0) * clamp((CARD_TICKS - age) / CARD_OUT, 0.0, 1.0));
}
// ===== end of CARD =====
