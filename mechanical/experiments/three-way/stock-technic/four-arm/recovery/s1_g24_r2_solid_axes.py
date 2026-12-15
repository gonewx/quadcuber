"""Stock-native solid witness augmentation, not a clearance certificate.

Uses conservative AABB pair filtering, then parity with independent 3D
rays, nearest-triangle margins, and explicit topology quality. Merely
not finding a probe is not pass. Coincident shaft / containment positives
may survive when a triangle edge-crossing predicate sees nothing.
"""
import argparse, json, itertools, time
from pathlib import Path
import numpy as np
from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
from vtkmodules.vtkCommonCore import vtkPoints, vtkIdList, mutable
from vtkmodules.vtkCommonDataModel import vtkPolyData, vtkCellArray, vtkStaticCellLocator, vtkGenericCell
import s1_g24_r2 as G
from s1_g24_r2_motion import kind, pose
from s1_3749_32054_isolation import p32054, local, section, radial
from r3_pin_local import strict
from bare_s1_full import save_atomic

H=Path(__file__).resolve().parent
EPS=2e-7
MARGIN=.045
AXES=np.array([[1,.283,.517],[-.353,1,.734],[.631,-.238,1.],[-1,.399,.859],[.773,-1.,.442],[.919,.363,-1.]])
AXES/=np.linalg.norm(AXES,axis=1)[:,None]

class NativeSolid:
    def __init__(self,id,part,tri):
        self.id=id;self.part=part;self.t=tri
        self.lo=tri.min((0,1));self.hi=tri.max((0,1))
        raw=tri.reshape(-1,3);P,first_old,idx=np.unique(np.round(raw,7),axis=0,return_index=True,return_inverse=True)
        F=idx.reshape(-1,3)
        # Retain exact coordinates associated with welded IDs. Eliminate
        # facet duplicates and zero-area facets only, never fill open holes.
        x=np.all(np.diff(np.sort(F,axis=1),axis=1)>0,axis=1)
        use=F[x]
        _,j=np.unique(np.sort(use,axis=1),axis=0,return_index=True)
        Q=use[np.sort(j)]
        P=raw[first_old]
        es=np.sort(Q[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1)
        n=np.unique(es,axis=0,return_counts=True)[1]
        self.topo=dict(boundary_edges=int((n==1).sum()),nonmanifold_edges=int((n>2).sum()), triangles=len(Q),
                       merged_tolerance_mm=1.e-7,welded_vertices=len(P))
        po=vtkPoints();po.SetData(numpy_to_vtk(np.ascontiguousarray(P),deep=True))
        faces=vtkCellArray();faces.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*(len(Q)+1),3,dtype=np.int64),deep=True),
                                           numpy_to_vtkIdTypeArray(np.ascontiguousarray(Q.reshape(-1),dtype=np.int64),deep=True))
        pd=vtkPolyData();pd.SetPoints(po);pd.SetPolys(faces)
        self.data=pd;self.cell=vtkGenericCell();self.loc=vtkStaticCellLocator();self.loc.SetDataSet(pd);self.loc.BuildLocator()
    def margin(self,p):
        target=[0.,0.,0.];i=mutable(0);j=mutable(0);r=mutable(0.)
        self.loc.FindClosestPoint(p,target,i,j,r)
        return float(np.sqrt(float(r)))
    def parity(self,p,limit=6):
        rays=[]
        l=max(float(np.linalg.norm(self.hi-self.lo))*2.,60.)
        for v in AXES[:limit]:
            w=p+l*v
            ret=vtkPoints();ids=vtkIdList()
            self.loc.IntersectWithLine(p,w,1.e-8,ret,ids,self.cell)
            vals=sorted([float(np.dot(np.array(ret.GetPoint(i))-p,v)) for i in range(ret.GetNumberOfPoints())])
            n=0;before=-1.
            for t in vals:
                if t<1.e-6:continue
                if t-before>1.e-5:n+=1;before=t
            rays.append(n)
        return rays
    def watertight(self):
        return not(self.topo['boundary_edges'] or self.topo['nonmanifold_edges'])

