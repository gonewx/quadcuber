"""R3 R-only real foot route: use the vertical base X104/Y stack and outward W leg.

  Existing cross posts and short lever are kept. The native 6536 round bolt
  axis points *away* from the original crossed X96/W48 vertical post.
"""
from pathlib import Path
from collections import Counter
import argparse,json
import numpy as np
import r2_foot as R2
F,N,W=R2.F,R2.N,R2.W
HERE=Path(__file__).resolve().parent
YAX=np.array([[0.,-1,0],[1.,0,0],[0,0,1.]])
R_OUT=YAX.T
XBEAM_WHOLES=N.T.TO_X_HOLES_Z

def build():
    pp=[q for q in R2.build() if not q['id'].startswith(('R2-lower-P','R2-lap-P','R2-host-P'))]
    def put(id,n,v,r=np.eye(3),st=2,c=71):
        pp.append(dict(id=id,part=n+'.dat',xyz_mm=list(v),rot=np.asarray(r).tolist(),group='R3-foot',color=c,step=st))
    put('R3-P-9L-outer-leg','40490',[112.,64.,56.],F.BEAM_Y_HOLES_Z)
    for y in (32,48):
        for z in (62.,66.):
            put(f'R3-P-4L-lap-bridge-{y}-{z:g}','32449',[100.,y,z],XBEAM_WHOLES)
        put(f'R3-P-lap-top-4L-{y}','3705',[88.,y,56.],F.AXIS_Z,c=0)
        put(f'R3-P-lap-top-support-{y}','3713',[88.,y,56.])
        for z in (42,70):
            put(f'R3-P-lap-top-end-{y}-{z}','32123a',[88.,y,z])
        put(f'R3-P-lap-lower-3L-{y}','4519',[112.,y,60.],F.AXIS_Z,c=0)
        for z in (50,70):
            put(f'R3-P-lap-lower-end-{y}-{z}','32123a',[112.,y,z])
    put('R3-P-vertical-8L-through-original-stack','3707',[104.,104.,48.],YAX,c=0,st=3)
    for y,n,r in ((74,'32123a',np.eye(3)),(88,'3713',np.eye(3)),(104,'3713',np.eye(3)),(134,'32123a',np.eye(3))):
        # Bush Z axis maps to vertical Y. Keep lips and original profiles.
        put(f'R3-P-stack-spacing-{y}',n,[104.,y,48.],np.array([[1.,0,0],[0,0,1],[0,-1.,0]]),st=3)
    for y in (80,96):
        put(f'R3-P-base-output-6536-{y}','6536',[104.,y,48.],R_OUT,st=3)
        put(f'R3-P-base-round-W-pin-{y}','2780',[112.,y,52.],F.AXIS_Z,c=0,st=4)
    return pp

def mate(a,b):
    old=R2.mates(a,b)
    if old:return old
    ids={a.split(':')[-1].strip(),b.split(':')[-1].strip()}
    short=lambda p:any(x.startswith(p) for x in ids)
    if 'R3-P-vertical-8L-through-original-stack' in ids and (
        short('R3-P-stack-spacing-') or short('R3-P-base-output-6536-') or
        bool(ids & {'R5 frame B32','R5 frame B56','R5 frame B78'})):
        return 'original X104/W48 Y-aligned layer stack and genuine axis locating bushes or keyed carrier'
    if short('R3-P-base-round-W-pin-') and (short('R3-P-base-output-6536-') or 'R3-P-9L-outer-leg' in ids):
        return 'OEM snap through actual W-directed round join'
    if short('R3-P-lap-top-4L-') and (short('R3-P-lap-top-support-') or short('R3-P-lap-top-end-') or short('R3-P-4L-lap-bridge-') or 'R-foot-top-P' in ids):
        return 'original two cross-end layers and real bridge spacer'
    if short('R3-P-lap-lower-3L-') and (short('R3-P-lap-lower-end-') or short('R3-P-4L-lap-bridge-') or 'R3-P-9L-outer-leg' in ids):
        return 'original short shaft, true stepped link ends and locating collars'
    return None
def contacts(A,B):
    return [dict(**h,reason=mate(*h['pair'])) for h in W.scoped_pairs(A,B) if h['pair'][0]!=h['pair'][1]]
