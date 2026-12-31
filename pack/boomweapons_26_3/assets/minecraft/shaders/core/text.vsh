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
const float NARROW_LOW = 140.0;   // but only what stands this near to the bottom. The weapon list starts 122 above it.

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
#ifndef AFFECTED_BY_FOG_AND_LIGHT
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

#endif
// ===== end of SMOOTH HUD =====

// ===== CITY MENU: 48 pictures of a turning city lie on top of each other. The ones that are not seen now are thrown away here, before they cost anything.
// tools/citymenu/menu.glsl in BoomCity-pack draws the other ones and explains the numbers. =====
#if !defined(AFFECTED_BY_FOG_AND_LIGHT) && !defined(IS_GRAYSCALE) && !defined(IS_SEE_THROUGH)
uniform sampler2D Sampler0;
void menuCull(vec3 mark) {
    ivec3 data = ivec3(round(mark * 255.0));
    if (data.g >= 25 || textureSize(Sampler0, 0) != ivec2(256) || ivec4(round(texelFetch(Sampler0, ivec2(255), 0) * 255.0)) != ivec4(78, 29, 176, 255)) return;
    ivec3 what = ivec3(round(texelFetch(Sampler0, ivec2(254, 255), 0).rgb * 255.0));
    if (what.r != 5) return;
    float ticks = GameTime * 24000.0, turn = mod(ticks, 240.0) / 5.0 - float(what.b), age = mod(ticks - float(data.r + 240 * (data.b >> 4)), 2400.0);
    if (turn < -24.0) turn += 48.0;
    if (turn < -1.0 || turn >= 1.0 || (what.g != data.g % 5 && (what.g != data.g / 5 || (age > 6.5 && age < 2300.0)))) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
}
#endif
// ===== end of CITY MENU =====

void main() {
    vec3 pos = Position;
    vec2 uv = UV0;
    vec4 textColor = Color;
#ifndef AFFECTED_BY_FOG_AND_LIGHT
    if (ProjMat[3][3] == 1.0) { // 1.0 = flat screen drawing, not the 3D world
        ivec3 c = ivec3(round(Color.rgb * 255.0));
        if (c.rg == ivec2(253, 254) && c.b >= 240 && c.b <= 248) {
            textColor.rgb = vec3(1.0);
            vec2 window = 2.0 / abs(vec2(ProjMat[0][0], ProjMat[1][1]));
            // The page with these is 768 wide. When that is too wide for the window, the game puts it 10 from the left edge.
            if (c.b < 244) pos.x -= max(0.0, 394.0 - floor(window.x * 0.5));
            if (isHidden(c.b - 240, window)) pos.x -= 100000.0;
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
#if !defined(AFFECTED_BY_FOG_AND_LIGHT) && !defined(IS_GRAYSCALE) && !defined(IS_SEE_THROUGH)
    menuCull(Color.rgb);
#endif

#ifdef AFFECTED_BY_FOG_AND_LIGHT
    sphericalVertexDistance = fog_spherical_distance(Position);
    cylindricalVertexDistance = fog_cylindrical_distance(Position);
    vertexColor = Color * sample_lightmap(Sampler2, UV2);
#else
    vertexColor = textColor;
#endif
    texCoord0 = uv;
}
