#!/usr/bin/env python3
"""Rebuild a local diagnostic for the 4bbccc1 common-foot native three-state MPD."""
import argparse
from collections import Counter
from hashlib import sha1, sha256
from html import escape
from importlib.util import module_from_spec,spec_from_file_location
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile
import numpy as np

HERE=Path(__file__).resolve().parent
STOCK=Path("mechanical/experiments/three-way/stock-technic")
SRC=STOCK/"four-arm/11478-crosslinked-centre-support"
RING=STOCK/"four-arm/11478-relocated-ring-root"
VIEW=STOCK/"native-viewer"
COMMIT="4bbccc168b1c464d0aadbdcd8b2073ecb2a24ce0"
MPD=("common-foot-preview.mpd","83ef4442a3964a73042359a4eadb79059f2b5de737fe85e90ee98ed5ef3c2f64","5be2d106aae430b73b10043cd84be2bf12b9db75")
REPORT=("report.json","653774a56852440f89d72da7d48ef1287562db4fc0cf76a35a85076465474445","53abc7802ccb5782d7dd598f20533e7185f29c97")
UTIL_SHA="4d532443fb6675bb05e09ba5df3ae01770e11112619ce238c07701225cb8d982"
CASE_NAMES=("raised-open-empty.ldr","raised-open-static-56.ldr","lowered-open-empty.ldr")
GROUPS={"wings":"common-wings-1152-open.ldr","foot":"new-support-at-zero.ldr"}
IDEAL="ideal-56-no-rounding.ldr"
Z0=[0.,0.,0.,1.,0.,0.,0.,1.,0.,0.,0.,1.]
BOM={"32316.dat":6,"62462.dat":4,"3705.dat":4,"2780.dat":4}
WIDE=str(STOCK/"turntable/correction/wide-full-fit/turntable-wide-reaction-candidate.mpd")
AXLE=str(STOCK/"four-arm/wing-r8/oem/50451.zip")

def need(ok,msg):
    if not ok:raise ValueError(msg)

def sha(raw):return sha256(raw).hexdigest()

def checked(raw,expected,src):
    need(sha(raw)==expected,"not locked source: "+str(src))
    return raw

def source(root,info):
    name,h,blob=info
    b=checked((root/name).read_bytes(),h,name)
    need(sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==blob,"wrong published blob "+name)
    return b

def sections(s):
    out={}
    node=None
    for row in s.splitlines():
        if row.startswith("0 FILE "):
            node=row[7:];need(node not in out,"duplicate MPD root")
            out[node]=[]
        elif row=="0 NOFILE":
            node=None
        elif node is not None:out[node].append(row)
    return out

def line(s):
    r=s.split(maxsplit=14)
    need(len(r)==15 and r[0]=="1","invalid native row")
    return r[1],[float(z) for z in r[2:14]],r[14]

def placed(rows):
    n=None
    out={}
    for raw in rows:
        if raw.startswith("0 !QC_INSTANCE "):
            need(n is None,"repeat pending part ID")
            n=raw[len("0 !QC_INSTANCE "):]
        elif raw.startswith("1 "):
            need(n is not None and n not in out,"missing or repeated authored part ID")
            c,m,k=line(raw)
            need(k.endswith(".dat"),"wrong kind of leaves")
            out[n]=(c,m,k,raw)
            n=None
        else:need(not raw.startswith(("2 ","3 ","4 ","5 ")),"unexpected free mesh in native part block")
    need(n is None,"dangling MPD id")
    return out

def packable(groups):
    return {k:{id:v for id,v in g.items() if v[2]!="62462.dat"} for k,g in groups.items()}

