"""Checks the text shader after a change.   usage: python3 shader_check.py CLIENT_26.2.jar [git revision to compare with, normally origin/main]
1. How big it is when everything is written out, as a graphics card does it. The bigger, the longer the game of every player stands still after an update. 27400 was
   about 15 seconds for Kacper, two times after every update (2027-01-01). Needs glslangValidator and spirv-opt (apt: glslang-tools spirv-tools).
2. Draws every picture of the menus with the old and the new shader, with random times and clicks, and counts the pixels that differ. Needs moderngl, numpy and Pillow."""
import collections, glob, os, random, re, struct, subprocess, sys, tempfile, zipfile
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=f'{HERE}/../..'; FILE='pack/boomlobby_26_2/assets/minecraft/shaders/core/text.fsh'; VERTEX='pack/boomweapons_26_2/assets/minecraft/shaders/core/text.vsh'

def expand(jar,s,defines=('IS_GUI',)):
    seen=set()
    def put(m):
        if m[1] in seen: return ''
        seen.add(m[1]); return re.sub(r'#version.*\n','',jar.read(f'assets/minecraft/shaders/include/{m[1]}').decode())
    s=re.sub(r'#moj_import <minecraft:([\w.]+)>',put,s); i=s.index('\n')+1
    return s[:i]+''.join(f'#define {d}\n' for d in defines)+s[i:]

def size(s,stage):
    with tempfile.TemporaryDirectory() as d:
        a=f'{d}/a.{stage}'; open(a,'w').write(s.replace('#version 330','#version 450',1))
        subprocess.run(['glslangValidator','-G','--aml','--amb',a,'-o',f'{d}/a.spv'],check=True,stdout=subprocess.DEVNULL)
        subprocess.run(['spirv-opt','--eliminate-dead-functions','--merge-return','--inline-entry-points-exhaustive','-O',f'{d}/a.spv','-o',f'{d}/b.spv'],check=True,stderr=subprocess.DEVNULL)
        t=subprocess.run(['spirv-dis',f'{d}/b.spv'],check=True,capture_output=True,text=True).stdout
    return sum(not re.match(r' *Op(Name|MemberName|Decorate|Source|Type)|.*= OpType',l) for l in t.split('\n'))

def compare(old,new,runs=30):
    import moderngl, numpy as np
    from PIL import Image
    ctx=moderngl.create_context(standalone=True,backend='egl',require=330); R=random.Random(1)
    vertex='''#version 330
in vec2 p; uniform vec4 col; out vec4 vertexColor; out vec2 texCoord0; flat out ivec3 menuBox;
void main() { gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); vertexColor = col; menuBox = ivec3(0, 0, 256); texCoord0 = (0.01 + vec2(p.x, 1.0 - p.y) * 255.98) / 256.0; }'''
    both=[]
    for s in(old,new):
        p=ctx.program(vertex_shader=vertex,fragment_shader=s); p['DynamicTransforms'].binding=0; p['Globals'].binding=1
        both.append((p,ctx.vertex_array(p,[(ctx.buffer(np.array([0,0,1,0,0,1,1,1],'f4')),'2f','p')])))
    kinds=collections.defaultdict(list)
    for f in sorted(glob.glob(f'{ROOT}/pack/**/*.png',recursive=True)):
        im=Image.open(f)
        if im.size==(256,256):
            a=np.asarray(im.convert('RGBA'))
            if tuple(a[255,255])==(78,29,176,255): kinds[int(a[255,254,0])].append((os.path.basename(f),a))
    for kind in sorted(kinds):
        bad=most=seen=0; where=''; n=runs*(6 if kind==50 else 1)
        for _ in range(n):
            name,a=R.choice(kinds[kind]); unit=int(a[255,253,0])+256*int(a[255,253,1]); S=max(8,unit*R.choice((1,2,3) if unit<250 else (1,2)))
            tex=ctx.texture((256,256),4,a.tobytes()); tex.filter=(moderngl.NEAREST,)*2; tex.use(0); fb=ctx.framebuffer([ctx.texture((S,S),4)]); fb.use()
            ticks=R.uniform(3000,20000); age=R.choice((R.uniform(0,20),R.uniform(20,300))); start=int(ticks-age)%2400; click=R.choice((0,1,2,3,4,5,6,7,8,9,10,14,15,15))
            green=R.randrange({40:72,44:144,47:123,51:11}.get(kind,50 if kind<20 else 32 if kind<40 else 256)); c=(start%240,green,start//240*16+click)
            if kind>=60: c=(start%240,R.randrange(96),start//240*16+R.randrange(16))
            if kind==65: c=(100+R.randrange(94),R.randrange(256),R.randrange(12))
            move=bytearray(512); struct.pack_into('4f',move,64,1,1,1,1); world=bytearray(256); struct.pack_into('4f',world,32,1280,720,1,ticks/24000)
            ctx.buffer(bytes(move)).bind_to_uniform_block(0); ctx.buffer(bytes(world)).bind_to_uniform_block(1); out=[]
            for p,va in both:
                p['col'].value=(c[0]/255,c[1]/255,c[2]/255,1.0); fb.clear(0,0,0,0); va.render(moderngl.TRIANGLE_STRIP); out.append(np.frombuffer(fb.read(components=4),np.uint8).reshape(S,S,4).astype(int))
            d=abs(out[0]-out[1]).max(2); d[(out[0][...,3]==0)&(out[1][...,3]==0)]=0; k=int((d>3).sum()); seen+=bool((out[0][...,3]>0).any()); bad+=k>0
            if k>most: most=k; where=f'{name} at {S} x {S}, colour {c}, {age:.1f} ticks old'
        print(f'kind {kind:2}: {len(kinds[kind]):2} pictures, {n:3} tries, {seen:3} with something to see, {bad} different{f", at most {most} pixels: {where}" if bad else ""}')

if __name__=='__main__':
    jar=zipfile.ZipFile(sys.argv[1]); text=expand(jar,open(f'{ROOT}/{FILE}').read())
    print('fragment shader',size(text,'frag'),' vertex shader',size(expand(jar,open(f'{ROOT}/{VERTEX}').read()),'vert'))
    if len(sys.argv)>2: compare(expand(jar,subprocess.run(['git','-C',ROOT,'show',f'{sys.argv[2]}:{FILE}'],check=True,capture_output=True,text=True).stdout),text)
