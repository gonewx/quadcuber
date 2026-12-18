"""Nominal bidirectional contact bounds at fixed gear angles, not a force simulation."""
from pathlib import Path
from contextlib import redirect_stdout
import io, runpy, sys
mesh=Path(sys.argv[2])
# Run the earlier source checks and reuse its exact audited polygons.
with redirect_stdout(io.StringIO()):
    m=runpy.run_path(str(mesh))
np=m['np']; R=m['R']; G=m['G']; centers=m['centers']; norm=m['norm']; tip=m['tip']
assert len(G)==24 and len(centers)==22
GEAR_X=56.; GEAR_Y=-46.
def bounds(x,y=GEAR_Y):
    angle=(x+.8)*np.pi/38.4
    gg=G@[[np.cos(angle),np.sin(angle)],[-np.sin(angle),np.cos(angle)]]+[GEAR_X,y]
    gg=gg[gg[:,:,1].min(1)<-57]
    a=np.concatenate([norm(gg),np.broadcast_to(norm(R),(len(gg),4,2))],axis=1)
    gp=np.einsum('gae,gve->gav',a,gg)
    gmin,gmax=gp.min(-1),gp.max(-1)
    # Evaluate offsets up to +/-2 mm about ideal. No omitted rack tooth can reach test zone.
    assert tip+1.2+2 < 17
    c=centers+28+x
    idx=np.flatnonzero(abs(c-GEAR_X)<17)
    r=R[None,:,:]+np.stack([c[idx],np.zeros(len(idx))],axis=-1)[:,None,:]
    rp=np.einsum('gae,kve->kgav',a,r)
    low,high=gmin-rp.max(-1),gmax-rp.min(-1)
    ax=a[...,0]; flat=abs(ax)<1e-10
    safe=np.where(flat,1,ax)
    u=low/safe; v=high/safe
    run=np.where(flat,-np.inf,np.minimum(u,v)).max(-1)
    end=np.where(flat,np.inf,np.maximum(u,v)).min(-1)
    # Strict overlap on all axes iff delta lies in the resulting open interval.
    valid=(run<end)&~(flat&((low>=0)|(high<=0))).any(-1)
    lo,hi=run[valid],end[valid]
    if ((lo<0)&(hi>0)).any():
        return None
    left=hi[hi<=0]; right=lo[lo>=0]
    if len(left)==0 or len(right)==0 or left.max() < -2 or right.min() > 2:
        return None
    return float(left.max()+x),float(right.min()+x)

def report(y):
    steps=np.linspace(0,48,2401)
    raw=[bounds(x,y) for x in steps]
    valid=[(float(x),a,b) for x,u in zip(steps,raw) if u is not None for a,b in [u]]
    if not valid:
        return dict(axis_y=y, valid=0, sampled=len(steps))
    a=np.asarray(valid)
    d=a[:,2]-a[:,1]
    def rec(i): return dict(at_mm=round(float(a[i,0]),6),window_mm=round(float(d[i]),6))
    advance=np.diff(a[:,1:],axis=0)
    adjacent=np.isclose(np.diff(a[:,0]),steps[1])
    if not adjacent.any():
        return dict(axis_y=y,valid=len(a),sampled=len(steps))
    incr=advance[adjacent]/steps[1]
    return dict(axis_y=y,valid=len(a),sampled=len(steps),min_window=rec(np.argmin(d)),max_window=rec(np.argmax(d)),
                minimum_sampled_contact_branch_displacement_ratio=np.round(incr.min(0),6).tolist(),
                maximum_sampled_contact_branch_displacement_ratio=np.round(incr.max(0),6).tolist(),
                decreasing_steps_on_contact_boundaries=(incr<0.).sum(0).tolist(),exact_stroke_first_last=np.round(a[[0,-1],:],6).tolist())
import json
ans=[report(y) for y in [-46.20,-46.1,-46.0,-45.9,-45.8,-45.5]]
assert ans[0]['valid']==0
assert ans[2]['valid']==2401
assert ans[2]['decreasing_steps_on_contact_boundaries']==[0,0]
assert 0.14 < ans[2]['min_window']['window_mm'] < ans[2]['max_window']['window_mm'] < 0.18
print(json.dumps(dict(scope='Two-dimensional nominal tooth contact from exact SAT intervals in x, sampled gear angle, no load, extrusion-end or physical evidence.', values=ans),indent=2))
