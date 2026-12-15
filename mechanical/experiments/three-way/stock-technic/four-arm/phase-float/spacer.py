"""Stock half-bush spaced guide, no claim of axial cage retention under force."""
from pathlib import Path
import json,itertools
import numpy as np
import floating as F
H=Path(__file__).resolve().parent
L=F.L
def rows(x,y,w,b,f=True,j=True):
    rr=F.rows(x,y,True,b,f,j); out=[]
    for p in rr:
        k=p['id']
        if k=='float-OEM-5L':p['xyz_mm'][2]=w
        if k.startswith('cage-W-bracket-'):p['xyz_mm'][2]=12*np.sign(p['xyz_mm'][2])
        if k.startswith('cage-pin-'):
            p['part']='3706.dat';x0,y0,_=p['xyz_mm']
            for z in (-18,-6,6,18):
                out.append(L.put('32123a',f'spacer-x{x0:g}-y{y0}-w{z}',(x0,y0,z),np.eye(3),color=14))
        out.append(p)
    return out
def statically_expected(a,b):
    ids=(a,b)
    pin=next((o for o in ids if o.startswith('cage-pin-')),None)
    if not pin:return False
    x0,y0=map(float,pin.split('-x')[1].split('-y'))
    peer=next(n for n in ids if n!=pin)
    matched=(peer.startswith(f'cage-side-x{int(x0/8)}') if x0 else peer.startswith(f'cage-end-y{int(y0/24)}'))
    return matched or peer.startswith(f'cage-W-bracket-y{int(y0)}-') or peer.startswith(f'spacer-x{x0:g}-y{int(y0)}-')
def main():
    st=L.scan(rows(0.,0.,0.,F.PRE),lambda a,b:not any(s in a+b for s in ('float-','selector','-shoulder')))
    unexpected=[h for h in st if not statically_expected(*h['pair'])]
    out=[]
    for x,y in [(0,0),(.2,-.2),(-.2,.2)]:
        for w in (-4.2,-.2,0,.2,4.2):
            rr=rows(x,y,w,F.POST)
            j=L.scan(rr,lambda a,b:'float-OEM-5L' in (a,b))
            out.append(dict(X=x,Y=y,W=w,hard=j))
    F.Q.C.mpd(rows(.2,-.2,.2,F.POST),H/'float-OEM-spaced-cage-HOLD.mpd')
    (H/'spacer-audit.json').write_text(json.dumps(dict(status='HOLD; real stock spaced axial retention cage, half bushes do not demonstrate physical end lock',
          nominal_W_free_mm=[-4.,4.],nominal_min_preinserted_selector_axial_overhang_mm=16.-5.5-4.-4.,
          static_unexpected=unexpected,probes=out),indent=2)+'\n')
    print('static nonmating',unexpected,flush=True)
    print([(p['X'],p['Y'],p['W'],len(p['hard'])) for p in out],flush=True)
if __name__=='__main__':main()
