// ----- CHANGELOG: the list of updates, /changelog. From tools/changelog/changelog.glsl. The frame around it is that of the city menu (kind 1).
// Here the green of the colour means something else for every kind, see below. clicked: 0 a filter, 1 an update, 2 the list turned, 3 the text turned, 14 nothing, 15 it opens -----
vec3 logKind(int i) { return i == 0 ? vec3(.424, .765, .286) : i == 1 ? vec3(1., .769, .169) : i == 2 ? vec3(.306, .608, 1.) : i == 3 ? vec3(.918, .231, .306) : vec3(1., .475, .102); }
const vec2 LOG_LEFT = vec2(8.0, 42.0), LOG_LEFT_SIZE = vec2(105.0, 133.0), LOG_RIGHT = vec2(116.0, 42.0), LOG_RIGHT_SIZE = vec2(196.0, 133.0);
vec4 logInset(vec2 q, vec2 size) { // a box that lies deeper than the page
    if (!menuIn(q, vec2(0.0), size)) return vec4(0.0);
    if (!menuIn(q, vec2(1.0), size - 2.0)) return vec4(q.y >= size.y - 1.0 || q.x >= size.x - 1.0 ? menuHex(0x48494A) : LINE, 1.0);
    return vec4(menuHex(0x242526), 1.0);
}
bool logDraw(vec2 q, ivec3 what, ivec3 wide, int green, int clicked, float s, float t, out vec4 color) {
    color = vec4(0.0);
    bool opens = clicked == 15;
    float come = opens ? menuOut((s - 0.12) / 0.25) : 1.0;
    if (what.r == 20) { // the two boxes. q 0, 0 is the corner of the page
        color = logInset(q - LOG_LEFT, LOG_LEFT_SIZE);
        if (color.a <= 0.0) color = logInset(q - LOG_RIGHT, LOG_RIGHT_SIZE);
        color.a *= come;
        return true;
    }
    if (what.r == 21) { // a filter: i is which, 4 for all of them. green: 1 on, 2 was on. q 1, 1 is its corner
        bool on = (green & 1) == 1, was = (green & 2) == 2, me = on && clicked == 0;
        float down = floor(menuPress(s, me) * 3.0 + 0.5), e = me ? menuOut(s / 0.25) : 1.0, m = on ? e : was && clicked == 0 ? 1.0 - menuOut(s / 0.25) : 0.0;
        vec2 p = q - 1.0, size = vec2(59.0, 18.0);
        color = menuButton(p, size, menuHex(on ? 0xD0D1D4 : 0x48494A), menuHex(on ? 0xECEDEE : 0x6D6D6E), menuHex(on ? 0x58585A : 0x313233), down);
        float w = float(wide.b) * menuSnap(1.0), x = 29.5 - (w + 8.0) * 0.5;
        int ink = menuText(p, vec2(x + 8.0, 3.0 + down), 1.0, ivec2(0), ivec2(wide.b, 8));
        if (ink == 1) color.rgb = on ? LINE : vec3(1.0);
        else if (ink == 2 && !on) color.rgb = vec3(0.12);
        vec2 o = p - vec2(floor(x), 5.0 + down);
        if (menuIn(o, vec2(0.0), vec2(5.0))) color.rgb = menuIn(o, vec2(1.0), vec2(3.0)) ? logKind(what.g) : LINE;
        if (menuIn(p, vec2(29.5 - 27.5 * m, 13.0 + down), vec2(55.0 * m, 1.0))) color.rgb = logKind(what.g);
        color.a *= opens ? menuOut((s - 0.12 - 0.03 * float(what.g == 4 ? 0 : what.g + 1)) / 0.25) : 1.0;
        return true;
    }
    if (what.r == 22) { // an update in the list. green: 1 on, 2 was on, + 4 * place. q 0, 0 is its corner, wide.b / 8 is how high it is
        bool on = (green & 1) == 1, was = (green & 2) == 2;
        vec2 size = vec2(101.0, float(wide.b) / 8.0);
        float m = on ? (clicked == 1 || opens ? menuOut((s - (opens ? 0.3 : 0.0)) / 0.22) : 1.0) : was && clicked == 1 ? 1.0 - menuOut(s / 0.22) : 0.0;
        if (!menuIn(q, vec2(0.0), size)) return true;
        if (q.y > size.y - 1.0) color = vec4(1.0, 1.0, 1.0, 0.07); // a thin line between two updates
        if (q.x < size.x * m) color = vec4(q.x < 2.0 ? logKind(4) : mix(menuHex(0x5A5B5E), menuHex(0x3A3B3D), clamp(floor(q.x / 4.0) * 4.0 / size.x, 0.0, 1.0)), 1.0);
        if (on && m < 1.0 && abs(q.x - size.x * m) < 3.0) color = vec4(1.0, 1.0, 1.0, 0.55);
        if (on && clicked == 1) color = mix(color, vec4(1.0), 0.35 * exp(-s * 9.0));
        return true;
    }
    if (what.r == 23) { // the head of Added, Changed, Fixed or Removed. green: which + 4 * how many are above it
        vec2 size = vec2(188.0, float(wide.b) / 8.0);
        float m = clicked == 2 || clicked == 14 ? 1.0 : menuOut((s - (opens ? 0.25 : 0.04) - 0.05 * float(green >> 2)) / 0.3);
        if (!menuIn(q, vec2(0.0), vec2(size.x * m, size.y))) return true;
        vec3 c = logKind(green & 3);
        float x = floor(q.x / 4.0) * 4.0 / size.x, shine = floor(mod(t * 0.35, 3.0) * 62.0) * 4.0 - q.x - floor(q.y / 2.0) * 2.0;
        color = q.x < 2.0 ? vec4(c, 1.0) : vec4(c, 0.42 * (1.0 - x) + 0.05);
        if (q.x >= 2.0 && shine > 0.0 && shine < 12.0) color.a += 0.12;
        return true;
    }
    if (what.r == 24) { // an arrow. i: 0 up, 1 down, 2 left, 3 right. green: 1 it works, 2 clicked. q 1, 1 is its corner
        bool can = (green & 1) == 1;
        float down = floor(menuPress(s, (green & 2) == 2) * 2.0 + 0.5);
        vec2 p = q - 1.0;
        color = can ? menuButton(p, vec2(17.0, 13.0), menuHex(0xD0D1D4), menuHex(0xECEDEE), menuHex(0x58585A), down) : menuButton(p, vec2(17.0, 13.0), menuHex(0x313233), menuHex(0x3C3D3E), menuHex(0x2A2B2C), 0.0);
        vec2 a = floor(p - vec2(5.0, 2.0 + down)); // 7 x 7
        if (menuIn(a, vec2(0.0), vec2(7.0))) {
            float along = what.g == 0 ? a.y - 2.0 : what.g == 1 ? 4.0 - a.y : what.g == 2 ? a.x - 2.0 : 4.0 - a.x, side = abs((what.g < 2 ? a.x : a.y) - 3.0);
            if (along >= 0.0 && along < 3.0 && (side == along || side == along + 1.0) && side <= 3.0) color.rgb = can ? LINE : menuHex(0x58585A);
        }
        color.a *= come;
        return true;
    }
    if (what.r == 25) { // lies over the words, and goes away line by line after a click. q 0, 0 is the corner of the page
        vec2 l = q - LOG_LEFT - 1.0, r = q - LOG_RIGHT - 1.0;
        bool left = (opens || clicked == 0 || clicked == 2) && menuIn(l, vec2(0.0), LOG_LEFT_SIZE - 2.0), right = (opens || clicked == 0 || clicked == 1 || clicked == 3) && menuIn(r, vec2(0.0), LOG_RIGHT_SIZE - 2.0);
        if (!left && !right) return true;
        vec2 p = left ? l : r;
        float late = s - (opens ? 0.2 : 0.0) - floor(p.y / 11.0) * 0.022 - floor(p.x / 8.0) * 8.0 * 0.0006;
        color = vec4(menuHex(0x242526), (1.0 - menuOut(late / 0.22)) * come);
        return true;
    }
    return true;
}