def probes(A,B,lo,hi,dense=False):
    # Grid plus deterministic triangle-centroid samples to expose a
    # fully contained small feature or a coaxial core which the
    # crossing stage cannot see. Face-normal offsets cover both sides.
    pts=[]
    n=5 if dense else 4
    for c in [np.full(3,.5),np.zeros(3)+.22,np.zeros(3)+.78]:
        pts.append(lo+c*(hi-lo))
    ps=np.array(list(itertools.product(np.linspace(.09,.91,n),repeat=3)))
    pts.extend(lo+ps*(hi-lo))
    for g in (A.t,B.t):
        c=g.mean(1)
        ok=np.all((c>=lo-.10)&(c<=hi+.10),axis=1)
        t=g[ok]
        if len(t)>36 and not dense:t=t[np.unique(np.linspace(0,len(t)-1,36,dtype=int))]
        if not len(t):continue
        c=t.mean(1)
        u=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);w=np.linalg.norm(u,axis=1);u=u/np.maximum(w[:,None],1e-14)
        for d in (-.14,.14,-.07,.07):
           z=c+d*u;sel=np.all((z>lo+EPS)&(z<hi-EPS),axis=1)
           pts.extend(z[sel])
    return np.unique(np.round(pts,8),axis=0)

def solid_witness(A,B,dense=False,extra=()):
    lo=np.maximum(A.lo,B.lo);hi=np.minimum(A.hi,B.hi)
    if np.any(hi-lo<2.*MARGIN):
        return None,0
    out=None;n=0
    for p in itertools.chain(extra,probes(A,B,lo,hi,dense)):
        if np.any(p<=lo+EPS) or np.any(p>=hi-EPS):continue
        n+=1
        m=A.margin(p)
        if m<MARGIN:continue
        w=B.margin(p)
        if w<MARGIN:continue
        ap=A.parity(p,3)
        if any(a%2==0 for a in ap):continue
        bp=B.parity(p,3)
        if any(a%2==0 for a in bp):continue
        ap=A.parity(p,6);bp=B.parity(p,6)
        if any(a%2==0 for a in (*ap,*bp)):continue
        q=dict(point_native_UVW_mm=p.tolist(),safe_inside_ball_radius_mm=min(m,w),boundary_distances_mm=[m,w],
             ray_crossing_counts=[ap,bp],native_mesh_quality=[A.topo,B.topo],
             both_welded_surfaces_topologically_closed=A.watertight() and B.watertight())
        if out is None or q['safe_inside_ball_radius_mm']>out['safe_inside_ball_radius_mm']:out=q
        if not dense and out['safe_inside_ball_radius_mm']>.18:break
    return out,n

AXLE_FILES=frozenset(n+'.dat' for n in ('3708','3707','3705','32062','32073','55013','2780','6558','32054','3749','4519','24316'))
def axial_center(solid):
    if solid.part not in AXLE_FILES:return None
    span=solid.hi-solid.lo
    k=int(np.argmax(span))
    if span[k]<=1.6*sorted(span)[-2]:return None
    return (solid.hi+solid.lo)/2.,np.eye(3)[k],span[k]/2.

