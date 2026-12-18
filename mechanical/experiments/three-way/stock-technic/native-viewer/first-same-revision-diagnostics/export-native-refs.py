#!/usr/bin/env python3
"""Two isolated source-bound HOLD snapshots. Emits type-1 references only, never geometry."""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

A=np.diag([1.,-1.,-1.])
PALM="palm-q48-fixed-u-wrist-base-REJECT"
TABLE="independent-74-b0-six-parked-empty-HOLD"
LABEL={
 PALM:"Fixed-U q48 legacy wrist-foot collision witness; 5 original native instances only. No new cap or repaired base.",
 TABLE:"Separate independent 74 bowl; exact B0, empty, all six sleeves parked. No motor, no upper custody or D release.",
}
PINS={
 "palmMpd":"5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56",
 "palmMeshCompiler":"5044983508d0fe1d6daae6e79c14ce8f878c2b05a461ebdfb5cf3900f0837525",
 "palmExtract":"6d588e7aad39127273ff6f3e4d345cea6047768993bc6e710b9dd9a7aa479510",
 "palmWitness":"85228a48838c63bd444fce8fab4516803052ac13d56c07afbefbe261d843ef78",
 "tableMpd":"779fa747c10ee5c329c59d22b8c7c5939fdc220ad0e10ff34ddc568be4aecf6e",
 "tableRuntime":"5004d9de83911d1d3cc0dab3c8800ddba4a6325384282b1f5d5ac32cd40fcf17",
 "tableGeometry":"af628df3927700a65a6181f9fd44b934c0ec5710dca768c2323e2cd3ec9ff277",
 "table57":"64afbd29402f45183ca8a54fbb560ee0a6609b118228d7c4a3b30fb80b24461a",
 "table68":"e1bbeb750e8a22ca1acaacdf7878a10cb2fc23101be68b68d227723e59d3a5d1",
 "tableX":"05690c0f7d688ec17eb492e6f1648ec0464493359308252925f5ab657df370b3",
 "table74":"4cb8a0294920c2f368114b6c64d843cd39a14d60c914e7e70bc8c00a999884ff",
 "nativeCheck":"85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb",
 "fixCode":"6ccd768cd284a345388a773fe5a0f2489b6562c315c0903ad22ad5ed38749064",
 "preloadCode":"02cfd21cc08c57b33c751ea67d317d5f759f96c651613f1e2fab383cdae20bfa",
}
DD="dd9887f89cb694b91a218a5c93368be3f4a5aa34"
STOCK="c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f"
FIX="b02261da3c4a692feac8583e2d0aa5838958e2e1"
FOOT="wrist-foot48--48"
COL="wrist-column48--48"
BASE="wrist-x-beam-1"
P_TYPES={FOOT:"32278.dat",COL:"32278.dat",BASE:"32278.dat",
         "foot-pin-upper48--48":"2780.dat","foot-pin-lower48--48":"2780.dat"}


def need(ok,msg):
    if not ok:raise ValueError(msg)


def sha(data):return sha256(data).hexdigest()


def pinned(p,k):
    b=p.read_bytes()
    need(sha(b)==PINS[k],"wrong source pin "+k)
    return b


def vec(x):return np.asarray(x,dtype=float)


def run(*cmd):
    return subprocess.check_output(cmd,timeout=100)


def exact_git(p,commit):
    need(run("git","-C",str(p),"rev-parse","HEAD").decode().strip()==commit,"not the exact frozen worktree")


def ref(id,part,t,q,color):
    need(re.fullmatch(r"[0-9][a-z0-9]*\.dat",part) is not None,"refuse non-stock "+part)
    need(len(q)==4 and abs(np.linalg.norm(q)-1.)<1e-8,"bad quaternion "+id)
    need(len(t)==3 and np.isfinite(t).all(),"bad source position "+id)
    r=Rotation.from_quat(q).as_matrix()
    return {"id":id,"stock":part,"diagnosticColor":color,"positionLDU":((A@vec(t))/.4).tolist(),
            "basis":(A@r@A).tolist()}


