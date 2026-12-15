"""Signed stock surfaces: X guide/lock CAD only. No actuation, no stand-down."""
from __future__ import annotations

import argparse, importlib.util, re, json, subprocess
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent
EPS=1e-7
spec=importlib.util.spec_from_file_location("basecheck",HERE/"five-native-audit.py")
native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)


def clipped(poly, dim, value, sense):
    out=[]
    for left,right in zip(poly,poly[1:]+poly[:1]):
        l,r=sense*(left[dim]-value),sense*(right[dim]-value)
        if l>=-EPS:
            out.append(left)
        if (l<-EPS and r>EPS) or (l>EPS and r<-EPS):
            out.append(left+(right-left)*(l/(l-r)))
    return out


def area_xz(poly):
    return abs(sum(a[0]*b[2]-a[2]*b[0] for a,b in zip(poly,poly[1:]+poly[:1])))/2


def signed_seat(part, xyz, width):
    # Project only genuine top-bearing CAD triangles; area is planar overlap,
    # not friction, preload, weight carried or area under flex.
    t=part["mesh"]
    y=float(t[:,:,1].max())
    flats=t[np.all(np.abs(t[:,:,1]-y)<EPS,axis=1)]
    gap=float(xyz[1]-width/2-y)
    area=0.0
    for tri in flats:
        c=list(tri)
        for dim in (0,2):
            c=clipped(c,dim,xyz[dim]-width/2,+1)
            c=clipped(c,dim,xyz[dim]+width/2,-1)
        area+=area_xz(c)
    return {"id":part["id"],"top_y_mm":y,"signed_gap_mm":round(gap,6),"projected_top_face_overlap_mm2":round(area,6)}


def cube_intrusion(mesh, xyz, width):
    # Convex triangle clipping against the *open* volume (offset ε inward).
    # Tangencies and coplanar face overlap are deliberately not strict witnesses.
    lo=np.asarray(xyz)-width/2+1e-5; hi=np.asarray(xyz)+width/2-1e-5
    possible=mesh[np.all((mesh.max(1)>=lo)&(mesh.min(1)<=hi),axis=1)]
    for tri in possible:
        poly=list(tri)
        for i in range(3):
            poly=clipped(poly,i,lo[i],+1);poly=clipped(poly,i,hi[i],-1)
        if len(poly)>=3:
            w=np.mean(poly,axis=0)
            if np.all(w>lo)&np.all(w<hi):return w.round(7).tolist()
    return None


def status(p):
    is_fastener=p["part"] in {"2780.dat","32073.dat","3706.dat","3707.dat","3708.dat","32123a.dat","6558.dat","15100.dat"}
    return ("explicit contact classification still required" if is_fastener else "body")


def collides(a,b,da=0,db=0):
    A=np.array([a["side"]*da,0,0]);B=np.array([b["side"]*db,0,0])
    if native.pairgap(a["bbox"]+A,b["bbox"]+B)>EPS:return None
    w=native.strict(a["mesh"]+A,b["mesh"]+B)
    if w is None:return None
    return {"a":a["id"],"b":b["id"],"parts":[a["part"],b["part"]],"point_mm":w,"a_interface":status(a),"b_interface":status(b)}


def run(s):
    for p in s["parts"]:
        p["mesh"]=np.asarray(p.pop("positions"),dtype=float).reshape(-1,3,3)
        p["bbox"]=native.bb(p["mesh"])
    allp=s["parts"]; end=s["travel"]
    moving=[p for p in allp if p["group"]=="sliding"]
    static=[p for p in allp if p["group"]=="fixed"]
    locked=[p for p in allp if p["group"]=="pin-locked-only"]
    base_parts=[p for p in allp if re.search(r"-shelf-shoe-?1$",p["id"]) or p["id"].startswith("center-cap-")]
    surveys=[]
    for xyz,width in [([0,0,0],56),([0,.25,0],56),([0,-.25,0],56),([.5,0,0],56),([-.5,0,0],56),([0,0,.5],56),([0,0,-.5],56),([0,0,0],55.8),([0,0,0],56.2)]:
        seats=[signed_seat(p,xyz,width) for p in base_parts]
        geometry=[]
        for p in allp:
            if native.pairgap(p["bbox"],np.asarray([np.array(xyz)-width/2,np.array(xyz)+width/2]))>EPS:continue
            w=cube_intrusion(p["mesh"],xyz,width)
            if w is not None:geometry.append({"part":p["id"],"xyz_mm":w})
        surveys.append({"cube_center_mm":xyz,"cube_side_mm":width,"seat":seats,"strict_cube_witnesses":geometry})
    fixture=[]
    for i,a in enumerate(static+locked):
        for b in (static+locked)[i+1:]:
            hit=collides(a,b)
            if hit:fixture.append(hit)
    travel_pairs=[]
    for a in moving:
        for b in static+[p for p in moving if p["side"]>a["side"]]:
            da=np.array([end*a["side"],0,0]); db=np.array([end*b["side"],0,0]) if b["group"]=="sliding" else np.zeros(3)
            if native.pairgap(np.stack((np.minimum(a["bbox"][0],a["bbox"][0]+da),np.maximum(a["bbox"][1],a["bbox"][1]+da))),
                              np.stack((np.minimum(b["bbox"][0],b["bbox"][0]+db),np.maximum(b["bbox"][1],b["bbox"][1]+db))))>EPS:continue
            travel_pairs.append((a,b))
    coverage=[]
    for x in [0,1,2,4,8,12,16,20,24,28,32,36,40]:
        issues=[]
        for a,b in travel_pairs:
            hit=collides(a,b,x,x if b["group"]=="sliding" else 0)
            if hit:issues.append(hit)
        coverage.append({"withdrawal_mm":x,"strict_mesh_witnesses":issues})
    lock=[]
    for p in locked:
        for a in moving:
            hit=collides(a,p)
            if hit:lock.append(hit)
    return {"status":"HOLD","allow_center_stand_release":False,"allow_power":False,"strict_crossing_method":"noncoplanar LDraw segment-through-triangle; not CAD watertight, not continuous or material deformation","cube_method":"ideal solid 56 mm box ± stated assumptions; positive seat gap means air, zero means tangent only, negative means nominal penetration. No force measured.",
            "source_mesh_sha256":s["source_mesh_sha256"],"stock_parts":len(allp),"parts_by_group":{g:len([p for p in allp if p["group"]==g]) for g in ("fixed","sliding","pin-locked-only")},
            "center_stand_mm":0,"survey":surveys,"fixture_crossings":fixture,
            "guide_scoped_pairs_without_positive_swept_aabb":len(travel_pairs),"samples":coverage,"engaged_lock_detected_crossings":lock}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path,nargs="?",default=Path("/tmp/qc-stock-base"))
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    s=json.loads(subprocess.check_output(["node",str(HERE/"five-x-module-v2.cjs"),str(a.root)]))
    report=run(s)
    out=json.dumps(report,ensure_ascii=False,indent=2)+"\n"
    if a.output:
        o=a.output.with_suffix(".tmp")
        o.write_text(out)
        o.replace(a.output)
    else:print(out,end="")
