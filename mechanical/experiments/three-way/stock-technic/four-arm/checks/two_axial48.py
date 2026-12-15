"""Four actual stock heads + OEM stop48 + virtual, disconnected axial nose.

A deliberately unbuilt kinematic comparison. The nose is transformed off
its native connections, not a telescoping Lego assembly. No actuator,
locks, stock guides, torque transfer or grip feedback is inferred.
"""
from functools import lru_cache
from pathlib import Path
import argparse,copy,json,math
import numpy as np
import two_oem_stop48 as E
import two_stock as A
import two_angle_window as Q
import sweep_samples as SAT

V='B51-flush-root'
D=48.8
HALF=np.full(3,28.)
ALLOWED_LAYER=56./6.
PARTIAL=.25
RETREAT=16.
DIR=Path(__file__).resolve().parent
ROOT=E.C
M=E.B.M
CANDIDATE_ONLY='The translating nose is not mechanically connected in this study; all command and grip acceptance gates remain disabled.'

def world_geometry(arm,op,roll):
    return A.candidate_parts(V,arm,op,roll,True)
@lru_cache(maxsize=14)
def oth(arm):
    return world_geometry(arm,0.,0.)

def translate(p,amount):
    cp=p.copy()
    if not amount:return cp
    v=np.array([amount,0.,0.])
    cp['triangles_mm']=p['triangles_mm']+v
    cp['origin_mm']=p['origin_mm']+v
    return cp

def nose(p):
    return p['group']=='stock-front' and p['rotating'] and 'short-backbone' not in p['id']

def pack(p):
    return (p['id'],p['part_id'],p['triangles_mm'])

def matrices(op,roll,retract):
    baseline=world_geometry('R',op,roll)
    shifted=[translate(p,retract) if nose(p) else p for p in baseline]
    return baseline,shifted

def cube_hit(parts,permit_pressure=False):
    seen=[]
    for p in parts:
        if not p['rotating']:continue
        t=p['triangles_mm'];lo,hi=t.min(1),t.max(1)
        i=np.flatnonzero(np.all(lo<HALF,axis=1)&np.all(hi>-HALF,axis=1))
        if not len(i):continue
        scores=SAT.sat(t[i],HALF); qmax=None
        for k in i[scores<1e-8]:
            q=SAT.interior(t[k],HALF)
            if q is None:continue
            if permit_pressure and p['material']=='rubber' and q[0]>ALLOWED_LAYER:continue
            d=float((HALF-np.abs(q)).min())
            if qmax is None or qmax['min_cube_inner_depth_mm']<d:
                qmax=dict(part=p['id'],ldraw=p['part_id'],material=p['material'],triangle=int(k),
                          xyz_native_mm=q.tolist(),min_cube_inner_depth_mm=d)
        if qmax:seen.append(qmax)
    return seen

def new_self(baseline,shifted):
    if all(np.allclose(x['origin_mm'],y['origin_mm'],atol=1.e-8) for x,y in zip(baseline,shifted)):
        return None
    b0={p['id']:p for p in baseline}
    fixed=[pack(p) for p in shifted if not nose(p)]
    # Restrict pairs via true geometric swept broadphase. For each hit compare
    # that exact named pair at the same opening/roll without virtual retreat.
    primitive=[(i,n,t,t.min((0,1)),t.max((0,1))) for i,n,t in fixed]
    sl=np.array([p[3] for p in primitive]);sh=np.array([p[4] for p in primitive])
    for p in shifted:
        if not nose(p):continue
        t=p['triangles_mm']; lo,hi=t.min((0,1)),t.max((0,1))
        for j in np.flatnonzero(np.all(np.minimum(sh,hi)-np.maximum(sl,lo)>1.e-7,axis=1)):
            a,n,y,l,h=primitive[j]
            if np.any(np.minimum(hi,h)-np.maximum(l,lo)<=1.e-7):continue
            r=A.tree.mesh_cross(t,y)
            if r is None:continue
            u=A.tree.mesh_cross(b0[p['id']]['triangles_mm'],b0[a]['triangles_mm'])
            if u is not None:continue
            q,k,m=r
            return dict(parts=[p['id'],a],ldraw=[p['part_id'],n],triangle=[k,m],
                        xyz_native_mm=q.tolist(),classification='new virtual nose vs current carrier intersection at same jaw/roll')
    return None

@lru_cache(None)
def other():
    return dict(partners={a:[pack(p) for p in oth(a)] for a in 'LFB'},
                frame=[(i,n,t) for i,n,t,r in E.fixture(D)])

def frame(label,roll,op,retract,allow):
    base,virtual=matrices(op,roll,retract)
    active=[pack(p) for p in virtual if p['rotating']]
    r={}
    for a,head in other()['partners'].items():
        c=Q.first(active,head)
        if c:r[a]=c
    fix=Q.first(active,other()['frame'])
    cb=cube_hit(virtual,allow)
    mingo=min(p['triangles_mm'][:,:,0].min() for p in virtual if p['rotating'])
    moving_nose=[p['id'] for p in virtual if nose(p)]
    return dict(stage=label,drive={'R_roll_deg':roll,'R_opening_fraction':op,'virtual_R_outward_mm':retract,'tray_drop_mm':D},
                candidate_pressure_on_goal_layer_allowed=allow,R_rotor_outside_x28_plane_mm=float(mingo-28.),
                strict_external=dict(neighbor_heads=r,fixture=fix,cube=cb),new_virtual_own_carrier=new_self(base,virtual),
                translated_component_count=len(moving_nose))