def fmt(x):return f"{x:.10g}" if abs(x)>1e-9 else "0"


def render_refs(key,r):
    need(key in LABEL,"unbound source frame")
    need(len(set(q["id"] for q in r))==len(r),"duplicate instance")
    w=["0 FILE "+key+".ldr","0 "+LABEL[key],"0 Native type-1 reference review only; complete evidence and HOLD are in the source manifest."]
    for i in r:
        w+=["0 !QC_INSTANCE "+i["id"]," ".join(("1",str(i["diagnosticColor"]),
            *(fmt(n) for n in i["positionLDU"]),*(fmt(n) for z in i["basis"] for n in z),i["stock"]))]
    return ("\n".join(w+["0 NOFILE",""])).encode()


def secs(text):
    p={}
    k=None
    for s in text.splitlines():
        if s.startswith("0 FILE "):
            k=s[7:].lower().replace(chr(92),"/")
            need(k not in p,"duplicate source block "+k);p[k]=[]
        elif s=="0 NOFILE":k=None
        elif k is not None:p[k].append(s)
    return p


def triangulator(db):
    @lru_cache(None)
    def triangles(name):
        out=[]
        for line in db[name]:
            s=line.split(maxsplit=14)
            if not s:continue
            if s[0]=="1":
                out.extend(triangles(s[14].lower().replace(chr(92),"/"))@vec(s[5:14]).reshape(3,3).T+vec(s[2:5]))
            elif s[0] in ("3","4"):
                P=vec(s[2:]).reshape(-1,3);out.append(P[[0,1,2]])
                if s[0]=="4":out.append(P[[0,2,3]])
        return vec(out).reshape(-1,3,3)
    return triangles


def roundtrip(refs,source):
    # Test the actual rounded row stored in the generated LDR, not only the precanonical inputs.
    found={}
    cur=None
    for line in refs.decode().splitlines():
        if line.startswith("0 !QC_INSTANCE "):cur=line[15:]
        if line.startswith("1 "):
            vals=line.split()
            need(cur is not None and vals[14]==source[cur]["stock"],"part reference changed")
            found[cur]=(vec(vals[2:5]),vec(vals[5:14]).reshape(3,3))
    need(found.keys()==source.keys(),"ref readback lost objects")
    return found


