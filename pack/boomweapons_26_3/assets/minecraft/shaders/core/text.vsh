#version 330
#extension GL_ARB_separate_shader_objects : require

#if !defined(IS_GUI) && !defined(IS_SEE_THROUGH)
#define AFFECTED_BY_FOG_AND_LIGHT
#endif

#ifdef AFFECTED_BY_FOG_AND_LIGHT
#include <minecraft:fog.glsl>
#include <minecraft:sample_lightmap.glsl>
#endif

#include <minecraft:dynamictransforms.glsl>
#include <minecraft:projection.glsl>

layout(location = 0) in vec3 Position;
layout(location = 1) in vec4 Color;
layout(location = 2) in vec2 UV0;
#ifdef AFFECTED_BY_FOG_AND_LIGHT
layout(location = 3) in ivec2 UV2;
#endif

#ifdef AFFECTED_BY_FOG_AND_LIGHT
uniform sampler2D Sampler2;
layout(location = 0) out float sphericalVertexDistance;
layout(location = 1) out float cylindricalVertexDistance;
#endif

layout(location = 2) out vec4 vertexColor;
layout(location = 3) out vec2 texCoord0;

// Everything here that moves text is only for the flat screen. Without it the text over the heads of players is built much faster.
#if !defined(AFFECTED_BY_FOG_AND_LIGHT) && !defined(IS_SEE_THROUGH)
#define ON_SCREEN
#endif

#ifdef ON_SCREEN
// ===== DRAWN PICTURES: the pages of BoomVoxels that text.fsh draws (tools/citymenu in BoomCity-pack) =====
// Such a picture has a secret pixel in its last corner, and the alpha of the one beside it says how big it is: that + 1, a whole number of 16s. tools/pack_small.py
// makes them as small as it can, so they can be anywhere in the texture of the font. This tells text.fsh where: x, y and how big, or 0 when it is another picture.
uniform sampler2D Sampler0;
layout(location = 4) flat out ivec3 menuBox;

ivec3 findMenu() {
#ifndef IS_GRAYSCALE
    ivec2 all = textureSize(Sampler0, 0);
    if (all != ivec2(256)) return ivec3(0);
    vec2 at = UV0 * 256.0;                                    // 0.01 inside of the picture, so that tells which corner this is
    ivec2 far = ivec2(step(0.5, fract(at))), edge = ivec2(round(at));
    // all.x and not 256: otherwise the graphics card writes this out 16 times, and the game stands still while it does that
    for (int n = 16; n <= all.x; n += 16) {
        ivec2 from = edge - far * n, last = from + n - 1;
        if (min(from.x, from.y) >= 0 && max(last.x, last.y) < 256 && ivec4(round(texelFetch(Sampler0, last, 0) * 255.0)) == ivec4(78, 29, 176, 255)
                && int(round(texelFetch(Sampler0, last - ivec2(1, 0), 0).a * 255.0)) == n - 1) return ivec3(from, n);
    }
#endif
    return ivec3(0);
}
#endif

// ===== SCREEN LIST: everything on the server that is moved to its own place on the screen =====
// Text in the action bar with one of these EXACT colours is moved. Nothing else on the server may use these colours.
// x is then counted from that edge of the screen. The height is not changed: the glyph's ascent in the font sets it.
//
//   RIGHT EDGE  ammo box      #F5FFFD  #FFC04B  #FF5B4E  #5A5A61
//   RIGHT EDGE  weapon list   no colours: smooth text on side 2, see SMOOTH HUD below
//
// Keep the colours the same as in AmmoHud.java.
bool isRightEdge(ivec3 c) {
    return c == ivec3(245, 255, 253) || c == ivec3(255, 192, 75) || c == ivec3(255, 91, 78) || c == ivec3(90, 90, 97);
}
const float NARROW = 400.0;       // a window with fewer interface pixels than this is narrow
const float NARROW_LIFT = 44.0;   // there, it sits this much higher: above the hotbar, not on it
const float NARROW_LOW = 160.0;   // but only what stands this near to the bottom. The weapon list starts 142 above it.

