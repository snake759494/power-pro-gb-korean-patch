from ext import d,W,off
def lz(o,n,vert=False):
    """0E0D: 1KB 링, 0x20으로 채움"""
    ring=bytearray(b'\x20'*0x400); bc=0x3de; out=bytearray(); s=o
    fl=0; k=1; 
    while True:
        k-=1
        if k==0: k=8; fl=d[o]; o+=1
        b=fl&1; fl>>=1
        if b:
            out.append(d[o]); ring[bc]=d[o]; o+=1; bc=bc+1&0x3ff
            if len(out)>=n: break
        else:
            lo=d[o]; hi=d[o+1]; o+=2; c=(hi&31)+3; p=lo|(hi>>5&3)<<8
            for _ in range(c):
                v=ring[p&0x3ff]; p=p+1&0x3ff; out.append(v); ring[bc]=v; bc=bc+1&0x3ff
                if len(out)>=n: break
            if len(out)>=n: break
    return bytes(out),o-s
def scan():
    R=[]; o=0
    while o<len(d)-8:
        p=o; L=[]; ok=False
        while True:
            t=d[p]
            if t==0: ok=len(L)>0; break
            if t in(1,2) and 1<=d[p+1]<16 and 0x4000<=W(p+2)<0x7fff and 0x80<=W(p+4)<0x200 and 0<d[p+6]<=0x80 and W(p+4)+d[p+6]<=0x200: L.append((t,d[p+1],W(p+2),W(p+4),d[p+6])); p+=7
            elif t==3 and L and W(p+1)<0x200 and W(p+3)<0x200: L.append((3,)+tuple(d[p+1:p+8])); p+=8 if d[p+6]&0x80 else 7
            else: break
        if ok: R.append((o,L)); o=p+1
        else: o+=1
    return R
if __name__=='__main__':
    for o,L in scan(): print('%X:%04X'%(o>>14,o&0x3fff|(0x4000 if o>0x3fff else 0)),' '.join('%d:%X:%04X>%03X+%02X'%x if x[0]<3 else str(x) for x in L))