def palm(a):
    exact_git(a.stock,STOCK)
    mp=pinned(a.stock/"mechanical/inputs/baseline-machine-899.mpd","palmMpd")
    pinned(a.extractor,"palmExtract")
    pinned(a.stock/"mechanical/experiments/three-way/viewer/build-assets.cjs","palmMeshCompiler")
    truth=json.loads(pinned(a.witness,"palmWitness"))
    native=a.stock/"mechanical/experiments/three-way/stock-technic/turntable/correction/native_check.py"
    pinned(native,"nativeCheck")
    cross=runpy.run_path(str(native))["crossing"]
    d=json.loads(run("node",str(a.extractor),str(a.stock),"48"))
    nodes={n["id"]:n for n in d["inherited"]}
    need(len(nodes)==198 and d["axis"]=="RH_Y_UP millimetres" and
         all(v==(48 if re.fullmatch(r"[xz]-[pn]-slide",k) else 0) for k,v in d["pose"].items()),
         "not the original q48, steady U0 and column pose")
    rs={}
    old={}
    native_vis={}
    tri=triangulator(secs(mp.decode()))
    for id,stock in P_TYPES.items():
        n=nodes[id];need(n["part"]==stock and n["group"]=="original_palm_static","required original fixed part missing")
        rs[id]=ref(id,stock,n["center"],n["quaternion"],4 if "pin" in id else 72)
        old[id]=vec(n["positions"]).reshape(-1,3,3)
    bits=render_refs(PALM,list(rs.values()))
    traced=roundtrip(bits,rs)
    peak=0.
    for id,r in rs.items():
        t,R=traced[id]
        vertices=native_vis[id]=(tri(r["stock"])@R.T+t)@A*.4
        a0=old[id].reshape(-1,3);b0=vertices.reshape(-1,3)
        # Exact c5835d build-assets.cjs rounds cached vertices to 0.001 mm on each axis.
        # A rigid transform preserves the maximum sqrt(3)*0.0005 mm quantization residual.
        need(len(a0)==len(b0),"native triangle inventory changed "+id)
        err=max(float(cKDTree(a0).query(b0)[0].max()),float(cKDTree(b0).query(a0)[0].max()))
        need(err<0.00087,"mesh/axis map differs beyond the original cache rounding for "+id)
        peak=max(peak,err)
    pairs=[(FOOT,BASE,truth["original_foot_to_original_beam_crossing_mm"])]
    for j in truth["original_pin_hits_before_loading"]:
        pin="foot-pin-"+j["legacy_pin"]+"48--48"
        pairs.extend(((pin,FOOT,j["penetration_old_foot"]),(pin,COL,j["penetration_old_column"])))
    for x,y,pt in pairs:
        p=cross(old[x],old[y]);r=cross(native_vis[x],native_vis[y])
        need(p is not None and np.allclose(p,pt,rtol=0,atol=.0002) and r is not None,"source red not restored "+x)
    return bits,{"case":PALM,"motionKey":None,"physicalAcceptance":False,
       "sourceMpdSHA256":PINS["palmMpd"],"sourceWitnessSHA256":PINS["palmWitness"],
       "sourceOldScene198OnlyFiveReferenced":True,"cubeOrNewLStopRepresented":False,
       "placements":[{"id":r["id"],"stock":r["stock"],"posLDU":r["positionLDU"],"basis":r["basis"]} for r in rs.values()],
       "strictCrossingsStillPresent":[{"left":x,"right":y,"sourceRH_XYZmm":p} for x,y,p in pairs],
       "cacheVertexQuantizationMm":.001,"vertexComparandBoundOnlyForCacheMm":.00087,
       "maxNativeVertexComparandMm":round(peak,10)}


