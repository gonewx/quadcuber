"""CAD tolerance perturbations (assumed), no statistical/RSS or molded tolerance claim."""
import json,math
from pathlib import Path
import numpy as np
import captive as K
from sweep_assembly import mesh_cross
H=K.H
def plug_wall(sign,c,dy,wall_out,seam_growth,b):
    base=K.fixture(c,0.,b*sign)
    bolt=K.A.world(next(p for p in base if p['id']=='transverse-32mm-keyed-bolt'))+[0.,dy,0.]
    w=[]
    for p in base:
        if not p['id'].startswith(f'W-catch-sidewall-{sign}-'):continue
        x=p['xyz_mm'][0]; sh=(-1 if x<12 else 1)*seam_growth/2.
        wall=K.A.world(p)+[sh,0.,sign*wall_out]
        r=mesh_cross(bolt,wall)
        if r is not None:w.append(dict(part=p['id'],witness_mm=r[0].round(6).tolist()))
    return w
def run():
    out=[]
    for name,dy,wall,seam in [('nominal',0,0,0),('signed+Y/out/seam larger',.5,.5,1.),('signed-Y/out/seam larger',-.5,.5,1.),
                            ('signed+Y/in/seam smaller',.5,-.5,-.4),('signed-Y/in/seam smaller',-.5,-.5,-.4)]:
        for c in (0.,8.,11.5,12.,12.5,16.,24.):
            for s in (-1,1):
                intermediate=plug_wall(s,c,dy,wall,seam,8.)
                first=None
                for b in (12.,12.5,13.,13.5,14.,14.5,15.,15.5,16.):
                    r=plug_wall(s,c,dy,wall,seam,b)
                    if r:
                        first=dict(b_abs_mm=b,witnesses=r);break
                out.append(dict(assumption=name,c_mm=c,side=s,dy_mm=dy,one_wall_signed_W_out_mm=wall,
                                seam_total_growth_mm=seam,interference_at_command_B8=intermediate,first_strict_beyond=first))
    res=dict(status='HOLD; deliberately perturbed signed CAD only; not LEGO production tolerances',
             sample_count=len(out),unwanted_at_command=sum(bool(e['interference_at_command_B8']) for e in out),
             challenge_missing=sum(e['first_strict_beyond'] is None for e in out),
             largest_B_abs_at_with_witness=max(e['first_strict_beyond']['b_abs_mm'] for e in out if e['first_strict_beyond']),
             axial_bolt_original_free_endpoint_abs_B_mm=28.5,samples=out,
             limitations=['No RSS. Worst shifted W opening and seam run together in both Y directions.',
                          'No measured deadband/pin movement; a brass stop or force is not implied.',
                          'Strict overlap at a challenge is a rejection of unrestrained stroke, not proof of calibrated stop angle.'])
    (H/'captive-signed-tolerance.json').write_text(json.dumps(res,indent=2)+'\n')
    print({k:v for k,v in res.items() if k!='samples'})
if __name__=='__main__':run()
