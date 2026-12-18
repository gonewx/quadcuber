#!/usr/bin/env python3
"""Frozen six-state four-wing empty CAD preview. Outputs local HTML only."""
from collections import Counter
from hashlib import sha1, sha256
from html import escape
from importlib.util import spec_from_file_location, module_from_spec
from io import BytesIO
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
STOCK = Path("mechanical/experiments/three-way/stock-technic")
BASE = "dd9887f89cb694b91a218a5c93368be3f4a5aa34"
EXT = "c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f"
MODEL = "OEM-relocated-ring-empty-V-stage.mpd"
NATIVE_SHA = "6bd55b5de19a5f83251ccfc3babcbf990df5fddbd84f628104a1eb1b2d466dcc"
PUBLISHED = "714404071c82ca8d6044971dae78ca88df107ba6"
REPORT_SHA = "859fb19fa8c60c48e35c1aa415dc3f902f58bb893bb4f0130af153c5ce1d957d"
ASSETS = {
    "mechanical/inputs/baseline-machine-899.mpd": "5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56",
    "web/native-presentation.json": "3fcb8bb56b8fed5f9798c9565a6cf3c253a9bc4d8aadee3931c2192fb974f23b",
    "web/vendor/THREE-LICENSE": "4c40a1ef62450b857c3b2aaf294936304cd552d965fbcd9d32d4c5bcf4ba4454",
    "web/candidate-colors.ldr": "30789849f293662e770ae0485bb075473ed693ca6f7e9ec3b43e2bcc4f3ec2b1"
}
PART_OVERRIDES = {
    "23948.dat": "7c8833a4a283f1eeab15ccb16c1f03f33f98bfc5578240a66aac3850329dee28",
    "60483.dat": "e9642b7d24f816f62a37ef798e2a7a21377febec2e857ce0ecc4eceb907ca47c",
    "60483s01.dat": "19502854a4f0a692bdf46cf90f901fbdf443aa96221fe8436965c6bd97d0b803",
    "6538s01.dat": "30b6df05538ec96ff07697f1b32ad6063bcce63a9d9a4d6a3ac16559f6378101",
}
ZIPS = {
    str(STOCK / "four-arm/preload/ldraw/74741-f1.zip"): "fd60305f8fa9c65438cff519c149db86fc1c0e94c8c9479657a326c320445329",
    str(STOCK / "four-arm/preload/ldraw/74741-f2.zip"): "c0a733f2d13f5c35e1abcfbc34ca111b603afbcfd908d44509cb5f16de5a910a",
    str(STOCK / "four-arm/axial/ldraw/55013.zip"): "b159c91089abaaee23b603f8593d5dbc7e1ee56f4a656a739352b5f87d36a13f",
}
COMMON = {
    "native_geometry.py": "c9ab9f4ce817cbdb0764f2897cd194db76a27ccc0d19bbc422a97f72749c85b9",
    "page-markup.template": "1672f58174128cd1199fce02c9e51451cac68aa2bbb483e32baa5c2eb8df7aa4",
    "viewer.css": "5ca4f9364ec333472bf5eb2754f3dba0e48c8aa430befb8bc9c8d219f524869e",
}
SHAPES = {"stationary": 73, "lower": 87, "upper": 87}
ARMS = {
    "R": [1,0,0,0,1,0,0,0,1], "L": [-1,0,0,0,1,0,0,0,-1],
    "F": [0,0,-1,0,1,0,1,0,0], "B": [0,0,1,0,1,0,-1,0,0],
}
STATES = (
    ("zero-all-closed", "全四侧名义闭合", 0., {}),
    ("r-lower-only", "仅 R 下半张开", 13.25, {"R": ("lower",)}),
    ("r-upper-only", "仅 R 上半张开", 13.25, {"R": ("upper",)}),
    ("r-both-halves", "R 上下半都张开", 13.25, {"R": ("lower","upper")}),
    ("both-r-and-l", "R/L 同时名义张开", 13.25, {"R": ("lower","upper"), "L": ("lower","upper")}),
    ("both-r-and-l-mid", "R/L 独立半程对照", 6.625, {"R": ("lower","upper"), "L": ("lower","upper")}),
)
LICENSES = {
    "0 !LICENSE Licensed under CC BY 4.0 : see CAreadme.txt",
    "0 !LICENSE Licensed under CC BY 2.0 and CC BY 4.0 : see CAreadme.txt",
    "0 !LICENSE Redistributable under CCAL version 2.0 : see CAreadme.txt",
}
START = "new-ring-empty-v-stage-"


def sha(b):
    return sha256(b).hexdigest()


def require(ok, error):
    if not ok:
        raise ValueError(error)


