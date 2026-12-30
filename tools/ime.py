# 한글 조합형 이름 자판
CHO='ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'; JUNG='ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ'
JONG=' ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ'
ROWS=['ㄱㄴㄷㄹㅁ|ㅏㅑㅓㅕㅗ|ABCDE','ㅂㅅㅇㅈㅊ|ㅛㅜㅠㅡㅣ|FGHIJ','ㅋㅌㅍㅎㄲ|ㅐㅔㅒㅖㅘ|KLMNO','ㄸㅃㅆㅉ |ㅙㅚㅝㅞㅟ|PQRST','12345|67890|UVWXY','ㅢ    |Z-?!.|     ']
CV=[('ㅗㅏ','ㅘ'),('ㅗㅐ','ㅙ'),('ㅗㅣ','ㅚ'),('ㅜㅓ','ㅝ'),('ㅜㅔ','ㅞ'),('ㅜㅣ','ㅟ'),('ㅡㅣ','ㅢ'),('ㅏㅣ','ㅐ'),('ㅑㅣ','ㅒ'),('ㅓㅣ','ㅔ'),('ㅕㅣ','ㅖ'),('ㅘㅣ','ㅙ'),('ㅝㅣ','ㅞ')]
CT=[('ㄱㅅ','ㄳ'),('ㄴㅈ','ㄵ'),('ㄴㅎ','ㄶ'),('ㄹㄱ','ㄺ'),('ㄹㅁ','ㄻ'),('ㄹㅂ','ㄼ'),('ㄹㅅ','ㄽ'),('ㄹㅌ','ㄾ'),('ㄹㅍ','ㄿ'),('ㄹㅎ','ㅀ'),('ㅂㅅ','ㅄ')]
def install(G):
    put,assemble,r,C,off,cell8,F1,MAP,L=(G[k] for k in('put','assemble','r','C','off','cell8','F1','MAP','L'))
    IB=G['IB']; far=G['far']
    # 타일: 0~2A 원본 글자, 30~ 자모, 60~ 제목, 70~75 이름
    T=bytearray(F1[:0x400]); T[0x2b*8:]=bytes(0x80*8-0x2b*8); JM={}
    def tile(k,c): T[k*8:k*8+8]=cell8(c)
    t=0x30
    for c in ''.join(ROWS):
        if 'ㄱ'<=c<='ㅣ': JM[c]=t; tile(t,c); t+=1
    assert t<=0x60
    ttl='이름을 등록합니다'; TT={}; t=0x60
    for c in ttl:
        if c!=' ' and c not in TT: TT[c]=t; tile(t,c); t+=1
    assert t<=0x70
    tiles=b''.join(bytes([v,v]) for v in T)
    m=bytearray(r[off(3,0x790e):off(3,0x790e)+2+20*18]); keys=[]
    for x in range(6,20):
        if m[2+20+x]<0x80: m[2+20+x]=0
    for i,c in enumerate(ttl): m[2+20+8+i]=TT.get(c,0)
    code=lambda c:0 if c==' ' else JM[c] if c in JM else C.index(c)
    def key(c): return 0 if c==' ' else 0x40+CHO.index(c) if c in CHO else 0x60+JUNG.index(c) if c in JUNG else C.index(c)
    for y,l in enumerate(ROWS):
        a=l.split('|'); assert [len(q) for q in a]==[5,5,5],l
        for g in range(3):
            for i,c in enumerate(a[g]):
                if y==5 and g==2: continue
                m[2+(6+2*y)*20+2+6*g+i]=code(c)
        keys+=[key(c) for c in ''.join(a)]
    org=0x4000; blob=tiles; TL=org; blob+=bytes(m); MP=org+len(tiles); KT=org+len(blob); blob+=bytes(keys)
    jo=KJ=org+len(blob); blob+=bytes(JONG.index(c) if c in JONG else 0 for c in CHO)
    CVT=org+len(blob); blob+=b''.join(bytes([JUNG.index(a[0]),JUNG.index(a[1]),JUNG.index(b)]) for a,b in CV)+b'\xff'
    CTT=org+len(blob); blob+=b''.join(bytes([JONG.index(a[0]),JONG.index(a[1]),JONG.index(b)]) for a,b in CT)+b'\xff'
    # 받침 떼기: (남는 받침, 다음 초성)
    sp=[(0,0)]
    for c in JONG[1:]:
        q=[a for a,b in CT if b==c]
        sp.append((JONG.index(q[0][0]),CHO.index(q[0][1])) if q else (0,CHO.index(c)))
    SPT=org+len(blob); blob+=b''.join(bytes(x) for x in sp)
    comp=[0x3131+i for i in range(51)]
    JCT=org+len(blob); blob+=bytes(ord(c)-0x3131 for c in CHO)
    asm='''
INIT: ld hl,TL
 ld de,$9000
 ld bc,$0800
 call $DED7
 xor a
 ld (NK),a
 ld (IGN),a
 ret
KEYA: ld a,($CB35)
 ld l,a
 swap a
 sub l
 ld l,a
 ld a,($CB34)
 add a,l
 ld l,a
 ld h,$00
 ld de,KT
 add hl,de
 ld a,(hl)
 or a
 ret z
 ld e,a
 ld a,(NK)
 cp $18
 ret nc
 ld l,a
 ld h,$D0
 ld (hl),e
 inc a
 ld (NK),a
 call COMP
 ld a,(OVR)
 or a
 jr z,DRAW
 ld hl,NK
 dec (hl)
 call COMP
 jr DRAW
KEYB: ld hl,NK
 ld a,(hl)
 or a
 ret z
 dec (hl)
 call COMP
DRAW: ld hl,$CB36
 ld bc,$9869
 ld d,$70
 ld e,$06
D1: ld a,($CB33)
 ld ($D01D),a
D2: ld a,($D01D)
 or a
 jr z,D5
 dec a
 ld ($D01D),a
 ld a,(hl+)
 bit 7,a
 jr z,D3
 and $3F
 or $40
 push hl
 push de
 push bc
 ld b,a
 ld c,(hl)
 ld a,d
 swap a
 ld h,a
 and $F0
 ld e,a
 ld a,h
 and $0F
 or $90
 ld d,a
 call GT
 pop bc
 pop de
 pop hl
 inc hl
 ld a,($D01D)
 dec a
 ld ($D01D),a
 ld a,d
 inc d
D3: call PUTC
 dec e
 jr D2
D5: ld a,($CB33)
 ld d,a
 ld a,$06
 sub d
 ld d,a
D6: ld a,d
 or a
 jr z,D7
 ld a,$25
 call PUTC
 dec e
 dec d
 jr D6
D7: ld a,e
 or a
 ret z
 xor a
 call PUTC
 dec e
 jr D7
PUTC: push af
P1: di
 ldh a,($FF41)
 bit 1,a
 jr nz,P1
 pop af
 ld (bc),a
 ei
 inc bc
 ret
FIN: ld a,($CB33)
 or a
 jr z,F2
 ld hl,$CB36
 ld de,$B124
 ld bc,$0006
 call $DEB9
 ld a,($CB3C)
 ld ($B123),a
F2: ld a,$01
 ld ($B12A),a
 ret
; ---- 처음부터 다시 조합 ----
COMP: xor a
 ld ($CB33),a
 ld (OVR),a
 ld hl,$CB36
 ld c,$06
 call $DED2
 call CLR
 ld h,$D0
 ld l,$00
C1: ld a,(NK)
 cp l
 jp z,FLUSH
 ld a,(hl+)
 push hl
 call STEP
 pop hl
 jr C1
CLR: ld a,$FF
 ld (VL),a
 ld (VV),a
 xor a
 ld (VT),a
 ret
STEP: cp $40
 jr nc,ST1
 push af
 call FLUSH
 pop af
 jp EMIT
ST1: cp $60
 jr nc,VOW
 sub $40
 ld c,a
 ld a,(VL)
 inc a
 jr z,CNW
 ld a,(VV)
 inc a
 jr z,CNW
 ld b,$00
 ld hl,KJ
 add hl,bc
 ld a,(hl)
 or a
 jr z,CNW
 ld b,a
 ld a,(VT)
 or a
 jr nz,CT2
 ld a,b
 ld (VT),a
 ret
CT2: ld hl,CTT
 ld d,a
 call FND2
 jr z,CNW
 ld (VT),a
 ret
CNW: push bc
 call FLUSH
 pop bc
 ld a,c
 ld (VL),a
 ret
VOW: sub $60
 ld b,a
 ld a,(VV)
 inc a
 jr z,VSET
 ld a,(VT)
 or a
 jr nz,VSPL
 ld a,(VV)
 ld d,a
 ld hl,CVT
 call FND2
 jr z,VNW
 ld (VV),a
 ret
VNW: push bc
 call FLUSH
 pop bc
VSET: ld a,b
 ld (VV),a
 ret
VSPL: ld l,a
 ld h,$00
 add hl,hl
 ld de,SPT
 add hl,de
 ld a,(hl+)
 ld (VT),a
 ld c,(hl)
 push bc
 call FLUSH
 pop bc
 ld a,c
 ld (VL),a
 jr VSET
; (d,b) → a, 없으면 z
FND2: ld a,(hl)
 inc a
 ret z
 ld a,(hl+)
 cp d
 jr nz,FN1
 ld a,(hl)
 cp b
 jr nz,FN1
 inc hl
 ld a,(hl)
 or a
 ret
FN1: inc hl
 inc hl
 jr FND2
FLUSH: ld a,(VL)
 inc a
 jr nz,FL1
 ld a,(VV)
 inc a
 ret z
 ld a,(VV)
 add a,$1E
 jr FLJ
FL1: ld a,(VV)
 inc a
 jr nz,FL2
 ld a,(VL)
 ld c,a
 ld b,$00
 ld hl,JCT
 add hl,bc
 ld a,(hl)
FLJ: ld l,a
 ld h,$00
 ld de,$2BA4
 add hl,de
 jr FLE
FL2: ld a,(VL)
 ld hl,$0000
 ld de,$024C
FM1: or a
 jr z,FM2
 add hl,de
 dec a
 jr FM1
FM2: ld a,(VV)
 ld de,$001C
FM3: or a
 jr z,FM4
 add hl,de
 dec a
 jr FM3
FM4: ld a,(VT)
 ld e,a
 add hl,de
FLE: call CLR
 ld a,($CB33)
 cp $05
 jr nc,OV
 ld a,h
 or $80
 push hl
 call EMIT
 pop hl
 ld a,l
EMIT: ld e,a
 ld a,($CB33)
 cp $06
 jr nc,OV
 ld hl,$CB36
 add a,l
 ld l,a
 ld (hl),e
 ld hl,$CB33
 inc (hl)
 ret
OV: ld a,$01
 ld (OVR),a
 ret
'''
    sy=dict(TL=TL,KT=KT,KJ=KJ,CVT=CVT,CTT=CTT,SPT=SPT,JCT=JCT,NK=0xd018,IGN=0xd019,OVR=0xd01a,VL=0xd01b,VV=0xd01c,VT=0xd020,GT=L['GT'])
    b,S=assemble(asm,org+len(blob),sy); blob+=b; assert len(blob)<0x4000; put(IB*0x4000,blob)
    f=lambda n:far(S[n],IB)
    put(0x292e,f('INIT').ljust(0x2941-0x292e,b'\0'),old=b'\xcd\xd3\x0b\x21\x00\xb0')
    put(0x2b71,bytes([0,0,IB,MP&255,MP>>8]),old=bytes([0,0,3,0x0e,0x79]))
    put(0x2a60,b'\0\0\0',old=b'\xfe\x06\xc8')
    put(0x2b16,f('KEYA')+b'\xc9',old=b'\xfa\x35\xcb')
    put(0x2b4b,f('KEYB')+b'\xc9',old=b'\xfa\x33\xcb')
    put(0x2a80,b'\xcd\x81\x1d'+f('FIN')+b'\xc9',old=b'\xcd\x81\x1d')
    print('자판 %X:%04X +%X'%(IB,0x4000,len(blob)))
