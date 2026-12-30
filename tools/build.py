# 파워프로GB 한글패치 빌드
import re,struct,sys,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from asm import assemble
from ext import d as r,C,off,lists,W,S as JS
from collections import Counter
OUT='ko.gb'
rom=bytearray(r)+bytearray(b'\xff'*0x40000)
FB,IB,HB=0x10,0x11,0x12           # 글꼴 / 자판 / 한글 전체 글꼴
def put(o,b,old=None):
    if old is not None: assert rom[o:o+len(old)]==bytes(old),(hex(o),bytes(rom[o:o+len(old)]).hex(),bytes(old).hex())
    rom[o:o+len(b)]=b
def bdf(f):
    g={}
    for c in open(f,encoding='utf8',errors='replace').read().split('STARTCHAR')[1:]:
        e=int(re.search(r'ENCODING (-?\d+)',c)[1]); w,h,x,y=map(int,re.search(r'BBX (-?\d+) (-?\d+) (-?\d+) (-?\d+)',c).groups())
        g[e]=(w,h,x,y,[int(l,16)<<(32-4*len(l)) for l in c.split('BITMAP')[1].split('ENDCHAR')[0].split()])
    return g
G7=bdf('font/Galmuri7.bdf')
def cell8(c):
    w,h,x,y,rows=G7[ord(c)]; b=[0]*8
    for i,v in enumerate(rows): b[7-y-h+i]|=(v>>24>>x)&255
    if (c>='가' or 'ㄱ'<=c<='ㅣ') and b[7]==0: b=[0]+b[:7]     # 원본 글자처럼 1~7줄에 앉힌다
    return bytes(b)
# ---- 원본 글꼴 ----
from gx import lz
ofs=[W(o+4) for o in ()]
p=bytes(open('w_j_title.bin','rb').read()) if 0 else None
fo=r.index(bytes([0xcd,0xa0,0x17]),0x2c00); assert fo==0x2c32
i=fo
while r[i]!=0x21: i-=1
fptr=W(i+1); j=fo
while r[j]!=0x3e and j>i-8: j-=1
FONTSRC=None
for b in range(1,16):
    try:
        t,_=lz(off(b,fptr),0x1000)
        if t[16:32]==bytes.fromhex('003c3c66666666')+t[23:32] or t[0:16]==bytes(16) and t[0x25*16:0x26*16].count(0)>10 and t[16:32].count(0)<=6: FONTSRC=(b,t); break
    except IndexError: pass
OF=FONTSRC[1]; print('원본 글꼴',hex(FONTSRC[0]),hex(fptr))
F1=bytearray(b''.join(OF[k*16+1:k*16+17:2]+b'' if 0 else bytes(OF[k*16+1+2*y] for y in range(8)) for k in range(256)))
# ---- 글자 배정 ----
FIX={0x2b:'좌',0x2c:'우',0x2d:'위',0x2e:'밑',0x2f:'회',0xa2:'포',0xa3:'투',0xa7:'옆',0xa8:'외',0xa9:'내',0xaa:'선',0xab:'마',0xac:'양',0xad:'홈',0xae:'점',0xaf:'방'}
SYM={' ':0,'_':0,'￣':0xa4,'▶':0xa5,'▷':0xa6}
for k in range(1,0x2b): SYM[C[k]]=k
for k in range(0x80,0xa0): SYM[C[k]]=k
UI=[]
for l in open('ko/ui.txt',encoding='utf8'):
    l=l.rstrip('\n')
    if l and l[0]!='#':
        a,t=l.split('|'); b,x=a.split(':'); UI.append((int(b,16),int(x,16),t))
NAMES=[l.split() for l in open('ko/names.txt',encoding='utf8')]
assert len(NAMES)==12 and all(len(x)==26 for x in NAMES)
def fit(t,n):
    m=t[:1]; t=t.lstrip('^>') if m in '^>' and m else t
    if len(t)>=n: return t
    return t.center(n) if m=='^' else t.rjust(n) if m=='>' else t.ljust(n)
