// ===== CITY MAP: the minimap. CityMap.java of BoomVoxels sends them, tools/map in BoomCity-pack makes the font =====
// Every piece is one letter: a side of a box, a piece of ground, a dot. The letter says what it is, by how much too low it stands (SMOOTH_LOW * side):
//   10 + piece
// The colour of the text is where it is, in squares of 4 blocks: red = x, green = z, blue = (wide - 1) * 16 + (deep - 1).
// Spaces before the letter move it 8 pixels to the left for every 1 of: height / 2 + colour * 64 + damage * 4096 + kind of dot * 131072.
// This knows where the player is in every frame, so nothing has to be sent while they walk.
const int MAP_COLOURS[64] = int[64](@PALETTE@);

float mapPack(vec3 c) { ivec3 i = ivec3(clamp(c, 0.0, 1.0) * 63.0 + 0.5); return float(i.r * 4096 + i.g * 64 + i.b); }
vec3 mapHex(int c) { return vec3(float((c >> 16) & 255), float((c >> 8) & 255), float(c & 255)) / 255.0; }

// The colour of a building.
vec3 mapTint(int id) {
    vec3 c = mapHex(MAP_COLOURS[id]);
    return mix(vec3(dot(c, vec3(0.3, 0.6, 0.1))), c, 0.80) * 0.90 + 0.035;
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
    if (side >= 20) { card(side, pos, uv, color); return; }
    vec2 window = 2.0 / abs(vec2(ProjMat[0][0], ProjMat[1][1]));
    // Which corner of the letter this is. Not from gl_VertexIndex, which does not start at a whole letter when other things are drawn with it. Minecraft puts letters
    // 0.01 inside of their pixels in pictures of 256 x 256.
    vec2 corner = step(0.5, fract(UV0 * 256.0));
    int band = int(floor((floor(window.x * 0.5 + 0.01) - pos.x) / 8.0 + 0.9));
    float high = float(band & 63) * 2.0;
    int id = (band >> 6) & 63, gone = (band >> 12) & 31, size = (band >> 17) & 7;
    ivec3 c = ivec3(round(color.rgb * 255.0));
    vec2 a = vec2(c.rg), b = a + vec2(float(c.b >> 4), float(c.b & 15)) + 1.0;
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
    float hurt = gone == 0 ? 0.0 : 0.25 + 0.6 * float(gone) / 31.0;
    vec3 paint = vec3(0.0);
    if (piece == 0) { a = vec2(0.0, float(c.r)); b = vec2(float(c.b), float(c.g)); }
    vec2 p = mix(a, b, corner) * 3.0 - cam;
    if (piece <= 1) paint = mapGround(id);
    else if (piece == 2) {
        p.y = b.y * 3.0 - cam.y - lift * (1.0 - corner.y);
        paint = mix(mapTint(id), HURT, hurt) * 0.62;
    } else if (piece == 3) {
        p.y -= lift;
        paint = mix(mapTint(id), HURT, hurt);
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
}
