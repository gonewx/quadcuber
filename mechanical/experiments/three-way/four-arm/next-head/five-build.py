"""Package frozen real meshes and candidate CAD export into one offline HTML."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
sys.path.insert(0,str(HERE.parent/"tolerances"))
from native_head import C, OPEN_STROKE_MM, head_parts  # frozen repo native mesh and arm poses

DEFAULT_CANDIDATE=HERE/"one-view.json"
FRAME="RH_Y_UP"
LEGAL={"hard","rubber","other"}
MESHES={}


def stl(path):
    buffer=path.read_bytes()
    n=struct.unpack_from("<I",buffer,80)[0] if len(buffer)>=84 else -1
    if 84+50*n==len(buffer) and n>0:
        dtype=np.dtype([("norm","<f4",(3,)),("v","<f4",(3,3)),("attribute","<u2")])
        return np.frombuffer(buffer[84:],dtype=dtype)["v"].astype(float)
    vertices=[]
    for row in buffer.decode("ascii").splitlines():
        line=row.strip().split()
        if len(line)==4 and line[0].lower()=="vertex":
            vertices.append(tuple(map(float,line[1:])))
    if not vertices or len(vertices)%3: raise ValueError(f"invalid STL triangle geometry: {path}")
    return np.asarray(vertices).reshape(-1,3,3)


def local(p,base):
    if "triangles_mm" in p:
        t=np.asarray(p["triangles_mm"],dtype=float).reshape(-1,3,3)
        source=str(p.get("source","candidate exported mesh"))
    else:
        file=base/p["stl"]
        t=stl(file)
        source=file.name+" SHA-256 "+hashlib.sha256(file.read_bytes()).hexdigest()[:12]
    if "transform" in p:
        m=np.asarray(p["transform"],dtype=float)
        if m.shape!=(4,4) or not np.allclose(m[-1],[0,0,0,1]) or not np.allclose(m[:3,:3].T@m[:3,:3],np.eye(3),atol=1e-5) or np.linalg.det(m[:3,:3])<0.99999:
            raise ValueError("candidate pose is not a proper rigid homogeneous transform")
        t=t@m[:3,:3].T+m[:3,3]
    return t,source


def display_part(id,label,material,t,source,*,template=None,orientation=None,origin=None,changed=False):
    if material not in LEGAL:
        raise ValueError(f"unclassified material {material}")
    a=np.asarray(t,dtype="<f4").reshape(-1,3,3)
    if not len(a) or not np.isfinite(a).all(): raise ValueError(f"missing mesh {id}")
    if not np.any(np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)>1e-7):
        raise ValueError(f"mesh has no finite-area facets: {id}")
    xyz=a.reshape(-1,3)
    if template is None:
        canonical=a
        m=np.eye(3); o=np.zeros(3)
    else:
        canonical=np.asarray(template,dtype="<f4").reshape(-1,3,3)
        m=np.asarray(orientation,dtype=float); o=np.asarray(origin,dtype=float)
        assert m.shape==(3,3) and o.shape==(3,),id
        assert np.linalg.det(m)>0.99999 and np.allclose(m.T@m,np.eye(3),atol=1e-6),id
        assert canonical.shape==a.shape and np.allclose(canonical@m.T+o,t,atol=1e-5,rtol=0),id
    buf=canonical.tobytes()
    key=hashlib.sha256(buf).hexdigest()
    MESHES.setdefault(key,base64.b64encode(buf).decode("ascii"))
    return {"id":id,"label":label,"material":material,"source":source,"triangles":len(a),
            "box":[xyz.min(axis=0).tolist(),xyz.max(axis=0).tolist()],
            "mesh":key,"rotation":m.tolist(),"origin":o.tolist(),"changed":changed}


def baseline(arm):
    next_poses=[]
    removed=set()
    if (HERE/"head_model.py").exists():
        import head_model
        removed=set(head_model.removed_index())
    for label,id,stroke in [("名义夹持","hold",0),("半推杆行程","mid",OPEN_STROKE_MM/2),("标称打开","open",OPEN_STROKE_MM)]:
        rows=head_parts(arm=arm,stroke_mm=stroke)
        parts=[display_part(p["id"],p["part_id"]+" "+p["note"],p["material"],p["triangles_mm"],
                            "旧版冻结 dd9887f LDraw 网格",template=C.mesh(p["part_id"])*.4,
                            orientation=p["rotation_native_mesh_to_analysis"],origin=p["translation_mm"],changed=int(p["id"].split("-")[-1]) in removed) for p in rows]
        if len(parts)!=73: raise ValueError("frozen baseline lost a part")
        next_poses.append({"id":id,"label":label,"parts":parts})
    return {"title":"旧版原夹头","status":"冻结 dd9887f 名义网格；每姿态 73 件",
            "arm":arm,"cube":[0,0,0],"states":next_poses}


def candidate(path):
    if not path or not path.is_file(): return None
    raw=json.loads(path.read_text())
    if raw["axes"]!=FRAME or raw["units"]!="mm":
        raise ValueError("candidate must export mm and RH_Y_UP")
    if raw.get("cube",[0,0,0])!=[0,0,0]:
        raise ValueError("comparison requires the same world cube center at [0,0,0]")
    result=[]
    for state in raw["states"]:
        parsed=[]
        for p in state["parts"]:
            if p.get("proxy") or p.get("evidence")=="proxy":
                raise ValueError("conceptual proxy boxes cannot masquerade as physical parts")
            triangles,source=local(p,path.parent)
            parsed.append(display_part(p["id"],p.get("label",p["id"]),p["material"],triangles,source))
        if not parsed or len(parsed)!=len({p["id"] for p in parsed}):
            raise ValueError("candidate state must have nonempty parts and distinct IDs")
        result.append({**{k:v for k,v in state.items() if k!="parts"},"parts":parsed})
    if not result: raise ValueError("no candidate CAD state")
    return {**{k:v for k,v in raw.items() if k!="states"},"states":result}


def from_head_model():
    path=HERE/"head_model.py"
    if not path.is_file(): return None
    import head_model as model
    h=hashlib.sha256(path.read_bytes()).hexdigest()
    arm="L"
    result=[]
    for id,label,stroke in (("hold","名义夹持",0),("mid","半推杆行程",model.OPEN_STROKE_MM/2),
                            ("open","标称打开",model.OPEN_STROKE_MM)):
        rows=model.parts(arm,stroke_mm=stroke,coord="viewer",include_fixed=False)
        parts=[display_part(p["id"],p["part_id"]+" "+p["note"],p["material"],p["triangles_mm"],
                            p["source"]+" / head_model.py SHA-256 "+h[:12],
                            template=model.custom_meshes()[p["part_id"]] if p["part_id"] in model.custom_meshes() else C.mesh(p["part_id"])*.4,
                            orientation=p["rotation_native_mesh_to_analysis"],origin=p["origin_mm"],changed=p["source"]=="candidate OCC solid") for p in rows]
        if not parts or len(parts)!=len({p["id"] for p in parts}):
            raise ValueError("invalid candidate instance inventory")
        result.append({"id":id,"label":label,"stroke_mm":stroke,"parts":parts})
    return {"title":"窄桥候选","status":"两件定制硬指、两件软靴与保留下来的原生零件，对照 L 臂旋转总成。三姿态为名义 CAD，未验负载、误差、四臂互撞或安全锁。",
        "arm":arm,"axes":FRAME,"units":"mm","cube":[0,0,0],"states":result,"sourceSHA256":h,"workingNoseMm":7,"contactPadMm":model.PAD_W}

def build(out,path,require):
    MESHES.clear()
    fresh=candidate(path) if path and path.is_file() else from_head_model()
    if require and not fresh: raise ValueError("candidate CAD is unavailable; refusing a comparison claiming two models")
    arm=(fresh or {}).get("arm","L")
    prior=baseline(arm)
    fault_file=HERE/"four-fault-report.cjs"
    faults=json.loads(subprocess.check_output(["node",str(fault_file)],cwd=ROOT,text=True)) if fault_file.exists() else None
    if faults:
        assert faults["hardwarePermission"] is False
        assert all(r["failed"] and not r["completed"] and r["stickerInvariant"] and not r["autoMove"] and not r["autoRelease"] for r in faults["rows"])
    sweep_path=HERE/"sweep-rig-targeted-draft.json"
    sweep=None
    if sweep_path.is_file():
        summary=json.loads(sweep_path.read_text())
        sweep={"scope":summary["scope"],"source":sweep_path.name,"rows":[]}
        for row in summary["results"]:
            sweep["rows"].append({k:row[k] for k in ("variant","phase","pressure","status","samples","sample_minimum_cube_lower_bounds","first_sample_witness_per_cube_pair")})
    data={"old":prior,"new":fresh,"cube_edge":56,"meshes":MESHES,"faults":faults,"sweep":sweep,
          "status":"HOLD","scope":"nominal digitized comparison; no physical acceptance"}
    script=ROOT/"web/native-presentation.json"
    runtime=json.loads(script.read_text())["library"]+"\nwindow.THREE=THREE;"
    license=(ROOT/"web/vendor/THREE-LICENSE").read_text()
    attribution=(ROOT/"mechanical/experiments/three-way/viewer/LDRAW-NOTICES.txt").read_text()
    def safe(value): return value.replace("</script","<\\/script")
    def escape(value): return value.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
    html=(HERE/"five-view.html").read_text()
    for key,value in (("<!--FIVE_RUNTIME-->",safe(runtime)),
                      ("<!--FIVE_DATA-->",safe(json.dumps(data,ensure_ascii=False,separators=(",",":")))),
                      ("<!--FIVE_LICENSE-->",escape(license+"\n\n"+attribution))):
        assert html.count(key)==1
        html=html.replace(key,value)
    out.write_text(html)
    print(json.dumps({"file":str(out),"bytes":out.stat().st_size,"uniqueMeshBuffers":len(MESHES),"old":len(prior["states"]),
        "new":len(fresh["states"]) if fresh else 0,
        "oldTriangles":sum(p["triangles"] for p in prior["states"][0]["parts"]),
        "newTriangles":sum(p["triangles"] for p in fresh["states"][0]["parts"]) if fresh else None,
        "physical":"HOLD"},ensure_ascii=False))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--candidate",type=Path,default=DEFAULT_CANDIDATE)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--require-candidate",action="store_true")
    a=p.parse_args()
    build(a.output,a.candidate,a.require_candidate)

