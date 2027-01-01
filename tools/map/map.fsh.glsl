// ===== CITY MAP: the pieces of the minimap, see tools/map. text.vsh puts them in their place and says here with an alpha of 2 and more what each is:
// red = the colour, green = how much light, blue = which way the arrow looks, alpha = 2 + kind =====
bool mapDraw(out vec4 color) {
    color = vec4(0.0);
    if (vertexColor.a < 1.5) return false;
    if (vertexColor.a > 20.0) return cardDraw(color);
    int all = int(floor(vertexColor.r + 0.5)), kind = int(floor(vertexColor.a - 1.5));
    float light = vertexColor.g, pixel = 1.0;
    vec2 at = vec2(0.0);
    if (light >= 1.0) { // the minimap: 80 x 80
        pixel = floor(light);
        at = vec2(gl_FragCoord.x, ScreenSize.y - gl_FragCoord.y) / pixel - vec2(floor(ScreenSize.x / pixel + 0.01) - 44.0, 44.0);
        light = fract(light);
        if ((kind == 7 || kind == 14) && max(abs(at.x), abs(at.y)) > 40.0) discard;
    }
    vec3 c = vec3(float(all >> 12), float((all >> 6) & 63), float(all & 63)) / 63.0;
    vec2 q = texCoord0, step1 = max(fwidth(q), vec2(1e-5));
    float seed = vertexColor.b;
    color = vec4(c * light, 1.0);
    if (kind == 4) { // the arrow of the player, turned here so that its pixels stay on the grid. It points down when they face south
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
    }
    if (kind == 11) {
        float m = max(abs(q.x), abs(q.y));
        if (m < 40.0 || (abs(q.x) > 40.9 && abs(q.y) > 40.9)) discard;
        color = m < 41.0 ? vec4(0.19, 0.195, 0.205, 1.0) : vec4(0.045, 0.045, 0.05, 1.0);
    }
    if (kind == 14) { // a house on the minimap, with a thin dark line
        vec2 e = min(q, 1.0 - q) / step1;
        if (min(e.x, e.y) < pixel) color.rgb *= 0.62;
    }
    return true;
}
// ===== end of CITY MAP =====
