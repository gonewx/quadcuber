"""R8 donor only: original dual-axle front with true 41677, 6536 and 45590.
No final actuator or mechanically held pad angle; samples are unpowered
geometry. The W24/S1 and R6 (double-occupied axle) designs are excluded.
"""
from pathlib import Path
from functools import lru_cache
from itertools import product, combinations
import argparse,hashlib,importlib.util,json,sys
import numpy as np

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent
# Prior stage sources are read-only. Geometry is regenerated from fixed input;
# same branch is supplied by --stock-sources, not from an old W24 script.
REPRO=PARENT/'R8-frozen'
sys.path.insert(0,str(PARENT))
if REPRO.is_dir():sys.path.insert(0,str(REPRO))
import twin_stock_8184_install as S
import twin_8184_dual_pilot as P
import twin_8184_two_real_base_axes_r4 as R4
import twin_8184_two_real_base_axes_r5 as R5
import twin_8184_two_real_base_axes_r6 as R6
import twin_8184_r8_single_through_axis as R8
def runtime_twin(src):
    ref=src/'axial'/'coordinator-twin-axial-port.py'
    spec=importlib.util.spec_from_file_location('twin_axial_source_r8',ref)
    result=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

U=np.array([1.,0.,0.]); V=np.array([0.,1.,0.]); W=np.array([0.,0.,1.])
I=np.eye(3)
RX180=np.diag([1.,-1.,-1.])
W_AX=np.array([[0.,0.,-1.],[0.,1.,0.],[1.,0.,0.]])
CUBE=np.array([104.,0.,0.])

def wing_rotation(degrees):
    return S.rot(degrees,0.,0.)
def by_id(rows):
    return {p['id']:p for p in rows}
def rz(degrees):
    return S.rot(0.,0.,degrees)
def leaf(id,n,origin,R,col=4):
    return dict(id=id,part=n+'.dat',xyz_mm=np.asarray(origin).tolist(),rot=np.asarray(R).tolist(),
                color=col,group='R8 independent front trial',step=20)
def additions(s,phi,beta=54.,kind='full'):
    a=16.+float(s);r=wing_rotation(phi)
    out=[]
    def m(id,n,p,b=I,co=4):
        out.append(leaf(id,n,r@p,r@b,co))
    for sym,side in [(1.,'P'),(-1.,'N')]:
        d=sym*W;Q=np.column_stack((np.cross(U,d),U,d))
        m('41677-front-'+side,'41677',[a+30.,8.*sym,0.],Q,14)
        if kind=='plate':continue
        m('front-6536-'+side,'6536',[a+36.,8.*sym,8.*sym],I if sym>0 else RX180,71)
        m('front-axial-2L-32062-'+side,'32062',[a+32.,8.*sym,8.*sym],I,0)
        if kind=='socket':continue
        m('rubber-eye-cross-2L-32062-'+side,'32062',[a+36.,16.*sym,4.*sym],W_AX,0)
        m('actual-45590-contact-'+side,'45590',[a+36.,16.*sym,0.],rz(beta*sym),0)
    return out

