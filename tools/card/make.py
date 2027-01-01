"""Makes the font of the card "WELL DONE!" (boomcity:card).   usage: python3 tools/card/make.py
The shaders card.vsh.glsl and card.fsh.glsl go in with tools/map/make.py and tools/citymenu/make.py. Card.java in BoomVoxels sends it."""
import json,os,sys
HERE=os.path.dirname(os.path.abspath(__file__)); A=f'{HERE}/../../pack/assets/boomcity'; LOW=10000
ROWS=['\0'*16]*2+[''.join(chr(16*r+c) for c in range(16)) for r in range(2,8)]+['\0'*16]*8      # Minecraft's own letters
def main():
    # All of it in one font: then it is one picture for the game, and it draws the letters after what is behind them. The big letters are 0xE100 later.
    space={chr(0xF100+i):-(1<<i) for i in range(12)}|{chr(0xF200+i):1<<i for i in range(12)}|{' ':4,chr(0xE120):8}
    big=[''.join('\0' if c=='\0' else chr(0xE100+ord(c)) for c in r) for r in ROWS]
    json.dump({'providers':[{'type':'space','advances':space},{'type':'bitmap','file':'boomcity:font/map/dot.png','height':1,'ascent':7-LOW*20,'chars':['\ue000']}]+
        [{'type':'bitmap','file':'minecraft:font/ascii.png','height':8*k,'ascent':7-LOW*(20+k),'chars':r} for k,r in((1,ROWS),(2,big))]},open(f'{A}/font/card.json','w'),separators=(',',':'))
if __name__=='__main__': main()