def audit_mpd(blocks):
    need(list(blocks)==["check-18-technics-three-views.ldr",*CASE_NAMES,*GROUPS.values(),IDEAL],
        "wrong frozen MPD case keys or order")
    need([line(raw)[2] for raw in blocks["check-18-technics-three-views.ldr"] if raw.startswith("1 ")]==list(CASE_NAMES),
         "top presentation order changed")
    groups={k:placed(blocks[v]) for k,v in GROUPS.items()}
    need({k:len(v) for k,v in groups.items()}=={"wings":1152,"foot":18},"wrong native piece count")
    need(Counter(v[2] for v in groups["foot"].values())==BOM,"wrong 18-part foot BOM")
    need(Counter(k.split(":",1)[0] for k in groups["wings"])==dict(R=288,L=288,F=288,B=288),
         "wrong frozen four-wing source assembly")
    need({k:len(g) for k,g in packable(groups).items()}=={"wings":1088,"foot":14},"uncredited root count changed")
    for arm in ("R","L","F","B"):
        for s in ("+1","-1"):
            node=groups["wings"][arm+":"+s+":contact"]
            need(node[2]=="11478.dat" and abs(node[1][1])==108.125,"not all four wings frozen open")
    cube=[r for r in blocks[IDEAL] if r.startswith("4 ")]
    need(len(cube)==6 and all(r.startswith("4 47 ") for r in cube)
         and all(abs(float(n))==70 for r in cube for n in r.split()[2:]),"ideal cube is not the centered native 56")
    frame=[]
    for name,depth,ideal in zip(CASE_NAMES,(0,0,16),(False,True,False)):
        rs=[line(x) for x in blocks[name] if x.startswith("1 ")]
        need([x[2] for x in rs]==[*GROUPS.values(),*([IDEAL] if ideal else [])],"source station unexpectedly adds or drops a model")
        need(rs[0][1]==Z0 and rs[0][0]=="16","must use the same wing placement")
        shift=Z0.copy();shift[1]=depth/.4
        need(rs[1][1]==shift and rs[1][0]=="16","foot pose not the original depth/rotation")
        if ideal:need(rs[2][1]==Z0 and rs[2][0]=="16","noncentered or moving ideal cube")
        frame.append({"key":name,"footYmm":depth,"idealCube":ideal,
                      "poseSHA256":sha(json.dumps(rs,separators=(",",":")).encode())})
    return groups,frame,cube

def imported(module,path):
    sp=spec_from_file_location(module,path)
    o=module_from_spec(sp);sp.loader.exec_module(o);return o

def compare_ring(repo,util,gs):
    raw=util.checked((repo/RING/util.MODEL).read_bytes(),util.NATIVE_SHA,util.MODEL)
    roots,old=util.audit_positions(util.sections(raw.decode()))
    common=gs["wings"]
    cases=[]
    def contract(q):
        return (q[2],np.asarray(q[1][:3]),np.asarray(q[1][3:]).reshape((3,3)))
    for f in old:
        world={}
        for grp in f["groups"]:
            M=np.asarray(grp["rowMajor"]).reshape((3,3))
            t=np.asarray(grp["tLdu"])
            for k,_c,m,name,_src in roots[grp["partGroup"]]:
                world[grp["via"]+":"+k]=(name,M@np.asarray(m[:3])+t,M@np.asarray(m[3:]).reshape((3,3)))
        shared=sorted(world.keys()&common.keys())
        same=[]
        for k in shared:
            a,x,Q=world[k]
            b,y,T=contract(common[k])
            if a==b and np.allclose(x,y,atol=1e-8,rtol=0) and np.allclose(Q,T,atol=1e-8,rtol=0):same.append(k)
        witness={}
        diff=set(shared)-set(same)
        for k in ("F:+1:contact","B:+1:contact","R:+1:contact"):
            if k in diff:
                witness[k]={"olderRingCoordMm":(world[k][1]*.4).tolist(),"fixedCommonCoordMm":(contract(common[k])[1]*.4).tolist()}
        cases.append({"olderKey":f["key"],"oldRoots":len(world),"sameIdCount":len(shared),"samePoseSameIdCount":len(same),
            "changedCommonIds":len(diff),"newOnlyIds":len(common.keys()-world.keys()),"olderOnlyIds":len(world.keys()-common.keys()),
            "contactWitness":witness,"permitMerge":False})
    need(all(x["samePoseSameIdCount"]<988 for x in cases) and all(x["oldRoots"]==988 for x in cases),"unexpected coordinate-identical older state")
    return {"olderMpdSHA256":util.NATIVE_SHA,"oldCases":cases,"allowedMatchingPoseCount":0,
            "commonBeforeAddingFoot":1152,"commonWithFoot":1170}

def assets(repo,u,doc):
    glyphs = {p: u.git_blob(repo,u.BASE,p,h).decode("utf-8-sig") for p,h in u.ASSETS.items()}
    db=u.sections(glyphs["mechanical/inputs/baseline-machine-899.mpd"])
    for name,h in u.PART_OVERRIDES.items():
        k=("s/" if name in ("60483s01.dat","6538s01.dat") else "")+name
        db[k]=u.git_blob(repo,u.BASE,"mechanical/parts/"+name,h).decode().splitlines()
    o=doc["same_native_source_hashes"]
    need(all(o[x]==v for x,v in u.ZIPS.items()),"foreign preload geometry")
    for p in (*u.ZIPS,AXLE):
        with ZipFile(BytesIO(u.git_blob(repo,u.EXT,p,o[p]))) as z:
            for n in z.namelist():
                if n.endswith(".dat"):db.setdefault(n.split("/",1)[1],z.read(n).decode("utf-8-sig").splitlines())
    extra=u.sections(u.git_blob(repo,u.EXT,WIDE,o[WIDE]).decode("utf-8-sig"))
    return glyphs,db,extra

