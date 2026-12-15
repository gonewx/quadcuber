#!/usr/bin/env python3
"""Use the 7.2 mm liftarm width as an actual stock datum for opposed 8.4 mm rack spacing."""
import csv,json
from collections import Counter
from itertools import combinations
import numpy as np
from native_check import bounds,gap,crossing
import build_rack_fixture as r
b=r.b;d=b.d
def fixture():
    r.build()
    s={}
    def add(k,p,at,rot=d.I,col=72):
        s[k]=dict(id=k,parent=None,position=list(at),quaternion=rot,partId=str(p),meshId=str(p)+'.dat',color=col,includeInBom=True)
        return k
    q=[.5,.5,.5,.5] # long native Z -> world X; stock narrow 7.2 mm side -> Y and pin bore -> Z
    add('lower-outward-datum',40490,(0,32,-52),q)
    add('upper-outward-datum',40490,(0,64,-52),q)
    for x in (-24,24):
        qwing=d.rot('x',90)
        if x<0:qwing=b.b.qmul(d.rot('y',180),qwing)
        add(f'fixed-3191-L-{x}',32526,(x,32,-60),qwing)
        for y in (32,64):
            add(f'fixed-datum-pin-{x}-{y}',2780,(x,y,-56),d.rot('y',90),0)
    add('rack-low-symmetric',87761,(-5,39.6,-52))
    add('rack-high-symmetric',87761,(5,56.4,-52),d.rot('z',180))
    add('12T-pinion-grid',32270,(0,48,-52),d.rot('z',13),0)
    return s

def audit(s):
    datums={k:b.mv(s[k],s) for k in s if 'datum' in k or 'fixed' in k}
    expected={};hits={}
    for i,j in combinations(datums,2):
        if gap(datums[i],datums[j])>=-1e-7:continue
        hit=crossing(datums[i],datums[j])
        if hit is None:continue
        k=i+' + '+j
        if 'pin' in k:expected[k]=hit
        else:hits[k]=hit
    low,up=[bounds(datums[k]) for k in ('lower-outward-datum','upper-outward-datum')]
    hard=[round(float(low[1][1]),6),round(float(up[0][1]),6)]
    assert hard==[35.6,60.4],hard
    G=b.ac.tris('32270.dat')@b.ac.c.a.CV
    R=b.ac.tris('87761.dat')@b.ac.c.a.CV
    c2=0
    for ph in (-.5,0,.5):
        witness={}
        for x in np.linspace(0,12,241):
            ng=G@np.array(d.mat(d.rot('z',13.+ph+x*30/3.2))).T+[0,48,-52]
            for sign,k in ((1,'rack-low-symmetric'),(-1,'rack-high-symmetric')):
                rr=b.mv(s[k],s)+[sign*x,0,0]
                for j,J in [('gear',ng),*datums.items()]:
                    if k+' + '+j in witness:continue
                    if j!='gear' and gap(rr,J)>=-1e-7:continue
                    h=crossing(rr,J)
                    if h:witness[k+' + '+j]={'travel_mm':x,'physical_geometric_crossing_mm':h}
        hits[str(ph)]=witness
    out={'stock_closed_datum_faces_Y_mm':hard,
        'rack_seated_axis_centres_Y_mm':[39.6,56.4],'pinion_Y_mm':48,'seated_offset_mm':8.4,
        'actual_geometric_12mm_phase_perturbation_241_samples':hits,
        'stock_datum_press_pin_witnesses_mm':expected,
        'limit':'Stock outward surfaces define positive datums. Inward retention, guide force, proof of seating, coupler bracket and sensing are separate gates.',
        'volt_or_force_applied':False,'physicalAcceptance':False}
    return out

def main():
    s=fixture();out=audit(s)
    cad=[dict(id='frame',parent=None,position=[0,0,0],quaternion=d.I)]+[dict(v,parent='frame') for v in s.values()]
    b.b.write_mpd(cad,[],b.ac.RAW,b.here/'rack-stock-8p4-datum.mpd',{})
    with (b.here/'rack-stock-8p4-datum-bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['part','quantity']);w.writerows(sorted(Counter(n['partId'] for n in s.values()).items()))
    (b.here/'rack-stock-8p4-datum-proof.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(out,flush=True)
if __name__=='__main__':main()
