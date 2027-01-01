// ===== CARD: the ticket when the building of the objective is gone. Ticket.java of BoomVoxels sends it once, tools/card in BoomCity-pack makes it =====
// The letter says what it is, by how much too low it stands (SMOOTH_LOW * side). Left of the middle of the screen is left of the middle of the ticket.
//   20 = a piece that card.fsh.glsl draws     red = start, world game time modulo 240, green = which one, blue = how many blocks: 0 the big part, 1 the stub, 2 the cross, 3 the edge of the stamp, 4 dust
//   21 and 22 = a letter, 1 and 2 times as big     red = start, green = how many ticks later it comes, blue = its line + 16 * colour + 128 when it is on the stub
//   23 = 4 pixels of the house     colour = 4 numbers of CARD_HOUSE with 6 bits each, place = 4096 * start + 64 * line + column
//   24 = the picture of a block     red = start, green = how many ticks later it comes, blue = which one
const vec2 CARD_SIZE = vec2(306.0, 122.0);
const float CARD_TEAR = 210.0, CARD_CROSS = 84.0, CARD_STAMP = 98.0, CARD_RIP = 132.0, CARD_END = 149.0;      // where the stub begins, and ticks
const float CARD_LINES[12] = float[12](7.0, 21.0, 32.0, 43.0, 59.0, 70.0, 81.0, 95.0, 106.0, 32.0, 54.0, 0.0);      // the last one is the stamp
const vec3 CARD_INK[5] = vec3[5](vec3(1.0, 0.957, 0.863), vec3(0.227, 0.173, 0.149), vec3(0.478, 0.416, 0.333), vec3(0.122, 0.478, 0.204), vec3(0.173, 0.373, 0.722));

float cardAge(float start) {
    float age = mod(GameTime * 24000.0 - start, 240.0);
    return age > 200.0 ? 0.0 : age;                 // the clock of the player is a little behind
}
float cardBack(float p, float s) { p = 1.0 - clamp(p, 0.0, 1.0); return 1.0 - (s + 1.0) * p * p * p + s * p * p; }
float cardNoise(float n) { return fract(sin(n * 127.1 + 3.7) * 43758.547) * 2.0 - 1.0; }
vec2 cardTurn(vec2 p, float degrees) { float a = radians(degrees), c = cos(a), s = sin(a); return vec2(p.x * c - p.y * s, p.x * s + p.y * c); }
// The stamp falls on the paper and stays a little turned.
vec2 cardStamped(vec2 p, float t) {
    return vec2(255.5, 76.0) - CARD_SIZE * 0.5 + cardTurn(p, -9.0) * (1.0 + 1.6 * (1.0 - clamp((t - CARD_STAMP) / 2.5, 0.0, 1.0)));
}
// From the ticket, 0 is its middle, to the screen: it spins in, shakes under the stamp, and at the end the stub is torn off and flies to the money.
vec2 cardPlace(vec2 p, bool stub, float t) {
    vec2 window = 2.0 / abs(vec2(ProjMat[0][0], ProjMat[1][1]));
    vec2 middle = vec2(floor(window.x * 0.5 + 0.01), floor(max(window.y * 0.51, 122.0)));
    float e = cardBack(t / 12.0, 1.2), turn = -3.0 - (1.0 - e) * 170.0 + 0.5 * sin(t / 9.0), size = 0.25 + 0.75 * e, hit = t - CARD_STAMP;
    middle += vec2(-240.0, 150.0) * (1.0 - e);
    if (hit > 0.0) middle += 4.0 * exp(-hit * 0.35) * vec2(cardNoise(floor(hit * 1.5)), cardNoise(floor(hit * 1.5) + 40.0));
    float gone = clamp((t - CARD_RIP) / 16.0, 0.0, 1.0), out3 = 1.0 - pow(1.0 - gone, 3.0), in3 = gone * gone * gone;
    if (gone <= 0.0) return middle + cardTurn(p * size, turn);
    vec2 pivot = vec2(stub ? CARD_TEAR * 0.5 : (CARD_TEAR - CARD_SIZE.x) * 0.5, 0.0), at = middle + cardTurn(pivot, turn);
    if (stub) {
        at = mix(at + vec2(16.0 * out3, 0.0), vec2(floor(window.x * 0.5), 15.0), in3);
        return at + cardTurn((p - pivot) * (1.0 - 0.85 * in3), turn + 10.0 * out3 * (1.0 - in3));
    }
    return at + vec2(-20.0 * out3, (window.y * 0.5 + 90.0) * in3) + cardTurn(p - pivot, turn - 25.0 * in3);
}

