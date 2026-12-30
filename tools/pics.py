# 그림 글자 한글화
import re,struct
from PIL import ImageFont
from gx import lz,scan
from ext import d as jp,off
def bdf(f):
    g={}
    for c in open(f,encoding='utf8',errors='replace').read().split('STARTCHAR')[1:]:
        e=int(re.search(r'ENCODING (-?\d+)',c)[1]); w,h,x,y=map(int,re.search(r'BBX (-?\d+) (-?\d+) (-?\d+) (-?\d+)',c).groups())
        g[e]=(w,h,x,y,[int(l,16)<<(32-4*len(l)) for l in c.split('BITMAP')[1].split('ENDCHAR')[0].split()])
    return g
_F={}
def glyph(f,c):
    """글자 먹 좌표 집합 (x는 먹 왼쪽 0, y는 글꼴 줄 기준)"""
    if f in('7','C'):
        if f not in _F: _F[f]=bdf({'7':'font/Galmuri7.bdf','C':'font/Galmuri11-Condensed.bdf'}[f])
        w,h,x,y,R=_F[f][ord(c)]; top=(7 if f=='7' else 11)-h-y
        P={(i,top+r) for r in range(h) for i in range(w) if R[r]>>(31-i)&1}
    else:
        n,s={'B':('Galmuri11-Bold.ttf',12),'N':('Galmuri11.ttf',12),'9':('Galmuri9.ttf',10),'14':('Galmuri14.ttf',15)}[f]
        if f not in _F: _F[f]=ImageFont.truetype('font/'+n,s)
        m,(ox,oy)=_F[f].getmask2(c,mode='1'); w,h=m.size; P={(i,oy+r) for r in range(h) for i in range(w) if m.getpixel((i,r))}
    x0=min(x for x,_ in P); return {(x-x0,y) for x,y in P}
def line(f,t,gap=1,sp=3,pitch=None,w=None):
    """글 한 줄 → 먹 집합. w 를 주면 넘칠 때 가장 덜 닿는 곳부터 간격을 0으로"""
    G=[None if c==' ' else glyph(f,c) for c in t]
    W=[sp if g is None else max(x for x,_ in g)+1 for g in G]; gaps=[gap]*(len(t)-1)
    if w and not pitch:
        while sum(W)+sum(gaps)>w:
            best=None
            for i,k in enumerate(gaps):
                if k and G[i] and G[i+1]:
                    a={y for x,y in G[i] if x==W[i]-1}; b={y for x,y in G[i+1] if x==0}
                    s=sum((y in b)+(y-1 in b)*.3+(y+1 in b)*.3 for y in a)
                    if best is None or s<best[0]: best=(s,i)
            assert best,(t,sum(W),w); gaps[best[1]]=0
    P=set(); x=0
    for i,g in enumerate(G):
        ox=i*pitch+(pitch-W[i])//2 if pitch else x
        if g: P|={(a+ox,b) for a,b in g}
        x+=W[i]+(gaps[i] if i<len(gaps) else 0)
    return P
def box(P): xs=[x for x,_ in P]; ys=[y for _,y in P]; return min(xs),min(ys),max(xs),max(ys)
class Sheet:
    def __init__(s,b): s.b=bytearray(b)
    def grid(s,cells):   # cells: 칸 번호 2차원
        A=[[0]*(len(cells[0])*8) for _ in range(len(cells)*8)]
        for r,l in enumerate(cells):
            for c,t in enumerate(l):
                for y in range(8):
                    p,q=s.b[t*16+y*2:t*16+y*2+2]
                    for x in range(8): A[r*8+y][c*8+x]=(p>>(7-x)&1)|(q>>(7-x)&1)<<1
        return A
    def put(s,cells,A):
        for r,l in enumerate(cells):
            for c,t in enumerate(l):
                for y in range(8):
                    v=A[r*8+y][c*8:c*8+8]; s.b[t*16+y*2]=sum((k&1)<<(7-i) for i,k in enumerate(v)); s.b[t*16+y*2+1]=sum((k>>1)<<(7-i) for i,k in enumerate(v))
rect=lambda c,w,h:[[c+i+j*16 for i in range(w)] for j in range(h)]
tall=lambda t,n:[[t+2*i for i in range(n)],[t+2*i+1 for i in range(n)]]
def fill(A,x0,y0,x1,y1,v):
    for y in range(y0,y1+1):
        for x in range(x0,x1+1): A[y][x]=v
