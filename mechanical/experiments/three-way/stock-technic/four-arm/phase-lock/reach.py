"""Native moving-reach counterexample and fixed slot acceptance window."""
import json,math,sys
from pathlib import Path
import statue as S
import short_gate as SG
H=Path(__file__).resolve().parent
L=S.L;R=S.R;X,Y,W=S.X,S.Y,S.W
def rows(a,y):
    base=S.build(a)
    base.append(L.put(32526,'reach-L-datum-bearing-not-installed',(a+8,y,-24),R(W,-Y,X)))
    return base
def main():
    qs=[]
    for y in (4,12,20,28,36):
        cc=[]
        for a in (8.,20.,31.8968936682092,32.):
            m=L.scan(rows(a,y),lambda a,b:'reach-L-datum-bearing-not-installed' in (a,b))
            cc.append(dict(a=a,hard=m))
        qs.append(dict(Y=y,strict=cc))
        print(y,[len(x['hard']) for x in cc],flush=True)
    S.Q.C.mpd(rows(32,12),H/'moving-reach-32526-REJECTED.mpd')
    l,h=.25,.5
    for _ in range(18):
        m=(l+h)/2
        if SG.check(SG.O.FRONT+m,-68.)['hits']:h=m
        else:l=m
    gap=lambda ang:32.-SG.O.L.axial(math.radians(SG.O.FRONT+ang),24)[0]
    out=dict(status='HOLD; stock L shapes sampled, attachment of moving 3705 guide and switch remains missing',
             route=qs, auxiliary_slot_window=dict(last_clear_undertravel_mm=gap(l),first_cut_undertravel_mm=gap(h),
             first_hit=SG.check(SG.O.FRONT+h,-68.)['hits']))
    (H/'moving-reach-audit.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
