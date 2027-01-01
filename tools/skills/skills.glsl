// ----- SKILLS: the skill tree, /skills. From tools/skills/skills.glsl. Its kinds are 60 to 64, the pictures come from pieces.py beside it, and SkillPage.java in BoomVoxels puts it
// on the page. Every hexagon is the same picture in another place. Its color says which one it is and how it looks:
//   green = 8 * which one + 4 when there is a way to it + how many ranks the player has. 24 is the one in the middle, 25 and 26 are a big and a small Skill Point
//   blue % 16 = 8 when it is chosen + 4 when it can be bought now + 1 the page opens, 2 it was just bought or opened, 3 it was just chosen
const vec2 SKILL_AT[25] = vec2[25](//PLACES
);
const float SKILL_R = 25.4;
vec3 skillTint(int b, int which) { // light middle, color, dark edge, glow
    if (b == 0) return which == 0 ? menuHex(0xFF6A55) : which == 1 ? menuHex(0xE01F24) : which == 2 ? menuHex(0x8F0714) : vec3(1.0, 0.27, 0.23);
    if (b == 1) return which == 0 ? menuHex(0x5CC4FF) : which == 1 ? menuHex(0x1680DC) : which == 2 ? menuHex(0x0A3F8E) : vec3(0.24, 0.65, 1.0);
    if (b == 2) return which == 0 ? menuHex(0x5FE07A) : which == 1 ? menuHex(0x14A843) : which == 2 ? menuHex(0x055A26) : vec3(0.24, 0.90, 0.43);
    if (b == 3) return which == 0 ? menuHex(0xDC6CFF) : which == 1 ? menuHex(0xA31FD0) : which == 2 ? menuHex(0x560A7E) : vec3(0.80, 0.31, 1.0);
    return which == 0 ? menuHex(0xFFE27A) : which == 1 ? menuHex(0xF0A21A) : which == 2 ? menuHex(0x9A5208) : vec3(1.0, 0.75, 0.24);
}
// How far from the edge of a hexagon with its tip up. Below 0 is inside.
float skillHex(vec2 p, float r) { p = abs(p); return max(p.x, p.x * 0.5 + p.y * 0.8660254) - r * 0.8660254; }
vec4 skillIcon(vec2 p, int i) { // p in 24 pixels
    ivec2 t = ivec2(floor(p));
    return any(lessThan(t, ivec2(0))) || any(greaterThan(t, ivec2(23))) ? vec4(0.0) : texelFetch(Sampler0, ivec2(i % 10, i / 10) * 24 + t, 0);
}
// Smooth letters, see smooth.py: how far a point is from the edge of a letter, in pixels of the picture. More than 0 is inside.
float skillEdge(vec2 q, int part, ivec2 low, ivec2 high) {
    q -= 0.5;
    ivec2 t = ivec2(floor(q));
    vec2 f = q - vec2(t);
    float a = texelFetch(Sampler0, clamp(t, low, high), 0)[part], b = texelFetch(Sampler0, clamp(t + ivec2(1, 0), low, high), 0)[part];
    float c = texelFetch(Sampler0, clamp(t + ivec2(0, 1), low, high), 0)[part], d = texelFetch(Sampler0, clamp(t + 1, low, high), 0)[part];
    return (mix(mix(a, b, f.x), mix(c, d, f.x), f.y) * 255.0 - 128.0) / 32.0;
}
// A word with a dark edge, so it can be read on top of an icon. middle: of its capitals. z: how big. one: pixels of the screen for 1 on the page
void skillText(inout vec3 c, vec2 p, vec2 middle, float z, int word, vec3 ink, float one) {
    ivec4 at = menuData(248 * 256 + word);
    if (at.b == 0) return;
    vec2 q = (p - middle) * 2.5 / z + vec2(float(at.b) * 0.5, 11.75);
    if (q.x < 0.0 || q.y < 0.0 || q.x > float(at.b) || q.y > 26.0) return;
    float d = skillEdge(q + vec2(at.rg), menuData(249 * 256 + word).r, at.rg, at.rg + ivec2(at.b, 26) - 1) / 2.5 * z * one;
    c = mix(c, vec3(0.03, 0.03, 0.05), 0.92 * clamp(0.5 + d + 0.85 * one, 0.0, 1.0));
    c = mix(c, ink, clamp(0.5 + d, 0.0, 1.0));
}
const float SKILL_SIZE[4] = float[4](//SIZES
);
const vec3 SKILL_INK[7] = vec3[7](vec3(1.0), vec3(0.816, 0.820, 0.831), vec3(0.608, 0.620, 0.659), vec3(1.0, 0.824, 0.243), vec3(0.608, 0.910, 0.416), vec3(1.0, 0.706, 0.353), vec3(0.467, 0.471, 0.494));
// The glass of a hexagon.
vec3 skillFace(vec2 p, int b, float r) {
    vec3 hi = skillTint(b, 0), mid = skillTint(b, 1), deep = skillTint(b, 2);
    float far = clamp(length(p + vec2(0.0, r * 0.12)) / (r * 1.02), 0.0, 1.0);
    vec3 c = far < 0.5 ? mix(hi, mid, far * 2.0) : mix(mid, deep, far * 2.0 - 1.0);
    float y = (p.y + r) / (2.0 * r);
    c = mix(c, vec3(1.0), y < 0.42 ? mix(0.34, 0.03, y / 0.42) : 0.03 * max(0.0, 1.0 - (y - 0.42) / 0.18));
    c = mix(c, vec3(0.0), 0.34 * clamp((y - 0.6) / 0.4, 0.0, 1.0));
    if (length((p + vec2(0.0, r * 1.05)) / vec2(r * 1.35, r * 0.92)) < 1.0) c = mix(c, vec3(1.0), 0.13);
    return c;
}
bool skillDraw(vec2 at1, float unit, ivec3 what, ivec3 wide, vec2 step1, ivec3 data, float s, float t, out vec4 color) {
    color = vec4(0.0);
    vec2 q = at1 * unit;
    float px = 1.0 / menuPixels;
    int i = min(data.g >> 3, 26), have = data.g & 3, clicked = data.b & 15, event = clicked & 3;
    bool open = (data.g & 4) != 0, sel = (clicked & 8) != 0, can = (clicked & 4) != 0;
    int b = i < 24 ? i / 6 : 4;
    vec2 at = SKILL_AT[min(i, 24)];
    float late = length(at - SKILL_AT[24]) * 0.0022, come = event == 1 && i < 25 ? clamp(menuBack((s - 0.05 - late) / 0.34), 0.0, 1.2) : 1.0;
    if (what.r == 65) { // a letter. red - 100: which one, green: its size and color, blue: how much further to the right it is, in 12ths
        int which = clamp(data.r - 100, 0, 93);
        float size = SKILL_SIZE[data.g >> 5 & 3];
        vec2 p = (q - vec2(3.0 + float(clicked) / 12.0, floor(21.0 * menuPixels + 0.5) / menuPixels)) / size * 3.0 + vec2(4.0, 25.0);
        if (p.x < 0.0 || p.y < 0.0 || p.x > 32.0 || p.y > 32.0) return true;
        ivec2 cell = ivec2(which % 8, which / 8 % 7) * 32;
        float d = skillEdge(p + vec2(cell), which / 56, cell, cell + 31) * size / 3.0 * menuPixels, ink = clamp(0.5 + d, 0.0, 1.0);
        color = vec4(mix(vec3(0.03, 0.03, 0.05), SKILL_INK[min(data.g & 31, 6)], ink), max(ink, 0.55 * clamp(0.5 + d + 0.6 * menuPixels, 0.0, 1.0)));
        return true;
    }
    if (what.r == 61) { // the light behind a hexagon
        vec2 p = q - unit * 0.5;
        float d = skillHex(p, SKILL_R * come);
        if (come < 0.05) return true;
        float breath = can ? 0.72 + 0.20 * sin(t * 3.1415927 - late * 9.0) : 0.34, a = exp(-max(d, 0.0) / (can || sel ? 6.0 : 4.0)) * breath;
        vec3 c = skillTint(b, 3);
        if (sel) { c = mix(c, vec3(1.0), 0.55); a = exp(-max(d, 0.0) / 6.5) * (0.92 + 0.08 * sin(t * 6.2831853)); }
        if (event == 2 && s < 1.2) { // a ring that runs away from it
            float ring = s * 60.0 * (1.0 - s * 0.28), w = 1.5 + 2.5 * s;
            c = mix(c, vec3(1.0, 0.9, 0.55), 0.6 * (1.0 - s / 1.2));
            a = max(a, (1.0 - smoothstep(w, w + 1.5, abs(d - ring))) * (1.0 - s / 1.2));
        }
        a *= 1.0 - smoothstep(18.0, 26.0, d);                    // nothing is left at the edge of the picture
        // and nothing at the edge of the page, where the game cuts everything off
        vec2 page = at + p, edge = min(page, vec2(400.0, 179.0) - page);
        a *= smoothstep(0.0, 4.0, edge.x) * smoothstep(0.0, 4.0, edge.y);
        color = vec4(c, clamp(a, 0.0, 1.0));
        return true;
    }
    if (what.r == 64) { // the whole screen gets dark, so the tree stands out everywhere. This one hangs on the title of the dialog, which the game does not cut off
        color = vec4(0.012, 0.016, 0.03, 0.70 * (event == 1 ? menuOut(s / 0.25) : 1.0));
        return true;
    }
    if (what.r == 62) { // the glass behind the tree, and the X. q 12, 12 is the corner of the page
        // The game draws a white line around the text after every click, until the next page comes. This frame lies on top of it. Where it is depends on the size:
        // green says where it ends below, and blue where it starts above.
        vec2 p = q - 12.0, from = vec2(0.0, -4.0 - float(clicked) / 16.0), to = vec2(400.0, 170.0 + float(data.g) / 8.0), edge = min(p - from, to - p);
        float d = min(edge.x, edge.y);
        if (d < -px * 0.5) return true;
        color = vec4(0.09, 0.11, 0.17, 0.30);
        if (d < 1.4) {
            float along = p.x + p.y, run = max(0.0, 1.0 - abs(fract(along / 420.0 - t * 0.10) - 0.5) * 14.0);
            color = vec4(mix(vec3(0.17, 0.19, 0.25), vec3(0.62, 0.68, 0.80), run), 1.0);
        }
        vec2 x = (p - vec2(390.0, 11.0)), y = x - 0.9;
        float far = min(abs(x.x - x.y), abs(x.x + x.y)) * 0.7071, shade = min(abs(y.x - y.y), abs(y.x + y.y)) * 0.7071;
        if (max(abs(x.x), abs(x.y)) < 5.0 && far < 1.1) color = vec4(1.0);
        else if (max(abs(y.x), abs(y.y)) < 5.0 && shade < 1.1) color = vec4(0.0, 0.0, 0.0, 0.75);
        return true;
    }
    if (what.r == 63) { // the card of the chosen one. green: its color. q 2, 2 is its corner
        vec2 p = q - 2.0, size = vec2(float(wide.r + 256 * wide.g) - 4.0, 38.0);
        float in1 = event == 1 ? menuOut((s - 0.25) / 0.3) : event == 3 ? menuOut(s / 0.18) : 1.0;
        p.y -= (1.0 - in1) * 8.0;
        if (!menuIn(p, vec2(0.0), size)) return true;
        int k = data.g & 3;
        color = vec4(mix(skillTint(k, 1) * 0.58, skillTint(k, 2) * 0.42, p.y / size.y), 1.0);
        float slide = p.x + p.y - mod(t * 0.22, 2.0) * 220.0 + 40.0;
        if (slide > 0.0 && slide < 16.0) color.rgb += 0.05;
        if (!menuIn(p, vec2(1.0), size - 2.0)) color.rgb = vec3(1.0);
        else if (p.y < 2.0) color.rgb = mix(color.rgb, vec3(1.0), 0.18);
        if (event == 2) color.rgb = mix(color.rgb, vec3(1.0), 0.45 * exp(-s * 6.0));
        color.a = in1;
        return true;
    }
    // ----- a hexagon. 0, 0 is its middle -----
    vec2 p = q - unit * 0.5;
    if (i >= 25) { // only a Skill Point, 24 or 8 wide
        float one = i == 25 ? 1.0 : 1.0 / 3.0;
        if (event == 1 && i == 25) one *= max(menuBack((s - 0.25) / 0.35), 0.01);
        if (event == 2 && i == 25) one *= 1.0 + 0.35 * exp(-s * 6.0) * cos(s * 18.0);
        vec2 o = i == 25 ? vec2(0.0, -12.5) : vec2(0.0, 13.5);
        color = skillIcon((p - o) / one + 12.0, 25);
        if (color.a > 0.0 && i == 25) { float x = p.x + p.y + 12.5 - (mod(t, 4.0) * 60.0 - 30.0); if (x > 0.0 && x < 5.0) color.rgb = mix(color.rgb, vec3(1.0), 0.45); }
        return true;
    }
    if (come < 0.05) return true;
    bool middle = i == 24;
    ivec4 know = menuData(250 * 256 + i);
    int ranks = max(know.r, 1);
    bool full = !middle && have >= ranks, lock = !open && !middle;
    float grow = come;
    if (sel && event == 3) grow *= 1.0 + 0.07 * exp(-s * 9.0) * cos(s * 24.0);
    if (event == 2) grow *= 1.0 + 0.10 * exp(-s * 6.0) * cos(s * 16.0);
    p /= grow;
    px /= grow;
    float r = SKILL_R + (sel ? 0.9 : 0.0), d = skillHex(p, r), inside = clamp(0.5 - d / px, 0.0, 1.0);
    if (inside <= 0.0) return true;
    vec3 c = skillFace(p, b, SKILL_R);
    float dim = lock ? 0.66 : middle || have > 0 ? 0.0 : 0.10;
    if (event == 2 && have == 0 && open) dim = mix(0.66, dim, smoothstep(0.1, 0.6, s));      // there is a way to it now
    c = mix(c, vec3(0.035, 0.04, 0.06), dim);
    // A light goes over the whole tree now and then.
    if (!lock) {
        vec2 page = at + p;
        float shine = page.x + page.y * 0.6 - mod(t, 7.0) * 260.0 + 60.0;
        if (shine > 0.0 && shine < 26.0) c = mix(c, vec3(1.0), 0.16 * (1.0 - abs(shine - 13.0) / 13.0));
    }
    // the edge: white, and gold for the part of the ranks that they have, clockwise from the top
    float thick = lock ? 0.9 : sel ? 2.7 : have > 0 ? 2.3 : 1.7, e = clamp(0.5 - (-d - thick) / px, 0.0, 1.0);
    float turn = fract(atan(p.x, -p.y) / 6.2831853 + 1.0), part = float(have) / float(ranks);
    if (event == 2 && have > 0) part = mix(float(have - 1) / float(ranks), part, menuOut(s / 0.45));
    vec3 line = lock ? mix(c, vec3(1.0), 0.28) : !middle && turn < part ? vec3(1.0, 0.824, 0.243) : vec3(1.0);
    if (sel) { float in2 = clamp(0.5 - (abs(-d - thick - 0.7) - 0.7) / px, 0.0, 1.0); c = mix(c, skillTint(b, 2) * 0.35, 0.85 * in2); }
    vec4 pic = skillIcon((p + vec2(0.0, 4.0)) + 12.0, i);
    float beat = can && !sel ? 0.10 * (0.5 + 0.5 * sin(t * 3.1415927 - late * 9.0)) : 0.0;
    c = mix(c, vec3(1.0), beat);
    c = mix(c, lock ? pic.rgb * 0.50 : pic.rgb, pic.a);
    c = mix(c, line, e);
    vec3 gold = vec3(1.0, 0.824, 0.243), ink = lock ? menuHex(0xA3A6B0) : vec3(1.0);
    if (!middle) {
        int k = (ranks == 1 ? 0 : ranks == 2 ? 2 : 5) + min(have, ranks);
        float one = 1.0 / px;
        skillText(c, p, vec2(0.0, -16.2), 0.72, 48 + k, lock ? menuHex(0xA3A6B0) : have > 0 ? gold : vec3(1.0), one);
        bool two = menuData(248 * 256 + i).b > 0;
        skillText(c, p, vec2(0.0, 4.3), 0.75, i, ink, one);
        skillText(c, p, vec2(0.0, two ? 10.9 : 8.4), 0.75, 24 + i, ink, one);
        if (full) skillText(c, p, vec2(0.0, 17.0), 0.7, 60, gold, one);
        else {
            vec4 point = skillIcon((p - vec2(-3.5, 17.2)) * 3.0 + 12.0, 25);
            c = mix(c, lock ? point.rgb * 0.55 : point.rgb, point.a);
            skillText(c, p, vec2(3.8, 17.1), 0.72, 56 + know.g, lock ? menuHex(0xA08A4C) : gold, one);
        }
    }
    if (event == 2 && have > 0) c = mix(c, vec3(1.0, 0.97, 0.85), 0.85 * exp(-s * 5.5));
    color = vec4(c, inside);
    return true;
}
// ----- end of SKILLS -----
