import re,struct,sys
d=open('jp.gb','rb').read()
C="　0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-?!./%左右上下回"+"ぁあぃいぅうぇえぉおかがきぎくぐけげこごさざしじすずせぜそぞただちぢっつづてでとどなにぬねのはばぱひびぴふぶぷへべぺほぼぽまみむめもゃやゅゆょよらりるれろわをん"
C+=''.join(chr(0x2460+i) for i in range(20))+''.join(chr(0x3251+i) for i in range(12))
C+="⑩゛捕投￣▶▷構外内先抑両本点防"+"ァアィイゥウェエォオカガキギクグケゲコゴサザシジスズセゼソゾタダチヂッツヅテデトドナニヌネノハバパヒビピフブプヘベペホボポマミムメモャヤュユョヨラリルレロワヲン"
assert len(C)==256,len(C)
def off(b,a): return a if a<0x4000 else b*0x4000+(a&0x3fff)
def S(b,a):
    o=off(b,a); n=d[o]; return ''.join(C[x] for x in d[o+1:o+1+n])
W=lambda o:d[o]|d[o+1]<<8
def lists(b):
    """[ptr,pos]* FFFF"""
    base=b*0x4000; out=[]; seen=set(); o=base
    lo,hi=(0x4000,0x8000) if b else (0,0x4000)
    while o<base+0x3ffc:
        if o in seen: o+=1; continue
        p=o; L=[]
        while p<base+0x3ffd:
            a=W(p)
            if a==0xffff: break
            q=W(p+2)
            if not(lo<=a<hi and q<0x800 and 1<=d[off(b,a)]<=24 and off(b,a)+d[off(b,a)]<base+0x4000): L=None; break
            L.append((a,q)); p+=4
        if L and p<base+0x3ffd and W(p)==0xffff:
            out.append((o,L)); seen|=set(range(o,p+2)); o=p+2
        else: o+=1
    return out
if __name__=='__main__':
    for b in range(16):
        for o,L in lists(b):
            print('%X:%04X'%(b,(o&0x3fff)|(0x4000 if b else 0)),' '.join('%04X@%X,%d"%s"'%(a,q>>5,q&31,S(b,a)) for a,q in L))
