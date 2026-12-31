"""Writes the sky shader and the world border for every version of the game from sky.glsl.   usage: python3 tools/sky/make.py [kind, 1 to 6]
The kind is the sky for everybody. A server can also pick one with the sky colour of a biome, see KINDS."""
import os, sys
from PIL import Image
here = os.path.dirname(os.path.abspath(__file__)); pack = os.path.join(here, '..', '..', 'pack')
# sky colour that picks the kind (also what players see who have no shaders)
KINDS = {1: 0x3f8fe8, 2: 0x5a6aa8, 3: 0x4aa5ff, 4: 0x0a1230, 5: 0x3a2c2c, 6: 0x3a2a78}
kind = int(sys.argv[1]) if len(sys.argv) > 1 else 1
body = open(os.path.join(here, 'sky.glsl')).read()
pick = '\n'.join(f'    if (is(vec3({c >> 16}, {c >> 8 & 255}, {c & 255}))) kind = {k};' for k, c in KINDS.items())
for v in ('26_2', '26_3', '26_4'):
    old = v == '26_2'
    head = '#version 330\n' + ('' if old else '#extension GL_ARB_separate_shader_objects : require\n') + '// Made by tools/sky/make.py from tools/sky/sky.glsl\n'
    use = lambda *n: ''.join(f'#moj_import <minecraft:{x}.glsl>\n' if old else f'#include <minecraft:{x}.glsl>\n' for x in n)
    at = lambda n: '' if old else f'layout(location = {n}) '
    vsh = head + use('dynamictransforms', 'projection') + f'''
{at(0)}in vec3 Position;

{at(0)}out vec3 direction;
{at(1)}flat out int kind;
{at(2)}flat out float light;

bool is(vec3 c) {{ return all(lessThan(abs(ColorModulator.rgb * 255.0 - c), vec3(1.5))); }}

void main() {{
    // The game's sky is a flat plate that ends above the horizon. Its edge goes down here, so it is a big tent.
    vec3 at = Position;
    if (at.y > 0.0 && dot(at.xz, at.xz) > 1.0) at.y = -60.0;
    gl_Position = ProjMat * ModelViewMat * vec4(at, 1.0);
    direction = at;
    kind = 0;
{pick}
    // A world without one of the skies gets this one, and it gets dark there with the time of the game.
    light = kind == 0 ? min(ColorModulator.b, 1.0) : 1.0;
    if (kind == 0) kind = {kind};
    if (Position.y <= 0.0) kind = 0;           // 0 = the dark plate under the world
}}
'''
    fsh = head + use('fog', 'dynamictransforms', 'globals') + f'''
{at(0)}in vec3 direction;
{at(1)}flat in int kind;
{at(2)}flat in float light;

{at(0)}out vec4 fragColor;

{body}
void main() {{
    if (kind == 0) {{
        fragColor = vec4(FogColor.rgb, 1.0);      // mist under the city and not a black hole
        return;
    }}
    fragColor = vec4(sky(normalize(direction), kind, light), 1.0);
}}
'''
    # The world border is a blue wall in front of the whole sky. Here it only shows close to the player, and it is not drawn at all farther away.
    bvsh = head + use('dynamictransforms', 'projection') + f'''
{at(0)}in vec3 Position;
{at(1)}in vec2 UV0;

{at(0)}out vec2 texCoord0;
{at(1)}out vec3 place;

void main() {{
    place = Position + ModelOffset;
    gl_Position = ProjMat * ModelViewMat * vec4(place, 1.0);
    texCoord0 = (TextureMat * vec4(UV0, 0.0, 1.0)).xy;
}}
'''
    oit = lambda a, b: a if not old else b
    bfsh = head + use('dynamictransforms', *([] if old else ['oit'])) + f'''
uniform sampler2D Sampler0;

{at(0)}in vec2 texCoord0;
{at(1)}in vec3 place;

{oit("""#ifndef OIT_ALPHA_ONLY
layout(location = 0) out vec4 fragColor;
#endif""", "out vec4 fragColor;")}

void main() {{
    float near = 1.0 - smoothstep(4.0, 16.0, length(place));
    if (near <= 0.0) discard;
    vec4 color = texture(Sampler0, texCoord0);
    color.a *= near;
    if (color.a == 0.0) discard;
{oit("""    #ifdef OIT_ALPHA_ONLY
    executeAlphaOnlyPhase(gl_FragCoord.z, color.a);
    #else
    color *= ColorModulator;
    #ifdef OIT_ACCUMULATE
    color = sampleColorForAccumulation(color);
    #endif
    fragColor = color;
    #endif""", "    fragColor = color * ColorModulator;")}
}}
'''
    out = os.path.join(pack, f'boomsky_{v}', 'assets', 'minecraft', 'shaders', 'core'); os.makedirs(out, exist_ok=True)
    border = 'rendertype_world_border' if old else 'world_border'
    for name, text in ((border + '.vsh', bvsh), (border + '.fsh', bfsh)): open(os.path.join(out, name), 'w', newline='\n').write(text)
    open(os.path.join(out, 'sky.vsh'), 'w', newline='\n').write(vsh); open(os.path.join(out, 'sky.fsh'), 'w', newline='\n').write(fsh)
sun = os.path.join(pack, 'assets', 'minecraft', 'textures', 'environment', 'celestial'); os.makedirs(sun, exist_ok=True)
Image.new('RGBA', (32, 32)).save(os.path.join(sun, 'sun.png'))      # the shader draws its own sun
