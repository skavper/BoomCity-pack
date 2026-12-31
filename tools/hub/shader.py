"""Puts item_pbr.glsl into the item shader of the game.   usage: python3 tools/hub/shader.py
shaders/item_26_*.fsh are the ones out of the client jars. A new version of the game with another item.fsh needs its own file and overlay."""
import os,sys
HERE=os.path.dirname(os.path.abspath(__file__)); PACK=HERE+'/../../pack'; CODE=open(HERE+'/item_pbr.glsl').read()
def once(s,a,b): assert s.count(a)==1,(s.count(a),a); return s.replace(a,b)
def build(src):
    get=next(l for l in src.split('\n') if 'dynamictransforms.glsl' in l); s=src.replace('#ifdef GLINT\n#include <minecraft:globals.glsl>\n#endif\n','')     # it is always needed now
    for extra in('globals','projection'):
        if extra+'.glsl' not in s: s=once(s,get,get+'\n'+get.replace('dynamictransforms',extra))
    s=once(s,'void main() {',CODE+'\nvoid main() {')
    line='    color *= vertexColor * ColorModulator;'
    return once(s,line,"""    vec4 pbr;
    if (pbrLight(ivec2(floor(texCoord0 * vec2(textureSize(Sampler0, 0)))), color, pbr)) {
        color = vec4(pbr.rgb, pbr.a * vertexColor.a) * ColorModulator;
    } else {
        color *= vertexColor * ColorModulator;
    }""")
def put(over,s):
    p=f'{PACK}/{over}/assets/minecraft/shaders/core'; os.makedirs(p,exist_ok=True); open(p+'/item.fsh','w').write(s); print(over)
for v in('26_2','26_3','26_4'): put('boomweapons_'+v,build(open(f'{HERE}/shaders/item_{v}.fsh').read()))