class Fit:
    def __init__(self,base,stocks):
        self.H,self.F,self.L,J=S.source(base,stocks)
        self.parts=P.asset(self.H)
        self.J=J;J.assets()
        self.t=runtime_twin(stocks)
        raw=(stocks/Path(S.PATH).relative_to(S.STOCK)).read_bytes()
        self.blob=hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
        assert self.blob==P.BLOB
        self.base=S.pose(raw,self.H)
        self.boot=R6.lower_brace(self.F)
    @lru_cache(None)
    def basepose(self,s,phi):
        d=s==16.
        m,stocks=R5.shortened(self.H,self.t.rows(s,phi,d,True))
        m,n=R8.adapt(m,self.boot)
        return m,n
    def points(self,t):
        return P.pack(t,self.H)
    def body(self,s,phi,beta,kind):
        m,n=self.basepose(s,phi)
        old=[x for x in m if not x['id'].startswith('twin-collar-')]
        current=additions(s,phi,beta,kind)
        return old,n,current
    def native_hole(self,part,key,coords):
        p=part['part']
        M=np.asarray(part['rot']);o=np.asarray(part['xyz_mm'])
        listed=[]
        for ln in self.H.N.C.files[p]:
            a=ln.split()
            if not a or a[0]!='1':continue
            if a[-1] not in ('axlehol4.dat','axlehole.dat','bush0.dat'): continue
            r=np.asarray(a[5:14],float).reshape(3,3); b=np.asarray(a[2:5],float)
            column=2 if a[-1]=='bush0.dat' else 1
            pos=.4*(b if column==2 else b+r[:,1]*.5);axis=r[:,column]/np.linalg.norm(r[:,column]); c=M@pos+o
            if np.linalg.norm(np.cross(c-coords[0],coords[1]))<=1.e-5 and abs((M@axis)@coords[1])>1.-1.e-6:
                listed.append(dict(local_native_primitive=ln,centre=c.tolist(),part=part['id']))
        return listed
    def engagement(self,beta,s):
        m,_,k=self.body(s,0.,beta,'full'); d=by_id(m+k);ans=[]
        for e,sym in [('P',1.),('N',-1.)]:
            x=by_id(k)
            plate=x['41677-front-'+e]; block=x['front-6536-'+e]; rubber=x['actual-45590-contact-'+e]
            root1=self.native_hole(plate,0,([16+s+30.,8*sym,0.],U))
            root2=self.native_hole(plate,1,([16+s+30.,8*sym,8*sym],U))
            socket=self.native_hole(block,0,([16+s+36.,8*sym,8*sym],U))
            support=self.native_hole(rubber,0,([16+s+36.,16*sym,0.],W))
            lid=self.L.holes(block['part']);R=np.asarray(block['rot']);o=np.array(block['xyz_mm'])
            anc=[(R@v+o).tolist() for v,w in lid if abs((R@w)@W)>1-1.e-6]
            # Shaft-to-receiver span must be read in the actual axis, not
            # from a rough visual tangent.
            def interval(key,axis):
                C=self.points(d[key])[2][...,axis]
                return [float(C.min()),float(C.max())]
            span={'twin_4519_U':interval('twin-rail-'+e,0),
                 'front_41677_U':interval(plate['id'],0),
                 'added_32062_U':interval('front-axial-2L-32062-'+e,0),
                 'added_32062_W':interval('rubber-eye-cross-2L-32062-'+e,2),
                 'rubber_45590_W':interval(rubber['id'],2),
                 'right_angle_block_W':interval(block['id'],2)}
            ans.append(dict(arm=e,root_and_outer_41677_true_axle_primitives=[root1,root2],stock_6536_true_key_axis=socket,
                            actual_6536_round_W_hole_centres=anc,actual_45590_cross_W_anchor=support,
                            measured_native_spans_mm=span,
                            can_assemble_and_hold_rubber_angle=False,
                            evidence_limit='Real cross and round native bores. Through-round 6536 lets the rubber rotate; no connected closure, axial retention, or load claim.'))
        return ans
    @lru_cache(None)
    def workshop(self,drop):
        return [x[:3] for x in self.F.fixture(drop) if x[0] not in R4.REPLACED_ONLY]
    def neighbours(self,kind):
        base,n=self.basepose(16.,0.)
        row=S.direct(base,self.H,104.,90.)
        H=self.H;yt=H.M.ARM_ROT['R'].T
        p=[[p[0],p[1],p[2]] for p in row]
        allp=[]
        for a in 'LFB':
            X=H.M.ARM_ROT[a]@yt
            allp.extend([(a+':'+i,k,t@X.T) for i,k,t in p])
        return allp
    def collision(self,s,phi,beta,kind,external=True):
        body,feet,new=self.body(s,phi,beta,kind)
        a=[self.points(x) for x in new];bb=[self.points(x) for x in body]
        true=set()
        for side in 'PN':
            ids=(side,)
            for i,j in [('41677-front-','twin-rail-'),('41677-front-','front-axial-2L-32062-'),
                        ('front-6536-','front-axial-2L-32062-'),('front-6536-','rubber-eye-cross-2L-32062-'),
                        ('actual-45590-contact-','rubber-eye-cross-2L-32062-')]:
                true.add(frozenset((i+side,j+side)))
        hard=[]
        def hit(z,w):
            i,n,t=z;j,m,q=w
            if not np.all(t.min((0,1))<q.max((0,1))) or not np.all(q.min((0,1))<t.max((0,1))):return None
            h=self.H.TREE.mesh_cross(t,q)
            if h is not None:
                return dict(pair=[i,j],OEM=[n,m],local_point_mm=h[0].tolist(),triangles=list(map(int,h[1:])))
        for x in a:
            for y in bb:
                d=hit(x,y)
                if d and frozenset(d['pair']) not in true:hard.append(d)
        for x,y in combinations(a,2):
            d=hit(x,y)
            if d and frozenset(d['pair']) not in true:hard.append(d)
        env=None
        if external:
            world=[x[:3] for x in S.direct(new,self.H,104.,90.)]
            wfeet=[self.points(x) for x in feet]
            for lab,ref in [('actual wing foot',wfeet),('48.8 tray and lever',self.workshop(48.8)),('3 other bare R8 mounts',self.neighbours(kind))]:
                y=self.H.first(world,ref)
                if y:env=dict(scope=lab,**y);break
        return dict(s=s,phi_deg=phi,beta_deg=beta,body=kind,internal_hard_count=len(hard),
                    first_internal_witness=hard[0] if hard else None,external_first=env)
    def pad_evaluation(self,s,phi,beta,offset=(0.,0.,0.),tilt=(0.,0.,0.)):
        R=S.rot(*tilt)
        axes=[]
        hard=[]
        for p in additions(s,phi,beta,'full'):
            id,n,t=self.points(p)
            D=(t-CUBE-np.array(offset))@R
            if n!='45590.dat':
                q=self.H.first_cube([(id,n,D)])
                if q:hard.append(q)
                continue
            support=clipped_support(D)
            axes.append(dict(id=id,**support))
        return dict(s=s,phi_deg=phi,beta_deg=beta,cube_offset_U_V_W_mm=offset,cube_tilt_deg=tilt,
                    cube_hard_hits=hard,pads=axes,no_claim_actual_normal_force=True)