def table(a):
    exact_git(a.base,DD)
    mp=pinned(a.dock/"bowl94-subassembly.mpd","tableMpd")
    pinned(a.dock/"verify_bowl94.py","tableRuntime")
    pinned(a.dock/"dock_geometry_v2.py","tableGeometry")
    for n,k in (("build_572_four_point_preload_trial.py","preloadCode"),("native_check.py","nativeCheck"),
                ("build_correction.py","fixCode")):
        pinned(a.correction/n,k)
    w57=json.loads(pinned(a.prior57,"table57"));w68=json.loads(pinned(a.prior68,"table68"))
    WX=json.loads(pinned(a.xsleeves,"tableX"));w74=json.loads(pinned(a.witness,"table74"))
    need(w74["physicalAcceptance"] is False,"source has different overall scope")
    os.environ["QC_FROZEN"]=str(a.base)
    sys.argv=[__file__,str(a.correction)]
    sys.path.insert(0,str(a.dock))
    import verify_bowl94 as q
    live={k:dict(q.N[k]) for k in q.V}
    need(len(live)==51 and len(q.F)==21 and len(q.R)==30,"different independent mother bowl")
    for name in ("frame","table"):
        need(q.N[name]["position"]==[0,0,0] and q.N[name]["quaternion"]==[0,0,0,1],"not zero parent frame")
    lds=next(iter(secs(mp.decode()).values()))
    placed=[s.split() for s in lds if s.startswith("1 ")]
    need(len(placed)==51,"independent input MPD no longer matches")
    for z,n in zip(placed,live.values()):
        r=ref(n["id"],n["meshId"],n["position"],n["quaternion"],n["color"])
        need(z[14]==r["stock"] and int(z[1])==r["diagnosticColor"] and
             np.allclose(vec(z[2:5]),r["positionLDU"],rtol=0,atol=1e-8) and
             np.allclose(vec(z[5:14]).reshape(3,3),r["basis"],rtol=0,atol=1e-7),
             "mother bowl authored row disagrees "+n["id"])
    target={k:T+[0.,-16.,0.] for k,T in q.V.items()}
    for n in live.values():n["position"]=(vec(n["position"])+[0.,-16.,0.]).tolist()
    for k,*_ in w68["replacementOldNewExtentY"]:
        need(k in q.R,"replacing unrelated root");del live[k],target[k]
    def add(ns):
        for k,n in ns.items():
            need(k not in live and n["id"]==k,"replaced or foreign role "+k)
            live[k]=n
            target[k]=q.b.mv(n,{"frame":q.N["frame"],k:n},q.j0)
    add({k:n for k,n in (w57["placement"]|w68["placement"]).items() if not k.startswith("Z-upper-32054/")})
    add({k:n for k,n in w74["Z_stockAlternatives"].items() if k.startswith("Z/actual4L/")})
    sleeves={k:n for k,n in WX["positionsA_openFloorB_seatedC_localRiseOnly"].items() if k.startswith("X/")}
    sleeves.update({k:n for k,n in w74["Z_stockAlternatives"].items() if k.startswith("Z-sleeve/")})
    need(len(sleeves)==6 and all(n["position"][1]==-38. and n["meshId"]=="32123a.dat" for n in sleeves.values()),
         "not six downward parked sleeves")
    add(sleeves)
    need(len(live)==74 and not any("motor" in k or "plunger" in k or "axis-post" in k for k in live),
         "not the retained independent 74 composition")
    r={k:ref(k,n["meshId"],n["position"],n["quaternion"],n["color"]) for k,n in live.items()}
    doc=render_refs(TABLE,list(r.values()))
    pos=roundtrip(doc,r)
    errors=[]
    for k,n in live.items():
        t,M=pos[k]
        T=(q.b.ac.tris(n["meshId"])@M.T+t)@A*.4
        err=float(np.max(np.abs(T-target[k])))
        need(err<1e-7,"authored mesh transform differs "+k)
        errors.append(err)
    return doc,{"case":TABLE,"motionKey":None,"physicalAcceptance":False,"sameIndependent74Source":True,
       "sourceMpdSHA256":PINS["tableMpd"],"sourceWitnessSHA256":PINS["table74"],
       "inputSupportFrames":{"mother":51,"fixedAtZero":21,"turningGroupAtB0":47,"parkedFreeSleeves":6},
       "nativePieceCount":len(r),"allSixSleevesCentresRH_Y_mm":-38.,"baseAngleDeg":0.,
       "cubePresent":False,"maxLDrawRoundTripNativeCoordinateMm":round(max(errors),12),
       "partRefBOM":dict(sorted(Counter(q["stock"] for q in r.values()).items()))}


def cli():
    c=argparse.ArgumentParser(description=__doc__)
    sub=c.add_subparsers(dest="case",required=True)
    for mode,opts in (("palm",("stock","extractor","witness")),("table",("base","correction","dock","prior57","prior68","xsleeves","witness"))):
        q=sub.add_parser(mode)
        for k in (*opts,"output"):q.add_argument("--"+k,required=True,type=Path)
    a=c.parse_args()
    for k,v in vars(a).items():
        if isinstance(v,Path):setattr(a,k,v.absolute())
    os.environ.update(GIT_NO_LAZY_FETCH="1",GIT_ALLOW_PROTOCOL="",GIT_TERMINAL_PROMPT="0",GIT_NO_REPLACE_OBJECTS="1",GIT_OPTIONAL_LOCKS="0")
    try:
        data,report=palm(a) if a.case=="palm" else table(a)
        with a.output.open("xb") as f:f.write(data)
        print(json.dumps({"referenceOnly":True,"webglVerified":False,"body":report,"refsSHA256":sha(data)},
                         ensure_ascii=False,indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as e:
        print("HOLD: "+str(e),file=sys.stderr);raise SystemExit(3)

if __name__=="__main__":cli()