void card(int side, inout vec3 pos, inout vec2 uv, inout vec4 color) {
    vec2 window = 2.0 / abs(vec2(ProjMat[0][0], ProjMat[1][1])), corner = step(0.5, fract(UV0 * 256.0)), p;
    float half1 = floor(window.x * 0.5 + 0.01);
    ivec3 c = ivec3(round(color.rgb * 255.0));
    float t;
    bool stub = false, there = true;
    if (side == 20) {
        t = cardAge(float(c.r));
        stub = c.g == 1 || c.g >= 3;
        if (c.g == 0) uv = mix(vec2(-4.0), vec2(CARD_TEAR + 5.0, CARD_SIZE.y + 8.0), corner);
        else if (c.g == 1) uv = mix(vec2(CARD_TEAR - 3.0, -4.0), CARD_SIZE + vec2(6.0, 8.0), corner);
        else if (c.g == 2) uv = mix(vec2(9.0, 20.0), vec2(80.0, 86.0), corner);
        else if (c.g == 3) uv = (corner - 0.5) * vec2(64.0, 20.0);
        else uv = (corner - 0.5) * 170.0;
        there = c.g < 2 || t > (c.g == 2 ? CARD_CROSS : CARD_STAMP) && (c.g < 4 || t < CARD_STAMP + 16.0);
        p = c.g == 3 ? cardStamped(uv, t) : c.g == 4 ? uv + vec2(255.5, 76.0) - CARD_SIZE * 0.5 : uv - CARD_SIZE * 0.5;
        color = vec4(t, float(c.g), float(c.b), 22.0);
    } else if (side == 23) {
        int n = int(round(pos.x - corner.x - half1));
        t = cardAge(float(n >> 12));
        p = vec2(14.0 + float(n & 63) + corner.x * 4.0, 25.0 + float((n >> 6) & 63) + corner.y) - CARD_SIZE * 0.5;
        uv = vec2(corner.x * 4.0, clamp((t - CARD_CROSS) / 11.0, 0.0, 1.0));
        color = vec4(vec3(c), 24.0);
    } else {
        t = cardAge(float(c.r));
        float late = t - float(c.g), k = float(side - 20);
        there = late >= 0.0;
        if (side == 24) {
            float big = 9.0 * cardBack(late / 6.0, 1.7);
            p = vec2(94.5, 24.5 + 11.0 * float(c.b)) + (corner - 0.5) * big - CARD_SIZE * 0.5;
            color = vec4(1.0);
        } else {
            int line = c.b & 15;
            stub = c.b > 127;
            float left = pos.x - half1 - corner.x * 8.0 * k, fresh = c.g == 0 ? 0.0 : 1.0 - clamp(late / 3.0, 0.0, 1.0);
            vec2 from = vec2(left + 3.0 * k, 4.0 * k), off = (corner * 8.0 - vec2(3.0, 4.0)) * k;
            if (line == 11) {
                p = cardStamped(vec2(from.x, 0.0) + off, t);
                there = t > CARD_STAMP;
            } else p = from + vec2(0.0, CARD_LINES[min(line, 11)] - CARD_SIZE.y * 0.5 + fresh) + off * (1.0 + (k > 1.0 ? 0.55 : 0.25) * fresh);
            color = vec4(CARD_INK[clamp((c.b >> 4) & 7, 0, 4)] * (1.0 - fresh), 1.0);
        }
    }
    pos.xy = cardPlace(p, stub, t);
    if (!there || t > CARD_END) pos.x -= 100000.0;
}
// ===== end of CARD =====
