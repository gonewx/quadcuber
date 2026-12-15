"""Stock vertical re-routing sensitivity. Keep previous source and guides unchanged."""
import json,sys,math
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'phase-link'))
import phase_link as L
Q=L.Q;A=L.A
YA=A.R(L.Y,-L.X,L.W)
PARTS={16:32062,24:4519,32:3705,40:32073,48:3706,64:3707,96:3708}
def shaft(rows,name,ys,ends=4):
    p=next(s for s in rows if s['id']==name)
    lo,hi=min(ys)-ends,max(ys)+ends
    length=min(k for k in PARTS if k>=hi-lo-1e-9)
    p['part']=str(PARTS[length])+'.dat'
    p['xyz_mm'][1]=(lo+hi)/2
    return dict(stock_part=p['part'],centre_mm=p['xyz_mm'][1],horizontal_bearing_planes_mm=ys,
      nominal_ends_mm=[p['xyz_mm'][1]-length/2,p['xyz_mm'][1]+length/2])
def shift(f,dy):
    rows,q,theta=L.join(f)
    for p in rows:
        if p['id'].startswith('R4-'):p['xyz_mm'][1]+=dy
    # Keep real shaft lengths, and ≥ 4mm beyond link center for full beam width; optional collar requires more.
    ay=shaft(rows,'chain-target-pin',[dy-8,dy,16],8)
    by=shaft(rows,'latch-drive-pin',[8,16+dy],4)
    cap=next(p for p in rows if p['id']=='chain-target-collar')
    cap['xyz_mm'][1]=ay['nominal_ends_mm'][1]-2
    return rows,q,dict(input_Y=ay,output_Y=by,old_input_moved_mm=0,
      separate_input_link_layers=dy not in (16,),separate_output_link_layers=dy not in (-8,))
def smallpair(a,b):
    def adj(p):return p.startswith('R4-') or p in ('chain-target-pin','chain-target-collar','latch-drive-pin')
    return adj(a) or adj(b)
def sameplate(a,b):
    return ('fixed' in a+' '+b or 'stop-insert' in a+' '+b)
def proof():
    out=[]
    for dy in [0,8,16,-8,-16,24,-24]:
        roll=[]
        for f in [0,.5,1]:
            rows,q,fit=shift(f,dy)
            hits=L.scan(rows,smallpair)
            groups={'hits':hits,'frame_hits':[r for r in hits if sameplate(*r['pair'])]}
            roll.append(dict(f=f,B_mm=q['B'],**fit,**groups))
        x=next((z for z in roll[0]['frame_hits'] if 'R4-input' in repr(z)),None)
        print(dy,[(len(r['hits']),len(r['frame_hits'])) for r in roll],x,flush=True)
        out.append(dict(R4_vertical_pitch_mm=dy,phase_roll=roll))
        if dy in (-16,8,16):
            Q.C.mpd(shift(0,dy)[0],H/f'port-{dy:+d}-REJECTED-entry.mpd')
    (H/'port-audit.json').write_text(json.dumps({'status':'HOLD; stepped stock reroutes are falsification screen only, no original actuator or physical fixtures moved', 'port_variants':out},indent=2)+'\n')
if __name__=='__main__':proof()
