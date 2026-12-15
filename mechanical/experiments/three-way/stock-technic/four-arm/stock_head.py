"""Unmodified LEGO stock tip studies; C v4 head and MIT? no release asserted.

A follows repository R6 geometry. B moves no custom shape: nominal official
45590 flexible two-hole link with bores along the local finger. This module
does not command a motor, authorize power, or claim grip-force validation.
"""
from __future__ import annotations
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import argparse
import json
import math
import os
from pathlib import Path
import sys
import subprocess
from urllib.error import HTTPError
from urllib.request import urlopen
import numpy as np

HERE=Path(__file__).resolve().parent
BASE=Path(os.environ.get('QC_STOCK_BASE','/tmp/qc-stock-base'))
sys.path.insert(0,str(BASE/'mechanical'))
import candidate as C
M=C.m
VARIANTS=('A-wheel','B-dogbone')
NATIVE_BASE='dd9887f89cb694b91a218a5c93368be3f4a5aa34'
R6='cfc3f5f7e455d58954c985870f76935af0cd0f7f'
VIEW=np.diag([1.,-1.,-1.])
I=np.eye(3)
OPEN_STROKE_MM=M.OPEN_S*.4
FORK_NOTES=frozenset(('压头支承薄梁','薄梁固定轴','薄梁固定轴限位','薄梁固定挡套销',
                     '轮毂贯穿轴','轮毂','橡胶胎'))
TOP_ASSETS=('10197.dat','59895.dat','32039.dat','45590.dat')
RUBBER=frozenset(('59895.dat','45590.dat'))
RELEASE=False

def asset_key(n):
    return n.strip().lower().replace(chr(92),'/')

def path_for(name):
    return HERE/'ldraw'/name

def targets(n):
    root='https://library.ldraw.org/library/official/'
    if n in TOP_ASSETS or n.startswith('s/'):
        return (root+'parts/'+n,root+'p/'+n)
    if '/' in n:return (root+'p/'+n,root+'parts/'+n)
    return (root+'p/'+n,root+'parts/'+n)

def fetch_assets():
    loaded={}
    def get(n,url=None):
        n=asset_key(n)
        if n in C.files and n not in TOP_ASSETS:return
        if n in loaded:return
        p=path_for(n)
        if p.exists():
            data=p.read_bytes()
            url=targets(n)[0]
        else:
            for u in targets(n):
                c=subprocess.run(['curl','-fsSL','--max-time','15',u],capture_output=True)
                if c.returncode==0 and c.stdout.startswith(b'0 '):
                    data=c.stdout;url=u;break
            else:raise RuntimeError('Official LDraw asset unavailable: '+n+' from '+repr(targets(n)))
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(data)
        lines=data.decode('utf-8-sig').splitlines()
        loaded[n]={'source':url,'sha256':sha256(data).hexdigest(),'title':lines[0]}
        for line in lines:
            x=line.split()
            if x and x[0]=='1':get(' '.join(x[14:]))
    for n in TOP_ASSETS:get(n)
    (HERE/'asset-sources.json').write_text(json.dumps(loaded,indent=2,ensure_ascii=False)+'\n')
    return loaded

@lru_cache(None)
def load_assets():
    p=HERE/'asset-sources.json'
    if not p.is_file():raise RuntimeError("Run python -B stock_head.py --fetch before building models")
    sources=json.loads(p.read_text())
    for n,row in sources.items():
        data=path_for(n).read_bytes()
        if sha256(data).hexdigest()!=row['sha256']:raise RuntimeError('Asset fingerprint differs: '+n)
        C.files[n]=data.decode('utf-8-sig').splitlines()
    return sources