def ctr(t,n): k=(n-len(t))//2; return ' '*k+t+' '*(n-len(t)-k)
def fit(t,n):
    if t[:1]=='^': return ctr(t[1:],n) if len(t)-1<n else t[1:]
    if t[:1]=='>': return t[1:].rjust(n)
    return t.ljust(n)
LREF={}
for b in (0,5,6,9):
    for o,L in lists(b):
        for k,(a,q) in enumerate(L): LREF.setdefault((b,a),[]).append(o+4*k)
for k in range(12): LREF[(6,W(off(6,0x76f0)+2*k))]=[off(6,0x76f0)+2*k]   # 수비 위치 표
han=lambda c:'가'<=c<='힣'
name=Counter(c for x in NAMES for n in x for c in n if han(c))
hard=Counter(); soft=Counter()
for b,a,t in UI:
    n=len(JS(b,a)); f=fit(t,n)
    (soft if (b,a) in LREF else hard).update(c for c in f if han(c))
FREE=[c for c in list(range(0x30,0x84))+list(range(0x90,0x9f))+list(range(0xb0,0xff)) if c not in(0x3a,0x7f)]
MAP={v:k for k,v in FIX.items()}
order=[c for c,_ in name.most_common()]+[c for c,_ in hard.most_common() if c not in name]
order+=[c for c,_ in soft.most_common() if c not in name and c not in hard]
EXT={}
for c in order:
    if c in MAP: continue
    if FREE: MAP[c]=FREE.pop(0)
    else: EXT[c]=len(EXT)
assert not any(c in EXT for c in name),'이름 글자가 한 바이트를 넘음'
print('한 바이트 %d자, 두 바이트 %d자'%(len(MAP),len(EXT)),'고정문구 속 두바이트:',''.join(c for c in EXT if c in hard))
for c,k in MAP.items(): F1[k*8:k*8+8]=cell8(c)
for k in(0x3a,0x7f): F1[k*8:k*8+8]=bytes(8)
def packed(txt,codes):
    """여러 글자를 폭에 맞춰 이어 그려 타일 몇 칸에 나눠 담는다"""
    W_=len(codes)*8; xs=[]; g=[]
    for c in txt:
        b=cell8(c); cols=[x for x in range(8) if any(v>>(7-x)&1 for v in b)]; g.append((b,cols[0],cols[-1]))
    tot=sum(z-a+1 for _,a,z in g); gap=(W_-tot)/(len(txt)-1); print('묶음',txt,'먹',tot,'폭',W_)
    assert gap>=0,(txt,tot); gap=min(gap,1); x=(W_-tot-gap*(len(txt)-1))/2; im=[[0]*W_ for _ in range(8)]
    for b,a,z in g:
        for y in range(8):
            for q in range(a,z+1):
                if b[y]>>(7-q)&1: im[y][int(x)+q-a]=1
        x+=z-a+1+gap
    for i,k in enumerate(codes): F1[k*8:k*8+8]=bytes(sum(im[y][i*8+q]<<(7-q) for q in range(8)) for y in range(8))
def enc(t):
    o=b''
    for c in t:
        if c in MAP: o+=bytes([MAP[c]])
        elif c in EXT: o+=bytes([0xff,EXT[c]])
        else: o+=bytes([SYM[c]])
    return o
def chk(b,o): assert all(x==0xff for x in r[o:o+16]),hex(o)
TAIL={0:0x35a8,1:None,5:None,6:None,9:None}
def tail(b):
    e=(b+1)*0x4000; p=e
    while rom[p-1]==0xff: p-=1
    return p+4
TAIL={b:[tail(b),(b+1)*0x4000] for b in range(16)}
def alloc(b,x):
    o=TAIL[b][0]; TAIL[b][0]+=len(x); assert TAIL[b][0]<=TAIL[b][1],('뱅크 자리 부족',b); put(o,x); return o if b==0 else 0x4000|(o&0x3fff)