def draw(A,P,x0,y0,x1,y1,ink,line=None,shade=None,dx=0,dy=0):
    """[x0..x1]x[y0..y1] 한가운데에 외곽선 글자"""
    a,b,c,e=box(P); w,h=c-a+1,e-b+1; ox=x0+(x1-x0+1-w)//2-a+dx; oy=y0+(y1-y0+1-h)//2-b+dy
    if shade is not None and shade is not False: oy-=0
    P={(x+ox,y+oy) for x,y in P}; H,Wd=len(A),len(A[0])
    S={(x+1,y+1) for x,y in P}-P if shade is not None else set()
    if line is not None:
        O={(x+i,y+j) for x,y in P|S for i in(-1,0,1) for j in(-1,0,1)}-P-S
        for x,y in O:
            if 0<=x<Wd and 0<=y<H: A[y][x]=line
    for x,y in S:
        if 0<=x<Wd and 0<=y<H: A[y][x]=shade
    for x,y in P:
        assert 0<=x<Wd and 0<=y<H,('글자가 칸을 벗어남',x,y,Wd,H); A[y][x]=ink
def pack(b):
    """1KB 링 LZ"""
    ring=bytearray(b'\x20'*0x400); pos=0x3de; out=bytearray(); i=0; n=len(b); IDX={}
    items=[]
    while i<n:
        best=(0,0)
        for q in range(0x400):
            if ring[q]!=b[i]: continue
            # 링을 흉내 내며 길이 재기 (겹침 포함)
            k=0; tmp={}
            while k<34 and i+k<n:
                p=(q+k)&0x3ff; v=tmp.get(p,ring[p])
                if v!=b[i+k]: break
                tmp[(pos+k)&0x3ff]=v; k+=1
            if k>best[0]:
                best=(k,q)
                if k==34: break
        k,q=best
        if k>=3: items.append((0,bytes([q&255,(k-3)|(q>>8)<<5])))
        else: k=1; items.append((1,b[i:i+1]))
        for j in range(k): ring[pos]=b[i+j]; pos=pos+1&0x3ff
        i+=k
    for j in range(0,len(items),8):
        g=items[j:j+8]; out.append(sum(f<<m for m,(f,_) in enumerate(g))); out+=b''.join(x for _,x in g)
    return bytes(out)
SH={}
def sh(b,a,n=0x800):
    if (b,a) not in SH: SH[(b,a)]=Sheet(lz(off(b,a),n)[0])
    return SH[(b,a)]
def label(s,cells,t,f='B',ink=0,ln=3,shade=None,bg=0,pitch=None,gap=1,w=None,reg=None,dy=0,dx=0):
    A=s.grid(cells); H,W=len(A),len(A[0]); x0,y0,x1,y1=reg or (0,0,W-1,H-1)
    fill(A,x0,y0,x1,y1,bg); draw(A,line(f,t,gap,pitch=pitch,w=w),x0,y0,x1,y1,ink,ln,shade,dx=dx,dy=dy); s.put(cells,A)
def tag(s,cells,t,x0=0,x1=None,gap=1,w=None):
    """회색 이름표의 흰 글자만 갈아 끼운다"""
    A=s.grid(cells); x1=len(A[0])-1 if x1 is None else x1
    W=[(x,y) for y in range(3,13) for x in range(x0,x1+1) if A[y][x]==0]; a,b,c,e=box(W)
    for x,y in W: A[y][x]=1
    P=line('7',t,gap,w=w); pa,pb,pc,pe=box(P); cx=(a+c+1-(pc-pa+1))//2-pa; cx=max(x0-pa,min(x1-pc,cx)); oy=(b+e+1-(pe-pb+1))//2-pb
    for x,y in P: assert x0<=x+cx<=x1,(t,x+cx); A[y+oy][x+cx]=0
    s.put(cells,A)
def dot(s,c,t,ref,f='N'):
    """점선 테두리 네모 16x16"""
    A=ref.copy(); A=[r[:] for r in A]; fill(A,1,1,14,14,2)
    if len(t)==1: draw(A,line(f,t),1,1,14,14,0,3)
    else:
        g=[glyph('C',c_) for c_ in t]; fill(A,1,1,14,14,3)
        def trim(p,last):   # 가로획 끝 한 칸 줄이기
            x=max(q for q,_ in p) if last else 0; col=[y for q,y in p if q==x]; hor=all((x-1 if last else x+1,y) in p for y in col)
            return ({q for q in p if q[0]!=x},True) if len(col)==1 and hor else (p,False)
        a,k=trim(g[0],True)
        if not k: g[1],k=trim(g[1],False)
        else: g[0]=a
        g=[{(x-min(q for q,_ in p),y) for x,y in p} for p in g]; w0=max(x for x,_ in g[0])+1; w1=max(x for x,_ in g[1])+1
        gap=1 if w0+w1<14 else 0; P=g[0]|{(x+w0+gap,y) for x,y in g[1]}; draw(A,P,1,1,14,14,0)
    s.put(rect(c,2,2),A)
