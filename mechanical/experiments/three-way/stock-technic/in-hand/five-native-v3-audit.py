"""Real stock LDraw triangles: top gear phasing and X-side overlapping capture.

Strict non-coplanar intersection witnesses and separated AABBs do not certify
assembled fit, covered interfaces, carrying force, tolerances or every angle.
"""
from __future__ import annotations
import argparse,json,subprocess
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
EPS=1e-7


def read(root):
    p=subprocess.check_output(["node",str(HERE/"five-native-v3-source.cjs"),str(root)])
    data=json.loads(p)
    for key in ("gear","inherited_capture","proposed_shoes","proposed_ears","shelves"):
        for m in data[key]:
            m["mesh"]=np.asarray(m.pop("positions"),dtype=float).reshape(-1,3,3)
    return data


def bb(t):
    return np.stack((np.min(t,axis=tuple(range(t.ndim-1))),np.max(t,axis=tuple(range(t.ndim-1)))))


def pairgap(a,b):
    return float(np.max(np.maximum(a[0]-b[1],b[0]-a[1])))


def yrot(t,deg,axis):
    angle=np.deg2rad(deg); c,s=np.cos(angle),np.sin(angle)
    return (t-axis)@np.array([[c,0,-s],[0,1,0],[s,0,c]])+axis


def strict_seg_pairs(p0,p1,tri):
    d=p1-p0;a=tri[:,1]-tri[:,0];b=tri[:,2]-tri[:,0];offset=p0-tri[:,0]
    ev=np.cross(d,b)
    det=np.sum(a*ev,axis=-1)
    good=np.abs(det)>EPS
    denom=np.where(good,det,1.0)
    u=np.sum(offset*ev,axis=-1)/denom
    ev2=np.cross(offset,a)
    v=np.sum(d*ev2,axis=-1)/denom
    w=np.sum(b*ev2,axis=-1)/denom
    which=np.flatnonzero(good&(u>EPS)&(v>EPS)&(u+v<1-EPS)&(w>EPS)&(w<1-EPS))
    return None if not len(which) else p0[which[0]]+w[which[0]]*d[which[0]]


