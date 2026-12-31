"""Puts item_pbr.glsl into the item shader of the game.   usage: python3 tools/hub/shader.py <item.fsh of 26.2> [<item.fsh of 26.4>]
The two files are the ones in the client jar of that version. Without the second one the overlay for 26.4 is left as it is."""
import os,sys
HERE=os.path.dirname(os.path.abspath(__file__)); PACK=HERE+'/../../pack'; CODE=open(HERE+'/item_pbr.glsl').read()
def once(s,a,b): assert s.count(a)==1,(s.count(a),a); return s.replace(a,b)
def build(src):
    get=next(l for l in src.split('\n') if 'dynamictransforms.glsl' in l); s=src
    for extra in('globals','projection'):
        if extra+'.glsl' not in s: s=once(s,get,get+'\n'+get.replace('dynamictransforms',extra))
    s=once(s,'void main() {',CODE+'\nvoid main() {')
    line='    color *= vertexColor * ColorModulator;'
    return once(s,line,"""    vec3 pbr;
    if (pbrLight(ivec2(floor(texCoord0 * vec2(textureSize(Sampler0, 0)))), color, pbr)) {
        color = vec4(pbr, color.a * vertexColor.a) * ColorModulator;
    } else {
        color *= vertexColor * ColorModulator;
    }""")
def put(over,s):
    p=f'{PACK}/{over}/assets/minecraft/shaders/core'; os.makedirs(p,exist_ok=True); open(p+'/item.fsh','w').write(s); print(over)
old=build(open(sys.argv[1]).read()); put('boomweapons_26_2',old); put('boomweapons_26_3',old)
if len(sys.argv)>2: put('boomweapons_26_4',build(open(sys.argv[2]).read()))