def axis_probes(A,B):
    a=axial_center(A);b=axial_center(B)
    if not a or not b:return None,[]
    X,u,t=a;Y,v,s=b
    z=(X+Y)/2.
    dot=float(u@v)
    if abs(dot)>.99:
        d=float(np.linalg.norm(np.cross(Y-X,u)))
        lo=max(float(u@X)-t,float(u@Y)-s);hi=min(float(u@X)+t,float(u@Y)+s)
        l=max(0.,hi-lo)
        z+=((lo+hi)/2.-float(u@z))*u
        info=dict(relation='coaxial' if d<1.e-7 else 'parallel',axis_clearance_mm=d,common_length_mm=l)
    else:
        d=np.linalg.lstsq(np.c_[u,-v],Y-X,rcond=None)[0]
        x=X+u*np.clip(d[0],-t,t);y=Y+v*np.clip(d[1],-s,s)
        z=(x+y)/2.
        info=dict(relation='orthogonal' if abs(dot)<.01 else 'skew',axis_clearance_mm=float(np.linalg.norm(x-y)),
                    both_closest_centers_inside_ends=bool(abs(d[0])<t and abs(d[1])<s))
    probes=[z,np.array(z)+u*.35,np.array(z)-u*.35,np.array(z)+v*.35,np.array(z)-v*.35]
    info['closest_center_points_midpoint_mm']=z.tolist()
    return info,probes

def calibration():
    def box(xmin,xmax):
        a=[np.array(t) for t in itertools.product(*zip(xmin,xmax))]
        w=[]
        for f in [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]:
           w.extend([[a[j] for j in (f[0],f[1],f[2])],[a[j] for j in (f[0],f[2],f[3])]])
        return np.array(w)
    P=NativeSolid('outer','box',box([-2]*3,[2]*3));Q=NativeSolid('contained','box',box([-1]*3,[1]*3))
    other=NativeSolid('tangent','box',box([2,-.5,-.5],[3,.5,.5]))
    x,_=solid_witness(P,Q)
    d,_=solid_witness(P,other)
    assert x and x['both_welded_surfaces_topologically_closed'] and not d
    assert strict(P.t,Q.t) is None
    return dict(contained_box_interior=x,external_plane_tangency_reports_no_positive_ball=(d is None))

def index_frames(arm):
    # actual state/lock starts near retreat zero and first latch seating.
    return [
      ('retracted empty index',0.,0.,[None,None]),
      ('retracted empty return +45',0.,45.,[None,None]),
      ('retracted empty return -45',0.,-45.,[None,None]),
      ('retracted outer half +90',0.,90.,[None,None]),
      ('retracted outer half -90',0.,-90.,[None,None]),
      ('retracted with reverse 180',0.,-180.,[None,None]),
      ('half stroke +90',8.,90.,[None,None]),
      ('at lock station without lock',16.,0.,[None,None]),
      ('outer snap begins at seat',16.,0.,[15.5,None]),
      ('shank touches inner seat',16.,0.,[8.5,None]),
      ('shank first enters inner seat',16.,0.,[7.5,None]),
      ('first pin almost seated',16.,0.,[1.,None]),
      ('complete pair both seated',16.,0.,[0.,0.]),
    ]

def key_type(i):
    return any(k in i for k in ('guide-and-rear-tie-','rear-center-native-6558','upper-6558','3749-inner','hand-32054',
                                'front-low-2780','overlay-V8-2780','raised-top-2780','upper-round-2780'))

def frame_candidates(W,arm,extra=None):
    # All physically near interfaces in which at least one candidate is an
    # axle/pin. Other broad phase surface coverage remains in frozen R2.
    out=[]
    high=np.array([z[2].max((0,1)) for z in W]);low=np.array([z[2].min((0,1)) for z in W])
    for i,a in enumerate(W):
        if not key_type(a[0]):continue
        js=np.flatnonzero(np.all(np.minimum(high,high[i])-np.maximum(low,low[i])>2*MARGIN,axis=1))
        for j in js:
            if i==j or (key_type(W[j][0]) and i>j):continue
            out.append((i,int(j)))
    return out

def is_dynamic(i,arm,x,p,w):
    return (i,x,p,w)