def strict(a,b):
    ma,mb=bb(a),bb(b)
    if pairgap(ma,mb)>0:return None
    alo,ahi=a.min(axis=1),a.max(axis=1);blo,bhi=b.min(axis=1),b.max(axis=1)
    aa=np.flatnonzero(np.all((alo<=mb[1]+EPS)&(ahi>=mb[0]-EPS),axis=1))
    bi=np.flatnonzero(np.all((blo<=ma[1]+EPS)&(bhi>=ma[0]-EPS),axis=1))
    for seg in np.array_split(aa,max(1,len(aa)//100)):
        ka,kb=np.where(np.all((alo[seg,None,:]<=bhi[bi]+EPS)&(ahi[seg,None,:]>=blo[bi]-EPS),axis=-1))
        if not len(ka):continue
        A,B=a[seg[ka]],b[bi[kb]]
        for ua,ub in ((A,B),(B,A)):
            for edge in range(3):
                witness=strict_seg_pairs(ua[:,edge],ua[:,(edge+1)%3],ub)
                if witness is not None:return np.round(witness,7).tolist()
    return None


def outer_band(shape,r):
    center=np.asarray(shape["center"])
    t=shape["mesh"].reshape(-1,3)
    t=t[np.linalg.norm((t-center)[:,[0,2]],axis=1)>=r]
    return [float(np.min(t[:,1])),float(np.max(t[:,1]))]


def scans(data):
    part={s["id"]:s for s in data["gear"]}
    ring=part["layer-turntable-ring"];pin=part["replacement-pinion"];prev=part["layer-pinion"]
    R=np.array(ring["center"]);P=np.array(pin["center"])
    assert np.isclose(np.linalg.norm((P-R)[[0,2]]),40)
    bandR=outer_band(ring,30.2);bandP=outer_band(pin,10.2)
    prevWitness=strict(ring["mesh"],prev["mesh"])
    def pair(angle,phase,shim):
        return yrot(ring["mesh"],angle,R),yrot(pin["mesh"],phase-3*angle,P)+[0,shim,0]
    offsets=[0,-1,1,-2,2,-3,3,-4,4]
    output=[]
    for shift in offsets:
        fresh=[]
        at_zero=[]
        for phase in np.arange(0.,18.,.5):
            p=strict(*pair(0,phase,shift))
            if p is None:at_zero.append(float(phase))
            else:fresh.append({"phase_deg":float(phase),"witness_mm":p})
        tested=[]
        for phase in at_zero:
            witness=None
            for angle in np.arange(0.25,6.001,.25):
                p=strict(*pair(angle,phase,shift))
                if p is not None:
                    witness={"ring_deg":float(angle),"crossing_mm":p};break
            tested.append({"pinion_index_deg":phase,"crossing":witness})
        band=[n+shift for n in bandP]
        overlap=max(0,min(band[1],bandR[1])-max(band[0],bandR[0]))
        output.append({"axial_shift_mm":shift,"sampled_tooth_tip_band_overlap_mm":overlap,
                       "starting_conflicts":len(fresh),"first_initial_crossing":fresh[0] if fresh else None,
                       "nominal_period_checks":tested})
    picks=[(r["axial_shift_mm"],p["pinion_index_deg"]) for r in output for p in r["nominal_period_checks"] if p["crossing"] is None and r["sampled_tooth_tip_band_overlap_mm"]>0]
    sweep=[]
    for z,phase in picks[:2]:
        result=None
        for angle in np.arange(-90,90.001,.5):
            witness=strict(*pair(angle,phase,z))
            if witness is not None:
                result={"ring_deg":float(angle),"crossing_mm":witness};break
        sweep.append({"axial_shift_mm":z,"pinion_index_deg":phase,"steps_requested":361,
                      "angle_step_deg":.5,"crossing":result})
    return {"units":"mm","native_ring_center":R.tolist(),"native_pinion_center":P.tolist(),
            "prior_24t_strict_crossing":prevWitness,
            "ring_tooth_tip_absolute_y_band_radius_ge_30_2":bandR,
            "20t_tooth_tip_absolute_y_band_radius_ge_10_2":bandP,
            "phase_grid_deg":.5,"period_mesh_intersection_step_deg":.25,
            "offset_search":output,"quarter_checks":sweep,
            "scope":"Strict edge/triangle crossings only; no root contact, surface tangency, inertia, backlash, axial holding, squeeze, mounting or physical release prediction. Axial offset search is sensitivity, not an installed shim."}


def capture(data):
    inherited=data["inherited_capture"]
    cube=np.asarray([[-28,-28,-28],[28,28,28]],dtype=float)
    near_centres=[p for p in inherited if p["id"].startswith("center-cap")]
    cams=[p for p in inherited if p["id"].startswith(("x-p-shell-rim","x-n-shell-rim")) and p["id"].endswith("-h-1")]
    inherited_gap=-28-max(float(bb(p["mesh"])[1][1]) for p in cams)
    result=[]
    for shoe in data["proposed_shoes"]:
        sign=np.sign(shoe["center"][0])
        shape=shoe["mesh"];bound=bb(shape)
        cube_gap=pairgap(bound,cube)
        closest=[]
        collisions=[]
        for p in inherited:
            gap=pairgap(bound,bb(p["mesh"]))
            point=strict(shape,p["mesh"]) if gap<=0 else None
            closest.append({"part":p["id"],"AABB_lower_bound_mm":gap})
            if point:collisions.append({"part":p["id"],"strict_point_mm":point})
        loft=[p for p in inherited if p["id"].startswith("x-p-" if sign>0 else "x-n-")]
        declared_static=[p for p in inherited if not any(p is f for f in loft)]
        during=[]
        for travel in [0,8,16,24,32,40,48]:
            t=shape+np.array([sign*travel,0,0]);g=bb(t)
            pairs=[]
            for p in declared_static:
                pt=strict(t,p["mesh"]) if pairgap(g,bb(p["mesh"]))<=0 else None
                if pt:pairs.append({"part":p["id"],"strict_point_mm":pt})
            during.append({"outboard_mm":travel,"witnesses":pairs})
        result.append({"id":shoe["id"],"part":shoe["part"],"point":shoe["center"],
            "bbox_mm":bound.tolist(),"neutral_clearance_to_cube_floor_mm":-28-float(bound[1][1]),
            "cube_AABB_gap_mm":cube_gap,
            "center_hat_AABB_min_mm":min(pairgap(bound,bb(p["mesh"])) for p in near_centres),
            "nominal_approach_snapshots":during,"closest_parts":sorted(closest,key=lambda p:p["AABB_lower_bound_mm"])[:6],
            "strict_crossings_except_cube":collisions,
            "attachment":"unconnected workpoint pending authoritative connector/fastener/load-bearing joint"})
    ears=[]
    for part in data["proposed_ears"]:
        bound=bb(part["mesh"])
        near=sorted(((pairgap(bound,bb(p["mesh"])),p["id"]) for p in inherited))[:1]
        ears.append({"node":part["id"],"part":part["part"],"bbox_mm":bound.tolist(),"nearest_old_AABB":near[0]})
    assert np.isclose(inherited_gap,.4,atol=1e-9)
    assert all(np.isclose(s["neutral_clearance_to_cube_floor_mm"],0) for s in result)
    return {"center_slide_mm":0,"inherited_bottom_cup_gap_mm":inherited_gap,"shoe_width_test":result,
            "fixed_bracket_fit_probe":ears,
            "loadTransfer":"HOLD: tangent nominal top face is not preloaded support. No shoe connector, lock ears braces or carriage load capacity proven; no central descent or powered rotation."}

def trial_bridge(data):
    a=data["shelves"]; removed=set(data["removed"])
    existing=[p for p in data["inherited_capture"] if p["id"] not in removed]
    assert len(data["inherited_capture"])-len(existing)==len(removed)
    def in_box(mesh,limit=28):
        # test vertices and box-face crossing independently
        pts=mesh.reshape(-1,3)
        inbound=pts[np.all(np.abs(pts)<limit-1e-7,axis=1)]
        if len(inbound):return np.round(inbound[0],6).tolist()
        corners=np.array(list(__import__('itertools').product((-limit,limit),repeat=3)))
        facets=np.array([[0,1,3],[0,3,2],[4,5,7],[4,7,6],[0,1,5],[0,5,4],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,3,7],[1,7,5]])
        return strict(mesh,corners[facets])
    allw=[]
    for i,x in enumerate(a):
        mesh=x["mesh"]
        organic=in_box(mesh)
        conflicts=[]
        for o in existing+a[i+1:]:
            if pairgap(bb(mesh),bb(o["mesh"]))>0: continue
            h=strict(mesh,o["mesh"])
            if h:
                prior=None
                if "-shelf-ax" in x["id"] and "-shelf-" not in o["id"]:
                    side=x["id"][:3];izz=int(x["id"].split("shelf-ax")[-1])
                    original_id=side+"-shell-corner-1-"+str(izz)
                    old=next((v for v in data["inherited_capture"] if v["id"]==original_id),None)
                    if old: prior=strict(old["mesh"],o["mesh"])
                conflicts.append({"adjacent":o["id"],"point_mm":h,"prior_same_mate_crossing_mm":prior})
        answer={"id":x["id"],"part":x["part"],
                "fixture_crossing":conflicts,"cube_crossing":organic}
        allw.append(answer)
    nbad=sum(bool(x["fixture_crossing"] or x["cube_crossing"]) for x in allw)
    rotor_radius=max(float(np.linalg.norm(k["mesh"][...,[1,2]],axis=-1).max()) for k in a)
    original_radius=48.855
    projected_existing_guard=3.145-max(0,rotor_radius-original_radius)
    return {"added_count":len(a),"replaced":sorted(removed),"reported_issues":nbad,
            "added_rotor_max_radius_mm":rotor_radius,
            "indicative_old_center_guard_after_radius_change_mm":projected_existing_guard,
            "states":allw,"status":"HOLD",
            "scope":"Endpoint with own geometry from native models. No role-based exception granted to needle-hole clashes. Mechanically joined proposed routes may have fastener/tangency concerns; no physical release."}

def trajectory_braces(data):
    active=data["shelves"]
    removed=set(data["removed"])
    all_bodies=active+[b for b in data["inherited_capture"] if b["id"] not in removed]
    def velocity(node):
        return 1 if node["id"].startswith("x-p-") else -1 if node["id"].startswith("x-n-") else 0
    passed=[];unknown=[];hits=[]
    for a in active:
        va=velocity(a)
        aa=bb(a["mesh"])
        for b in all_bodies:
            vb=velocity(b)
            if va==vb:continue
            if b["id"].startswith("x-p-shelf") and a["id"].startswith("x-n-shelf"):continue
            vbbox=bb(b["mesh"])
            du=48*(va-vb)
            ext=aa.copy()
            ext[0,0]+=min(0,du);ext[1,0]+=max(0,du)
            guard=pairgap(ext,vbbox)
            pairs=[a["id"],b["id"]]
            if guard>1e-8:
                passed.append((guard,pairs));continue
            unknown.append((guard,pairs))
            for travel in [0,4,8,12,16,20,24,28,32,36,40,44,48]:
                shifted=a["mesh"]+[travel*(va-vb),0,0]
                hit=strict(shifted,b["mesh"])
                if hit is not None:
                    hits.append({"pair":pairs,"travel_mm":travel,"point_in_b_frame":hit});break
    accepted=sorted(passed)
    return {"recorded_motion":"X both cages approach t=48→0, native central stand fixed y=0, no payload roll",
            "continuous_separating_aabb_pairs":len(accepted),
            "smallest_positive_box_distance":accepted[0] if accepted else None,
            "unresolved_pairs":len(unknown),"unresolved_details":unknown,"explicit_non_mate_crossing":hits,
            "limits":"This tests added V3 stock parts vs differently moving hardware only, not existing-vs-existing, rotation, load transfer, or the lock ears whose supporting bracket remains unmodeled."}

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("root",type=Path,nargs="?",default=Path("/tmp/qc-stock-base"))
    a.add_argument("--capture-only",action="store_true")
    args=a.parse_args()
    base=read(args.root); out={"mesh_sha256":base["mesh_sha256"],"units":base["axis"],"capture":capture(base),"bridge_trial":trial_bridge(base),"approach_motion":trajectory_braces(base)}
    if not args.capture_only: out["pinion"]=scans(base)
    print(json.dumps(out,ensure_ascii=False,indent=2))