def checked(blob, pin, identity):
    require(sha(blob) == pin, "source SHA mismatch: " + str(identity))
    return blob


def git_blob(repo, commit, path, known):
    env = {**os.environ, "GIT_NO_LAZY_FETCH":"1", "GIT_ALLOW_PROTOCOL":"", "GIT_TERMINAL_PROMPT":"0",
           "GIT_OPTIONAL_LOCKS":"0", "GIT_NO_REPLACE_OBJECTS":"1"}
    data = subprocess.run(["git","-C",str(repo),"show",f"{commit}:{path}"],
                          env=env, capture_output=True, timeout=18)
    require(data.returncode == 0, "missing local Git object: " + path)
    return checked(data.stdout, known, str(path))


def key(v):
    return v.strip().replace("\\","/").lower()


def sections(text):
    blocks = {}
    cur = None
    for row in text.splitlines():
        s = row.strip()
        if s.upper().startswith("0 FILE "):
            cur = key(s[7:])
            require(cur not in blocks, "duplicate source block: " + cur)
            blocks[cur] = []
        elif s.upper() == "0 NOFILE":
            cur = None
        elif cur is not None:
            blocks[cur].append(s)
    return blocks


def read_roots(block):
    out = []
    label = None
    for line in block:
        if line.startswith("0 // "):
            require(label is None, "two instance IDs without a placement")
            label = line[5:]
        elif line.startswith("1 "):
            row = line.split(maxsplit=14)
            require(label is not None and len(row)==15, "missing native root ID or transform")
            out.append((label, row[1], [float(x) for x in row[2:14]], key(row[14]), line))
            label = None
        else:
            require(not line.startswith(("2 ","3 ","4 ","5 ")), "non-part shape; nothing can supply a hidden cube")
    require(label is None and len({q[0] for q in out}) == len(out), "missing final or duplicate instance ID")
    return out


def audit_positions(src):
    expected = [START+name+".ldr" for name,*_ in STATES]+["oem-zero-"+r+".ldr" for r in SHAPES]
    require(list(src) == expected, "wrong six ordered source identities")
    groups = {name: read_roots(src["oem-zero-"+name+".ldr"]) for name in SHAPES}
    require({x:len(v) for x,v in groups.items()} == SHAPES, "source group count mismatch")
    require(len(set(root[0] for g in groups.values() for root in g)) == 247, "duplicate shared root identity")
    require(Counter(name for g in groups.values() for n,_,_,name,l in g)["62462.dat"] == 12 and
            all(part[3] != "62462.dat" for g in ("lower","upper") for part in groups[g]),
            "license-hidden roots are not the original twelve stationary ones")
    result=[]
    for name,label,h,schedule in STATES:
        scene = START+name+".ldr"
        rows=read_roots(src[scene])
        require([r[0] for r in rows]==[f"{arm} {role}" for arm in ARMS for role in SHAPES],
                "wing/group order or identity changed")
        moving=0
        spans=[]
        for role,color,m,sub,_ in rows:
            arm, group=role.split()
            active=group in schedule.get(arm,())
            shift=(h/(.4) if group=="lower" else -h/(.4)) if active else 0
            require(m[:3] == [0,shift,0] and m[3:]==ARMS[arm]
                    and sub == "oem-zero-"+group+".ldr" and color == ("14" if active else "71"),
                    "unexpected translation, sign, material or mapping: "+arm+":"+group)
            if active:moving+=len(groups[group])
            spans.append(dict(id=f"{arm}:{group}", partGroup=group, via=arm, tLdu=m[:3], rowMajor=m[3:],
                              color=color, active=active))
        obj=dict(key=scene,label=label,openingEachHalfMm=h,movingCount=moving,sourceRoots=988,visibleRoots=940,groups=spans)
        obj["poseSHA256"]=sha(json.dumps(spans,separators=(",",":"),sort_keys=True).encode())
        result.append(obj)
    return groups,result


def compiled_assets(repo, report):
    raw = {path: git_blob(repo,BASE,path,digest).decode("utf-8-sig") for path,digest in ASSETS.items()}
    db = sections(raw["mechanical/inputs/baseline-machine-899.mpd"])
    for part, digest in PART_OVERRIDES.items():
        txt=git_blob(repo,BASE,"mechanical/parts/"+part,digest).decode().splitlines()
        db[("s/" if part in ("60483s01.dat","6538s01.dat") else "")+part]=txt
    require(report["base_asset_SHA"]==[BASE,EXT] and report["OEM_asset_SHA"]==ZIPS and
            report["missing_gear_mount_live_output_and_stator_base_and_real_pan"] is True,
            "engineering report scope or OEM pins changed")
    for path,digest in ZIPS.items():
        with ZipFile(BytesIO(git_blob(repo,EXT,path,digest))) as z:
            for n in z.namelist():
                if n.endswith(".dat"):
                    db.setdefault(n.split("/",1)[1],z.read(n).decode("utf-8-sig").splitlines())
    return db, raw


