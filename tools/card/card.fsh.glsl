// ===== CARD: "WELL DONE!", see tools/card. vertexColor: red = age in ticks, blue = pixels of the screen for one of the interface =====
// The letters W E L D O N ! are 9 squares high. Each number is a row of one, its first bit is on the left.
const int CARD_ABC[63] = int[63](455, 455, 471, 471, 511, 511, 511, 495, 198, 63, 63, 7, 31, 31, 7, 7, 63, 63, 7, 7, 7, 7, 7, 7, 7, 63, 63, 31, 63, 119, 119, 119, 119, 119, 63, 31, 62, 127, 119, 119, 119, 119, 119, 127, 62, 231, 239, 239, 255, 255, 247, 247, 231, 231, 7, 7, 7, 7, 7, 2, 0, 7, 7);
const int CARD_WIDE[7] = int[7](9, 6, 6, 7, 7, 8, 3), CARD_AT[10] = int[10](0, 10, 17, 24, 0, 34, 42, 50, 59, 66);     // how wide they are, and where each one of the words starts
const float CARD_ALL = 69.0;
const int CARD_WORD[10] = int[10](0, 1, 2, 2, -1, 3, 4, 5, 1, 6);
float cardHash(float n) { return fract(sin(n * 127.1 + 3.7) * 43758.547); }
float cardOut(float p) { p = 1.0 - clamp(p, 0.0, 1.0); return 1.0 - p * p * p; }
float cardBack(float p) { p = 1.0 - clamp(p, 0.0, 1.0); return 1.0 - 3.2 * p * p * p + 2.2 * p * p; }
void cardOver(inout vec4 under, vec3 c, float a) { float all = a + under.a * (1.0 - a); under = vec4(all > 0.0 ? (c * a + under.rgb * under.a * (1.0 - a)) / all : vec3(0.0), all); }
bool cardBit(int l, vec2 p) {
    ivec2 c = ivec2(floor(p));
    return c.x >= 0 && c.x < 9 && c.y >= 0 && c.y < 9 && ((CARD_ABC[l * 9 + c.y] >> c.x) & 1) == 1;
}
// 0 nothing, 1 the thick dark line around, 2 the side under it, 3 the face
int cardLetter(int l, vec2 p) {
    if (cardBit(l, p)) return 3;
    if (cardBit(l, p - vec2(0.0, 0.5)) || cardBit(l, p - vec2(0.0, 1.0))) return 2;
    for (int i = 0; i < 4; i++) {
        vec2 o = vec2(i < 2 ? -0.75 : 0.75, (i & 1) == 0 ? -0.75 : 0.75);
        if (cardBit(l, p + o) || cardBit(l, p + o - vec2(0.0, 1.0))) return 1;
    }
    return 0;
}
// How letter i stands at this moment. x and y = moved by, z = how big, w = how clear
vec4 cardPose(int i, float t) {
    float p = (t - 2.0) / 7.0;                      // thrown out of the middle
    float shake = 3.0 * exp(-max(t - 3.0, 0.0) * 0.22);
    return vec4((CARD_ALL * 0.5 - float(CARD_AT[i] + 3)) * 4.0 * (1.0 - cardBack(p)) + shake * (cardHash(floor(t * 1.5)) - 0.5) * 2.0, shake * (cardHash(floor(t * 1.5) + 9.0) - 0.5) * 2.0,
        0.25 + 0.75 * cardBack(p) + 0.25 * sin(clamp((t - 7.0) / 5.0, 0.0, 1.0) * 3.14159), clamp(p * 5.0, 0.0, 1.0));
}
// Squares that fly out of a place and fall. All fall equally fast, so every one stays in its own slice of a circle, and only one slice has to be looked at.
void cardBits(inout vec4 c, vec2 q, vec2 from, float slices, float lo, float hi, float speed, float t, float seed) {
    if (t <= 0.0) return;
    vec2 p = q - from - vec2(0.0, 0.055 * t * t);
    float a = atan(p.y, p.x) / 6.2831853 * slices, n = floor(a);
    float turn = (n + 0.5) / slices * 6.2831853;
    if (turn < lo || turn > hi) return;
    float h = cardHash(n + seed), far = speed * (0.35 + 0.65 * h) * 9.0 * (1.0 - exp(-t / 9.0));
    turn += (cardHash(n + seed + 31.0) - 0.5) * 0.5 / slices * 6.2831853;
    vec2 d = p - vec2(cos(turn), sin(turn)) * far;
    float m = cardHash(n + seed + 55.0);
    float roll = t * (0.25 + 0.4 * h) + h * 6.0, s = 1.5 + 2.5 * cardHash(n + seed + 7.0);
    vec2 e = vec2(d.x * cos(roll) + d.y * sin(roll), d.y * cos(roll) - d.x * sin(roll));
    if (max(abs(e.x), abs(e.y)) > s) return;
    vec3 k = m < 0.35 ? vec3(1.0, 0.62, 0.16) : m < 0.6 ? vec3(0.45, 0.43, 0.44) : m < 0.8 ? vec3(0.28, 0.26, 0.27) : vec3(0.62, 0.30, 0.20);
    if (e.y < -s * 0.3) k *= 1.3;
    cardOver(c, k, clamp((46.0 - t) / 12.0, 0.0, 1.0));
}
bool cardDraw(out vec4 color) {
    float t = vertexColor.r, left = clamp((72.0 - t) / 8.0, 0.0, 1.0);
    vec2 q = texCoord0, p = floor(q) + 0.5;         // p stands on the pixels of the interface
    vec4 c = vec4(0.0);
    const float CY = -2.0;
    // ---- what is behind the letters ----
    float far = length((p - vec2(0.0, 2.0)) * vec2(1.0, 1.15)), a = atan(p.y, p.x), rough = 6.0 * cardHash(floor(a * 7.0) + floor(far / 9.0) * 17.0);
    float smoke = clamp(1.0 - (abs(p.x) + rough) / (160.0 * cardOut(t / 9.0) + 1.0), 0.0, 1.0) * clamp((48.0 + rough - abs(p.y - 12.0)) / 14.0, 0.0, 1.0);
    cardOver(c, vec3(0.05, 0.035, 0.035), min(smoke * 1.6, 0.74));
    float ball = 110.0 * cardOut(t / 8.0), hot = (ball - far - rough * 2.0) / 30.0 - t * 0.16;
    if (far < ball && hot > -0.9 && t < 13.0) cardOver(c, hot > 0.5 ? vec3(1.0, 0.98, 0.85) : hot > 0.0 ? vec3(1.0, 0.80, 0.25) : hot > -0.5 ? vec3(1.0, 0.48, 0.10) : vec3(0.72, 0.18, 0.06), clamp((13.0 - t) / 6.0, 0.0, 1.0));
    float ring = abs(far - 15.0 * t);
    if (ring < 4.0) cardOver(c, vec3(1.0, 0.9, 0.7), clamp(1.0 - t / 11.0, 0.0, 1.0) * 0.9);
    cardBits(c, p, vec2(0.0), 40.0, -3.15, 3.15, 26.0, t - 1.0, 0.0);
    cardBits(c, p, vec2(0.0), 54.0, -3.15, 3.15, 20.0, t - 1.0, 400.0);
    cardBits(c, p, vec2(0.0), 28.0, -3.15, 0.0, 15.0, t - 2.0, 800.0);
    // Sparks rise from the ground.
    float lane = floor(p.x / 9.0), h = cardHash(lane + 60.0), up = fract(h * 7.0 + t * (0.012 + 0.014 * h));
    vec2 s = abs(p - vec2(lane * 9.0 + 2.0 + 5.0 * h + 2.0 * sin(t * 0.3 + h * 9.0), 52.0 - 100.0 * up));
    if (t > 10.0 && max(s.x, s.y) < 1.0 && abs(p.x) < 140.0) cardOver(c, mix(vec3(1.0, 0.85, 0.35), vec3(1.0, 0.35, 0.10), up), 1.0 - up);
    // ---- the letters. They are 4 pixels for each square, and 57 squares wide ----
    const float U = 4.0;
    for (int j = 0; j < 10; j++) {
        int l = CARD_WORD[j];
        if (l < 0) continue;
        float half1 = float(CARD_WIDE[l]) * 0.5, start = float(CARD_AT[j]);
        vec4 pose = cardPose(j, t);
        if (pose.w <= 0.0) continue;
        vec2 o = (q - vec2((start + half1 - CARD_ALL * 0.5) * U + pose.x, CY + pose.y)) / (U * pose.z) + vec2(half1, 4.5);
        if (o.x < -0.8 || o.x > half1 * 2.0 + 0.8 || o.y < -0.8 || o.y > 10.8) continue;
        int part = cardLetter(l, o);
        if (part == 0) continue;
        float y = clamp(o.y / 9.0, 0.0, 1.0);
        float lick = y + 0.10 * sin(o.x * 2.1 + t * 0.9 + float(j)) + 0.06 * sin(o.x * 4.7 - t * 1.4);
        vec3 face = lick < 0.28 ? vec3(1.0, 0.97, 0.72) : lick < 0.55 ? vec3(1.0, 0.83, 0.25) : lick < 0.80 ? vec3(1.0, 0.56, 0.10) : vec3(0.93, 0.30, 0.07);
        face = mix(face, vec3(1.0), clamp(1.0 - (t - 5.0) / 6.0, 0.0, 1.0));
        cardOver(c, part == 3 ? face : part == 2 ? vec3(0.42, 0.07, 0.03) : vec3(0.06, 0.03, 0.03), pose.w);
    }
    color = vec4(c.rgb, c.a * left);
    return true;
}
// ===== end of CARD =====
