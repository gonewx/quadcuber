"""Necessary bounds for existing cup roll against two long-rack routes."""
import hashlib,json,subprocess,sys
from pathlib import Path
import numpy as np
repo=Path(sys.argv[1]); extractor=Path(sys.argv[2])
assert hashlib.sha256(extractor.read_bytes()).hexdigest()=="6d588e7aad39127273ff6f3e4d345cea6047768993bc6e710b9dd9a7aa479510"
def nodes(k):
    d=json.loads(subprocess.check_output(["node",str(extractor),str(repo),str(k)]))
    return {p["id"]:np.array(p["positions"]).reshape(-1,3) for p in d["inherited"]}
a,b=nodes(0),nodes(48)
assert len(a)==len(b)==198 and a.keys()==b.keys()
shell={}
for k,verts in a.items():
    if not k.startswith(("x-n-","x-p-","z-n-","z-p-")) or k.endswith(("-turntable-base","-motor","-pinion")):
        continue
    axis=0 if k.startswith("x-") else 2
    assert np.allclose(np.delete(b[k]-verts,axis,axis=1),0,atol=1e-7)
    r=float(np.linalg.norm(np.delete(verts,axis,axis=1),axis=1).max())
    lo=float(min(verts[:,axis].min(),b[k][:,axis].min()))
    hi=float(max(verts[:,axis].max(),b[k][:,axis].max()))
    shell[k]=(axis,lo,hi,r)
assert len(shell)==92
out={}
for cz in (64,72):
    # Nominal rack swept bounding box (Y upper bound rounded outward).
    L=np.array([-24,-64,cz-4]);U=np.array([128,-55.9998,cz+4])
    rows=[]
    for k,(axis,lo,hi,r) in sorted(shell.items()):
        dist=np.maximum(np.maximum(L,-U),0)
        radial=float(np.linalg.norm(np.delete(dist,axis)))
        separation=max(lo-U[axis],L[axis]-hi,radial-r)
        rows.append((separation,k,radial,r))
    gap,k,radial,r=min(rows)
    out[str(cz)]={"rotating_root_clear":bool(gap>0),"minimum_separating_axis_or_radial_margin_mm":round(float(gap),7),
        "closest_root":k,"its_maximum_native_radius_mm":round(r,7),"rack_minimum_radial_mm_for_that_axis":round(radial,7),
        "overlap_candidates":[k for margin,k,*_ in rows if margin<=1e-7]}
print(json.dumps(dict(checked_rotating_roots=len(shell),routes=out,scope="Four side cups only, full rotation radial envelopes. Upper/lower and center still frozen; drive, mount and actual hold not included."),indent=2))