def _skin(variant,shaft_stroke_ua,roll_deg):
    load_assets()
    if variant not in VARIANTS:raise ValueError(variant)
    rr=M.rot_x(roll_deg)
    sh=np.array([M.MODULE_DX,0.,0.])
    beta=M.jaw_beta(shaft_stroke_ua)
    rows=[]
    for sign in (1,-1):
        pivot=np.array([M.PIVOT_X,M.JAW_Y*sign,0.])
        b=M.rot_z(beta*sign)
        x,y,z=b.T  # columns of b in LDraw world
        local=b@np.diag([1.,sign,sign])  # variant B local v points away from cube
        beam=b@M.BEAM_X_HOLES_Z
        axle_w=b@M.ALONG_Z
        sleeve_w=b@M.BUSH_Z
        def push(n,col,u,w,rot,tag,v=0.,specific=None):
            d=b@np.array([u*2.5,v*2.5,w*2.5]) if specific is None else specific
            p=M.Part(n,col,rr@(pivot+d)+sh,rr@rot,0,tag)
            p.head=True
            rows.append(p)
        for s in (-1,1):
            push('32449.dat',4,20.,6.*s,beam,'fork cheek')
        push('32062.dat',0,8.,0.,axle_w,'2L rear axle through both last-hole supports')
        push('4519.dat',0,24.,0.,axle_w,'3L front cheek/jaw link')
        for s in (-1,1):
            push('32123a.dat',71,24.,10.*s,sleeve_w,'shaft end half bush')
        if variant=='A-wheel':
            Rw=np.stack([y,z,x],axis=1)
            Rh=np.stack([np.cross(-x,z),-x,z],axis=1)
            push('10197.dat',0,32.,0.,Rh,'native keyed mount, one axle installed into thin fork X-hole')
            push('32123a.dat',71,38.,0.,Rw,'2nd axis spacer against shoulder')
            push('32123a.dat',71,42.,0.,Rw,'keyed wheel core')
            push('59895.dat',0,42.,0.,Rw,'native tire over half-bush; fit may slip and pop off')
        else:
            connector=local@np.array([[0,0,1],[0,-1,0],[1,0,0]]) # native X->w, native Z->u, cross hole X at z=-8 mm
            pad=local@np.array([[0,0,1],[-1,0,0],[0,-1,0]]) # second native bore at x8 projects to v=-8
            bush_u=local@np.array([[0,0,1],[1,0,0],[0,1,0]])
            # To keep both thin cheek anchors and the cross-keyed hub, the
            # 3L outer anchor doubles as the second support using the outermost holes.
            # The original through-attach at u=24 stays; hold the transverse cross
            # by a 3L axle and retained caps if necessary as a second buildable option.
            # Variant B uses a physically keyed transverse 3L plus two cap bushes,
            # and therefore has three more instances than A.
            push('32039.dat',0,40.,0.,connector,'two cross bores; transverse at u=32, blind axial socket opens at u=40')
            push('4519.dat',0,32.,0.,axle_w,'3L axle across both fork end holes and elbow socket')
            for s in (-1,1):
                push('32123a.dat',71,32.,10.*s,sleeve_w,'elbow cross-axle end stop by reduced half bush')
            push('32062.dat',0,44.,0.,local,'2L axle seats at u=36..40, pad u=40..48, cap u=48..52')
            push('45590.dat',0,44.,0.,pad,'keyed upper eye; lower elastomer eye contacts, controlled shear must be measured')
            push('32123a.dat',71,50.,0.,bush_u,'upper eye axial end half bush, away from cube contact plane')
    return rows

@lru_cache(maxsize=1)
def B_closed():
    # Nominal CAD closes to shallow geometric contact by changing the mechanism
    # endpoint, not by telling the user to tighten the old 3.84° endpoint.
    def g(theta):
        s=M.cross_x_for_beta(math.radians(theta))-M.CROSS_CLOSED_X
        sol=next(p for p in _skin('B-dogbone',s,0.) if p.name=='45590.dat')
        q=C.world(sol).reshape(-1,3)
        keep=(q[:,0]>=-28.)&(q[:,0]<=-56./6.)&(abs(q[:,2])<=9.33333334)
        return float(q[keep,1].min())-28.+.30
    lo,hi=6.,16.
    if not g(lo)<0<g(hi):raise RuntimeError('This stock geometry does not cross the target pressure plane')
    for _ in range(30):
        mid=(lo+hi)/2
        if g(mid)>0:hi=mid
        else:lo=mid
    return (lo+hi)/2

def closed_angle(variant):
    if variant=='A-wheel':return math.degrees(M.CLAMP_BETA)
    if variant=='B-dogbone':return B_closed()
    raise ValueError(variant)

def _nominal_stroke(variant,opening_fraction):
    f=float(opening_fraction)
    if not 0<=f<=1:raise ValueError('opening fraction outside [0,1]')
    s0=M.cross_x_for_beta(math.radians(closed_angle(variant)))-M.CROSS_CLOSED_X
    return max(0.,s0)+(M.OPEN_S-max(0.,s0))*f

def parts(variant,arm='L',opening_fraction=0.,roll_deg=0.,coord='ldraw',include_fixed=False):
    load_assets()
    arm=arm.upper(); yaw=M.ARM_ROT[arm]
    if coord=='ldraw':basis=I
    elif coord=='viewer':basis=VIEW
    else:raise ValueError('unknown coordinates')
    s=_nominal_stroke(variant,opening_fraction);a=float(roll_deg)
    if not np.isfinite(a):raise ValueError('nonfinite roll')
    whole=C.module(s,a); kept=[(f'{arm}-{i:03}',p,'frozen-native') for i,p in enumerate(whole,1) if p.note not in FORK_NOTES]
    front=[(f'{arm}-{variant}-{i:02}',p,'stock-front') for i,p in enumerate(_skin(variant,s,a),1)]
    rows=[]
    for id,p,group in kept+front:
        if not include_fixed and not p.head:continue
        r=basis@yaw@p.rot;t=basis@yaw@(p.pos*.4)
        rows.append(dict(id=id,part_id=p.name,arm=arm,group=group,material='rubber' if p.name in RUBBER else 'hard',
                         rotating=bool(p.head),note=p.note,color=p.color,origin_mm=t,rotation=r,
                         triangles_mm=C.mesh(p.name)*.4@r.T+t))
    return rows