nr=0; POS={}
for b,a,t in UI:
    POS[(b,a)]=(b,a); o=off(b,a); n=r[o]; f=fit(t,n); e=enc(f); s=bytes([len(f)])+e
    if len(e)>n:           # 꼬리 빈칸부터 줄여 본다
        g=f
        while len(enc(g))>n and g.endswith(' ') and (b,a) not in LREF: g=g[:-1]
        if len(enc(g))<=n: s=bytes([len(g)])+enc(g); put(o,s.ljust(n+1,b'\0')); continue
        assert (b,a) in LREF,(hex(b),hex(a),t); na=alloc(b,s); nr+=1; POS[(b,a)]=(b,na)
        for q in LREF[(b,a)]: put(q,struct.pack('<H',na),old=struct.pack('<H',a))
    else: put(o,s.ljust(n+1,b'\0'))
print('옮긴 문구',nr)
# 선수 이름
for t in range(12):
    a=W(off(4,0x5ded)+2*t)
    for k,n in enumerate(NAMES[t]):
        x=enc(n); assert len(n)<=5 and len(x)<=5,n; o=off(4,a+6*k); assert r[o]==5; put(o,bytes([5])+x.ljust(5,b'\0'))
# ---- 엔진 ----
put(FB*0x4000,bytes(F1)+b''.join(cell8(c) for c in EXT))
allg=b''.join(cell8(chr(0xac00+i)) for i in range(11172))+b''.join(cell8(chr(0x3131+i)) for i in range(51))
put(HB*0x4000,allg); assert HB*0x4000+len(allg)<=0x80000
code='''
; a=글자 → a=타일 (0=자리 없음)
CH: push hl
 push de
 push bc
 ld c,a
 ld b,$00
GL: ld a,($C00A)
 push af
 ld a,$03
 call $0BB8
 ld hl,$CA94
 ld de,$B000
L1: ld a,($CB14)
 cp e
 jr z,NEW
 ld a,(hl+)
 cp c
 jr nz,L2
 ld a,(de)
 cp b
 jr z,FND
L2: inc e
 jr L1
NEW: ld a,($CB15)
 cp e
 jr z,FULL
 jr c,FULL
 ld (hl),c
 ld a,b
 ld (de),a
 push de
 ld a,$FF
 sub e
 swap a
 ld d,a
 and $F0
 ld e,a
 ld a,d
 and $0F
 or $80
 ld d,a
 call GT
 pop de
 ld a,e
 inc a
 ld ($CB14),a
FND: ld a,$FF
 sub e
 jr DN
FULL: xor a
DN: ld d,a
 pop af
 call $0BB8
 ld a,d
 pop bc
 pop de
 pop hl
 ret
; 문자열에서 한 글자 읽기
RD: ld a,(hl+)
 cp $FF
 jr nz,CH
 ld a,(hl+)
 push hl
 push de
 push bc
 ld c,a
 ld b,$01
 jr GL
; bc=글자 열쇠, de=비디오 주소 → 타일 그리기
GT: push de
 ld a,($C000)
 push af
 ld a,($C00A)
 push af
 bit 6,b
 jr nz,HG
 ld h,b
 ld l,c
 add hl,hl
 add hl,hl
 add hl,hl
 ld a,h
 add a,$40
 ld h,a
 ld a,FB
 jr GO
HG: ld a,b
 and $3F
 ld h,a
 ld l,c
 srl a
 srl a
 srl a
 add a,HB
 push af
 add hl,hl
 add hl,hl
 add hl,hl
 ld a,h
 and $3F
 or $40
 ld h,a
 pop af
GO: call $0B4A
 ld a,$03
 call $0BB8
 ld de,$B100
 ld b,$08
G1: ld a,(hl+)
 ld (de),a
 inc e
 ld (de),a
 inc e
 dec b
 jr nz,G1
 db $F8,$04
 ld e,(hl)
 inc hl
 ld d,(hl)
 ld hl,$B100
 ld bc,$0010
 call $DED7
 pop af
 call $0BB8
 pop af
 call $0B4A
 pop de
 ret
; 등록 이름 6바이트(hl)를 bc 자리에 여섯 칸으로
NM: push de
 ld d,$06
 ld e,$06
N1: ld a,e
 or a
 jr z,NPAD
 ld a,(hl+)
 dec e
 bit 7,a
 jr nz,N2
 call CH
 jr N3
N2: push hl
 push de
 push bc
 and $3F
 or $40
 ld b,a
 ld c,(hl)
 call N9
 pop hl
 inc hl
 dec e
N3: call NW
 dec d
 jr N1
NPAD: ld a,d
 or a
 jr z,NEND
 xor a
 call CH
 call NW
 dec d
 jr NPAD
NEND: pop de
 ret
; GL 은 hl,de,bc 를 스택에서 꺼내고 돌아간다: hl 자리를 남기려 한 번 더 쌓기
N9: ld a,b
 ld ($D01F),a
 ld a,c
 ld ($D01E),a
 pop hl
 pop bc
 pop de
 push hl
 push hl
 push de
 push bc
 ld a,($D01F)
 ld b,a
 ld a,($D01E)
 ld c,a
 jp GL
NW: push af
NW1: di
 ldh a,($FF41)
 bit 1,a
 jr nz,NW1
 pop af
 or a
 jr z,NW2
 ld (bc),a
NW2: ei
 inc bc
 ret
'''
# N2/N9 는 헷갈리므로 간단한 꼴로 바꾼다
s0=code.index('N2: push hl'); s1=code.index('N3: call NW')
code=code[:s0]+'''N2: and $3F
 or $40
 ld ($D01F),a
 ld a,(hl+)
 dec e
 call HC
'''+code[s1:]
s0=code.index('; GL 은 hl'); s1=code.index('NW: push af')
code=code[:s0]+'''HC: push hl
 push de
 push bc
 ld c,a
 ld a,($D01F)
 ld b,a
 jp GL
'''+code[s1:]
org=0x35a8; assert all(x==0xff for x in r[0x35a4:0x4000])
org=TAIL[0][0]
b0,L=assemble(code,org,dict(FB=FB,HB=HB)); alloc(0,b0); print('엔진 0:%04X +%X'%(org,len(b0)))
jp=lambda a:bytes([0xc3,a&255,a>>8]); cl=lambda a:bytes([0xcd,a&255,a>>8]); far=lambda a,b:bytes([0xcd,0x4d,0x0b,a&255,a>>8,b])
put(0x17e4,jp(L['CH']),old=b'\xe5\xd5\xc5')
put(0x1858,b'\xc5\xe5'+cl(L['RD'])+b'\0' if 0 else b'\xc5'+b'\x00'*0+b'',old=b'\x2a\xc5\xe5\xcd\xe4\x17')
# 1858: ld a,(hl+) push bc push hl call CH / 185E.. / pop hl pop bc  → RD 가 hl 을 전진시키므로 순서를 바꾼다
b1,_=assemble('''SL: push bc
 call RD
 pop bc
 or a
 jr z,S3
 ld c,a
S1: di
 ldh a,($FF41)
 bit 1,a
 jr nz,S1
 ld a,c
 ld (de),a
 ei
 inc de
S3: dec b
 jr nz,SL
 ret''',0x1858,dict(RD=L['RD'])); assert 0x1858+len(b1)<=0x1873,len(b1); put(0x1858,b1.ljust(0x1873-0x1858,b'\0'))
put(0x28be,cl(L['NM'])+jp(0x28d7),old=b'\x2a\xcd\xe4\x17')
import ime; ime.install(globals())
import pics; pics.install(globals())
import sgbk; sgbk.install(rom)
# ---- 머리말 ----
rom[0x148]=4; x=0
for v in rom[0x134:0x14d]: x=(x-v-1)&255
rom[0x14d]=x; rom[0x14e:0x150]=b'\0\0'; s=sum(rom)&0xffff; rom[0x14e:0x150]=bytes([s>>8,s&255])
open(OUT,'wb').write(rom); print('완성',OUT,len(rom))
