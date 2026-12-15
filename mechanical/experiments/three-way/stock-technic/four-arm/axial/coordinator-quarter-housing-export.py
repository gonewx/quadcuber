"""Generate actual four bare-housing MPD comparison: standard vs vertically indexed."""
import argparse
import importlib.util
import json
from pathlib import Path
import numpy as np

P=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('q',P/'coordinator-quarter-housing-screen.py')
Q=importlib.util.module_from_spec(sp)
sp.loader.exec_module(Q)
H,N=Q.H,Q.N

def scene(x,lr,fb,strokes):
    out=[]
    for arm in 'LRFB':
        idx=lr if arm in 'LR' else fb
        y=H.M.ARM_ROT[arm]
        o=y@np.array([-x,0.,0.])
        transform=y@N.rX(idx)
        travel=strokes[arm]
        col=14 if arm in 'LR' else 3
        for p in N.one(travel,0.,travel==16.):
            out.append(dict(id=arm+'-'+p['group']+'-'+p['id'],part=p['part'],
                xyz_mm=(transform@np.asarray(p['xyz_mm'])+o).tolist(),rot=(transform@np.asarray(p['rot'])).tolist(),
                group=p['group'],step=p['step'],color=(col if p['group'] in ('stator','dock-stator') else p['color'])))
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--origin-mm",default=104.,type=float)
    args=p.parse_args()
    xorigin=args.origin_mm
    target=H.output_dir()
    neutral={x:16. for x in 'LRFB'}
    index={'horizontal-both':(0.,0.,neutral),'vertical-LR-only':(90.,0.,neutral),
           'vertical-both':(90.,90.,neutral),'vertical-both-LR-withdrawn':(90.,90.,{**neutral,'L':0.,'R':0.})}
    out=[]
    for k,(lr,fb,strokes) in index.items():
        x=scene(xorigin,lr,fb,strokes)
        p=target/f'four-stators-X{xorigin:g}-{k}.mpd'
        H.mpd(x,p)
        data=p.read_text().splitlines()
        p.write_text('\n'.join([data[0], '0 FOUR BARE STOCK HOUSINGS. NO BASE MOUNT, GEEK/PICO, GRIP, FORCE OR OPERATION.', *data[1:]])+'\n')
        out.append(dict(mpd=p.name,count=len(x),indices_degrees=[lr,fb],travels_mm=strokes))
        print(p.name,len(x))
    (target/f'four-stators-comparison-X{xorigin:g}.json').write_text(json.dumps({
         "status":"HOLD_GEOMETRY_ONLY","source_geometry":H.source_geometry(),"world_origin_along_axes_mm":xorigin,"scenes":out,
         "meaning":"True manually keyed bare native housing mounted at the ideal four fixed axes, without mechanisms that fix it to base or clamp a cube. Part colours only indicate pairs."},indent=2)+'\n')
if __name__=='__main__':main()
