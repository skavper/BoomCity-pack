// ===== CITY MAP: the minimap and the big map. CityMap.java of BoomVoxels sends them, tools/map in BoomCity-pack makes the font =====
// Every piece is one letter: a side of a box, a piece of ground, a dot. The letter says what it is, by how much too low it stands (SMOOTH_LOW * side):
//   10 + piece = the minimap.   100 + size of the page * 96 + zoom * 32 + quarter * 8 + piece = the big map
// The colour of the text is where it is, in squares of 4 blocks: red = x, green = z, blue = (wide - 1) * 16 + (deep - 1).
// Spaces before the letter move it 8 pixels to the left for every 1 of: height / 2 + colour * 64 + (rarity + 5 * state) * 4096 + size of the city * 131072.
// This knows where the player is in every frame, so nothing has to be sent while they walk.
const int MAP_COLOURS[64] = int[64](@PALETTE@);
const int MAP_RARE[5] = int[5](0x8A93A0, 0x5CCB57, 0x4B93F5, 0xB067F0, 0xFFAE2B);
const float MAP_CELLS[8] = float[8](61.0, 74.0, 94.0, 114.0, 134.0, 154.0, 174.0, 200.0);

float mapPack(vec3 c) { ivec3 i = ivec3(clamp(c, 0.0, 1.0) * 63.0 + 0.5); return float(i.r * 4096 + i.g * 64 + i.b); }
vec3 mapHex(int c) { return vec3(float((c >> 16) & 255), float((c >> 8) & 255), float(c & 255)) / 255.0; }

// The colour of a building. wall: a wall and not a roof. state: 0 whole, 1 damaged, 2 gone
vec3 mapTint(int id, int state, bool wall) {
    vec3 c = mapHex(MAP_COLOURS[id]);
    c = mix(vec3(dot(c, vec3(0.3, 0.6, 0.1))), c, 0.80) * 0.90 + 0.035;
    if (state == 1) c = mix(c, vec3(0.95, 0.45, 0.15), 0.35);
    if (state == 2) c = mix(vec3(0.30, 0.10, 0.08), vec3(0.62, 0.20, 0.13), wall ? 0.4 : 0.8);
    return c;
}

vec3 mapGround(int id) {
    vec3 c = mapHex(MAP_COLOURS[id]);
    return c.b > c.r + 0.2 ? vec3(0.17, 0.42, 0.62) : mix(vec3(dot(c, vec3(0.3, 0.6, 0.1))), c, 0.7) * 0.72;
}

// How much is still missing of the way that something went in the last 2 ticks, 1 to 0. So it glides, although the server only speaks 20 times in a second.
float mapLate(float tick, float clock) {
    float age = mod(GameTime * 24000.0 - tick, clock);
    return age > clock - 3.0 ? 1.0 : 1.0 - min(age * 0.5, 1.0);
}