// ===== MENUS: the server is never told how big a window is, but this shader knows =====
// Pictures with the colour #FDFEF0 to #FDFEF8 are only drawn in some windows. Nothing else on the server may use these colours. The menus of
// BoomVoxels use them (MenuArt.java, Fit): only the button that fits is seen, so a click on it tells the server the size.
//   blue 240 + size: seen when that size fits best, and in the middle of the window.
//        244 + size: seen when another one does.  248: never seen, so only without this shader
const vec2 SIZES[3] = vec2[3](vec2(500.0, 335.0), vec2(660.0, 425.0), vec2(790.0, 497.0)); // interface pixels that sizes 1, 2 and 3 need

bool isHidden(int mark, vec2 window) {
    int fits = 0;
    for (int i = 0; i < 3; i++) if (all(greaterThanEqual(window + 0.01, SIZES[i]))) fits = i + 1;
    return mark == 8 || (mark < 4 ? mark != fits : mark - 4 == fits);
}

// The same with more windows, for the shop: #FDFDF0 to #FDFDFC, ShopPage.java.
//   blue 240 + window: seen only in that window.  246 + window: seen in every other one.  252: never seen
// Window 0 is smaller than the first of these. Keep them the same as SIZES in tools/shop/make.py of BoomCity-pack.
const vec2 SHOP_SIZES[5] = vec2[5](vec2(420.0, 240.0), vec2(480.0, 264.0), vec2(620.0, 335.0), vec2(820.0, 425.0), vec2(980.0, 497.0));

bool isShopHidden(int mark, vec2 window) {
    int fits = 0;
    for (int i = 0; i < 5; i++) if (all(greaterThanEqual(window + 0.01, SHOP_SIZES[i]))) fits = i + 1;
    return mark == 12 || (mark < 6 ? mark != fits : mark - 6 == fits);
}
// ===== end of the list =====

#if !defined(AFFECTED_BY_FOG_AND_LIGHT) || !defined(IS_GRAYSCALE)
#include <minecraft:globals.glsl>
#endif

// ===== SMOOTH HUD: text that moves by itself in every frame. Smooth.java makes it =====
// The font puts the text 10000 pixels too low for each side number, so normal text can never be taken for smooth text.
//   side 1 = middle of the screen, 2 = right edge, 3 = left edge. 4 is the party list, which only goes to the left edge,
//   and 5 the server box of operators, which only goes to the right edge. 6 is the list of broken blocks, 7 and 8 the level bar
// boomweapons:space puts it 4096 * band too far right.  band = look + 8 * easing
// The colour is not a colour, it holds the move:
//   red   = start: world game time modulo 240, or 255 = stands still
//   green = 128 + pixels away from its place at the start
//   blue  = (ticks - 1) * 16 + kind * 4 + fade
//           kind: 0 none, 1 up and down, 2 left and right, 3 only the right side of each letter (a strip that gets shorter)
//           fade: 0 none, 1 in, 2 out
// The text always ENDS where it is really placed. A wrong clock can never leave it in a wrong place.
#ifdef ON_SCREEN
const float SMOOTH_LOW = 10000.0;
const float SMOOTH_BAND = 4096.0;
const float SMOOTH_CLOCK = 240.0;  // 24000 can be divided by it, so there is no jump when GameTime starts again from 0
const float SMOOTH_EARLY = 200.0;  // an age above this = the clock of the player is not at the start yet
const vec3 SMOOTH_LOOK[8] = vec3[8](
    vec3(1.0),                          // 0 white
    vec3(255.0, 192.0, 74.0) / 255.0,   // 1 orange, low
    vec3(255.0, 91.0, 77.0) / 255.0,    // 2 red, almost empty
    vec3(255.0, 200.0, 61.0) / 255.0,   // 3 gold, XP
    vec3(255.0, 74.0, 61.0) / 255.0,    // 4 red, kill
    vec3(90.0, 90.0, 97.0) / 255.0,     // 5 dark grey, used up
    vec3(180.0, 180.0, 186.0) / 255.0,  // 6 light grey
    vec3(20.0, 22.0, 22.0) / 255.0);    // 7 almost black

float smoothEase(int ease, float p) {
    float q = 1.0 - p;
    if (ease == 1) return p;                                          // even speed
    if (ease == 2) return p * p * (3.0 - 2.0 * p);                    // soft start and soft end
    if (ease == 3) return 1.0 - 2.7 * q * q * q + 1.7 * q * q;        // goes a little too far and comes back
    return 1.0 - q * q * q;                                           // fast start, soft end
}