def compile_geometry(u,g,db,additional,gr,cube):
    credit={}
    parts={}
    extra_used=set()
    def add(name):
        n=u.key(name)
        for k in [n,"p/"+n,"parts/"+n,"s/"+n]:
            if k in db or k in additional:break
        else:raise ValueError("missing original mesh "+name)
        if k in parts:return k
        # Other potential historical blocks, including servo proxies, cannot enter this closure.
        need(k.endswith(".dat") and k not in {"geekservo.dat","88738_raw.dat","2-4ring6.dat"},"unsupported derivative "+k)
        r=db.get(k)
        if r is None:r=additional[k];extra_used.add(k)
        a=[x for x in r if x.startswith("0 Author:")]
        c=[x for x in r if x.startswith("0 !LICENSE")]
        need(len(a)==len(c)==1 and c[0] in u.LICENSES and any(x.startswith("0 !LDRAW_ORG") for x in r),"unknown attribution "+k)
        credit[k]=a+c
        parts[k]=[]
        for ln in r:
            if ln.startswith("1 "):
                p=ln.split(maxsplit=14);ln=" ".join(p[:14]+[add(p[14])])
            parts[k].append(ln)
        return k
    display=packable(gr)
    cases={}
    for group,v in display.items():
        ls=[]
        for _,_,part,raw in v.values():ls.append(" ".join(raw.split(maxsplit=14)[:14]+[add(part)]))
        cases[group]=ls
    need(len(credit)==182 and not set(credit).intersection({"62462.dat","2-4ring6.dat","1-4ring6.dat"}),"wrong local geometry closure")
    library=["0 FILE "+k+"\n"+"\n".join(v) for k,v in parts.items()]
    models={}
    for group,ls in cases.items():
        name="diag-"+group+".ldr"
        models[group]=g.frame(["0 FILE "+name+"\n"+"\n".join(ls),*library],name)
        need(models[group]["instances"]==len(display[group]),"compiled display mesh part count wrong")
    clear=g.frame(["0 FILE "+IDEAL+"\n"+"\n".join(cube)],IDEAL,audit_overlay=True)
    need(clear["auditTriangles"]==12 and len(clear["audit"])==1,"invalid exact nominal cube")
    return models,sorted(credit.items()),clear["audit"][0][0],sorted(extra_used)

def wrap(repo,u,data,assets):
    common=repo/VIEW/"local-action-source/source/common"
    files={n:u.checked((common/n).read_bytes(),h,n).decode() for n,h in u.COMMON.items()}
    html=files["page-markup.template"]
    stop=html.index('<details class="notices">')
    html=html[:html.index('<div id="families"')]+"""
<section class="viewport" aria-labelledby="model-title">
<div class="stage-head"><div><h2 id="model-title">同足诊断：相同 1152 件背景</h2><span id="pose-line"></span></div><span id="status-badge" class="hold">HOLD · 不接重、不转方</span></div>
<div class="navtool"><label for="foot-state">三个原生对照（不是动作）</label>
<select id="foot-state" disabled>
<option value="raised-open-empty.ldr">高位／空</option>
<option value="raised-open-static-56.ldr">高位／静态理想方</option>
<option value="lowered-open-empty.ldr">低位 d16／空</option></select><button id="foot-reset" disabled>复位相机</button></div>
<div id="view" tabindex="0" aria-label="同足诊断：拖动视角，滚轮缩放"></div>
<p id="render-status" class="render" role="status" aria-live="polite">HOLD · 等待本机 WebGL。</p>
<p class="omission-note">源：1152 翼＋18 足。画面为 1088 翼＋14 足；64 翼件及四根承压柱 62462 没有显示。缺件只为许可，不代表省装，不能从本图判断实际承压。透明方是 56 mm 锐边几何，不是扫描或夹持。</p>
<p>三态的四翼都在同一 h13.25 开口，四个转子 0°；低位只是同足原 CAD 端位。该 1152 件背景不是原 988 件六态，不混模型、不插值、不自动播放。</p>
<fieldset id="unverified-actions" disabled><legend>未验，不可操作</legend>
<button type="button" disabled>接重／释放承托</button><button type="button" disabled>带方升降／转动</button><button type="button" disabled>启动驱动／整机复原</button></fieldset>
</section>
"""+html[stop:]
    html=html.replace("原厂R8裸台架五站","18件同足三态诊断").replace("R8 裸台架五站","18件同足：三个原生快照")
    html=html.replace("端位与原厂网格 · 可分发审阅候选","同版快照 · 只本机建，不发布网格")
    html=re.sub(r'<p>按相机或取证姿态.*?</p>',"<p>同一份新轴座装配下的静态对照。只转相机、只切源姿态；不能操作承重或换方。</p>",html,count=1)
    html=re.sub(r'<p>LDraw 原生.*?</p>',"<p>仅保留可归属原厂数据和固定历史许可，画面本机生成。所有旧近似舵机与许可未闭 62462 不入画；无装配或受力操作。</p><ol id=\"credits\"></ol>",html,count=1)
    css=files["viewer.css"]+"\n#view{height:clamp(300px,64vh,760px)} #view canvas{width:100%;height:100%;touch-action:none} #credits{max-height:12rem;overflow:auto}"
    js=json.loads(assets["web/native-presentation.json"])["library"]+"\n"+(HERE/"preview.js").read_text()
    b=dict(CSS=css, SCRIPT=re.sub(r"</script",lambda _:r"<\/script",js,flags=re.I),
         PAYLOAD=json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False).replace("<","\\u003c"),
         LICENSE=escape(assets["web/vendor/THREE-LICENSE"]))
    for k,v in b.items():
        t="{{"+k+"}}";need(html.count(t)==1,"changed static shell token");html=html.replace(t,v)
    return html.encode()

