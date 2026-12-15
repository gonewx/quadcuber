"""Audit stock part meshes. Protected mating surfaces are named, not hidden."""
from itertools import combinations
from pathlib import Path
import argparse
import json
import sys
import numpy as np
from scipy.spatial import cKDTree
import nose24 as A

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'b2'))
from b2_fit import planar_face,inside_projection

def body_parts(q):
    return {p['id']:p for p in q}
def mate(p,q):
    ids={p['id'],q['id']}
    k,m=sorted(ids)
    together=lambda a,b:any(p.startswith(a) for p in ids) and any(p.startswith(b) for p in ids)
    if together('fixed-linear-guide-','gear-positive-front-retaining-bearing') or together('fixed-linear-guide-','gear-front-bearing-spacer') or together('fixed-linear-guide-','input-back-bridge-lower'):
        return 'two native guide shafts intentionally pass the rear and intermediate station round holes'
    if {'gear-positive-front-retaining-bearing','moving-8L-stop-spindle'}==ids:
        return 'round front station co-registers stock sliding cross axle'
    if together('8mm-stop-insert-','8mm-stop-insert-anchor-') or together('8mm-stop-insert-','8mm-stop-insert-second-anchor-'):
        return 'source front stop insert native snap fitting'
    if together('common-centred-riser-pin','common-centred-vertical-riser') or together('common-centred-riser-pin','fixed-top-tie') or together('common-centred-riser-pin','fixed-guide') or together('common-centred-riser-pin','dock-lower-fixed-bridge'):
        return 'one shared riser round original pin in each distinct bearing station'
    if together('fixed-back-bridge-tie-lower-', '16mm-rear-hard-stop-') or together('fixed-linear-guide-8L','16mm-rear-hard-stop-'):
        return 'one long shared 5L tie and the fixed 8L guide pass the new rear stop through holes'
    if together('8mm-stop-insert-anchor-','fixed-guide-48.') or together('8mm-stop-insert-second-anchor-','fixed-guide-48.'):
        return 'source core original snap engagement'
    if together('16mm-rear-stop-anchor-','fixed-guide-0.') or together('16mm-rear-stop-anchor-','16mm-rear-hard-stop-'):
        return 'new original 2780 x axial snap-pin, round holes'
    if 'moving-8L-stop-spindle' in ids and len(ids&{'moving-round-through-hole-crossbar','input-back-bridge-lower'}):
        return 'native round spindle running bearings'
    if 'moving-8L-stop-spindle' in ids and len(ids&{'turning-stock-60483-manual-key','rear-yoke-follow-collar','front-real-compression-spacer','front-output-key-bearing'}):
        return 'intentional native keyed driven shaft, bush or output; confirm clutch force'
    if 'working-hand-crank-axle' in ids and len(ids&{'input-back-bridge-upper','fixed-top-tie-0.0','manual-Crank-2L','working-driver-20T'}):
        return 'driver axle in genuine keyed gear/handle or round bearing'
    if {'manual-crank-turn-grip','manual-Crank-2L'}==ids:
        return 'original 32062 handle cross hole'
    if together('fixed-back-bridge-tie','fixed-back-bridge-spacing'):
        return 'cross axle through intended collar'
    if together('dock-lower-vertical-fixed-pin','dock-lower-vertical-riser') or together('dock-lower-vertical-fixed-pin','fixed-guide-') or together('dock-lower-vertical-fixed-pin','dock-lower-fixed-bridge'):
        return 'lower bridge a separate original snap-pin join'
    if together('lower-dock-fixed-15100','dock-lower-fixed-bridge'):
        return 'lower support native head snap into round bearing'
    if together('lower-dock-fixed-join','lower-dock-7L-rail') or together('lower-dock-fixed-join','lower-dock-fixed-15100'):
        return 'native round transverse snap fit'
    if together('preload-rib-2780-through','stock-preload-vertical-compression-rib') or together('preload-rib-2780-through','moving-round-through-hole-crossbar') or together('preload-rib-2780-through','lower-moving-round-crossbar'):
        return 'original snap at the registered hard compression rib'
    if together('moving-dock-seat-guiding-axle','moving-dock-hard-seat') or together('moving-dock-seat-guiding-axle','lower-moving-round-crossbar'):
        return 'dock hard seat physically located by the native short X key in the original cross/round holes'
    if together('dock-side-through-pin','dock-side-cross-spacer') or together('dock-side-through-pin','dock-side-end-bush'):
        return 'original axle is through the matched stock spacing and end stops'
    if together('dock-side-15100','dock-lower-fixed-bridge') or together('dock-side-through-pin','dock-side-15100') or together('dock-side-through-pin','dock-side-5L-riser') or together('dock-side-through-pin','dock-W-round-hole-7L-rail'):
        return 'side dock pier anchored in original orthogonal round stock holes'
    if together('LOAD-DUAL-MANUAL-DOCK-PIN','moving-dock-hard-seat'):
        return 'stock pin in the actual Y lock bore, nonrotating lower frame'
    if together('twin-follower-eye','moving-round-through-hole-crossbar') or together('twin-follower-eye','lower-moving-round-crossbar') or together('lower-moving-dock-eye','lower-moving-round-crossbar'):
        return 'native round snap into intended crossbar'
    if together('twin-follower-tie','twin-follower-eye') or together('twin-follower-tie','twin-follower-spacer'):
        return 'follower vertical lap and spacer'
    if together('LOAD-DUAL-MANUAL-DOCK-PIN','dock-W-round-hole-7L-rail') or together('LOAD-DUAL-MANUAL-DOCK-PIN','lower-moving-dock-eye'):
        return 'loaded removable OEM vertical lock pin in the two actual holes'
    return None