def poly_clip(poly,axis,limit,sign):
    out=[]
    if not len(poly):return out
    p=poly[-1];a=sign*(p[axis]-limit)
    for q in poly:
        b=sign*(q[axis]-limit)
        if (a<=1.e-9)!=(b<=1.e-9):
            out.append(p+(q-p)*a/(a-b))
        if b<=1.e-9:out.append(q)
        p,a=q,b
    return out

def pad_contact(variant,opening_fraction=0.):
    result=[]
    for z in parts(variant,opening_fraction=opening_fraction):
        if z['material']!='rubber':continue
        tri=z['triangles_mm']; sign=1 if tri[...,1].mean()>0 else -1
        witness=[]
        for t in tri[(tri[...,0].max(axis=1)>=-28)&(tri[...,0].min(axis=1)<=-56./6.)]:
            poly=list(t)
            for a,o,q in [(0,-28,-1),(0,-56./6.,1),(2,-56./6.,-1),(2,56./6.,1)]:
                poly=poly_clip(poly,a,o,q)
            witness.extend(poly)
        p=min(witness,key=lambda x:float(sign*x[1]))
        result.append(dict(instance_id=z['id'],part_id=z['part_id'],gap_mm=float(sign*p[1]-28.),
                           pressure_face_sign=sign,witness_mm=p.tolist(),scope='static ideal cube and straight hardwalled nominal pad mesh'))
    return result

def mpd(path,variant,opening_fraction=0.,roll_deg=0.):
    rows=parts(variant,opening_fraction=opening_fraction,roll_deg=roll_deg,include_fixed=True)
    line=lambda p:'1 '+str(p['color'])+' '+' '.join(f'{v:.10g}' for v in np.r_[p['origin_mm']/.4,p['rotation'].ravel()])+' '+p['part_id']
    assets=json.loads((BASE/'mechanical/inputs/asset-order.json').read_text())
    assets+=list(load_assets())
    assets=list(dict.fromkeys(assets))
    lines=[f'0 FILE {variant}.ldr','0 LEGO stock tip CAD only - NOT verified on a physical machine']
    lines.extend(line(p) for p in rows)
    for k in assets:lines+=['0 FILE '+k,*C.files[k]]
    path.write_text('\n'.join(lines)+'\n')

def write(out):
    out.mkdir(parents=True,exist_ok=True)
    obj={}
    for v in VARIANTS:
        r=parts(v,include_fixed=True);front=[p for p in r if p['group']=='stock-front']
        obj[v]={'closed_angle_deg':closed_angle(v),'open_angle_deg':math.degrees(M.OPEN_BETA),
                'closed_stroke_mm_from_old_actuator_start':_nominal_stroke(v,0.)*.4,
                'open_stroke_mm_from_old_actuator_start':OPEN_STROKE_MM,
                'one_armed_model_total_instances':len(r),
                'tip_parts_per_arm':dict(sorted(Counter(x['part_id'] for x in front).items())),
                'retention':'A has keyed hub and a stock spacer but tire slip and axial half-bush retention remain tests; B has keyed upper eye and axial half-bush, shear of lower eye and blind axle retention remain tests.',
                'nominal_local_contact':pad_contact(v), 'physical_release':False}
        for tag,f,ang in [('clamped',0,0),('opened',1,0),('roll45',0,45),('roll90',0,90),('roll180',0,180)]:
            mpd(out/f'{v}-{tag}.mpd',v,f,ang)
    report={'model_scope':'single arm/nominal stock geometry. Evidence of local dimensions and fit only.',
            'base':NATIVE_BASE,'historical_benchmark':R6,'source_ldraw_url':'https://library.ldraw.org/',
            'assets':load_assets(),'variants':obj,'no_printing_drilling_glue_or_custom_material':True}
    (out/'stock-head-model.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print(json.dumps(obj,ensure_ascii=False,indent=2))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--fetch',action='store_true')
    ap.add_argument('--out',type=Path)
    a=ap.parse_args()
    if a.fetch:fetch_assets()
    if a.out is not None:write(a.out)