def build(repo,where,target):
    mpd=source(where,MPD);d=json.loads(source(where,REPORT))
    need(d["hardware_commands"]==0 and d["physical_acceptance"] is False and d["assembly_total"]==BOM and
         len(d["nominal_same_d_for_all_native_parts_delta16mm_max_deviation"])==18 and
         max(d["nominal_same_d_for_all_native_parts_delta16mm_max_deviation"].values())<1e-8,"changed geometric proof scope")
    groups,states,cube=audit_mpd(sections(mpd.decode()))
    utility=repo/VIEW/"four-arm-ring-empty-local-preview/build-preview.py"
    checked(utility.read_bytes(),UTIL_SHA,utility)
    u=imported("ring_util",utility)
    cmp=compare_ring(repo,u,groups)
    gfx_path=repo/VIEW/"local-action-source/source/common/native_geometry.py"
    u.checked(gfx_path.read_bytes(),u.COMMON[gfx_path.name],gfx_path)
    native=imported("common_native",gfx_path).NativeGeometry()
    assets_raw,db,extras=assets(repo,u,d)
    models,credits,ideal,added=compile_geometry(u,native,db,extras,groups,cube)
    need(set(added)=={"59443.dat","axl3hole.dat"},"wide-fit part graph changed")
    payload=dict(source="common-foot-4bbccc1", immutableMpdSHA256=MPD[1], immutableReportSHA256=REPORT[1],
                 geometry=native.geometry,models=models,ideal=ideal,credits=credits,states=states,
                 palette=dict(re.findall(r"\bCODE\s+(\d+)\s+VALUE\s+#([a-f0-9]{6})",assets_raw["web/candidate-colors.ldr"],re.I)))
    page=wrap(repo,u,payload,assets_raw)
    with target.open("xb") as fp:fp.write(page)
    return {"status":"HOLD_ISOLATED_COMMON_FOOT_3_POSES","sourceCommit":COMMIT,"mpdSHA256":MPD[1],"reportSHA256":REPORT[1],
            "htmlSHA256":sha(page),"allOriginalParts":1170,"localRenderedParts":1102,"omittedForDisplayOnly":{"wings62462":64,"foot62462":4},
            "steps":states,"signedLicenceGeometryBlocks":len(credits),"attributableLocalWideDependenciesActuallyUsed":added,
            "oldCompatibility":cmp,"physicalAccepted":False,"loadTransferAuthorized":False,"realBrowserVerified":False}


if __name__=="__main__":
    sys.dont_write_bytecode=True
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--repo",type=Path,required=True)
    cli.add_argument("--source",type=Path)
    cli.add_argument("--output",type=Path,required=True)
    a=cli.parse_args()
    try:
        print(json.dumps(build(a.repo,a.source or a.repo/SRC,a.output),ensure_ascii=False,indent=2))
    except (OSError,ValueError,KeyError) as e:
        print("HOLD: "+str(e),file=sys.stderr)
        raise SystemExit(3)
