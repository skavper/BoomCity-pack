"""Makes gui.vsh and gui.fsh in the boomlobby overlays: the files of the game, and a few lines more that leave out the white line around a dialog.
Needs the client.jar of each version: python3 line.py <26.2> <26.3> <26.4>"""
import os,sys,zipfile
PACK=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../pack')
CORNER='''    // BoomCity: where this corner is in its box. Which corner comes first does not matter to gui.fsh.
    int corner = %s & 3;
    boxAt = vec2(corner >= 2 ? 1.0 : 0.0, corner == 1 || corner == 2 ? 1.0 : 0.0);
'''
LEAVE='''    // BoomCity: after a click the game draws a white line around the text of a dialog, which is the whole page of our menus. Leave it out.
    // It is made of four long boxes, one pixel of the menu wide. Nothing else here is white and that thin.
    vec2 perPixel = vec2(length(vec2(dFdx(boxAt.x), dFdy(boxAt.x))), length(vec2(dFdx(boxAt.y), dFdy(boxAt.y))));
    if (color.r > 0.99 && color.g > 0.99 && color.b > 0.99 && max(perPixel.x, perPixel.y) > 100.0 * min(perPixel.x, perPixel.y)) {
        discard;
    }
'''
def after(s,line,more):
    assert s.count(line)==1,line
    return s.replace(line,line+more)
for v,jar in zip((2,3,4),sys.argv[1:]):
    z=zipfile.ZipFile(jar); vsh,fsh=(z.read(f'assets/minecraft/shaders/core/gui.{k}').decode() for k in('vsh','fsh'))
    at='layout(location = %d) ' if v>2 else ''; one,two=(at%0,at%1) if at else ('','')
    vsh=after(vsh,one+'out vec4 vertexColor;\n',two+'out vec2 boxAt;\n'); end=vsh.rindex('}')
    vsh=vsh[:end]+CORNER%('gl_VertexIndex' if v>2 else 'gl_VertexID')+vsh[end:]
    fsh=after(fsh,one+'in vec4 vertexColor;\n',two+'in vec2 boxAt;\n')
    line='    fragColor = color * ColorModulator;'; assert fsh.count(line)==1; fsh=fsh.replace(line,LEAVE+line)
    for k,s in(('vsh',vsh),('fsh',fsh)): open(f'{PACK}/boomlobby_26_{v}/assets/minecraft/shaders/core/gui.{k}','w').write(s)