def clipping(L,S,a,b):
    out=[]
    if not len(L):return []
    p=L[-1];s=S*(p[a]-b)
    for q in L:
        v=S*(q[a]-b)
        if (s<=0)!=(v<=0):
            out.append(p+(q-p)*s/(s-v))
        if v<=0:out.append(q)
        p,s=q,v
    return out

def clipped_support(mesh):
    nodes=[]
    v=mesh[(mesh[:,:,1:].min(axis=1)<28.0).all(axis=1)&(mesh[:,:,1:].max(axis=1)>-28.0).all(axis=1)]
    for t in v:
        poly=t
        for a in (1,2):
            poly=clipping(clipping(poly,-1.,a,-28.),1.,a,28.)
            if not len(poly):break
        if len(poly):nodes.extend(poly)
    if not nodes:
        return dict(signed_U_squeeze_mm=None,patch_vertices_measured=0,no_projected_contact=True)
    w=np.asarray(nodes)
    mt=float(w[:,0].max())
    p=w[w[:,0]>-28.0+1.e-8]
    # Boundary intersection of rubber with exact plane U=-28; measure
    # the whole clipped CAD contact projection, not just max support pt.
    if len(v):
        lst=[]
        for x in v:
            filt=clipping(x,-1.,0,-28.0)
            for a in (1,2):
                filt=clipping(clipping(filt,-1.,a,-28.),1.,a,28.)
            lst.extend(filt)
        if lst:p=np.array(lst)
    return dict(signed_U_squeeze_mm=mt+28.,patch_vertices_measured=len(p),
                highest_U_support_point_in_cube_frame_mm=w[np.argmax(w[:,0])].tolist(),
                projection_VW_bounds_mm=[p[:,1:].min(0).tolist(),p[:,1:].max(0).tolist()] if len(p) else None)

def coordinate_reach():
    return [dict(s=s,status='UNLOADED diagnostic only',a_mm=16.+s,old_front_4519_offset_U=[24.+s,48.+s],
                 same_plane_41677_U=[44.+s,48.+s],real_6536_through_root_centre_U=52.+s,
                 initial_rubber_hinge_U_V_W=[52.+s,16.,0.],no_command_or_pressure=True) for s in (0.,8.,16.)]

