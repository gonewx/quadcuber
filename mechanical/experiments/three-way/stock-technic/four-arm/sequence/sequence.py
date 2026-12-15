"""R24 OEM start-to-hard-stop / passive-sequence counterexample. No power."""
from itertools import combinations
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import json,math,sys
import numpy as np
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H.parent/'axial'/'drive'),str(H.parent/'axial')]
import split_drive as SD
from sweep_assembly import mesh_cross
A,C=SD.A,SD.core
X,Y,W=np.eye(3)
CXY=(-32.,-8.); OUTPUT_Y=-24.;R=24.;L=48.
CLOSED=3.811081126882854
for src in sorted((H/'ldraw').glob('*.zip')):
    with ZipFile(src) as z:
        for n in z.namelist():
            k=n.split('/',1)[1]
            if k not in A.C.files or k==src.stem+'.dat':A.C.files[k]=z.read(n).decode('utf-8-sig').splitlines()
def kin(theta):
    u=math.radians(theta)
    P=np.array([CXY[0]+R*math.cos(u),CXY[1]-R*math.sin(u),0.])
    Q=np.array([P[0]+math.sqrt(L*L-(P[1]-OUTPUT_Y)**2),OUTPUT_Y,0.])
    return P,Q,float(Q[0]+8.)
def angle(u):
    lo,hi=45.,140.
    for _ in range(50):
        m=(lo+hi)*.5
        if kin(m)[2]>u:lo=m
        else:hi=m
    return (lo+hi)*.5
def stock(theta):
    P,Q,a=kin(theta); bound=min(32.,max(8.,a)); delta=a-bound
    # Frozen stator snapshots are transformed/copied. No writes to either old experiment.
    rows=[p for p in SD.make(90.) if p['group'] in ('fixed','drive-fixed')]
    for p in list(rows):
        k=p['id']
        if k.startswith('pivot-mount-4mm-spacer-'):
            rows.remove(p);continue
        if k.startswith(('pivot-aft-bearing-rail-','pivot-mount-6536-','pivot-mount-radial-pin-','pivot-mount-tail-retainer-','pivot-mount-8mm-spacer-')):
            p['xyz_mm'][0]+=4.
    rows.extend(p for p in C.core(bound-8.,24) if p['group'] in ('slide','slide-rotate'))
    for p in rows:
        if p['group'] in ('slide','slide-rotate'):p['xyz_mm'][0]+=delta
    def add(n,id,p,rr=np.eye(3),step=6,color=71):
        assert np.allclose(np.asarray(rr).T@rr,np.eye(3)) and np.linalg.det(rr)>.999
        rows.append(dict(part=str(n)+'.dat',id=id,xyz_mm=list(p),rot=np.array(rr).tolist(),group='moving-stage',step=step,color=color))
    add(3708,'common-rotating-hand-crank-shaft',(*CXY,0.),SD.WAX,step=5,color=0)
    add('32123a','pivot-shaft-retainer--1',(*CXY,-46.),step=5)
    q=math.radians(theta)
    hand=np.array([math.cos(q),-math.sin(q),0.])
    add(41677,'outer-manual-crank-handle',(*CXY,46.),SD.line_axes(hand),step=5,color=14)
    add(32062,'outer-manual-crank-hand-pin',np.array([*CXY,52.])+8*hand,SD.WAX,step=5,color=71)
    add(32316,'lower-output-crossbar',(a,OUTPUT_Y,0.),A.TO_W_HOLES_X,color=4)
    for s in (-1,1):
        for y in (OUTPUT_Y,0.):
            add(15100,f'forward-coupler-{s}-{y}',(a+8.,y,s*8.),np.diag([-1.,1.,-1.]),color=0)
        for y in (-16.,-8.):
            add(18654,f'forward-coupler-spacer-{s}-{y}',(a+8.,y,s*8.))
        add(32073,f'forward-tie-5L-{s}',(a+8.,-12.,8.*s),A.R(Y,-X,W),color=0)
        for y in (-30.,6.):
            # Native bore of a half bush is local Z, oriented to +Y.
            add('32123a',f'forward-tie-endcap-{s}-{y}',(a+8.,y,s*8.),A.R(W,X,Y),color=14)
    add(15100,'output-eye-W-fixed-to-lower-crossbar',Q,A.R(X,W,-Y),color=0)
    for s in (-1,1):
        add(32449,f'twin-hand-crank-{s}',(P+[*CXY,0.])/2+[0.,0.,10.*s],SD.line_axes(P-[*CXY,0.]),step=7,color=4)
        add(32524,f'twin-48mm-round-hole-link-{s}',(P+Q)/2+[0.,0.,16.*s],SD.line_axes(Q-P),step=7)
        add(4519,f'twin-crank-end-axle-{s}',P+[0.,0.,14.*s],SD.WAX,step=7,color=0)
        add(3713,f'output-axle-W-8mm-spacer-{s}',Q+[0.,0.,8.*s],step=7)
        add('32123a',f'output-axle-W-collar-{s}',Q+[0.,0.,22.*s],step=7,color=14)
    add(3706,'shared-output-pivot-W',Q,SD.WAX,step=7,color=0)
    return rows
def intentional(a,b):
    old=SD.approved_fit(a,b)
    if old:
        return old
    for s in (-1,1):
        for y in (-24.,0.):
            if f"forward-coupler-{s}-{y}" in (a,b) and (('lower-output-crossbar' if y<0 else 'moving-round-through-hole-crossbar') in (a,b)):
                return 'native snap pin to intended slider seat'
        if f'forward-tie-5L-{s}' in (a,b) and any(k.startswith((f'forward-tie-endcap-{s}-',f'forward-coupler-{s}-',f'forward-coupler-spacer-{s}-')) for k in (a,b)):
            return '24mm vertical spacer tie, intended OEM circular and keeper fits'
    return None