def install(G):
    put,r=G['put'],G['r']
    # --- 성적표 2:740A
    s=sh(2,0x740a); label(s,rect(0x44,4,2),'통신',pitch=16,shade=1); label(s,rect(0x48,8,2),'대전성적',pitch=16,shade=1)
    c8=lambda s,t,c,col=3: s.put([[t]],[[col if G['cell8'](c)[y]>>(7-x)&1 else 0 for x in range(8)] for y in range(8)] if c!=' ' else [[0]*8 for _ in range(8)])
    for t,c in((0x64,' '),(0x65,'번'),(0x66,'호'),(0x79,' '),(0x67,'대'),(0x69,'전'),(0x1f,'승'),(0x10,'패')): c8(s,t,c)
    # --- 타이틀 작은 글자
    s=sh(3,0x6770); cells=rect(0x35,8,1); A=s.grid(cells)
    for y in range(6):
        for x in range(9,56):
            if A[y][x]==3: A[y][x]=0
    P=line('7','파워프로GB'); b=box(P)
    for x,y in P: A[y-b[1]][x+6]=3
    s.put(cells,A)
    # --- 타석 화면
    for a in(0x4000,0x43f1):
        s=sh(7,a)
        for t,c in((7,'회'),(8,'타'),(9,'율'),(0xa,'홈'),(0xb,'방'),(6,'어')): c8(s,t,c)
    for a,x in((0x73ad,0),(0x751c,15),(0x768b,0),(0x77fa,15)):
        o=off(7,a)+2+11*20+x; put(o,bytes([0xb,6,9]),old=bytes([0xb,9,0]))
    # 번트 수비 / 타임
    R=Sheet(r[off(7,0x47fb):off(7,0x47fb)+0xc60]); T=(0x52fb-0x47fb)//16+12
    cells=[[T,T+2,T+4],[T+1,T+3,T+5]]; A=R.grid(cells); fill(A,1,1,22,14,0)
    draw(A,line('7','번트'),1,1,22,7,3); draw(A,line('7','수비'),1,8,22,14,3); R.put(cells,A)
    label(R,tall((0x493b-0x47fb)//16,3),'타임',ink=1,shade=2,w=21); put(off(7,0x47fb),bytes(R.b))
    # --- 오더 화면
    ref=sh(8,0x527b).grid(rect(0x62,2,2)); ref=[q[:] for q in ref]
    for a in(0x527b,0x5c66,0x576c,0x6111,0x6700):
        s=sh(8,a)
        dot(s,0x62 if a==0x5c66 else 0x64,'대' if a==0x5c66 else '후',ref)
        if a==0x5c66: dot(s,0x64,'후',ref)
        if a in(0x5c66,0x576c): dot(s,4,'오더',ref)
        if a in(0x527b,0x5c66): dot(s,0x6a,'투수',ref)
        if a==0x576c: dot(s,0x6a,'상대',ref)
        if a in(0x527b,0x576c): dot(s,0x6c,'야수',ref)
        if a==0x6111:
            dot(s,0x48,'주자',ref)
            for c,t in((0x67,'대'),(0x69,'타'),(4,'주')): label(s,rect(c,2,2),t,shade=1)
        if a in(0x5c66,0x6111):
            for c,t in((0xa,'힘'),(0xb,'발'),(0xc,'팔'),(0xf,'타'),(0x2b,'점'),(0x2c,'수'),(0x2d,'비'),(0x66,'율')): tag(s,rect(c,1,2),t)
            tag(s,rect(0xd,2,2),'미트')
        if a in(0x576c,0x6700):
            tag(s,rect(0xa,2,2),'투법'); tag(s,rect(0xc,1,2),'방'); tag(s,rect(0xd,2,2),'어'); tag(s,rect(0xf,1,2),'율')
            c=0x40 if a==0x576c else 0x66; tag(s,rect(c,1,2),'구'); tag(s,rect(c+1,1,2),'속')
            c=0x43 if a==0x576c else 0x69; tag(s,rect(c,5,2),'체력',5,18,w=14); tag(s,rect(c,5,2),'제구',21,34,w=14)
    s=sh(8,0x527b)
    for a in(0x527b,0x65f5,0x6c1f,0x7311): label(sh(8 if a==0x527b else 0xc,a),rect(6,2,2),'대',ink=0,shade=2)
    # 타순표 (세로)
    R=Sheet(r[off(8,0x73e8):off(8,0x73e8)+160]); cells=[[2*i,2*i+1] for i in range(5)]; A=[[0]*16 for _ in range(40)]
    for i,c in enumerate('타순표'): draw(A,line('N',c),0,1+13*i,15,11+13*i,0,3)
    R.put(cells,A); put(off(8,0x73e8),bytes(R.b))
    # 구종 이름·경기시작
    s=sh(8,0x4e29)
    for t,n in((0x26,'슬라'),(0x2c,'커브'),(0x32,'슈트'),(0x38,'싱커'),(0x3e,'스크루'),(0x44,'포크'),(0x50,'팜볼'),(0x56,'너클')):
        A=s.grid(tall(t,3)); fill(A,0,0,23,15,0); draw(A,line('7',n,w=22),0,0,23,8,1,3); s.put(tall(t,3),A)
    cells=[]
    for t in range(0x60,0x78,4): cells+=[[t,t+2],[t+1,t+3]]
    A=s.grid(cells); fill(A,2,25,13,70,2)
    for i,c in enumerate('경기시작'): draw(A,line('9',c),0,26+11*i+(i>1),15,35+11*i+(i>1),1,3)
    s.put(cells,A)
    # --- 점수판
    s=sh(0xa,0x499a,0x690)
    for c,t in((0x30,'대'),(0x32,'회'),(0x34,'초'),(0x36,'말')): label(s,rect(c,2,2),t,shade=2)
    label(s,rect(0x38,8,2),'경기결과',pitch=15,shade=2,dx=-2)
    A=s.grid(rect(0x50,5,2)); fill(A,2,2,37,13,3); draw(A,line('B','홈런'),1,1,38,14,0); 
    for x in(3,4): A[15][x]=0
    s.put(rect(0x50,5,2),A)
    # --- 경기 방식·설정
    s=sh(0xc,0x7311); cells=rect(0x26,8,3); A=s.grid(cells)
    fill(A,2,2,29,21,0); fill(A,34,2,61,21,1); draw(A,line('B','선공',2),2,2,29,21,0,3,2); draw(A,line('B','후공',2),34,2,61,21,0,3,2); s.put(cells,A)
    label(s,rect(0x50,5,2),'게임 설정','C',shade=None,w=38)
    cells=rect(0x55,6,3); A=s.grid(cells)
    for x,t in((23,'있음'),(39,'없음')):
        fill(A,x,2,x+6,21,0)
        for i,c in enumerate(t): draw(A,line('7',c),x,3+10*i,x+6,10+10*i,3)
    s.put(cells,A)
    # --- 큰 글자(스프라이트)
    s=sh(0xc,0x5269)
    for t,n,k in((0x40,'홈런',4),(0x50,'게임세트',1),(0x60,'플레이볼',1),(0x70,'인정2루타',1)):
        label(s,tall(t,8),n,ink=1,shade=2,pitch=16 if len(n)==4 else None,gap=k)
    R=Sheet(r[off(0xc,0x56b8):off(0xc,0x56b8)+0x600])
    for i,n in enumerate('야쿠르트 요코하마 히로시마 요미우리 한신 주니치 세이부 오릭스 긴테쓰 니혼햄 다이에 롯데'.split()):
        label(R,tall(i*8,4),n,'B' if len(n)==2 else 'C',ink=1,shade=2 if len(n)==2 else None,w=30)
    put(off(0xc,0x56b8),bytes(R.b))
    # --- 다시 압축해 새 뱅크로
    bank,pos=0x18,0; NEW={}
    for k,s in SH.items():
        z=pack(bytes(s.b)); assert lz_check(z,bytes(s.b)),k
        if pos+len(z)>0x4000: bank+=1; pos=0
        put(bank*0x4000+pos,z); NEW[k]=(bank,0x4000+pos); pos+=len(z)
    assert bank<0x20; n=0
    for o,L in scan():
        for x in L:
            if x[0]==1 and x[1:3] in NEW:
                b,a=NEW[x[1:3]]; put(o+1,bytes([b,a&255,a>>8]),old=bytes([x[1],x[2]&255,x[2]>>8])); n+=1
            o+=7 if x[0]<3 else (8 if x[6]&0x80 else 7)
    print('그림 %d장, 목록 %d곳, 뱅크 %X:%04X 까지'%(len(NEW),n,bank,0x4000+pos))
def lz_check(z,b):
    import gx
    d0=gx.d; gx.d=z+bytes(4)
    try: return gx.lz(0,len(b))[0]==b
    finally: gx.d=d0
