// ===== CITY MAP: the pieces of the minimap and the big map, see tools/map. text.vsh puts them in their place and says here with an alpha of 2 and more what each is:
// red = the colour, green = how much light, blue = which windows have light, alpha = 2 + kind =====
float mapHash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
bool mapDraw(out vec4 color) {
    color = vec4(0.0);
    if (vertexColor.a < 1.5) return false;
    int all = int(floor(vertexColor.r + 0.5)), kind = int(floor(vertexColor.a - 1.5));
    float light = vertexColor.g, pixel = 1.0;
    vec2 at = vec2(0.0);
    if (kind >= 32) { // the big map: only inside of its window
        float middle = float(kind / 32), wide = floor(light);
        kind = kind % 32;
        light = fract(light);
        if (kind != 9 && (abs(gl_FragCoord.x - ScreenSize.x * 0.5) > wide || abs(gl_FragCoord.y - middle) > wide * 77.0 / 152.0)) discard;
    }
    else if (light >= 1.0) { // the minimap: 80 x 80
        pixel = floor(light);
        at = vec2(gl_FragCoord.x, ScreenSize.y - gl_FragCoord.y) / pixel - vec2(floor(ScreenSize.x / pixel + 0.01) - 44.0, 44.0);
        light = fract(light);
        if ((kind == 7 || kind == 14) && max(abs(at.x), abs(at.y)) > 40.0) discard;
    }
    vec3 c = vec3(float(all >> 12), float((all >> 6) & 63), float(all & 63)) / 63.0;
    vec2 q = texCoord0, step1 = max(fwidth(q), vec2(1e-5));
    float seed = vertexColor.b;
    color = vec4(c * light, 1.0);
    if (kind == 1) { // a wall. q in blocks
        vec2 w = q / vec2(3.0, 4.0), f = fract(w), cell = floor(w);
        float there = f.x > 0.22 && f.x < 0.78 && f.y > 0.28 && f.y < 0.78 && q.y > 2.0 ? 1.0 : 0.0;
        float far = clamp(1.6 - max(step1.x / 3.0, step1.y / 4.0) * 3.0, 0.0, 1.0);    // too small to see: one even colour
        vec3 glass = mapHash(cell + seed * 91.0) > 0.86 ? vec3(0.90, 0.77, 0.50) : color.rgb * 0.45, even = color.rgb * 0.86;
        color.rgb = mix(even, mix(color.rgb, glass, there), far);
        color.rgb *= mix(0.62, 1.0, clamp(q.y / 26.0, 0.0, 1.0));
    } else if (kind == 2) { // a roof with a light edge
        vec2 e = min(q, 1.0 - q) / step1;
        float edge = 1.0 - clamp(min(e.x, e.y) - 0.6, 0.0, 1.0);
        color.rgb = mix(color.rgb, vec3(1.0), edge * 0.22);
    } else if (kind == 3) { // somebody else
        float r = length(q) * 4.0;
        if (r > 3.4) discard;
        color.rgb = r > 2.4 ? vec3(0.05) : c;
    } else if (kind == 4) { // the arrow of the player, turned here so that its pixels stay on the grid. It points down when they face south
        vec2 p = (floor(at * 2.0) + 0.5) * 0.5; // half pixels, or a slow turn would go in visible steps
        p = vec2(abs(p.x * cos(seed) + p.y * sin(seed)), p.y * cos(seed) - p.x * sin(seed));
        float inside = min(5.4 - p.y - p.x * 2.0, p.y + 4.6 - max(0.0, 2.2 - p.x) * 0.9);
        if (inside < 0.0) discard;
        color.rgb = inside < 1.3 ? vec3(0.05) : vec3(1.0);
    } else if (kind == 15) { // the arrow of the objective: two sides, one in the light. It points up when the goal is straight ahead
        vec2 p = (floor(q * 2.0) + 0.5) * 0.5;
        p = vec2(p.x * cos(seed) + p.y * sin(seed), p.y * cos(seed) - p.x * sin(seed));
        float x = abs(p.x), inside = min((p.y + 11.0) * 0.406 - x * 0.914, (4.5 + x * 0.5 - p.y) * 0.894);
        if (inside < 0.0) discard;
        color.rgb = inside < 1.3 ? vec3(0.07, 0.04, 0.04) : p.x < 0.0 ? mix(c, vec3(1.0), 0.18) : c * 0.74;
    } else if (kind == 12 || kind == 13) { // somebody else, or a place, 8 x 8 pixels
        vec2 p = abs(floor(q) + 0.5);
        float d = kind == 12 ? length(p) : p.x + p.y;
        if (d > (kind == 12 ? 3.85 : 4.1)) discard;
        color.rgb = d > (kind == 12 ? 2.95 : 3.1) ? vec3(0.05) : c;
    } else if (kind == 5 || kind == 6) { // a pin
        vec2 p = kind == 6 ? vec2(q.x * 6.0, q.y * 8.0) : q * 5.0;
        float d = kind == 6 ? max(length(p + vec2(0.0, 2.5)) - 4.6, -99.0) : abs(p.x) + abs(p.y) - 4.4;
        if (kind == 6 && p.y > 0.0) d = min(d, abs(p.x) + (p.y - 7.0) * 0.55);
        if (d > 0.0) discard;
        color.rgb = d > -1.2 ? vec3(0.05) : kind == 6 && length(p + vec2(0.0, 2.5)) < 1.6 ? vec3(0.05) : c;
    } else if (kind == 9) { // a box of the page: 0 the window of the map, 1 dark and see-through, 2 a button
        int style = int(floor(vertexColor.b + 0.5));
        color = style == 0 ? vec4(0.075, 0.08, 0.095, 1.0) : vec4(0.0, 0.0, 0.0, 0.62);
        if (style == 2) color = vec4(1.0, 1.0, 1.0, 0.10);
        if (style >= 3) { // buttons: 3 turn left, 4 turn right, 5 further away, 6 closer. 16 x 16
            color = q.x < 1.0 || q.y < 1.0 || q.x > 15.0 || q.y > 15.0 ? vec4(0.12, 0.12, 0.125, 1.0) : q.y > 13.0 ? vec4(0.19, 0.19, 0.20, 1.0) : q.x < 2.0 || q.y < 2.0 || q.x > 14.0 ? vec4(0.43, 0.43, 0.432, 1.0) : vec4(0.283, 0.287, 0.29, 1.0);
            vec2 p = floor(q - vec2(4.0, 3.0));  // 8 x 9
            if (style == 3) p.x = 7.0 - p.x;
            bool on;
            if (style >= 5) on = (p.y == 3.0 || p.y == 4.0) && p.x >= 0.0 && p.x < 8.0 || style == 6 && (p.x == 3.0 || p.x == 4.0) && p.y >= 0.0 && p.y < 8.0;
            else on = p.x >= 0.0 && p.x < 8.0 && p.y >= 0.0 && p.y < 8.0 && (p.y == 2.0 && p.x < 7.0 && p.x > 0.0 || p.x == 0.0 && p.y > 2.0 && p.y < 7.0 || p.y == 7.0 && p.x > 0.0 && p.x < 5.0 || p.x == 5.0 && (p.y == 1.0 || p.y == 3.0) || p.x == 4.0 && (p.y == 0.0 || p.y == 4.0));
            if (on) color = vec4(1.0);
        }
    }
    if (kind >= 10) {
        if (kind == 11) {
            float m = max(abs(q.x), abs(q.y));
            if (m < 40.0 || (abs(q.x) > 40.9 && abs(q.y) > 40.9)) discard;
            color = m < 41.0 ? vec4(0.19, 0.195, 0.205, 1.0) : vec4(0.045, 0.045, 0.05, 1.0);
        }
        if (kind == 14) { // a house on the minimap, with a thin dark line
            vec2 e = min(q, 1.0 - q) / step1;
            if (min(e.x, e.y) < pixel) color.rgb *= 0.62;
        }
    }
    return true;
}
// ===== end of CITY MAP =====
