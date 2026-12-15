"""Generate actual four bare-housing MPD comparison: standard vs vertically indexed."""
import importlib.util
import json
from pathlib import Path
import numpy as np

P=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('q',P/'coordinator-quarter-housing-screen.py')
Q=importlib.util.module_from_spec(sp)
sp.loader.exec_module(Q)
L,N=Q.L,Q.N

def scene(x,lr,fb,strokes):
    out=[]
    for arm in 'LRFB':
        idx=lr if arm in 'LR' else fb
        y=L.R.E.M.ARM_ROT[arm]
        o=y@np.array([-x,0.,0.])
        transform=y@N.rX(idx)
        travel=strokes[arm]
        col=14 if arm in 'LR' else 3
        for p in N.one(travel,0.,travel==16.):
            out.append(dict(label=arm+'-'+p['group']+'-'+p['id'],part=p['part'],
                p=transform@np.asarray(p['xyz_mm'])+o,r=transform@np.asarray(p['rot']),
                color=(col if p['group'] in ('stator','dock-stator') else p['color'])))
    return out

def main():
    L.R.BASE.assets()
    target=P/'narrow-root'
    neutral={x:16. for x in 'LRFB'}
    index={'horizontal-both':(0.,0.,neutral),'vertical-LR-only':(90.,0.,neutral),
           'vertical-both':(90.,90.,neutral),'vertical-both-LR-withdrawn':(90.,90.,{**neutral,'L':0.,'R':0.})}
    out=[]
    for k,(lr,fb,strokes) in index.items():
        x=scene(96.,lr,fb,strokes)
        p=target/f'four-stators-{k}.mpd'
        L.R.E.mpd(x,p)
        data=p.read_text().replace('CAD-ONLY TEST COUPON, UNPOWERED, NOT AN INTEGRATED HEAD.',
            'FOUR BARE STOCK CARRIER GEOMETRIC FIT. NO BASE MOUNT, GEEK/PICO, GRIP, FORCE OR OPERATION.')
        p.write_text(data)
        out.append(dict(mpd=p.name,count=len(x),indices_degrees=[lr,fb],travels_mm=strokes))
        print(p.name,len(x))
    (target/'four-stators-comparison.json').write_text(json.dumps({
         "status":"HOLD_GEOMETRY_ONLY","world_origin_along_axes_mm":96.,"scenes":out,
         "meaning":"True 105-element manually keyed bare housing mounted at the ideal four fixed axes, without mechanisms that fix it to base or clamp a cube. Part colours only indicate pairs."},indent=2)+'\n')
if __name__=='__main__':main()