// Puts pos in its place for this frame and returns the real colour.
vec4 smoothText(int side, inout vec3 pos, vec4 mark) {
    pos.y -= SMOOTH_LOW * float(side);
    int band = int(floor((pos.x + 1200.0) / SMOOTH_BAND));
    pos.x -= SMOOTH_BAND * float(band);
    vec4 color = vec4(SMOOTH_LOOK[band & 7], mark.a);
    ivec3 m = ivec3(round(mark.rgb * 255.0));
    if (m.r < 240) {
        float age = mod(GameTime * 24000.0 - float(m.r), SMOOTH_CLOCK);
        if (age > SMOOTH_EARLY) age = 0.0;
        float e = smoothEase((band >> 3) & 3, clamp(age / float((m.b >> 4) + 1), 0.0, 1.0));
        int kind = (m.b >> 2) & 3, fade = m.b & 3;
        float onePixel = ScreenSize.y * abs(ProjMat[1][1]) * 0.5;     // real pixels in one interface pixel
        float away = round(float(m.g - 128) * (1.0 - e) * onePixel) / onePixel;
        if (kind == 1) pos.y += away;
        if (kind == 2 || (kind == 3 && (gl_VertexIndex & 3) >= 2)) pos.x += away;
        if (fade == 1) color.a *= clamp(e, 0.0, 1.0);
        if (fade == 2) color.a *= clamp(1.0 - e, 0.0, 1.0);
    }
    return color;
}

// ===== BROKEN BLOCKS: the list over the weapon box. Feed.java of BoomVoxels makes it =====
// Side 6, on the right edge. The font puts it at the bottom of the screen, and a space moves it 512 * band too far right:
//   band = 2 * pixels over the bottom of the screen + 1 for gold
// The colour holds the move, a bit like above:
//   red   = start, the same as above
//   green = 128 + pixels too low at the start (at most 126)
//   blue  = (ticks / 2 - 1) * 32 + 16 for the shadow of a letter + kind * 4 + fade
//           kind: 0 up and down, 1 comes in from the right, 2 goes out to the right
const float FEED_BAND = 512.0;
const float FEED_IN = 70.0, FEED_OUT = 30.0;

vec4 feedText(inout vec3 pos, vec4 mark, float middle) {
    pos.y -= SMOOTH_LOW * 6.0;
    int band = int(floor((pos.x - middle + 400.0) / FEED_BAND));
    pos.x -= FEED_BAND * float(band);
    pos.y -= float(band >> 1);
    ivec3 m = ivec3(round(mark.rgb * 255.0));
    vec4 color = vec4((band & 1) == 1 ? vec3(255.0, 210.0, 74.0) / 255.0 : vec3(1.0), mark.a);
    if ((m.b & 16) != 0) color.rgb *= 0.25;
    if (m.r < 240) {
        float age = mod(GameTime * 24000.0 - float(m.r), SMOOTH_CLOCK);
        if (age > SMOOTH_EARLY) age = 0.0;
        float p = clamp(age / float(((m.b >> 5) + 1) * 2), 0.0, 1.0), e = smoothEase(0, p);
        int kind = (m.b >> 2) & 3, fade = m.b & 3;
        float onePixel = ScreenSize.y * abs(ProjMat[1][1]) * 0.5;
        pos.y += round(float(m.g - 128) * (1.0 - e) * onePixel) / onePixel;
        if (kind == 1) pos.x += round(FEED_IN * (1.0 - smoothEase(3, p)) * onePixel) / onePixel;
        if (kind == 2) pos.x += round(FEED_OUT * e * onePixel) / onePixel;
        if (fade == 1) color.a *= e;
        if (fade == 2) color.a *= 1.0 - p;
    }
    return color;
}

// ===== LEVEL BAR: the box with the level and the XP, at the bottom in the middle. Hud.java of BoomVoxels makes it =====
// Side 7 = the box and the words, with their real colours. Side 8 = the full bar, which is cut off where the XP end. 2000 pixels lower is the shine
// that runs over it all the time, and 4000 lower the white flash of what is new. The colour of all three holds the move:
//   red = start, the same as above.  green = pixels of the bar at the start.  blue = at the end
// The font puts everything as far over the bottom as it says, and what is above the hotbar of the lobby 500 pixels lower.
// In windows this wide the box would touch the buttons left of the ammo box, so there it sits higher.
const float LEVEL_TICKS = 10.0, LEVEL_FLASH = 20.0, LEVEL_WIDE = 182.0;
const float LEVEL_SHINE = 28.0, LEVEL_EVERY = 60.0, LEVEL_RUNS = 36.0;     // how wide the shine is, and in ticks how often it comes and how long it runs
const vec2 LEVEL_TIGHT = vec2(400.0, 475.0);
const float LEVEL_LIFT = 26.0;

