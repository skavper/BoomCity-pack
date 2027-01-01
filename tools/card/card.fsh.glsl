// ===== CARD: the ticket when the building of the objective is gone, see tools/card. vertexColor: red = age in ticks, green = which piece, alpha = 22, or 24 for the house =====
// texCoord0 is the place on the ticket, 0 to 306 and 0 to 122. The same numbers are in card.vsh.glsl.
const float CARD_W = 306.0, CARD_H = 122.0, CARD_S = 210.0;
const int CARD_HOUSE[64] = int[64](@HOUSE@);
float cardHash(float n) { return fract(sin(n * 127.1 + 3.7) * 43758.547); }
float cardIn(vec2 q, vec4 box) { return q.x > box.x && q.y > box.y && q.x < box.x + box.z && q.y < box.y + box.w ? 1.0 : 0.0; }
float cardPop(float p) { p = 1.0 - clamp(p, 0.0, 1.0); return 1.0 - 2.7 * p * p * p + 1.7 * p * p; }
// Whether there is paper here. The corners are round, there is half a hole at each end of the line between the two parts, and that line is rough when it is torn.
bool cardPaper(vec2 q, bool stub, float t) {
    vec2 edge = min(q, vec2(CARD_W, CARD_H) - q);
    if (edge.x < 0.0 || edge.y < 0.0 || edge.x + edge.y < 3.0) return false;
    float tear = CARD_S + (t > 132.0 ? floor(cardHash(floor(q.y / 2.0)) * 3.0) - 1.0 : 0.0);
    if (stub != (q.x > tear)) return false;
    return length(q - vec2(CARD_S, 0.0)) > 7.0 && length(q - vec2(CARD_S, CARD_H)) > 7.0;
}
vec3 cardPrint(vec2 q, float t) {
    vec3 c = vec3(0.953, 0.914, 0.824);
    vec2 i = floor(q);
    if (q.y > 4.0 && q.y < 17.0 || min(q.x, CARD_W - q.x) < 5.0) c = vec3(0.878, 0.314, 0.227);
    else if (abs(q.x - CARD_S) < 1.0) { if (mod(i.y - 9.0, 5.0) < 3.0 && i.x == CARD_S) c = vec3(0.718, 0.663, 0.533); }
    else if (cardIn(q, vec4(11.0, 22.0, 66.0, 62.0)) > 0.5) c = vec3(0.902, 0.847, 0.722);
    else if (i.y == 55.0 && q.x > 90.0 && q.x < CARD_S - 6.0 && mod(i.x, 2.0) < 1.0) c = vec3(0.718, 0.663, 0.533);
    else if (q.y > 98.0 && q.y < 112.0 && q.x > CARD_S + 13.0 && q.x < CARD_S + 77.0) {
        float n = floor((i.x - CARD_S - 13.0) / 2.0);
        if (mod(i.x - CARD_S - 13.0, 2.0) < 1.0 || mod(n * 7.0, 3.0) < 0.5) c = vec3(0.227, 0.173, 0.149);
    }
    return c;
}
float cardStroke(vec2 q, vec2 a, vec2 b, float done, float seed) {
    vec2 d = b - a;
    float all = length(d), f = dot(q - a, d) / (all * all), side = (q.x - a.x) * d.y / all - (q.y - a.y) * d.x / all;
    if (f < 0.0 || f > done) return 0.0;
    side += 1.2 * sin(f * 9.0 + seed) + 0.6 * sin(f * 23.0 + seed * 3.0);
    return abs(side) < 1.5 + 1.1 * sin(3.14 * min(1.0, f * 1.15)) + 0.6 * cardHash(floor(f * 40.0) + seed) ? 1.0 : 0.0;
}
bool cardDraw(out vec4 color) {
    if (vertexColor.a > 23.0) {     // the house
        ivec3 b = ivec3(vertexColor.rgb + 0.5);
        int all = b.r << 16 | b.g << 8 | b.b, n = (all >> (18 - 6 * int(clamp(texCoord0.x, 0.0, 3.99)))) & 63;
        if (n == 0) discard;
        vec3 c = vec3(float(CARD_HOUSE[n] >> 16), float((CARD_HOUSE[n] >> 8) & 255), float(CARD_HOUSE[n] & 255)) / 255.0;
        color = vec4(mix(c, vec3(dot(c, vec3(0.25)) + 0.118), texCoord0.y), 1.0);
        return true;
    }
    float t = vertexColor.r;
    int piece = int(vertexColor.g + 0.5);
    vec2 q = floor(texCoord0) + 0.5;
    color = vec4(0.0);
    if (piece < 2) {
        if (cardPaper(q, piece == 1, t)) {
            color = vec4(cardPrint(q, t), 1.0);
            // The pictures of the blocks are in another font, which may be drawn before this one. So they lie in holes with a dark edge.
            for (int i = 0; i < 3; i++) {
                float big = 9.0 * cardPop((t - 14.0 - float(i) * 3.0) / 6.0), far = max(abs(texCoord0.x - 94.5), abs(texCoord0.y - 24.5 - 11.0 * float(i)));
                if (t < 14.0 + float(i) * 3.0 || float(i) >= vertexColor.b || far > big * 0.5 + 1.0) continue;
                if (far < big * 0.5 - 0.25) discard;
                color.rgb = vec3(0.10, 0.086, 0.078);
            }
        } else if (cardPaper(q - vec2(2.0, 4.0), piece == 1, t)) color = vec4(0.0, 0.0, 0.0, 0.35);
    } else if (piece == 2) {
        float done = (t - 84.0) / 5.5, first = clamp(done, 0.0, 1.0), second = clamp(done - 1.0, 0.0, 1.0);
        first = 1.0 - pow(1.0 - first, 3.0); second = 1.0 - pow(1.0 - second, 3.0);
        if (cardStroke(q, vec2(15.0, 27.0), vec2(73.0, 79.0), first, 1.0) + cardStroke(q, vec2(73.0, 26.0), vec2(15.0, 80.0), second, 4.0) > 0.0) color = vec4(0.847, 0.149, 0.173, 1.0);
    } else if (piece == 3) {
        vec2 edge = vec2(32.0, 10.0) - abs(q);
        if (min(edge.x, edge.y) < 2.0 && edge.x + edge.y > 1.5) color = vec4(0.173, 0.373, 0.722, 0.92);
    } else {
        // Dust under the stamp. All of it falls equally fast, so every bit stays in its own slice of a circle.
        float s = t - 98.0, a = atan(texCoord0.y - 0.05 * s * s, texCoord0.x) / 6.2831853 * 26.0, n = floor(a), turn = (n + 0.5) / 26.0 * 6.2831853;
        vec2 d = texCoord0 - vec2(0.0, 0.05 * s * s) - vec2(cos(turn), sin(turn) * 0.8) * (26.0 + 46.0 * cardHash(n + 7.0)) * (1.0 - exp(-s / 5.0));
        if (max(abs(d.x), abs(d.y)) < 0.8 + cardHash(n) * 1.2) color = vec4(mix(vec3(0.769, 0.694, 0.518), vec3(0.953, 0.914, 0.824), cardHash(n + 3.0)), clamp((16.0 - s) / 6.0, 0.0, 1.0));
    }
    return true;
}
// ===== end of CARD =====
