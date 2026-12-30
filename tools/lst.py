from gbdis import dis
d=open('jp.gb','rb').read()
for b in range(16):
    f=open('b%d.lst'%b,'w'); pc=b*0x4000; e=pc+0x4000
    while pc<e:
        a=pc if b==0 else 0x4000+(pc&0x3fff); s,l=dis(d,pc,a); f.write('%X:%04X  %-9s %s\n'%(b,a,d[pc:pc+l].hex(),s)); pc+=l