// what: 0 = the full bar, 1 = the shine, 2 = the flash
void levelBar(int what, inout vec3 pos, inout vec2 uv, inout vec4 color) {
    ivec3 m = ivec3(round(color.rgb * 255.0));
    float age = mod(GameTime * 24000.0 - float(m.r), SMOOTH_CLOCK);
    if (age > SMOOTH_EARLY) age = 0.0;
    if (m.r >= 240) age = 1000.0;
    float start = 0.0, end = mix(float(m.g), float(m.b), smoothEase(0, clamp(age / LEVEL_TICKS, 0.0, 1.0)));
    float wide = LEVEL_WIDE, at = 0.0;
    if (what == 1) {
        wide = LEVEL_SHINE;
        at = mix(-LEVEL_SHINE, LEVEL_WIDE, min(mod(GameTime * 24000.0, LEVEL_EVERY) / LEVEL_RUNS, 1.0));
    }
    if (what == 2) {
        start = min(float(m.g), end);
        color.a *= 1.0 - clamp(age / LEVEL_FLASH, 0.0, 1.0);
    }
    color.rgb = vec3(1.0);
    // Only what lies between start and end is seen. Minecraft puts the letters in pictures of 256 x 256.
    float side = (gl_VertexIndex & 3) >= 2 ? wide : 0.0, to = clamp(at + side, start, end);
    pos.x += to - side;
    uv.x += (to - at - side) / 256.0;
}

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
// ===== CITY MAP: the minimap. CityMap.java of BoomVoxels sends them, tools/map in BoomCity-pack makes the font =====
// Every piece is one letter: a side of a box, a piece of ground, a dot. The letter says what it is, by how much too low it stands (SMOOTH_LOW * side):
//   10 + piece
// The colour of the text is where it is, in squares of 4 blocks: red = x, green = z, blue = (wide - 1) * 16 + (deep - 1).
// Spaces before the letter move it 8 pixels to the left for every 1 of: height / 2 + colour * 64 + damage * 4096 + kind of dot * 131072.
// This knows where the player is in every frame, so nothing has to be sent while they walk.
const int MAP_COLOURS[64] = int[64](0,8368696,16247203,13092807,16711680,10526975,10987431,31744,16777215,10791096,9923917,7368816,4210943,9402184,16776437,14188339,11685080,6724056,15066419,8375321,15892389,5000268,10066329,5013401,8339378,3361970,6704179,6717235,10040115,1644825,16445005,6085589,4882687,55610,8476209,7340544,13742497,10441252,9787244,7367818,12223780,6780213,10505550,3746083,8874850,5725276,8014168,4996700,4993571,5001770,9321518,2430480,12398641,9715553,6035741,1474182,3837580,5647422,1356933,6579300,14200723,8365974,0,0);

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
// ===== end of CITY MAP =====
#endif
// ===== end of SMOOTH HUD =====