def pack(groups, db, geom):
    blocks={}
    credits={}
    def resolve(name):
        n=key(name)
        for q in (n,"p/"+n,"parts/"+n,"s/"+n):
            if q in db:return q
        raise ValueError("missing original stock dependency: "+name)

    def add(name):
        n=resolve(name)
        if n in blocks:return n
        lines=db[n]
        a=[x for x in lines if x.startswith("0 Author:")]
        c=[x for x in lines if x.startswith("0 !LICENSE")]
        require(len(a)==len(c)==1 and c[0] in LICENSES and any(x.startswith("0 !LDRAW_ORG") for x in lines),
                "not an attributable local source: "+n)
        credits[n]=a+c
        blocks[n]=[]
        for line in lines:
            if line.startswith("1 "):
                t=line.split(maxsplit=14)
                line=" ".join(t[:14]+[add(t[14])])
            blocks[n].append(line)
        return n

    direct=[]
    for group,roots in groups.items():
        wrapped=[]
        for _, color, m, name, source in roots:
            if name == "62462.dat":continue
            wrapped.append(" ".join(source.split(maxsplit=14)[:14]+[add(name)]))
        direct.append((group,wrapped))
    require(len(credits)==161 and set(credits).isdisjoint({"62462.dat","2-4ring6.dat","1-4ring6.dat"}),
            "geometry attribution/omission differs from the audited source")
    library=["0 FILE "+n+"\n"+"\n".join(lines) for n,lines in blocks.items()]
    result={}
    for role,roots in direct:
        sub="local-root-"+role+".ldr"
        parent="local-palette-wrapper.ldr"
        native=["0 FILE "+parent+"\n1 9999 0 0 0 1 0 0 0 1 0 0 0 1 "+sub,
                "0 FILE "+sub+"\n"+"\n".join(roots)]
        r=geom.frame(native+library,parent)
        require(r["instances"]==len(roots),"native mesh compilation root count changed")
        result[role]=r
    return result,sorted(credits.items())


def page(repo, data, raw):
    common=repo/STOCK/"native-viewer/local-action-source/source/common"
    def asset(name):
        return checked((common/name).read_bytes(),COMMON[name],name).decode()
    html=asset("page-markup.template")
    css=asset("viewer.css")+"""
#view{height:clamp(300px,65vh,760px)} #view canvas{width:100%;height:100%;display:block;touch-action:none}
#native-stages ol{padding-left:1.3rem} #native-stages li{margin:.3rem 0} #credits{max-height:16rem;overflow:auto}
"""
    start=html.index('<div id="families"')
    end=html.index('<details class="notices">',start)
    opts="".join(f'<option value="{escape(f["key"])}">{i+1}. {escape(f["label"])}</option>' for i,f in enumerate(data["frames"]))
    html=html[:start]+f"""
<div class="workspace">
<section class="viewport" aria-labelledby="model-title">
<div class="stage-head"><div><h2 id="model-title">四侧环座和夹臂 · 无方</h2><span id="pose-line"></span></div><span class="hold" id="status-badge">HOLD · 不带方、不执行整机</span></div>
<div id="view" aria-label="无方四侧夹臂：拖动旋转，滚轮或双指缩放" tabindex="0"></div>
<p class="omission-note" role="note">MPD 每态 988 件；本机显示 940 件。48 个 62462 只因历史几何许可未闭而不显示；并未从源模型或碰撞审计删除，不能照缺件搭建。</p>
<div class="navtool"><button id="reset-view" disabled>视角复位</button></div>
<p class="render" id="render-status" role="status" aria-live="polite">HOLD · 等待本地 WebGL。</p>
</section>
<aside class="review" id="native-stages" aria-label="六个按原序独立样点">
<div class="select"><label for="state">原生样点</label><select id="state" disabled>{opts}</select></div>
<div class="pose-controls"><button id="prev" disabled>上一样点</button><span id="pose-counter">1 / 6</span><button id="next" disabled>下一样点</button></div>
<p>黄＝当前离开零位的夹臂半组；灰＝该站不动。橙＝接触件，蓝＝原定子下环。F/B 永不动，四个转子均 0°。</p>
<p>末项是 6.625 mm 半程对照，不是上一站的自动下一动作。各样点不插值、不自动播放。</p>
<p>为独立空载局部：无统一底架、真实驱动、承托/进料或魔方。未核物理间隙与驱动负载。</p>
<fieldset id="unverified-actions" disabled><legend>未验证 · 不能操作</legend>
<button type="button" disabled>带方夹持／接管</button><button type="button" disabled>旋转任一转子／转层</button><button type="button" disabled>整机运行／复原</button></fieldset>
<p><code>{data['mpdSHA256']}</code></p></aside></div>
"""+html[end:]
    html=html.replace("原厂R8裸台架五站","四臂移环六态 · 空载").replace("R8 裸台架五站","四臂移环：空载开合六态")
    html=html.replace("端位与原厂网格 · 可分发审阅候选","同版原厂局部 · 仅本机生成")
    html=re.sub(r'<p>按相机或取证姿态.*?</p>',"<p>依原 MPD 六态顺序，只查看实际数字形状与固定/随动关系。未接真实驱动。没有沿用旧十件薄夹头页面。</p>",html,count=1)
    html=re.sub(r'<p>LDraw 原生.*?</p>',"<p>几何仅由本机冻结 Git 对象生成。历史 11478 作者及 CCAL 2.0 原注保留；这不是对外发放网格。未展示 62462 的派生半环不入载荷。Three 原许可见下。</p><ol id=\"credits\"></ol>",html,count=1)
    inline=json.loads(raw["web/native-presentation.json"])["library"]+"\n"+(HERE/"preview.js").read_text()
    inline=re.sub(r"</script", lambda _: r"<\/script",inline,flags=re.I)
    serial=json.dumps(data,separators=(",",":"),ensure_ascii=False,allow_nan=False).replace("<","\\u003c")
    for name,v in dict(CSS=css,SCRIPT=inline,PAYLOAD=serial,LICENSE=escape(raw["web/vendor/THREE-LICENSE"])).items():
        require(html.count("{{"+name+"}}")==1,"legacy template marker changed")
        html=html.replace("{{"+name+"}}",v)
    return html.encode()


