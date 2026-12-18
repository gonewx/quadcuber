#!/usr/bin/env python3
"""Native, isolated Type-1 reproductions. No mesh, GUI controls, joining or animation."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
from functools import lru_cache
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import runpy
import sys

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

A = np.diag([1.,-1.,-1.])
T = Path("mechanical/experiments/three-way")
STOCK = T/"stock-technic"
BED = "four-open-bed-h0-fixed-40"
SEAT = "table61-right-split-seat-15"
CAGE = "palm-moving-cage-positive-z-red-32"
NOTE = {
 BED:"Native receiving bed and seated tray only. No keepers (open or closed), wings, powered hardware or accepted custody.",
 SEAT:"Independent low61 right split-ear fixture parts only. No output crank, motor shaft, servo or whole low61.",
 CAGE:"Independent +Z2.125 mm fault pose. One support pair loses its actual footprints; not limited by a hard stop. No G2 plate or alternate support.",
}
MPD = "5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56"

def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pin(file, digest):
    b = file.read_bytes()
    require(sha256(b).hexdigest() == digest, f"wrong frozen bytes {file.name}")
    return b


def part_db(content):
    db = {}
    current = None
    for line in content.decode("utf-8-sig").splitlines():
        if line.startswith("0 FILE "):
            current = canon(line[7:])
            require(current not in db,"duplicate native block: "+current)
            db[current] = []
        elif line == "0 NOFILE":
            current = None
        elif current is not None:
            db[current].append(line)
    return db


def canon(k):
    return k.strip().lower().replace(chr(92),"/")


def children(lines):
    for l in lines:
        a = l.split(maxsplit=14)
        if a and a[0] == "1":
            yield canon(a[14])


def recursive_authors(db, parts):
    done = {}
    def add(k):
        if k in done: return
        raw = db[k]
        authors = [l for l in raw if l.startswith("0 Author:") and l[9:].strip()]
        licenses = [l for l in raw if l.startswith("0 !LICENSE ") and l[11:].strip()]
        require(authors and licenses, "unattributed component cannot be emitted: "+k)
        done[k] = True
        for child in children(raw): add(child)
    for k in set(parts): add(k)
    return len(done)


def raw_triangles(db):
    @lru_cache(maxsize=None)
    def mesh(k):
        out = []
        for l in db[k]:
            a = l.split(maxsplit=14)
            if not a: continue
            if a[0] == "1":
                out.extend(mesh(canon(a[14]))@np.array(a[5:14],float).reshape(3,3).T + np.array(a[2:5],float))
            elif a[0] in ("3","4"):
                v=np.array(a[2:],float).reshape(-1,3)
                out.append(v[[0,1,2]])
                if a[0]=="4": out.append(v[[0,2,3]])
        return np.asarray(out).reshape(-1,3,3)
    return mesh


def ldraw(part, pos_mm, R, native_tri, raw, *, rh=False, colour=16):
    """Build a Type1 row model, with actual-source triangles for independent readback."""
    pos=np.asarray(pos_mm,float)
    R=np.asarray(R,float)
    require(re.fullmatch(r"[0-9][a-z0-9]*\.dat",part) and len(pos)==3 and
            np.isfinite(pos).all() and np.isfinite(R).all() and
            np.allclose(R@R.T,np.eye(3),atol=1e-8,rtol=0) and
            abs(np.linalg.det(R)-1.)<1e-8, "not a proper stock placement: "+part)
    if rh:
        pos=A@pos
        R=A@R@A
    return dict(part=part,pos=pos/.4,R=R,target=native_tri,raw=raw,colour=colour,rh=rh)


def enc(n):
    return format(float(n),".12g") if abs(n)>1e-11 else "0"


def render(key, items, closure):
    out=["0 FILE "+key+".ldr","0 "+NOTE[key],"0 Static local Type 1 only; neutral colour 16 for geometry-only source. No motion, no join or next."]
    error={}
    for id,r in items.items():
        require(id and "\n" not in id,"invalid source ID")
        vals=[enc(n) for n in np.r_[r["pos"],r["R"].ravel()]]
        # Roundtrip the actual rounded line, not just the pre-render object.
        l=" ".join(["1",str(r["colour"]),*vals,r["part"]])
        tt=l.split()
        actual=(r["raw"]@np.asarray(tt[5:14],float).reshape(3,3).T + np.asarray(tt[2:5],float))*.4
        if r["rh"]: actual=actual@A
        v,t=actual.reshape(-1,3),np.asarray(r["target"]).reshape(-1,3)
        require(len(v)==len(t),"wrong native triangle inventory: "+id)
        d=max(float(cKDTree(v).query(t)[0].max()),float(cKDTree(t).query(v)[0].max()))
        require(d<=r.get("roundedCacheBound",1e-7),"native mesh changed: "+id)
        error[id]=d
        out+=["0 !QC_INSTANCE "+id,l]
    data=("\n".join(out+["0 NOFILE",""])).encode()
    return data, dict(frameId=key,rootReferences=len(items),closureBlocks=closure,
             maxNativeVertexRoundTripMm=max(error.values()),sourceTransformChecks=len(error),
             stockBOM=dict(sorted(Counter(r["part"] for r in items.values()).items())),
             motionKey=None,nextKey=None,interpolation=False,physicalAcceptance=False,
             refsSHA256=sha256(data).hexdigest())


def bed(a):
    f=a.sources/"four-arm"
    src=f/"11478-open-seat-keeper"
    audit=src/"audit.py"
    pin(audit,"ac3266f078eefd926da57d301a30f5f7760435d1a84c14d8dd1ceca09f7ded9c")
    truth=json.loads(pin(src/"report.json","120cd8ba3ff9a685c1086340ed75ce8974ab7f29975f0246d789932f03a1e9d5"))
    with redirect_stdout(io.StringIO()):
        p=runpy.run_path(str(audit)); r=p["rail"](f/"11478-compact-two-height-rail")
        swing=r.sibling(f/"11478-outboard-short-swing")
        g=swing.ground(f/"11478-grounded-guide-duty")
        x=g.cross(f/"11478-crosslinked-centre-support")
        s=x.load_s(f/"11478-split-centre-support")
        c=s.load(f/"11478-common-case-datum")
        m,_=c.P.load(a.base,a.stock)
        c.D.gear(m,a.stock)
        dock,_=p["dock"](g,s,m,20.)
        tray=swing.compact(g,s,m,20.)
        calculated=p["contact_chain"](g,c,dock,tray,20.)
    native=truth["two_independent_fixed_station_constructions"]["0.0"]
    require(native["fixed_bed_dock_V_plane"]==64. and not truth["positive_rotor_permission"],"bed scope changed")
    require(calculated.keys()==native["actual_true_native_compression_chain_patch_area_mm2"].keys() and
      all(abs(v-native["actual_true_native_compression_chain_patch_area_mm2"][k])<1e-8 for k,v in calculated.items()),
      "not the actual seated-foot native pose")
    require(len(dock)==32 and len(tray)==8 and not (dock.keys()&tray.keys()), "unexpected bed or tray refs")
    parts={**dock,**tray}
    db={canon(k):v for k,v in m.files.items()}
    items={k:ldraw(v["stock"],v["xyz"],v["rot"],v["tri"],m.mesh(v["stock"]),rh=False) for k,v in parts.items()}
    data,meta=render(BED,items,recursive_authors(db,[v["stock"] for v in parts.values()]))
    return data,{**meta,"bedPose":{"h":0,"d":20,"landingPlaneV":64},"trayFootMm2":[calculated["tray-to-land-8"],calculated["tray-to-land+8"]],
      "keeperReferences":0,"originalR5AndWingsShown":False,"emptyClosureNotCertifiedCustody":True}


def prefix_program(file, marker, argv):
    source, mark, _=file.read_text().partition(marker)
    require(mark,"frozen native entry marker missing")
    env={"__file__":str(file),"__name__":"static_native_input"}
    old_args=sys.argv; old_path=list(sys.path)
    try:
        sys.argv=[str(file),*map(str,argv)]
        with redirect_stdout(io.StringIO()):
            exec(compile(source,str(file),"exec"),env)
    finally:
        sys.argv=old_args;sys.path[:]=old_path
    return env


def seat(a):
    src=a.sources/"turntable/independent-61-right-split-drive-seat"
    script=src/"split.py"
    pin(script,"893ebaf7e0bb4cfac5d6cde3044edc16c3a3c3a2c8def2a0235261d009c8eb2e")
    truth=json.loads(pin(src/"witness.json","e72b4f8ce96207e568209483216083a6184676be68dcad48a4f3deb18d392a59"))
    z=prefix_program(script.resolve(),"\ndef gap(g,h):",(a.dock,a.correction,a.sweep,a.stock))
    nodes=z["seat"]
    require(nodes==truth["fixedSeat"] and len(nodes)==15 and not truth["actualServoMount"] and not truth["physical"],
            "split-ear native immutable placement changed")
    db={canon(k):v.splitlines() for k,v in z["records"].items()}
    mesh=raw_triangles(db)
    parts={}
    for n,v in nodes.items():
        require(v["parent"]=="frame","wrong split-ear parent")
        part=v["meshId"]
        parts[n]=ldraw(part,v["position"],Rotation.from_quat(v["quaternion"]).as_matrix(),z["V"][n],mesh(part),
                       rh=True,colour=v["color"])
    data,meta=render(SEAT,parts,recursive_authors(db,[v["meshId"] for v in nodes.values()]))
    return data,{**meta,"factory60483Rendered":False,"actualServoMount":False,"hostLow61Rendered":False}


def actual_row_rotation(raw, live):
    """Recover only the exact right-angle orientation from the paired, ordered intrinsic vertices."""
    x=raw.reshape(-1,3)*.4
    y=np.asarray(live).reshape(-1,3)
    require(x.shape==y.shape,"row provenance cannot pair source vertices")
    U,_,V=np.linalg.svd((x-x.mean(0)).T@(y-y.mean(0)))
    R=(U@V).T
    exact=np.rint(R)
    require(np.allclose(R,exact,atol=1e-8,rtol=0) and np.linalg.det(exact)==1., "cage row is not the actual stock transform")
    t=y.mean(0)-x.mean(0)@exact.T
    require(np.max(np.abs(x@exact.T+t-y))<1e-8,"wrong cage native transform")
    return t,exact


def cage(a):
    src=a.sources/"in-hand/palm-g2-candidate-moving-cage"
    script=src/"cage.py"
    pin(script,"696b2d99d6b3742787a0c081027ad4f0506bd13219be7aa1e509b03e0fc48bfb")
    w=pin(src/"witness.json","c61e69585db53a7804f3f47fc87e28dc3f29375d1bef0e816dacf7e6d23f6a16")
    pin(a.extractor,"6d588e7aad39127273ff6f3e4d345cea6047768993bc6e710b9dd9a7aa479510")
    db=part_db(pin(a.stock/"mechanical/inputs/baseline-machine-899.mpd",MPD))
    mesh=raw_triangles(db)
    old=list(sys.argv)
    with redirect_stdout(io.StringIO()) as buffer:
        try:
            sys.argv=[str(script),str(a.stock),str(a.extractor)]
            z=runpy.run_path(str(script))
        finally:
            sys.argv=old
    require(buffer.getvalue().encode()==w,"cage native witness changed")
    native=json.loads(w)
    lost=native["independent_bundle_support_loss_virtual"]["2.125"]
    require(native["lateralAxleCapture"] is False and not lost["strictBodyCrossingAgainstCage"] and
            len(lost["lostOriginalFootprintsWithZGapMm"])==2 and
            set(lost["lostOriginalFootprintsWithZGapMm"].values())=={.125},"not the prior side-fault witness")
    q={v["id"]:v for v in z["W"]["inherited"]}
    rows={}
    for k,t in z["moved"].items(): # final original loop iteration, +Z2.125 only
        n=q[k]
        part=n["part"]
        R=Rotation.from_quat(n["quaternion"]).as_matrix()
        pos=np.asarray(n["center"])+[0,0,2.125]
        require(np.allclose(t-z["bundle"][k],[0,0,2.125],atol=1e-10,rtol=0),"wrong original red offset")
        rows[k]=ldraw(part,pos,R,t,mesh(part),rh=True)
        rows[k]["roundedCacheBound"]=.00087
    for k,t in z["G"].items():
        if k in ("moved-original-upper-64179","lower-64179"):
            part="64179.dat"
            n=q["center-crossmember"]
            R=Rotation.from_quat(n["quaternion"]).as_matrix()
            pos=np.asarray(n["center"])+[0,4 if k.startswith("moved-") else -20,0]
            cache=True
        else:
            part=("32316.dat" if k.startswith("column/") else "32524.dat" if k.startswith("seat/") else "2780.dat")
            pos,R0=actual_row_rotation(mesh(part),t)
            # actual_row_rotation maps original LDraw raw axes directly to physical right-handed world.
            R=R0@A
            cache=False
        rows[k]=ldraw(part,pos,R,t,mesh(part),rh=True)
        if cache: rows[k]["roundedCacheBound"]=.00087
    require(len(rows)==32 and not native["entireExistingWristIncludedInScan"],"not the isolated red fragment")
    data,meta=render(CAGE,rows,recursive_authors(db,[r["part"] for r in rows.values()]))
    return data,{**meta,"virtualColumnBundleWorldZOffsetMm":2.125,
      "lostFootprints":lost["lostOriginalFootprintsWithZGapMm"],"anyStrictCrossingAtOffsetAgainstCage":False,
      "hasHardSideStop":False,"includesSupportOrG2Plate":False}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    choices=cli.add_subparsers(dest="case",required=True)
    for mode,need in (("bed",("base",)),("seat",("dock","correction","sweep")),("cage",("extractor",))):
        p=choices.add_parser(mode)
        for k in ("sources","stock","output",*need):
            p.add_argument("--"+k,required=True,type=lambda x:Path(x).absolute())
    a=cli.parse_args()
    try:
        require(not a.output.exists() and not a.output.is_symlink(),"output must be a new local file")
        doc,report={"bed":bed,"seat":seat,"cage":cage}[a.case](a)
        with a.output.open("xb") as f: f.write(doc)
        print(json.dumps(report,indent=2,ensure_ascii=False))
    except (ValueError,KeyError,AssertionError,OSError) as e:
        sys.stderr.write("HOLD: "+str(e)+"\n")
        return 3
    return 0


if __name__=="__main__":
    sys.exit(main())
