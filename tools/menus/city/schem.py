import gzip,struct,sys
def nbt(path):
    b=gzip.open(path).read(); p=0
    def rd(f):
        nonlocal p; n=struct.calcsize('>'+f); v=struct.unpack('>'+f,b[p:p+n]); p+=n; return v[0]
    def s(): 
        nonlocal p; n=rd('H'); v=b[p:p+n].decode('utf8','replace'); p+=n; return v
    def val(t):
        nonlocal p
        if t in(1,2,3,4,5,6): return rd(' bhiqfd'[t])
        if t==7: n=rd('i'); v=b[p:p+n]; p+=n; return v
        if t==8: return s()
        if t==9: k=rd('b'); return [val(k) for _ in range(rd('i'))]
        if t==10:
            o={}
            while (k:=rd('b')): n=s(); o[n]=val(k)
            return o
        if t==11: return [rd('i') for _ in range(rd('i'))]
        if t==12: return [rd('q') for _ in range(rd('i'))]
    rd('b'); s(); return val(10)
def load(path):
    r=nbt(path); r=r.get('Schematic',r); B=r.get('Blocks',r); pal=B.get('Palette'); d=B.get('Data') or B.get('BlockData')
    ids=[];v=sh=0
    for x in d:
        v|=(x&127)<<sh; sh+=7
        if not x&128: ids.append(v); v=sh=0
    return r['Width'],r['Height'],r['Length'],{i:n for n,i in pal.items()},ids
if __name__=='__main__':
    import collections
    for f in sys.argv[1:]:
        w,h,l,p,i=load(f); c=collections.Counter(i); print(f,w,h,l,len(p)); print([(p[k],n) for k,n in c.most_common(70)])