void cityMap(int side, inout vec3 pos, inout vec2 uv, inout vec4 color) {
    vec2 window = 2.0 / abs(vec2(ProjMat[0][0], ProjMat[1][1]));
    // Which corner of the letter this is. Not from gl_VertexIndex, which does not start at a whole letter when other things are drawn with it. Minecraft puts letters
    // 0.01 inside of their pixels in pictures of 256 x 256.
    vec2 corner = step(0.5, fract(UV0 * 256.0));
    int band = int(floor((floor(window.x * 0.5 + 0.01) - pos.x) / 8.0 + 0.9));
    float high = float(band & 63) * 2.0;
    int id = (band >> 6) & 63, rare = ((band >> 12) & 31) % 5, state = ((band >> 12) & 31) / 5, size = (band >> 17) & 7;
    ivec3 c = ivec3(round(color.rgb * 255.0));
    vec2 a = vec2(c.rg), b = a + vec2(float(c.b >> 4), float(c.b & 15)) + 1.0;
    if (side < 100) {
        int piece = side - 10;
        vec2 middle = vec2(floor(window.x + 0.01) - 44.0, 44.0);     // the map is 80 x 80, 4 from the corner
        float kind = 7.0, scale = floor(ScreenSize.y / window.y + 0.5), seed = 0.0;
        // 3 pixels for a square of 4 blocks, seen from above, and houses rise by whole pixels: so everything stands on one grid. The player moves that grid by the
        // smallest step the screen has, all of it at once. If every edge was rounded alone, the houses would wobble.
        const float ZOOM = 0.75;
        vec2 cam = floor((vec3(CameraBlockPos) - CameraOffset).xz * ZOOM * scale + 0.5) / scale;
        float lift = floor(high * 0.2 + 0.5);
        // Here the third number says how much of the house is gone, 0 to 31. It turns red from the first hit on.
        const vec3 HURT = vec3(0.80, 0.22, 0.14);
        int gone = (band >> 12) & 31;
        float hurt = gone == 0 ? 0.0 : 0.25 + 0.6 * float(gone) / 31.0;
        vec3 paint = vec3(0.0);
        if (piece == 0) { a = vec2(0.0, float(c.r)); b = vec2(float(c.b), float(c.g)); }
        vec2 p = mix(a, b, corner) * 3.0 - cam;
        if (piece <= 1) paint = mapGround(id);
        else if (piece == 2) {
            p.y = b.y * 3.0 - cam.y - lift * (1.0 - corner.y);
            paint = mix(mapTint(id, 0, true), HURT, hurt) * 0.62;
        } else if (piece == 3) {
            p.y -= lift;
            paint = mix(mapTint(id, 0, false), HURT, hurt);
        } else if (piece == 4) { // under everything
            p = (corner * 2.0 - 1.0) * 42.0;
            paint = vec3(0.04, 0.045, 0.055);
        } else if (piece == 7) { // the edge, over everything
            p = (corner * 2.0 - 1.0) * 42.0;
            paint = vec3(1.0);
            kind = 11.0;
        } else if (piece == 5 || piece == 8) { // somebody. The colour is x and z in quarters of a block, 12 bits each. The spaces say how far that is from 2 ticks ago
            int all = c.r << 16 | c.g << 8 | c.b, k = size;
            vec2 now = vec2(float(all >> 12), float(all & 4095)), way = vec2(float(band & 63), float(id)) - 32.0;
            now = (now - way * mapLate(float((band >> 12) & 31), 30.0)) * 0.25;
            vec2 q = clamp(floor(now * ZOOM * scale + 0.5) / scale - cam, vec2(-36.0), vec2(36.0));
            p = q + (corner * 2.0 - 1.0) * 4.0;
            paint = k == 0 ? vec3(0.35, 0.75, 1.0) : k == 1 ? vec3(0.42, 0.90, 0.40) : k == 2 ? vec3(1.0, 0.82, 0.29) : vec3(1.0, 0.42, 0.37);
            kind = piece == 5 ? 12.0 : 13.0;
        } else if (piece == 6) { // the player: red is the way they look, green how far that is from 2 ticks ago, blue the tick
            seed = (float(c.r) - float(c.g - 128) * mapLate(float(c.b), 240.0)) / 256.0 * 6.2831853;
            p = (corner * 2.0 - 1.0) * 7.0;
            paint = vec3(1.0);
            kind = 4.0;
        }
        if (piece == 9) { // the arrow of the objective, in its box at the top: see goal() in Hud.java. The spaces say how far it is from the middle of the screen, the line of
            // the box, and 1 = the player is there. Red is the way to go, 0 = straight on, green how far that is from 2 ticks ago, blue the tick
            vec2 at = vec2(floor(window.x * 0.5 + 0.01) + float((band & 4095) - 2048), 20.0 + 17.0 * float(((band >> 12) & 31) - 1));
            uv = (corner * 2.0 - 1.0) * 13.0;
            pos.xy = at + uv + vec2(0.0, size == 1 ? 2.0 * sin(GameTime * 24000.0 * 0.5236) : 0.0);
            color = vec4(mapPack(vec3(1.0, 0.42, 0.37)), 0.98 + scale, (float(c.r) - float(c.g - 128) * mapLate(float(c.b), 240.0)) / 256.0 * 6.2831853, 17.0);
            return;
        }
        bool house = piece == 2 || piece == 3;
        if (kind == 7.0) p = clamp(p, vec2(-42.0), vec2(42.0));
        uv = house ? corner : kind == 11.0 ? p : (corner * 2.0 - 1.0) * 4.0;
        pos.xy = middle + p;
        color = vec4(mapPack(paint), 0.98 + scale, seed, 2.0 + (house ? 14.0 : kind));
        return;
    }
    // ----- the big map -----
    side -= 100;
    float page = side < 96 ? 1.0 : side < 192 ? 1.5 : side < 288 ? 2.0 : 2.4, cells = MAP_CELLS[size];
    side %= 96;
    int zoom = side / 32, turned = side / 8 % 4, piece = side % 8;
    vec2 middle = vec2(floor(window.x * 0.5 + 0.01), pos.y - corner.y);
    if (piece == 0) { a = vec2(0.0, float(c.r)); b = vec2(cells, float(c.g)); }
    // The city turns by quarters, so the server can send everything in the order in which it has to be drawn.
    vec2 m = turned == 0 ? a : turned == 1 ? vec2(a.y, cells - b.x) : turned == 2 ? cells - b : vec2(cells - b.y, a.x);
    vec2 n = turned == 0 ? b : turned == 1 ? vec2(b.y, cells - a.x) : turned == 2 ? cells - a : vec2(cells - a.y, b.x);
    vec3 p;
    vec3 paint = mapTint(id, state, piece == 2 || piece == 3);
    float kind = 0.0, shade = 1.0;
    if (piece <= 1) { p = vec3(mix(m, n, corner), 0.0); paint = mapGround(id); uv = corner * (n - m) * 4.0; kind = piece == 0 ? 0.0 : 8.0; }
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
    color = vec4(mapPack(paint), shade, piece == 6 ? float(id) : float((c.r * 7 + c.g * 13) & 63) / 64.0, 2.0 + kind);
}