def inspect(theta):
    d={p['id']:p for p in stock(theta)}; tri={k:A.world(p) for k,p in d.items()}
    b={k:(t.reshape(-1,3).min(0),t.reshape(-1,3).max(0)) for k,t in tri.items()}
    hard=[];fits=[]
    for a,c in combinations(d,2):
        if not any(d[k]['group'] in ('moving-stage','slide','slide-rotate','drive-fixed') for k in (a,c)):continue
        loa,hia=b[a];loc,hic=b[c]
        if np.any(np.maximum(loa-hic,loc-hia)>=-1.e-5):continue
        res=mesh_cross(tri[a],tri[c])
        if res is not None:
            jo=intentional(a,c)
            (hard if jo is None else fits).append({'pair':[a,c],'parts':[d[a]['part'],d[c]['part']],
                 'xyz_mm':res[0].round(6).tolist(),'intended':jo})
    return {'theta_deg':theta,'requested_slider_a_mm':kin(theta)[2],'first_hard_contact':hard,'intended':fits}
def slot_checks():
    block=A.C.mesh('41665.dat')*.4
    axle=A.C.mesh('32062.dat')*.4
    # Native slot goes along Z; tongue axis is X and must remain centered in Y.
    # Keep enough round-end margin on both ends; no guide-size fit inferred from open run.
    states=[]
    for name,c,z in [('correct_travel_open',12.,0.),('forbidden_early_close',12.,CLOSED),
                     ('front_held_closed',24.,CLOSED),('forbidden_retract_before_open',23.,1.)]:
        for phase in (0.,45.,90.):
            m=A.M.rot_x(phase)
            # Translate whole gate with its moving carriage; z=0.25 avoids relying on round-end exact tangency.
            u=np.array([0.,0.,c]);move=axle@m.T+u+[0.,0.,.25+z]
            hit=mesh_cross(block+u,move)
            states.append({'pose':name,'sled_x_mm':c,'closure_x_mm':z,'slot_pin_phase_deg':phase,
                        'strict_CAD_slot_axle_cross':None if hit is None else hit[0].round(6).tolist()})
    return {'asset':'41665.dat native straight slot centre span 8mm (does not depend on position c); OEM 32062 follower.',
            'nominal_slot_geometry_mm':dict(native_centre_Z_start=0,native_centre_Z_end=8,sidewall_Y_abs=6.364*.4,axle_outer_radius=2.4,
                nominal_straight_lateral_clearance_per_side=6.364*.4-2.4),
            'logic':'Absence of a physical contact blocker in the slot at both forbidden relative positions is a counterexample to slot-only passive sequencing. Repeatability and fit are not guaranteed.',
            'states':states}
def run():
    first=angle(32.)
    req=angle(32.+CLOSED)
    ss=[inspect(t) for t in (130.,115.,100.,90.,80.,72.,first,first-.25,req,50.)]
    rr=slot_checks()
    vals={'status':'HOLD; direct press link blocked and NO passive sequencing closure',
          'scope':__doc__,'source_parts':{'crank_32449_L':24.,'link_32524_L':48.,'crank_to_output_y_mm':16.},
          'kinematics':{'sector_deg':[50.,130.],'raw_requested_centres_mm':[kin(130)[2],kin(50)[2]],
                        'raw_travel_mm':kin(50)[2]-kin(130)[2],
                        'required_sled_plus_jaw_mm':24.+CLOSED,'raw_margin_mm':kin(50)[2]-kin(130)[2]-24.-CLOSED,
                        'physical_front_stop_theta_deg':first,'theoretical_full_jaw_theta_without_isolation_deg':req,
                        'rear_datum_offset_at130_mm':kin(130.)[2]-8.},
          'move_records':ss,'slot_screen':rr,
          'archive_sources':{p.name:{'sha256':sha256(p.read_bytes()).hexdigest(),
                                    'url':'https://library.ldraw.org/library/official/parts/'+p.name} for p in sorted((H/'ldraw').glob('*.zip'))}}
    (H/'sequence-audit.json').write_text(json.dumps(vals,indent=2)+'\n')
    for k,t in [('retract',130.),('approach',90.),('front-stop',first),('REJECTED-direct-overtravel',req)]:
        C.mpd(stock(t),H/f'R24-{k}.mpd')
    for lbl,c,j in [('early-closure',12.,CLOSED),('retract-with-jaw-closed',23.,1.)]:
        C.mpd([
            dict(part='41665.dat',id='slide-mounted-straight-slot / no fixed interlock',xyz_mm=[0.,0.,c],rot=np.eye(3).tolist(),group='datum',step=1,color=4),
            dict(part='32062.dat',id=f'AXLE in an unsafe pose: sled={c:g}, jaw={j:g}',xyz_mm=[0.,0.,c+.25+j],rot=np.eye(3).tolist(),group='moving',step=2,color=14),
        ],H/f'slot-UNSAFE-{lbl}.mpd')
    for e in ss:print(e['theta_deg'],len(e['first_hard_contact']),[r['pair'] for r in e['first_hard_contact']][:5],flush=True)
    print([(s['pose'],s['strict_CAD_slot_axle_cross']) for s in rr['states']],flush=True)
if __name__=='__main__':run()