def build(repo,assembly,output):
    s=checked((assembly/MODEL).read_bytes(),NATIVE_SHA,MODEL)
    report_raw=checked((assembly/"report.json").read_bytes(),REPORT_SHA,"report.json")
    for b,blob in ((s,"e0046ed3e49960eef7f92fa24374c7f7454f5c83"),(report_raw,"d389f1a86d929a3e773c1e0b8c8ed643e56e9fc9")):
        require(sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==blob,"published MPD/report object mismatch")
    report=json.loads(report_raw)
    groups,frames=audit_positions(sections(s.decode()))
    common=repo/STOCK/"native-viewer/local-action-source/source/common/native_geometry.py"
    for name,pin in COMMON.items():
        checked((common.parent/name).read_bytes(),pin,name)
    spec=spec_from_file_location("known_native_geometry",common)
    mod=module_from_spec(spec)
    spec.loader.exec_module(mod)
    geom=mod.NativeGeometry()
    assets,raw=compiled_assets(repo,report)
    native,credits=pack(groups,assets,geom)
    data=dict(mpdSHA256=NATIVE_SHA, reportSHA256=REPORT_SHA, source="original-zero-ring-empty",
              geometry=geom.geometry, native=native, frames=frames, credits=credits, omitted={"62462.dat":48},
              allFourRotorsZero=True,noCube=True, noMechanismCommand=True,
              palette=dict(re.findall(r"\bCODE\s+(\d+)\s+VALUE\s+#([a-f0-9]{6})",raw["web/candidate-colors.ldr"],re.I)))
    blob=page(repo,data,raw)
    with output.open("xb") as fp:
        fp.write(blob)
    return dict(status="HOLD_STOCK_EMPTY_FOUR_WINGS",sourceMPD=NATIVE_SHA,sourceReport=REPORT_SHA,
                sourceGitCommit=PUBLISHED,htmlSHA256=sha(blob),roles={role:len(g) for role,g in groups.items()}, assetCount=len(credits),
                perPose=[{k:f[k] for k in ("key","sourceRoots","visibleRoots","movingCount","openingEachHalfMm","poseSHA256")} for f in frames],
                hiddenDisplayOnly=data["omitted"],browserVerified=False,mechanicalAcceptance=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",required=True,type=Path)
    p.add_argument("--assembly",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    try:
        print(json.dumps(build(a.repo,a.assembly,a.output),ensure_ascii=False,indent=2))
    except (OSError,ValueError,KeyError,subprocess.TimeoutExpired) as e:
        print("HOLD: "+str(e),file=sys.stderr)
        return 3
    return 0


if __name__=="__main__":
    sys.dont_write_bytecode=True
    raise SystemExit(main())