def run(out,base,arm='R',maxframes=None):
    G.ready(base)
    b,c=G.local_body(arm,16.,0.,'inner-splice',False)
    geo=b+c;modes=[kind(x[0],arm) for x in geo]
    report=dict(scope=__doc__,no_release=True,reference=G.REF,no_new_hard_is_not_clearance=True,
            calibration=calibration(),arm=arm,frames=[])
    # Two actual axle pairs are positive controls; use the native stock
    # meshes, not a placeholder or manufactured copies of triangles.
    u=NativeSolid('OEM-3708-at-W24','3708.dat',G.part(G.C,'3708',[16.,0.,24.]))
    v=NativeSolid('OEM-32073-original-W24','32073.dat',G.part(G.C,'32073',[-4.,0.,24.]))
    dx,pq=axis_probes(u,v)
    h,j=solid_witness(u,v,extra=pq)
    assert h and dx['relation']=='coaxial'
    report['calibration']['true_OEM_duplicate_shafts']={'axis':dx,'interior':h,
          'prior_triangle_test':bool(strict(u.t,v.t))}
    R=np.array([[0.,0.,-1.],[0.,1.,0.],[1.,0.,0.]])
    c=NativeSolid('OEM-2780-crossing-positive','2780.dat',G.part(G.C,'2780',[0.,0.,24.],R))
    dx,pq=axis_probes(u,c);h,j=solid_witness(u,c,extra=pq)
    assert h and dx['relation']=='orthogonal'
    report['calibration']['true_OEM_orthogonal_positive']={'axis':dx,'interior':h}
    results={};native={}
    seq=index_frames(arm)
    if maxframes is not None:seq=seq[:maxframes]
    for phase,s,p,ls in seq:
       W=pose(geo,modes,arm,s,p,tuple(ls))
       design=[];bad=[];shapes={};axis=[]
       jjs=frame_candidates(W,arm)
       for i,j in jjs:
          ia,a,X,xa,pa,wa=W[i];ib,b,Y,xb,pb,wb=W[j]
          m=G.mating(ia,ib)
          key=(ia,ib,xa-xb,pa-pb,wa-wb)
          if key in results:
             raw=results[key];pt=raw['solid_witness']
             if pt:
                pt=dict(pt,point_native_UVW_mm=(G.rotate_x(pb)@np.array(pt['inside_ball_right_frame_mm'])+[xb,0.,wb]).tolist())
             q=dict(raw,solid_witness=pt)
          else:
             def solid(k):
                if k not in shapes:
                    i,n,f,x,p,w=W[k];key=(i,x,p,w)
                    if key not in native:native[key]=NativeSolid(i,n,f)
                    shapes[k]=native[key]
                return shapes[k]
             A,B=solid(i),solid(j)
             relation,aim=axis_probes(A,B)
             pt,n=solid_witness(A,B,extra=aim)
             if pt:
                 spt=np.array(pt['point_native_UVW_mm'])-[xb,0.,wb]
                 pt['inside_ball_right_frame_mm']=(G.rotate_x(pb).T@spt).tolist()
             r=strict(X,Y) if pt else None
             q=dict(ids=[ia,ib],ldraw=[a,b],mating_flag=m,point_probes=n,
                 solid_witness=pt,strict_also_reports_if_positive_ball=bool(r),
                 watertight_surfaces=[A.watertight(),B.watertight()],narrow_axis_relation=relation)
             results[key]=q
          if q['narrow_axis_relation']:axis.append(dict(ids=q['ids'],data=q['narrow_axis_relation']))
          if m:
              design.append(q)
          elif q['solid_witness']:
              bad.append(q)
       report['frames'].append(dict(phase=phase,s=s,phi=p,lock=ls,screened_pairs=len(jjs),
                     known_bore_results=design,crossed_or_collinear_axes=axis,unplanned_positive_local_ball_screen=bad))
       save_atomic(out,report)
       print(phase,'pairs',len(jjs),'unplanned',[(z['ids'],round(z['solid_witness']['safe_inside_ball_radius_mm'],3),z['watertight_surfaces']) for z in bad],flush=True)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,default=G.BASE);p.add_argument('--arm',default='R');p.add_argument('--maxframes',type=int)
    p.add_argument('-o','--output',type=Path,default=H/'s1-g24-r2-solid-qualified.json')
    a=p.parse_args();run(a.output,a.base,a.arm,a.maxframes)