def samples(sign=1):
    angle=90.*sign
    for i in range(6):
        yield 'release_first',angle,PARTIAL*i/5,0.,True
    for u in np.linspace(0.,RETREAT,9):
        yield 'slide_out_virtual_only',angle,PARTIAL,float(u),False
    for q in np.linspace(angle,0.,10):
        yield 'empty_return_at_retreat',float(q),PARTIAL,RETREAT,False
    for u in np.linspace(RETREAT,0.,9):
        yield 'approach_unpowered_comparison',0.,PARTIAL,float(u),False

def has_strict(res,key='strict_external'):
    if key=='new_virtual_own_carrier':return bool(res[key])
    return any(res[key].values())

def snapshot(callback_rows,outdir):
    outdir.mkdir(exist_ok=True,parents=True)
    head_fmt=lambda p: '1 '+str(p['color'])+' '+' '.join(f'{v:.9f}' for v in [*(p['origin_mm']/.4),*p['rotation'].ravel()])+' '+p['part_id']
    raw_fmt=lambda p: '1 '+str(p.color)+' '+' '.join(f'{v:.9f}' for v in [*p.pos,*p.rot.ravel()])+' '+p.name
    # Independent native stationary geometry: original library parts with
    # named stop/short-X BOM deltas, and a moving tray at the new legal stop.
    core=[]
    for p in ROOT.core_parts(0.):
        if E.retired(p.note) or E.B.ROLE[p.note]=='lever' or p.note in E.S.REMOVE:continue
        q=copy.copy(p)
        if E.B.ROLE[q.note]=='moving':q.pos=p.pos+[0.,D/.4,0.]
        if q.note=='x_locator_upper_bar':q.name='32523.dat'
        core.append(q)
    standing=core+E.B.frame_parts()+E.B.pivot_parts()+E.B.lever(D)
    for _,toe,pins,_ in E.changes():standing.extend([toe,*pins])
    for label,(stage,roll,op,rv,_) in callback_rows.items():
        model=[f'0 B51/48.8 raw native stock with virtual geometry stage {label}',
              '0 VIRTUAL NOSE DISCONNECTED. NO VEHICLE OR MOTION AUTHORIZATION. NO HARDWARE CONTROL.',
              '0 Native axes RH with Y down. Cube indicated by formula in accompanying report, not a fabricated LEGO part.',
              f'0 pose: roll={roll}; aperture={op}; virtual_R_outward={rv}; tray=48.8']
        model.extend(raw_fmt(p) for p in standing)
        model.extend(head_fmt(p) for a in 'LFB' for p in oth(a))
        _,m=matrices(op,roll,rv)
        model.extend(head_fmt(p) for p in m)
        (outdir/(label+'.ldr')).write_text('\n'.join(model)+'\n')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('-o','--output',type=Path,required=True)
    p.add_argument('--sign',type=int,choices=[-1,1],default=1)
    p.add_argument('--snapshots',type=Path)
    args=p.parse_args()
    out=dict(scope=__doc__,does_not_authorize_use=CANDIDATE_ONLY,face='R',sign=args.sign,
        physical_arm_models=['B51-flush-root']*4,tray={'mode':'OEM bilateral 32140 first stop', 'nominal_drop_mm':D},
        active_grip_fixture_condition='F and B remain closed at 0 degrees for eligible middle-band reaction; actual clamp and no-slip are NOT proven.',
        staged_notes=[
          'Roll already stopped at final quarter. No release if any motion, dual contact or feed-back uncertain.',
          'Open part of existing jaw aperture only after confirmed support transfer; .25 means mechanical aperture coordinate and is not a PWM.',
          'Only a virtual rigid group of stock nose meshes now translates +X by 16 mm. Current pivots, jaws, fixed actuator and supports do not.',
          'Empty return uses virtual clearance. Stop at first strict crossing or unverified gate; later frames are independent counterfactuals, not an executable control path.'],
        frames=[],first_by_phase={},evidence_type='discrete strict intersections of actual OEM triangle geometry (not complete swept certification)')
    for s in samples(args.sign):
        row=frame(*s)
        out['frames'].append(row)
        dest=out['first_by_phase'].setdefault(s[0],{})
        for key in ('strict_external','new_virtual_own_carrier'):
            if has_strict(row,key) and key not in dest:dest[key]=row
        args.output.write_text(json.dumps(out,indent=2)+'\n')
        print(s[0],s[1:4],list(row['strict_external']['neighbor_heads']),bool(row['strict_external']['fixture']),
              len(row['strict_external']['cube']),bool(row['new_virtual_own_carrier']),flush=True)
    if args.snapshots:
        a=args.sign*90.
        sm={'native-held':('held',a,0.,0.,True),'partial-release':('release',a,.25,0.,True),
            'virtual-retreat8':('slide',a,.25,8.,False),'virtual-park16':('slide',a,.25,16.,False),
            'virtual-return45':('roll',a/2,.25,16.,False),'virtual-return0':('roll',0.,.25,16.,False)}
        snapshot(sm,args.snapshots)

if __name__=='__main__':main()
