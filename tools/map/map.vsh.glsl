// ===== CITY MAP: the minimap and the big map. CityMap.java of BoomVoxels sends them, tools/map in BoomCity-pack makes the font =====
// Every piece is one letter: a side of a box, a piece of ground, a dot. The letter says what it is, by how much too low it stands (SMOOTH_LOW * side):
//   10 + look * 10 + piece = the minimap.   100 + look * 96 + zoom * 32 + quarter * 8 + piece = the big map
// The colour of the text is where it is, in squares of 4 blocks: red = x, green = z, blue = (wide - 1) * 16 + (deep - 1).
// Spaces before the letter move it 8 pixels to the left for every 1 of: height / 2 + colour * 64 + (rarity + 5 * state) * 4096 + size of the city * 131072.
// This knows where the player is in every frame, so nothing has to be sent while they walk.
const int MAP_COLOURS[64] = int[64](@PALETTE@);
const int MAP_RARE[5] = int[5](0x8A93A0, 0x5CCB57, 0x4B93F5, 0xB067F0, 0xFFAE2B);
const float MAP_CELLS[8] = float[8](61.0, 74.0, 94.0, 114.0, 134.0, 154.0, 174.0, 200.0);

float mapPack(vec3 c) { ivec3 i = ivec3(clamp(c, 0.0, 1.0) * 63.0 + 0.5); return float(i.r * 4096 + i.g * 64 + i.b); }
vec3 mapHex(int c) { return vec3(float((c >> 16) & 255), float((c >> 8) & 255), float(c & 255)) / 255.0; }

// The colour of a piece. wall: a wall and not a roof
vec3 mapTint(int look, int id, int rare, int state, bool wall) {
    vec3 c = mapHex(MAP_COLOURS[id]);
    if (look == 0) c = mix(vec3(dot(c, vec3(0.3, 0.6, 0.1))), c, 0.80) * 0.90 + 0.035;
    else {
        vec3 r = mapHex(MAP_RARE[rare]);
        float grey = dot(c, vec3(0.3, 0.6, 0.1));
        c = look == 1 ? mix(vec3(0.30, 0.34, 0.41) + 0.16 * grey, r * 0.95, rare == 0 ? 0.0 : rare == 1 ? 0.30 : 0.80) : mix(vec3(0.13, 0.15, 0.24) + 0.10 * grey, r, wall ? 0.0 : rare < 2 ? 0.06 : 0.65);
    }
    if (state == 1) c = mix(c, vec3(0.95, 0.45, 0.15), 0.35);
    if (state == 2) c = mix(vec3(0.30, 0.10, 0.08), vec3(0.62, 0.20, 0.13), wall ? 0.4 : 0.8);
    return c;
}

vec4 mapGround(int look, int id) {
    vec3 c = mapHex(MAP_COLOURS[id]);
    float grey = dot(c, vec3(0.3, 0.6, 0.1));
    bool sea = c.b > c.r + 0.2;
    if (look == 0) return vec4(sea ? vec3(0.17, 0.42, 0.62) : mix(vec3(grey), c, 0.7) * 0.72, 1.0);
    return vec4(look == 1 ? (sea ? vec3(0.10, 0.17, 0.27) : vec3(0.10 + 0.13 * grey, 0.115 + 0.135 * grey, 0.14 + 0.15 * grey)) : (sea ? vec3(0.05, 0.10, 0.22) : vec3(0.07 + 0.06 * grey, 0.08 + 0.06 * grey, 0.13 + 0.08 * grey)), 1.0);
}