void main() {
    vec3 pos = Position;
    vec2 uv = UV0;
    vec4 textColor = Color;
#ifdef ON_SCREEN
    menuBox = findMenu();
    if (ProjMat[3][3] == 1.0) { // 1.0 = flat screen drawing, not the 3D world
        ivec3 c = ivec3(round(Color.rgb * 255.0));
        if (c.rg == ivec2(253, 254) && c.b >= 240 && c.b <= 248) {
            textColor.rgb = vec3(1.0);
            vec2 window = 2.0 / abs(vec2(ProjMat[0][0], ProjMat[1][1]));
            // The page with these is 768 wide. When that is too wide for the window, the game puts it 10 from the left edge.
            if (c.b < 244) pos.x -= max(0.0, 394.0 - floor(window.x * 0.5));
            if (isHidden(c.b - 240, window)) pos.x -= 100000.0;
        }
        if (c.rg == ivec2(253, 253) && c.b >= 240 && c.b <= 252) {
            textColor.rgb = vec3(1.0);
            vec2 window = 2.0 / abs(vec2(ProjMat[0][0], ProjMat[1][1]));
            if (c.b < 246) pos.x -= max(0.0, 394.0 - floor(window.x * 0.5));
            if (isShopHidden(c.b - 240, window)) pos.x -= 100000.0;
        }
        // MONEY: the $1.00 popups of BoomVoxels. The blue is 10 + 28 * row + age in ticks, see Pop in BoomUI.java.
        if ((c.rg == ivec2(86, 255) || c.rg == ivec2(22, 63)) && c.b >= 10 && c.b < 94) {
            float age = float((c.b - 10) % 28);
            float up = clamp((age - 3.0) / 24.0, 0.0, 1.0);
            pos.y += 22.0 - 17.0 * float((c.b - 10) / 28) - round(16.0 * (1.0 - (1.0 - up) * (1.0 - up)));
            textColor = vec4((c.g == 255 ? vec3(85.0, 255.0, 85.0) : vec3(21.0, 63.0, 21.0)) / 255.0, Color.a * clamp((28.0 - age) / 11.0, 0.0, 1.0));
        }
        bool toRight = isRightEdge(c), toLeft = false;
        int side = int(floor((pos.y + 2000.0) / SMOOTH_LOW));
        float restY = pos.y; // its real height when it stands still, so nothing jumps while it moves
        if (side >= 1 && side <= 3) {
            restY -= SMOOTH_LOW * float(side);
            textColor = smoothText(side, pos, Color);
            toRight = side == 2;
            toLeft = side == 3;
        }
        // PARTY LIST: the list on the left of BoomVoxels, see Hud.java. It has its real colours, because of the heads.
        if (side == 4) {
            pos.y -= SMOOTH_LOW * 4.0;
            restY = 0.0;
            toRight = false;
            toLeft = true;
        }
        // SERVER BOX: memory, CPU and tick time for operators, in the top right corner. Also from Hud.java, with its real colours.
        if (side == 5) {
            pos.y -= SMOOTH_LOW * 5.0;
            restY = 0.0;
            toRight = true;
            toLeft = false;
        }
        // BROKEN BLOCKS
        if (side == 6) {
            pos = Position;
            textColor = feedText(pos, Color, floor(1.0 / ProjMat[0][0] + 0.01));
            restY = 1000000.0;
            toRight = true;
            toLeft = false;
        }
        // LEVEL BAR
        if (side == 7 || side == 8) {
            vec2 window = 2.0 / abs(vec2(ProjMat[0][0], ProjMat[1][1]));
            pos = Position;
            pos.y -= SMOOTH_LOW * float(side);
            int what = pos.y > 3000.0 ? 2 : pos.y > 1000.0 ? 1 : 0;
            pos.y -= 2000.0 * float(what);
            bool lobby = pos.y > 200.0;
            if (lobby) pos.y -= 500.0;
            else if (window.x >= LEVEL_TIGHT.x && window.x < LEVEL_TIGHT.y) pos.y -= LEVEL_LIFT;
            pos.y += floor(window.y + 0.01);
            textColor = Color;
            if (side == 8) levelBar(what, pos, uv, textColor);
            toRight = toLeft = false;
        }
        if (side >= 10) {
            pos = Position;
            pos.y -= SMOOTH_LOW * float(side);
            textColor = Color;
            cityMap(side, pos, uv, textColor);
            toRight = toLeft = false;
        }
        if (toRight || toLeft) {
            float guiWidth = 2.0 / ProjMat[0][0];
            float toEdge = floor(guiWidth * 0.5 + 0.01); // from the middle of the screen to the edge
            pos.x += toRight ? toEdge : -toEdge;
            float guiHeight = 2.0 / abs(ProjMat[1][1]);
            if (guiWidth < NARROW && restY > guiHeight - NARROW_LOW) pos.y -= NARROW_LIFT;
        }
    }
#endif
    gl_Position = ProjMat * ModelViewMat * vec4(pos, 1.0);

#ifdef AFFECTED_BY_FOG_AND_LIGHT
    sphericalVertexDistance = fog_spherical_distance(Position);
    cylindricalVertexDistance = fog_cylindrical_distance(Position);
    vertexColor = Color * sample_lightmap(Sampler2, UV2);
#else
    vertexColor = textColor;
#endif
    texCoord0 = uv;
}
