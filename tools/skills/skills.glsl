// ----- SKILLS: the cards of /skills. From tools/skills/skills.glsl. Its kinds are 60 to 65, the pictures come from pieces.py beside it, and SkillPage.java in BoomVoxels puts it
// on the page. The color of a card or a tile says which skill it is and how it looks:
//   green = 8 * which one + how many ranks the player has. A tile has 4 more when it is a big one
//   blue % 4 = 1 the page opens, 2 something was just picked. Of a card blue / 4 % 4 is its place, of a tile it is 1 when it is the one that was picked
vec3 skillTint(int b, int which) { // light, color, dark edge
    if (b == 0) return which == 0 ? menuHex(0xFF5546) : which == 1 ? menuHex(0xC9201F) : menuHex(0x7D0F16);
    if (b == 1) return which == 0 ? menuHex(0x3FB0FF) : which == 1 ? menuHex(0x1B6FD6) : menuHex(0x0F3F8C);
    if (b == 2) return which == 0 ? menuHex(0x4BE07A) : which == 1 ? menuHex(0x17A34A) : menuHex(0x0B5F31);
    return which == 0 ? menuHex(0xC977FF) : which == 1 ? menuHex(0x8B2FE0) : menuHex(0x501A8A);
}
// How far from the edge of a box with round corners. Below 0 is inside.
float skillBox(vec2 p, vec2 half1, float r) { vec2 a = abs(p) - half1 + r; return length(max(a, 0.0)) + min(max(a.x, a.y), 0.0) - r; }
vec4 skillIcon(vec2 p, int i) { // p in 24 pixels
    ivec2 t = ivec2(floor(p));
    return any(lessThan(t, ivec2(0))) || any(greaterThan(t, ivec2(23))) ? vec4(0.0) : texelFetch(Sampler0, ivec2(i % 10, i / 10) * 24 + t, 0);
}
void skillPut(inout vec3 c, vec3 ink, float d, float px) { c = mix(c, ink, clamp(0.5 - d / px, 0.0, 1.0)); }
// Smooth letters, see smooth.py: how far a point is from the edge of a letter, in pixels of the picture. More than 0 is inside.
float skillEdge(vec2 q, int part, ivec2 low, ivec2 high) {
    q -= 0.5;
    ivec2 t = ivec2(floor(q));
    vec2 f = q - vec2(t);
    float a = texelFetch(Sampler0, clamp(t, low, high), 0)[part], b = texelFetch(Sampler0, clamp(t + ivec2(1, 0), low, high), 0)[part];
    float c = texelFetch(Sampler0, clamp(t + ivec2(0, 1), low, high), 0)[part], d = texelFetch(Sampler0, clamp(t + 1, low, high), 0)[part];
    return (mix(mix(a, b, f.x), mix(c, d, f.x), f.y) * 255.0 - 128.0) / 32.0;
}
const float SKILL_SIZE[4] = float[4](//SIZES
);
const vec3 SKILL_INK[7] = vec3[7](vec3(1.0), vec3(0.816, 0.820, 0.831), vec3(0.608, 0.620, 0.659), vec3(1.0, 0.824, 0.243), vec3(1.0, 0.953, 0.627), vec3(0.97, 0.97, 1.0), vec3(0.467, 0.471, 0.494));
// The three ranks. next: how bright the one is that comes next, 0 to 1
void skillRanks(inout vec3 c, vec2 p, vec2 size, float gap, int have, float next, float dark, float px) {
    for (int k = 0; k < 3; k++) {
        float d = skillBox(p - vec2(float(k - 1) * (size.x + gap), 0.0), size * 0.5, size.y * 0.3);
        vec3 gold = vec3(1.0, 0.824, 0.243), none = mix(c, vec3(1.0), 0.24 * dark);
        skillPut(c, k < have ? gold : k == have ? mix(none, vec3(1.0, 0.93, 0.65), next) : none, d, px);
    }
}
bool skillDraw(vec2 at1, float unit, ivec3 what, ivec3 wide, vec2 step1, ivec3 data, float s, float t, out vec4 color) {
    color = vec4(0.0);
    vec2 q = at1 * unit;
    float px = 1.0 / menuPixels;
    int i = min(data.g >> 3, 11), have = data.g & 3, event = data.b & 3, place = data.b >> 2 & 3, b = i / 3;
    if (what.r == 65) { // a letter. red - 100: which one, green: its size and color, blue: how much further to the right it is, in 12ths
        int which = clamp(data.r - 100, 0, 93);
        float size = SKILL_SIZE[data.g >> 5 & 3];
        vec2 p = (q - vec2(3.0 + float(data.b & 15) / 12.0, floor(21.0 * menuPixels + 0.5) / menuPixels)) / size * 3.0 + vec2(4.0, 25.0);
        if (p.x < 0.0 || p.y < 0.0 || p.x > 32.0 || p.y > 32.0) return true;
        ivec2 cell = ivec2(which % 8, which / 8 % 7) * 32;
        float d = skillEdge(p + vec2(cell), which / 56, cell, cell + 31) * size / 3.0 * menuPixels, ink = clamp(0.5 + d, 0.0, 1.0);
        color = vec4(mix(vec3(0.03, 0.03, 0.05), SKILL_INK[min(data.g & 31, 6)], ink), max(ink, 0.55 * clamp(0.5 + d + 0.6 * menuPixels, 0.0, 1.0)));
        return true;
    }
    if (what.r == 64) { // the whole screen gets dark. This one hangs on the title of the dialog, which the game does not cut off
        color = vec4(0.012, 0.016, 0.03, 0.74 * (event == 1 ? menuOut(s / 0.25) : 1.0));
        return true;
    }
    if (what.r == 62) { // the X, and a dark line around the page. q 12, 12 is the corner of the page
        // The game draws a white line around the text after every click, until the next page comes. This one lies on top of it. Where it is depends on the size:
        // green says where it ends below, and blue where it starts above.
        vec2 p = q - 12.0, from = vec2(0.0, -4.0 - float(data.b & 15) / 16.0), to = vec2(400.0, 170.0 + float(data.g) / 8.0), edge = min(p - from, to - p);
        float d = min(edge.x, edge.y);
        if (d < -px * 0.5) return true;
        if (d < 1.4) color = vec4(0.045, 0.055, 0.085, 1.0);
        vec2 x = (p - vec2(390.0, 9.0)), y = x - vec2(0.0, 1.2);
        float far = min(abs(x.x - x.y), abs(x.x + x.y)) * 0.7071, shade = min(abs(y.x - y.y), abs(y.x + y.y)) * 0.7071;
        if (max(abs(x.x), abs(x.y)) < 5.0 && far < 1.2) color = vec4(1.0);
        else if (max(abs(y.x), abs(y.y)) < 5.0 && shade < 1.2) color = vec4(0.0, 0.0, 0.0, 0.75);
        return true;
    }
    vec2 p = q - unit * 0.5;
    vec3 hi = skillTint(b, 0), mid = skillTint(b, 1), deep = skillTint(b, 2);
    if (what.r == 63) { // a card to pick, 104 x 116. The words on it stand still, so it does too, and only its light and its picture move
        vec2 size = vec2(52.0, 58.0);
        float d = skillBox(p, size, 7.0), wait = s - 0.10 * float(place), breath = 0.5 + 0.5 * sin(t * 2.5 - float(place) * 1.3);
        float flash = event > 0 ? exp(-max(wait, 0.0) * 5.0) : 0.0;
        float a = exp(-max(d, 0.0) / (3.6 + 1.4 * breath + 6.0 * flash)) * (0.55 + 0.2 * breath + 0.25 * flash) * (1.0 - smoothstep(16.0, 21.0, d));
        color = vec4(mix(hi, vec3(1.0), 0.15 + 0.5 * flash), a);
        float in1 = clamp(0.5 - d / px, 0.0, 1.0);
        if (in1 <= 0.0) return true;
        float y = p.y / size.y * 0.5 + 0.5;
        vec3 c = y < 0.45 ? mix(hi, mid, y / 0.45) : mix(mid, deep, (y - 0.45) / 0.55);
        float ray = atan(p.x, -(p.y + 27.0)), far = length(p + vec2(0.0, 27.0));
        c = mix(c, vec3(1.0), 0.07 * step(0.5, fract(ray * 2.5464791 + t * 0.04)) * (1.0 - smoothstep(18.0, 46.0, far)));     // light around the picture
        c = mix(c, vec3(1.0), 0.20 * (1.0 - smoothstep(6.0, 30.0, far)));
        float shine = p.x + p.y * 0.6 - mod(t + 0.35 * float(place), 5.0) * 190.0 + 150.0;
        if (shine > 0.0 && shine < 16.0) c = mix(c, vec3(1.0), 0.14);
        float pop = event > 0 ? max(menuBack((wait + 0.02) / 0.30), 0.02) : 1.0, hang = sin(t * 2.0 - float(place)) * 0.7;
        vec2 o = (p + vec2(0.0, 29.0 + floor(hang * menuPixels + 0.5) / menuPixels)) / (pop * 2.0);
        vec4 under = skillIcon(o + 12.0 - vec2(0.0, 1.2), i), pic = skillIcon(o + 12.0, i);
        c = mix(c, c * 0.45, under.a);
        c = mix(c, pic.rgb, pic.a);
        skillRanks(c, p - vec2(0.0, 47.0), vec2(15.0, 4.0), 3.5, have, 0.35 + 0.35 * sin(t * 4.0), 1.0, px);
        c = mix(c, vec3(1.0), clamp(0.5 - (-d - 1.5) / px, 0.0, 1.0) * (0.55 + 0.25 * breath));
        color = vec4(mix(c, vec3(1.0), 0.75 * flash), 1.0);
        if (in1 < 1.0) color = mix(vec4(hi, a), color, in1);
        return true;
    }
    // ----- a tile with a skill of the player: 20 x 20, or 60 x 58 with its name on it -----
    bool big = (data.g & 4) != 0, mine = place == 1;
    vec2 size = big ? vec2(30.0, 29.0) : vec2(10.0);
    float flash = event == 2 && mine ? exp(-s * 3.0) : 0.0;
    float d = skillBox(p, size, big ? 5.0 : 3.0), in1 = clamp(0.5 - d / px, 0.0, 1.0), a = flash * exp(-max(d, 0.0) / 3.0) * (1.0 - smoothstep(3.0, 6.0, d));
    color = vec4(mix(hi, vec3(1.0), 0.6), a);
    if (in1 <= 0.0) return true;
    float y = p.y / size.y * 0.5 + 0.5;
    vec3 c = have > 0 ? mix(hi, deep, y) : mix(vec3(0.165, 0.18, 0.22), vec3(0.10, 0.11, 0.145), y);
    if (big) {
        vec4 pic = skillIcon((p + vec2(0.0, 11.0)) / 1.3333333 + 12.0, i);
        if (have == 0) pic.rgb = vec3(dot(pic.rgb, vec3(0.30, 0.59, 0.11))) * 0.5;
        c = mix(c, pic.rgb, pic.a);
        skillRanks(c, p - vec2(0.0, 22.5), vec2(11.0, 3.0), 2.5, have, 0.0, have > 0 ? 1.0 : 0.5, px);
    } else {
        vec4 pic = skillIcon((p + vec2(0.0, 1.6)) / 0.6666667 + 12.0, i);
        if (have == 0) pic.rgb = vec3(dot(pic.rgb, vec3(0.30, 0.59, 0.11))) * 0.45;
        c = mix(c, pic.rgb, pic.a);
        skillRanks(c, p - vec2(0.0, 7.6), vec2(4.3, 1.7), 1.0, have, 0.0, have > 0 ? 1.0 : 0.5, px);
    }
    c = mix(c, have == 3 ? vec3(1.0, 0.824, 0.243) : mix(c, vec3(1.0), have > 0 ? 0.35 : 0.10), clamp(0.5 - (-d - (big ? 1.2 : 0.7)) / px, 0.0, 1.0));
    color = vec4(mix(c, vec3(1.0, 0.97, 0.85), 0.85 * flash), in1);
    if (flash > 0.01) color.a = max(color.a, a);
    return true;
}
// ----- end of SKILLS -----