void cityMap(int side, inout vec3 pos, inout vec2 uv, inout vec4 color) {
    vec2 window = 2.0 / abs(vec2(ProjMat[0][0], ProjMat[1][1]));
    vec2 corner = vec2((gl_VertexIndex & 3) >= 2 ? 1.0 : 0.0, ((gl_VertexIndex + 1) & 3) >= 2 ? 1.0 : 0.0);
    int band = int(floor((floor(window.x * 0.5 + 0.01) - pos.x) / 8.0 + 0.9));
    float high = float(band & 63) * 2.0;
    int id = (band >> 6) & 63, rare = ((band >> 12) & 31) % 5, state = ((band >> 12) & 31) / 5, size = (band >> 17) & 7;
    ivec3 c = ivec3(round(color.rgb * 255.0));
    vec2 a = vec2(c.rg), b = a + vec2(float(c.b >> 4), float(c.b & 15)) + 1.0;
    if (side < 100) {
        int look = side / 10 - 1, piece = side % 10;
        vec2 middle = vec2(floor(window.x + 0.01) - 44.0, 44.0), at;     // the map is 80 x 80, 4 from the corner
        vec3 cam = vec3(CameraBlockPos) - CameraOffset;
        float tilt = look == 1 ? 1.0 : 0.82, lift = look == 1 ? 0.0 : 0.42, zoom = 0.5, kind = 7.0;
        vec4 paint = vec4(0.0);
        if (piece == 0) { a = vec2(0.0, float(c.r)); b = vec2(float(c.b), float(c.g)); }
        vec2 p = (mix(a, b, corner) * 4.0 - cam.xz) * vec2(zoom, zoom * tilt);
        if (piece <= 1) paint = mapGround(look, id);
        else if (piece == 2) {
            p.y = (b.y * 4.0 - cam.z) * zoom * tilt - high * lift * zoom * (1.0 - corner.y);
            paint = vec4(mapTint(look, id, rare, state, true) * 0.62, 1.0);
        } else if (piece == 3) {
            p.y -= high * lift * zoom;
            paint = vec4(mapTint(look, id, rare, state, false) + (look == 2 && state < 2 ? 0.11 : 0.0), 1.0);
        } else if (piece == 4) { // under everything
            p = (corner * 2.0 - 1.0) * 42.0;
            paint = vec4(0.04, 0.045, 0.055, 1.0);
        } else if (piece == 7) { // the edge, over everything
            p = (corner * 2.0 - 1.0) * 42.0;
            paint = vec4(1.0);
            kind = look == 2 ? 13.0 : 11.0;
        } else if (piece == 5 || piece == 8) { // somebody: x and z have 10 bits, then 4 for the colour
            int all = c.r << 16 | c.g << 8 | c.b;
            vec2 q = (vec2(float(all >> 14), float((all >> 4) & 1023)) + 0.5 - cam.xz) * vec2(zoom, zoom * tilt);
            q = look == 2 ? q * min(1.0, 36.0 / max(length(q), 0.01)) : clamp(q, vec2(-36.0), vec2(36.0));
            p = q + (corner * 2.0 - 1.0) * 4.0;
            int k = all & 15;
            paint = vec4(k == 0 ? vec3(0.35, 0.75, 1.0) : k == 1 ? vec3(0.42, 0.90, 0.40) : k == 2 ? vec3(1.0, 0.82, 0.29) : vec3(1.0, 0.42, 0.37), 1.0);
            kind = piece == 5 ? 3.0 : 5.0;
        } else if (piece == 6) { // the player: red is the way they look
            float turn = float(c.r) / 256.0 * 6.2831853;
            vec2 q = (corner * 2.0 - 1.0) * 6.0;
            p = vec2(q.x * cos(turn) - q.y * sin(turn), q.x * sin(turn) + q.y * cos(turn));
            paint = vec4(1.0);
            kind = 4.0;
        }
        bool house = piece == 2 || piece == 3;
        if (kind == 7.0) p = clamp(p, vec2(-42.0), vec2(42.0));
        uv = house ? corner : kind >= 10.0 ? p : corner * 2.0 - 1.0;
        pos.xy = middle + p;
        color = vec4(mapPack(paint.rgb), 0.98 + floor(ScreenSize.y / window.y + 0.5), float(look), 2.0 + (house ? 14.0 : kind));
        return;
    }
    side -= 100;
    int look = side / 96, zoom = side / 32 % 3, turned = side / 8 % 4, piece = side % 8;
    vec2 middle = vec2(floor(window.x * 0.5 + 0.01), pos.y - corner.y);
    int fits = 0;
    for (int i = 0; i < 3; i++) if (all(greaterThanEqual(window + 0.01, SIZES[i]))) fits = i + 1;
    float page = fits == 0 ? 1.0 : fits == 1 ? 1.5 : fits == 2 ? 2.0 : 2.4, cells = MAP_CELLS[size];
    if (piece == 0) { a = vec2(0.0, float(c.r)); b = vec2(cells, float(c.g)); }
    // The city turns by quarters, so the server can send everything in the order in which it has to be drawn.
    vec2 m = turned == 0 ? a : turned == 1 ? vec2(a.y, cells - b.x) : turned == 2 ? cells - b : vec2(cells - b.y, a.x);
    vec2 n = turned == 0 ? b : turned == 1 ? vec2(b.y, cells - a.x) : turned == 2 ? cells - a : vec2(cells - a.y, b.x);
    vec3 p;
    vec3 paint = mapTint(look, id, rare, state, piece == 2 || piece == 3);
    float kind = 0.0, shade = 1.0;
    if (piece <= 1) { p = vec3(mix(m, n, corner), 0.0); paint = mapGround(look, id).rgb; uv = corner * (n - m) * 4.0; kind = piece == 0 ? 0.0 : 8.0; }
    else if (piece == 2) { p = vec3(mix(m.x, n.x, corner.x), n.y, high * (1.0 - corner.y)); shade = 0.78; uv = vec2(corner.x * (n.x - m.x) * 4.0, p.z); kind = 1.0; }
    else if (piece == 3) { p = vec3(n.x, mix(n.y, m.y, corner.x), high * (1.0 - corner.y)); shade = 0.55; uv = vec2(corner.x * (n.y - m.y) * 4.0, p.z); kind = 1.0; }
    else if (piece == 4) { p = vec3(mix(m, n, corner), high); uv = corner; kind = 2.0; }
    else {
        p = vec3((m + n) * 0.5, high);
        if (state == 4 && id == 1) { // the player: always right, also while the page is open
            vec2 q = (vec3(CameraBlockPos) - CameraOffset).xz / 4.0;
            p.xy = turned == 0 ? q : turned == 1 ? vec2(q.y, cells - q.x) : turned == 2 ? cells - q : vec2(cells - q.y, q.x);
        }
    }
    float turn = 0.7854 + 0.20 * sin(GameTime * 24000.0 / 1200.0 * 6.2831853 * 2.0);
    const float SIN = 0.60, COS = 0.80;    // how steep the camera looks down
    float big = page * 148.0 / (cells * 4.0 * 1.4142 * SIN + 50.0 * COS) * (zoom == 0 ? 1.0 : zoom == 1 ? 1.8 : 3.2);
    vec2 aim = vec2(cells * 0.5);
    if (zoom > 0) {
        vec3 cam = vec3(CameraBlockPos) - CameraOffset;
        vec2 q = clamp(cam.xz / 4.0, vec2(0.0), vec2(cells));
        aim = turned == 0 ? q : turned == 1 ? vec2(q.y, cells - q.x) : turned == 2 ? cells - q : vec2(cells - q.y, q.x);
    }
    vec2 r = (p.xy - aim) * 4.0;
    vec2 s = vec2(r.x * cos(turn) - r.y * sin(turn), (r.x * sin(turn) + r.y * cos(turn)) * SIN - p.z * COS + (zoom == 0 ? 50.0 * COS * 0.55 : 0.0)) * big;
    s.x -= 40.0 * page;      // the list of places stands on the right
    if (piece == 5) { // a pin, always equally big
        bool pin = state < 3;
        s += (pin ? vec2(corner.x * 2.0 - 1.0, corner.y * 2.0 - 2.0) * vec2(6.0, 8.0) : (corner * 2.0 - 1.0) * vec2(5.0)) * page;
        uv = corner * 2.0 - 1.0;
        kind = pin ? 6.0 : state == 3 ? 5.0 : 3.0;
        paint = state == 0 ? vec3(0.35, 0.75, 1.0) : state == 1 ? vec3(0.42, 0.90, 0.40) : state == 2 ? vec3(1.0, 0.82, 0.29) : state == 3 ? mapHex(MAP_RARE[rare]) : id == 1 ? vec3(1.0) : vec3(0.35, 0.75, 1.0);
    }
    if (piece == 6 && id == 0) { // the window of the map
        s = (vec2(-152.0, -77.0) + corner * vec2(304.0, 154.0)) * page;
        kind = 9.0;
        paint = vec3(0.0);
        shade = 0.5;
    } else if (piece == 6) { // a box of the page: red = x / 2, green = y, blue = (wide / 8 - 1) * 16 + high / 4 - 1. The colour says which kind
        s = (vec2(float(c.r) * 2.0 - 160.0, float(c.g) - 98.0) + corner * vec2(float((c.b >> 4) + 1) * 8.0, float((c.b & 15) + 1) * 4.0)) * page;
        kind = 9.0;
        paint = vec3(0.0);
        uv = corner * vec2(float((c.b >> 4) + 1) * 8.0, float((c.b & 15) + 1) * 4.0);
        shade = 0.5;
    }
    // Nothing is drawn outside of the window in the page: its middle and how wide it is, in pixels of the screen.
    float pixel = ScreenSize.y / window.y;
    shade = min(shade, 0.98) + floor(152.0 * page * pixel + 0.5);
    kind += 32.0 * floor(ScreenSize.y - middle.y * pixel + 0.5);
    pos.xy = middle + s;
    color = vec4(mapPack(paint), shade, piece == 6 ? float(id) : float(look) + float((c.r * 7 + c.g * 13) & 63) / 64.0, 2.0 + kind);
}