def holes():
    rs=[x for x in R2.holes() if x['group'] not in ('positive stepped lap','positive unused host holes')]
    own=build()
    platform={p.note:p for p in W.E.B.frame_parts()}
    parts={q['id']:(q['part'],np.array(q['xyz_mm']),np.array(q['rot'])) for q in own}
    for id in ('R5 frame B32','R5 frame B56','R5 frame B78'):
        r=platform[id];parts[id]=(r.name,r.pos*.4,r.rot)
    def add(id,xyz,ax,group):
        n,p,r=parts[id]; v=np.eye(3)[ax]
        round_ok=any(np.allclose(r@c+p,xyz) and abs(abs((r@a)@v)-1)<1.e-7 for c,a in W.S.holes(n))
        cross_ok=False
        for line in N.C.files[n]:
            q=line.split()
            if not q or q[0]!='1' or q[-1]!='axlehol4.dat':
                continue
            o=np.array(q[2:5],float)
            m=np.array(q[5:14],float).reshape(3,3)
            c=.4*(o+m@np.array([0.,.5,0.]))
            d=m[:,1]/np.linalg.norm(m[:,1])
            cross_ok|=bool(np.allclose(r@c+p,xyz) and abs(abs((r@d)@v)-1)<1.e-7)
        rs.append(dict(group=group,part=id,center=xyz,native_round_W_bore=round_ok or cross_ok,
            native_hole_kind='round bore' if round_ok else 'molded cross bore' if cross_ok else 'unverified',
            axis='Y' if ax==1 else 'W'))
    for id,y in [('R5 frame B32',112.),('R5 frame B78',120.),('R5 frame B56',128.)]:
        add(id,[104.,y,48.],1,'real original vertical Y bearing')
    for y in (80,96):
        add(f'R3-P-base-output-6536-{y}',[112.,y,48.],2,'positive W brace away from old post')
        add('R3-P-9L-outer-leg',[112.,y,56.],2,'positive W brace away from old post')
    for y in (32,48):
        add('R-foot-top-P',[88.,y,48.],2,'24mm positive lap')
        add('R3-P-9L-outer-leg',[112.,y,56.],2,'24mm positive lap')
        for z in (62.,66.):
            for u in (88.,112.):
                add(f'R3-P-4L-lap-bridge-{y}-{z:g}',[u,y,z],2,'24mm positive lap')
    return rs
def run(out):
    p=build(); feet=F.hardware(p)
    internal=contacts(feet,feet)
    fixed={d:contacts(feet,R2.platform(d)) for d in (0.,24.4,48.8)}
    other={a:contacts(feet,F.model_r(16.,0.,True,a)) for a in 'LFB'}
    poses=[]
    seen=set()
    for s,phi,dock in [(16.,0.,True),(16.,90.,True),(0.,90.,False)]:
        own=contacts(feet,F.model_r(s,phi,dock))
        for d in (0.,24.4,48.8):
            z=own+fixed[d]+sum(other.values(),[])+internal
            new=[]
            for x in z:
                ids=tuple(sorted(x['pair']))
                if ids not in seen:
                    seen.add(ids);new.append(x)
            bad=[h for h in z if not h['reason']]
            poses.append(dict(s=s,phi_deg=phi,tray_drop_mm=d,new_unique_pairs=new,non_mating_strict=bad))
            print(s,phi,d,[(x['pair'],x['point_native_mm']) for x in bad],flush=True)
    g=dict(release=False,model='R3 right wing native foot hypothesis: existing four-wing vertical base anchoring not expanded to L/F/B.',
        source_13L_zip=F.BRIDGE_ASSET_SHA,positives_fixture_holes=[(104,112,48),(104,120,48),(104,128,48)],
        original_short_pins_replaced_on_negative_side_only=sorted(R2.REMOVE),native_bore_checks=holes(),poses=poses,
        parts=p,BOM=dict(Counter(x['part'] for x in p)),capacity='No measured beam stiffness, assembly or turn capacity.')
    t=out.with_suffix('.tmp');t.write_text(json.dumps(g,indent=2,ensure_ascii=False)+'\n');t.replace(out)
    N.CORE.mpd(p,HERE/'models'/'S1-R3-native-foot.mpd')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=HERE/'models'/'S1-R3-mount-audit.json')
    a=p.parse_args();run(a.out)
