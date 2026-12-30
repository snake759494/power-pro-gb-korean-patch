# SGB 테두리 한글화 (뱅크 D)
from pics import glyph,line,box
B=0xd*0x4000; TA=B+0x43b+0x4000-0x4000; MA=B+0x643b-0x4000
def dec(b): return [[sum((b[o+q*2+z]>>k&1)<<n for n,(o,z) in enumerate(((0,0),(0,1),(16,0),(16,1)))) for k in range(7,-1,-1)] for q in range(8)]
def enc(t):
    b=bytearray(32)
    for q in range(8):
        for i,v in enumerate(t[q]):
            for n,(o,z) in enumerate(((0,0),(0,1),(16,0),(16,1))): b[o+q*2+z]|=(v>>n&1)<<(7-i)
    return bytes(b)
def fl(t,w):
    if w&0x8000: t=t[::-1]
    if w&0x4000: t=[r[::-1] for r in t]
    return t
def install(rom):
    T=[dec(rom[TA+i*32:TA+i*32+32]) for i in range(256)]
    W=[[rom[MA+(y*32+x)*2]|rom[MA+(y*32+x)*2+1]<<8 for x in range(32)] for y in range(28)]
    A=[[0]*256 for _ in range(224)]
    for y in range(28):
        for x in range(32):
            t=fl(T[W[y][x]&255],W[y][x])
            for j in range(8): A[y*8+j][x*8:x*8+8]=t[j]
    old=[[r[8*k:8*k+8] for r in A[192:200]] for k in (16,17,18,19)]
    new=[]
    for c in '파워프로':
        g=glyph('7',c); x0,y0,x1,y1=box(g); ox=(7-(x1-x0+1))//2+(1 if x1-x0+1<7 else 0); oy=0
        new.append([[10 if (x-ox,y-oy+0) in g else 12 for x in range(8)] for y in range(8)])
    # 글자 칸마다: 바탕 화소(원래 무늬와 같고 바탕끼리 이어진 곳)만 새 무늬로
    M=set(); C={}; A0=[r[:] for r in A]
    def L(x,y):
        r=y//8
        if r&1: return None
        k=(r//2 if r<12 else (r-12)//2)%5; c=(x//8-k)%5
        if c==4 or (x//8,r) in((8,4),(26,6)): return None
        if (r,x//8) not in C:   # 글자가 비워진 칸 거르기
            q=[A0[r*8+j][x//8*8+i] for j in range(8) for i in range(8) if old[c][j][i]==10]; C[(r,x//8)]=q.count(10)>2*q.count(12)
        return c if C[(r,x//8)] else None
    for y in range(224):
        for x in range(256):
            c=L(x,y); want=12 if c is None else old[c][y%8][x%8]
            if A[y][x]==want and W[y//8][x//8]>>10&7 in(4,5,6): M.add((x,y))
    seen=set(); 
    for s in list(M):
        if s in seen: continue
        st=[s]; comp=[]; seen.add(s)
        while st:
            x,y=st.pop(); comp.append((x,y))
            for n in((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                if n in M and n not in seen: seen.add(n); st.append(n)
        if len(comp)<40: M-=set(comp)
    for x,y in M:
        c=L(x,y)
        if c is not None: A[y][x]=new[c][y%8][x%8]
    # 로고 위 작은 글자 → 지비
    for y in range(6,13):
        for x in range(152,174):
            if A[y][x]==1: A[y][x]=2 if y==6 else 3
    P=line('7','지비',2); x0,y0,x1,y1=box(P); w=x1-x0+1
    for x,y in P: A[6+y-y0][154+(20-w)//2+x-x0]=1
    # 다시 타일로
    out={}; n=0; first={}; split={}; O=[r[:] for r in W]
    for y in range(28):
        for x in range(32):
            w=W[y][x]; t=[r[x*8:x*8+8] for r in A[y*8:y*8+8]]; k=w&255
            if fl(t,w)==T[k] : first.setdefault(k,None)
            hit=None
            for fw in(0,0x4000,0x8000,0xc000):
                b=enc(fl(t,fw))
                if b in out: hit=(out[b],fw); break
            if not hit: b=enc(t); out[b]=n; hit=(n,0); n+=1
            W[y][x]=(w&0x3c00)|hit[1]|hit[0]
    if n>256:
        for y in range(28):
            for x in range(32):
                split.setdefault(O[y][x]&255,{}).setdefault(W[y][x]&255,[]).append((x,y))
        print('갈라짐',{k:v for k,v in split.items() if len(v)>1})
    print('SGB 타일',n); assert n<=256
    for b,i in out.items(): rom[TA+i*32:TA+i*32+32]=b
    for y in range(28):
        for x in range(32): rom[MA+(y*32+x)*2:MA+(y*32+x)*2+2]=W[y][x].to_bytes(2,'little')
