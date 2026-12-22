#!/usr/bin/env python3
"""Emit the HOLD handoff demo as standalone HTML; does not drive hardware.

Usage: python -B preview-historical-handoff.py HISTORICAL > handoff-hold.html
HISTORICAL is the c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f worktree.
Requires numpy/scipy plus its generated viewer/runtime.js and viewer/meshes.js.
This only reads the historical tree, and does not use the newer clamp/pinion.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import sys

def blob(data):
    return hashlib.sha1(("blob %d\0" % len(data)).encode() + data).hexdigest()

def verify(path, sha):
    data = path.read_bytes()
    if blob(data) != sha:
        raise SystemExit(f"Wrong historical source: {path}")
    return data.decode()

def preview(historical, build_path=None, assets=None, samples=None):
    root = historical / "mechanical"
    case = root / "experiments/three-way"
    # Optional separate asset roots for read-only archived trees, not mixed poses.
    assets = assets or case
    build_path = build_path or case / "four-arm/build.py"
    src = verify(build_path, "3830bf3074ca83852f7b887df1d5a4e57342d5f0")
    verify(root / "candidate.py", "8d8afb59e15e700b29d38a89e32537cba37298ad")
    verify(root / "inputs/baseline_model.py", "aae1f20d27b32b565268c822996623e05d6a838f")
    verify(build_path.parent / "r5-base.ldr", "779efb7d28311790916a2b8f9b334f58ea6feaf2")
    verify(root / "inputs/assembly-integrated-R1.json", "a938ed2b40f1baabbe95a090f34df71fbeb98ead")
    # Compile only the pinned scene constructor, stopping before any writes.
    begin = src.index(" OO=[12]*4;")
    end = src.index(" jaw_samples=[]")
    replacement = """
 keys=[(0,0,[50,50,0,0],[12,12,0,0],0,'托盘在位；F/B 名义收紧，R/L 张开 50°')]
 for k,a in enumerate(range(55,91,5),1):
  keys.append((k*200,0,[a,a,0,0],[12,12,0,0],0,'两侧空夹调位；托盘仍承托'))
 for k in range(11,-1,-1):
  keys.append((1600+(12-k)*140,0,[90,90,0,0],[k,k,0,0],0,'两侧闭合；只标记名义接触'))
 for k in range(1,13):
  keys.append((3280+k*140,TRAVEL*k/12,[90,90,0,0],[0,0,0,0],0,'托盘下降；方块固定仅作预览，尚未证明夹持承重'))
 warning='HOLD：仅检验离散几何；真实夹持力、反扭和邻层未验收。禁止作为解方完成或上电依据。'
 frames=[]
 for t,drop,angles,opens,_,label in keys:
  frames.append(dict(tMs=t,pose=pose(drop,dict(zip(M.ARMS,angles)),dict(zip(M.ARMS,opens))),
    cube=dict(position=[0,140,0]),contact=label))
 actions=[dict(id='handoff-hold',label='50° → 90° → 合夹 → 撤托（HOLD）',frames=frames,warning=warning)]
 return dict(id='four-arm',label='四臂交接 · 离线证据预览',status='HOLD · 尚未证实夹得住',
   description=warning,units='mm',axes='RH_Y_UP',cube=56,cubeCenter=[0,140,0],nodes=nodes,joints=joints,actions=actions)