def normal_calibration(F):
    le,ri=42.,71.
    for _ in range(17):
        mid=(le+ri)/2
        r=F.pad_evaluation(16.,0.,mid)
        sq=min(x['signed_U_squeeze_mm'] for x in r['pads'])
        if sq>.3:le=mid
        else:ri=mid
    return .5*(le+ri)

def real_double_static(F,beta):
    ans=[]
    for d1,d2,r1,r2 in product((-1.,1.),(-1.,1.),(-2.,2.),(-2.,2.)):
        r=F.pad_evaluation(16.,0.,beta,[d1,0.,d2],[0.,r1,r2])
        ans.append(r)
    return ans

def simple_static_attachment(F,beta,s):
    m,n,rot=F.body(s,0.,beta,'full')
    # The parts are fitted separately on a bench. All reports remain local
    # and explicitly do not allow transfer under a squeezed face.
    raw=F.engagement(beta,s)
    return dict(status='UNLOADED_NOMINAL_RUN_NOT_A_QUICK_SWAP_APPROVAL',s=s,interface=raw,
                stock_plate_draw_lane=F.collision(s,0.,beta,'plate'),
                full_adapter_geometry=F.collision(s,0.,beta,'full'))

def guardar(path,o):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(o,indent=2,ensure_ascii=False)+'\n');tmp.replace(path)

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    a.add_argument('--stock-sources',type=Path,default=PARENT/S.STOCK)
    a.add_argument('--out',type=Path,default=HERE/'R8-41677-front-study.json')
    a.add_argument('--short',action='store_true')
    p=a.parse_args()
    F=Fit(p.baseline,p.stock_sources)
    beta=normal_calibration(F)
    pool=dict(status='HOLD_NO_CUBE_OR_MOTOR',frozen_donor_sha=S.COMMIT,frozen_native_pose_blob=F.blob,
         real_contact_candidate='Two native 45590 eyes on actual front bracket; neither a freely turning round connection nor computed rubber interference measures usable clamp force or stage actuation.',
         coordinates_local='right hand U into cube, V and W cross section; R8 machine index fixed +90 to local view',
         nominal_beta_deg=beta,stage_real_parts=coordinate_reach(),
         nominal_engaged_cube_support=F.pad_evaluation(16.,0.,beta),
         combined_double_static_pose_samples=real_double_static(F,beta),
         three_s_stations_actual_mount=[simple_static_attachment(F,beta,s) for s in (0.,8.,16.)],
         motion_advance_to_operational=False,phase_diagnostic_5deg=[],envelope_declaration='No full machine path. Only this test assembly, original internal stator and other three naked R8 arms.',
         later_direction='Do not install or extend a servo. First remove the exact nose hit, then prove continuous neighboring-layer and pad-lock/shear, then prove axial holding and powered release separately.')
    guardar(p.out,pool)
    print('nominal beta',beta, 'pressure', [q['signed_U_squeeze_mm'] for q in pool['nominal_engaged_cube_support']['pads']],flush=True)
    print('paired static hold',[(r['cube_offset_U_V_W_mm'],r['cube_tilt_deg'], [x['signed_U_squeeze_mm'] for x in r['pads']]) for r in pool['combined_double_static_pose_samples'][:2]],flush=True)
    if not p.short:
        for family,s in product(('plate','full'),(0.,8.,16.)):
            d=[]
            for r in range(-180,181,5):
                d.append(F.collision(s,r,beta,family))
            pool['phase_diagnostic_5deg'].extend(d);guardar(p.out,pool)
            a=[w for w in d if w['internal_hard_count'] or w['external_first']]
            print(family,s,'strict',len(a),'of',len(d),a[0] if a else 'no nominal sample collision',flush=True)
    for s,phi in ((0.,0.),(8.,90.),(16.,0.)):
        B,K,A=F.body(s,phi,beta,'full')
        f=p.out.with_name(f'41677-oem-front-s{s:g}-phi{phi:g}.mpd')
        F.H.mpd(B+A,f)