def positive_area_patch(a,b,coord,expect):
    aa,area=planar_face(a[:,:,coord],expect)
    bb,v=planar_face(b[:,:,coord],expect)
    matches=[]
    grid=np.linspace(-32,32,129)
    if len(aa) and len(bb):
        amin=aa[:,:,1:].min(axis=(0,1)); bmin=bb[:,:,1:].min(axis=(0,1)); lo=np.maximum(amin,bmin)
        amax=aa[:,:,1:].max(axis=(0,1)); bmax=bb[:,:,1:].max(axis=(0,1)); hi=np.minimum(amax,bmax)
        for u in grid[(grid>lo[0])&(grid<hi[0])]:
            for w in grid[(grid>lo[1])&(grid<hi[1])]:
                if inside_projection(aa,u,w) and inside_projection(bb,u,w):
                    matches.append([float(u),float(w)])
    return dict(two_face_area_mm2=[area,v],sample_points_in_both_face_projections=len(matches),first_common_projection=matches[:6])
def preload_and_gear():
    q=body_parts(A.one(16.,0.,True));meshes={k:A.mesh(v) for k,v in q.items()}
    S=(0,1,2)
    X=(0,1,2)
    yx=(1,0,2)
    checks=[
        ('manual-key-rear-thrust', 'input-back-bridge-lower','turning-stock-60483-manual-key',X,-12.),
        ('manual-key-front-thrust-central-captive-bearing', 'gear-positive-front-retaining-bearing','turning-stock-60483-manual-key',X,-4.),
        ('fresh-master-spindle-molded-cap', 'moving-8L-stop-spindle','front-output-key-bearing',X,48.),
        ('front-hard-nose-spacer', 'front-real-compression-spacer','front-output-key-bearing',X,40.),
        ('spacer-into-movable-frame', 'moving-round-through-hole-crossbar','front-real-compression-spacer',X,36.),
        ('frame-rear-load-land-N', 'moving-round-through-hole-crossbar','stock-preload-vertical-compression-rib--8',X,28.),
        ('frame-rear-load-land-P', 'moving-round-through-hole-crossbar','stock-preload-vertical-compression-rib-8',X,28.),
        ('dock-lower-rear-load-land-N','lower-moving-round-crossbar','moving-dock-hard-seat-N',X,28.),
        ('dock-lower-rear-load-land-P','lower-moving-round-crossbar','moving-dock-hard-seat-P',X,28.),
    ]
    interfaces=[]
    for id,left,right,coords,axis in checks:
        record=positive_area_patch(meshes[left],meshes[right],coords,axis)
        interfaces.append(dict(id=id,left=left,right=right,axis_value=axis,**record))

    intervals=[]
    for phi in range(-180,181,15):
        q=body_parts(A.one(16,phi,True)); drive=A.mesh(q['turning-stock-60483-manual-key'])
        front=positive_area_patch(A.mesh(q['gear-positive-front-retaining-bearing']),drive,X,-4.)
        rear=positive_area_patch(A.mesh(q['input-back-bridge-lower']),drive,X,-12.)
        intervals.append(dict(phi_deg=phi,front_captive_projection=front['sample_points_in_both_face_projections'],
                              rear_captive_projection=rear['sample_points_in_both_face_projections']))
    return dict(interface_planar_witnesses=interfaces,direct_key_face_sweep=intervals,
        limitation='Plane projection is solid contact evidence only. No friction, backlash, retention endurance or preload stiffness.')

def scan(s,phi,locked):
    ps=A.one(s,phi,locked)
    shapes=[(p,A.mesh(p)) for p in ps]
    bound=[(z,t,t.min(axis=(0,1)),t.max(axis=(0,1))) for z,t in shapes]
    expected=[]; illegal=[]
    for (a,x,l,h),(b,y,q,r) in combinations(bound,2):
        if a['step']<=3 and b['step']<=3:
            continue
        if np.min(np.minimum(r,h)-np.maximum(l,q))<=1e-5:continue
        cross=A.CORE.mesh_cross(x,y)
        if cross:
            ok=mate(a,b)
            row=dict(parts=[a['id'],b['id']],point_Native_U_Y_W_mm=cross[0].tolist(),expect=ok)
            (expected if ok else illegal).append(row)
    return dict(s_mm=s,phase_deg=phi,dock_in=locked,new_non_mating_crossing=illegal,mating_boundaries=expected)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=HERE/'models'/'nose16-audit.json')
    p.add_argument('--deep',action='store_true')
    a=p.parse_args()
    k=[(0,0,False),(8,30,False),(16,0,True),(16,45,True),(16,90,True)]
    if a.deep:k+=[(x,0,False) for x in (2,4,6,10,12,14,16)]+[(16,x,True) for x in (-90,-60,-45,-30,-15,15,30,60,75)]
    ev=[]
    for s,phi,d in k:
        x=scan(s,phi,d);ev.append(x)
        print(s,phi,d,[q['parts'] for q in x['new_non_mating_crossing']],flush=True)
    out=dict(status='hold; no physical assembly/motion approved',
             nominal_mesh_samples=ev,**preload_and_gear())
    t=a.out.with_suffix('.tmp');t.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n');t.replace(a.out)