"""
    src = src[:begin] + replacement
    env = {"__file__": str(case / "four-arm/build.py"), "__name__": "handoff_preview"}
    # Resolve the original frame text from a separate, verified archive when needed.
    if build_path.parent != case / "four-arm":
        a = str(build_path.parent)
        src = src.replace("raw=(DIR/'r5-base.ldr').read_text()", f"raw=(Path({a!r})/'r5-base.ldr').read_text()")
    exec(compile(src, str(build_path), "exec"), env)
    scene = env["build"]()
    frames = scene["actions"][0]["frames"]
    assert len(frames) == 33 and frames[0]["pose"]["R_roll"] == 50
    assert frames[8]["pose"]["R_roll"] == 90 and frames[20]["pose"]["tray"] == 0
    assert abs(frames[-1]["pose"]["tray"] - 40.8) < 1e-8
    assert all(f["cube"]["position"] == [0,140,0] for f in frames)
    if samples is not None:
        scene=overlay(scene,samples,env["C"])
    html = (case / "index.html").read_text()
    html = html[:html.index('<section id="run-panel"')] + html[html.index('<label for="action">'):]
    html = html.replace("三案机构实验", "四臂原厂新头 · HOLD").replace(
        "在同一个 56 mm 魔方基准下，拖动模型，逐步比较夹持、翻面和转层。",
        "拖动旋转、滚轮缩放、拖时间条人工逐档查看试装开合。不是解方或持方演示。")
    js = "QUADCUBER_3D.register(" + json.dumps(scene,ensure_ascii=False,separators=(",",":")) + ");"
    required = {"viewer/runtime.js","viewer/meshes.js","viewer/viewer.js","four-arm/viewer-proposal.js"}
    def inline(match):
        file = match.group(1)
        if file not in required:
            return ""
        if file == "four-arm/viewer-proposal.js":
            data = js
        else:
            data = (assets/file).read_text()
            if file == "viewer/viewer.js":
                data = re.sub(r"const supported=.*?;", "const supported=[['four-arm','四臂交接 · HOLD']];", data, count=1)
        return "<script>\n" + re.sub(r"</script",r"<\\/script",data,flags=re.I) + "\n</script>"
    html = re.sub(r'<script defer src="([^"]+)"></script>', inline, html)
    notices = '\n'.join((assets/"viewer"/x).read_text() for x in ("THREE-LICENSE","LDRAW-NOTICES.txt"))
    from html import escape
    return html.replace("</main>", '<details><summary>资产来源与许可</summary><pre>'+escape(notices)+'</pre></details></main>')




"""Overlay the experimental stock F/B/R/L CAD on the historical machine scene.
This demonstrates sampled joint position geometry, not a complete solve.
"""
import argparse
from pathlib import Path
import subprocess, sys, json
import numpy as np
from scipy.spatial.transform import Rotation

def probe(code, mech, geo, parts, k):
    args=[str(code),str(mech),str(geo),str(parts),"--pose",str(k),"--fb-open-13","--fb-crossbar-hold"]
    return json.loads(subprocess.check_output([sys.executable,"-B",*args]))

def overlay(scene, samples, C):
    D=np.diag([1.,-1.,-1.]); I=np.eye(3)
    P0=D@C.m.ARM_ROT['R']
    walk=[]
    repl={}
    scene['meshes']={}
    for arm in "RLFB":
        P=D@C.m.ARM_ROT[arm]
        when=90 if arm in "RL" else 0
        convert=P.T@D@C.m.ARM_ROT[arm]@C.m.rot_x(when-90)@P0.T
        flip=when
        series=[]
        for v in samples:
            if arm in "RL":
                parts=[]
                for raw in v["parts"]:
                    if raw.get("group")=="STATIC_UNMOUNTED":continue
                    obj=raw.copy()
                    x,y,z=obj["position_mm"]
                    if abs(y)==32 and (obj["part"]=="32123a.dat" or (obj["part"]=="3707.dat" and x==48)):
                        obj["position_mm"]=[x, y-8*np.sign(y),z]
                    parts.append(obj)
                removed=set(v["removals"])
            else:
                parts=v["fb_open_13_hold"]["parts"].copy()
                shoe_q = np.asarray([[0,1,0],[0,0,1],[1,0,0]])
                for y in [-16,16]:
                    for zz in [-1,1]:
                        z=zz*(32+v["fb_open_13_hold"]["stroke_mm"])
                        parts.append(dict(part="32523.dat",position_mm=[24,y,z],rotation=shoe_q.tolist()))
                removed=set(v["removals"])|{116,117,118,119}|set(v['fb_crossbar_hold'].get('removed_original_fb_carrier_indices',[]))
            series.append(parts)
        repl[arm]=removed
        for n,base in enumerate(series[0]):
            ident=f'{arm}_trial_{n}'
            parent=arm+'_roll'
            item=base["part"]
            if any(v[n]['part']!=item for v in series): raise ValueError('unordered placement list')
            px=np.asarray([convert@p[n]["position_mm"] for p in series])
            rot=[convert@np.asarray(p[n]["rotation"])@D for p in series]
            rel=np.asarray([Rotation.from_matrix(r@rot[0].T).as_rotvec() for r in rot])
            max_k=np.argmax(np.linalg.norm(rel,axis=1));r=rel[max_k]
            for l,e in enumerate(I):
                node=ident+"_"+"xyz"[l]
                scene['nodes'].append(dict(id=node,parent=parent,position=[0,0,0],quaternion=[0,0,0,1]))
                scene['joints'].append(dict(id=node,nodeId=node,type='prismatic',axis=e.tolist(),min=-100,max=100))
                parent=node
                walk.append((node,(px-px[0])[:,l].tolist()))
            if np.linalg.norm(r)>1e-7:
                unit=r/np.linalg.norm(r)
                projected=rel@unit
                if np.max(np.linalg.norm(rel-projected[:,None]*unit,axis=1))>1e-6:raise ValueError(item+' has mismatched axes')
                scene['nodes'].append(dict(id=ident+'_q',parent=parent,position=[0,0,0],quaternion=[0,0,0,1]))
                scene['joints'].append(dict(id=ident+'_q',nodeId=ident+'_q',type='revolute',axis=unit.tolist(),min=-360,max=360))
                parent=ident+'_q';walk.append((parent,np.degrees(projected).tolist()))
                # The rotational joint is at the moving component origin.
                scene['nodes'][-1]['position']=px[0].tolist()
                position=[0,0,0]
            else:position=px[0].tolist()
            scene['nodes'].append(dict(id=ident,parent=parent,partId=item,meshId=item,
                position=position,quaternion=Rotation.from_matrix(rot[0]).as_quat().tolist(),color=1 if arm in 'RL' else 14))
            if item not in scene['meshes']:
                scene['meshes'][item]=dict(positions=np.round((C.mesh(item)*.4@D).flatten(),6).tolist())
    remove={f"{a}_element{i}" for a,ids in repl.items() for i in ids}
    scene['nodes']=[n for n in scene['nodes'] if n['id'] not in remove]
    frames=[]
    ref=scene["actions"][0]["frames"][20]["pose"]
    for pair in ['RL','FB']:
        for k in list(range(13))+list(range(11,-1,-1)):
            values=dict(ref)
            for node,states in walk: values[node]=round(states[k if node[0] in pair else 0],8)
            frames.append(dict(tMs=len(frames)*150,pose=values,cube=dict(position=[0,140,0]),
              contact=f'{pair}试装第 {k}/12 档，另一对保持闭位。方块仅作位置参考，不表示持方成功。'))
    scene["actions"]=[dict(id="stock-open-close",label="四头开合试装 · 不代表解方",frames=frames)]
    scene["label"]="四臂原厂新头 · 试装"
    scene["status"]="HOLD · 未验证持方、撤托、转层"
    return scene

p=argparse.ArgumentParser();p.add_argument("historical",type=Path);p.add_argument("--build",type=Path);p.add_argument("--assets",type=Path);p.add_argument("--geometry",type=Path);p.add_argument("--ldraw",type=Path);p.add_argument("--probe",type=Path)
a=p.parse_args()
assert a.probe and a.geometry and a.ldraw
samples=[json.loads(x) for x in subprocess.check_output([sys.executable,'-B',str(a.probe),str(a.historical/'mechanical'),str(a.geometry),str(a.ldraw),'--fb-open-13','--fb-crossbar-hold','--emit-overlay-poses'],text=True).splitlines()]
assert len(samples)==13
sys.stdout.write(preview(a.historical.resolve(),a.build.resolve() if a.build else None,a.assets.resolve() if a.assets else None,samples))
