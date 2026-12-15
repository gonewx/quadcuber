#!/usr/bin/env python3
"""Named, independent two-shaft nonintersection and axial-stop test."""
import argparse,importlib.util,json
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('axis',H/'five-x-heel-audit.py')
a=importlib.util.module_from_spec(S);S.loader.exec_module(a)
def load(f):
    out={}
    for p in json.loads(f.read_text())['parts']:
        p["mesh"]=np.asarray(p.pop("positions")).reshape(-1,3,3);p["bbox"]=a.g.native.bb(p["mesh"]);out[p['id']]=p
    return out
def radial_profile(o,section_x,pivot_yz):
    # Intersect actual triangles with a cross plane. Then cast radial lines
    # against cross-section edges; parity after the trial point is solid.
    crossing=[]
    for tri in o['mesh'][(o['mesh'].min(1)[:,0]<section_x)&(o['mesh'].max(1)[:,0]>section_x)]:
        sec=[]
        for left,right in zip(tri,np.roll(tri,-1,axis=0)):
            if (left[0]-section_x)*(right[0]-section_x)<0:
                q=left+(right-left)*(section_x-left[0])/(right[0]-left[0]);sec.append(q[1:]-pivot_yz)
        if len(sec)==2:crossing.append(sec)
    seg=np.array(crossing);assert len(seg)
    left=seg[:,0];V=seg[:,1]-left
    radii=[]
    for t in np.arange(0,360,.5):
        q=np.array([np.cos(np.deg2rad(t)),np.sin(np.deg2rad(t))]);det=q[0]*V[:,1]-q[1]*V[:,0]
        keep=np.abs(det)>1e-9
        R=(left[keep,0]*V[keep,1]-left[keep,1]*V[keep,0])/det[keep]
        u=(left[keep,0]*q[1]-left[keep,1]*q[0])/det[keep]
        one=sorted(set(np.round(R[(u>=-1e-8)&(u<=1+1e-8)&(R>1e-6)],8)))
        assert one
        radii.append(one)
    return radii

def summarize_radial(head,eye,sign,pivot):
    highest=float(np.max(head['mesh'][:,:,0]*sign));skin=round(highest-.4,7)
    prof={
        'molded_shoulder_before_shift':radial_profile(head,skin*sign,pivot),
        'nominal_eye_mouth':radial_profile(eye,43.9*sign,pivot),
        'nominal_eye_throat':radial_profile(eye,42.5*sign,pivot),
    }
    for p in prof.values():assert len(p)==720
    assert np.allclose([r[0] for r in prof['molded_shoulder_before_shift']],
                       [r[0] for r in prof['nominal_eye_mouth']],atol=1e-7)
    section={k:{'nearest_radius_min_mm':min(x[0] for x in v),
                'nearest_radius_max_mm':max(x[0] for x in v),'ray_17_deg_radius_mm':v[34],
                'at_r2p8_ray_17deg_inside_solid':bool(sum(r>2.8 for r in v[34])%2)}
             for k,v in prof.items()}
    assert section['molded_shoulder_before_shift']['at_r2p8_ray_17deg_inside_solid']
    assert section['nominal_eye_throat']['at_r2p8_ray_17deg_inside_solid']
    assert not section['nominal_eye_mouth']['at_r2p8_ray_17deg_inside_solid']
    return {'section_rays':720,'sections':section,'local_axial_translation_example_mm':round(42.5-skin,7),
            'shared_solid_witness_after_translation_mm':[
                sign*42.5,round(float(pivot[0])+2.8*np.cos(np.deg2rad(17)),7),
                round(float(pivot[1])+2.8*np.sin(np.deg2rad(17)),7)],
            'mouth_larger_than_throat':True,
            'meaning':'Native coaxial rigid containment witness, not an exact stop angle, slack threshold, fit tolerance or carrying-force result.'}

def run(old,new):
    out={}
    for x,y in [('x-n',-1),('x-p',1)]:
        for side in (-1,1):
            id=f'{x}-heel-{side}'
            take=lambda o,k:o[id+'-'+k]
            shaft=lambda o:take(o,'short-keyed-shoe-axis')
            inner=lambda o:take(o,'spine-inside-axle')
            p,q=shaft(old),inner(old)
            before=a.g.collides(p,q)
            assert before,(p['id'],q['id'])
            oldaxis={"historical_3706_X_bounds":p["bbox"].round(7).tolist(),
                     "historical_3705_Y_bounds":q["bbox"].round(7).tolist(),
                     "center_line_cross_mm":[q['center'][0],p['center'][1],p['center'][2]],
                     "strict_mesh":before}
            pn,qn=shaft(new),inner(new)
            signed_gap=(qn["bbox"][0][0]-pn["bbox"][1][0]) if y==1 else (pn["bbox"][0][0]-qn["bbox"][1][0])
            assert signed_gap>0 and a.g.collides(pn,qn) is None
            l=take(new,'keyed-heel-link-24');r=take(new,'fixed-round-eye-32');r2=take(new,'fixed-round-eye-40')
            def probe(mover,eye,sign):
                pos=[]
                for z in (0,.05,.1,.2,.4,.8,1.6):
                    m={**mover,'mesh':mover['mesh']+np.array([sign*y*z,0,0])};m['bbox']=a.g.native.bb(m['mesh'])
                    w=a.g.collides(m,eye)
                    pos.append({"shift_local_mm":sign*z,"strict_native":w})
                return pos
            # On the innermost direction isolate the molded-head portion so its
            # intended shaft/bore cylindrical fit cannot mask the axial keeper.
            mid=np.mean(pn['mesh'][:,:,0],axis=1)*y
            head=pn['mesh'][mid>float(np.max(pn['mesh'][:,:,0]*y))-.799995]
            assert len(head)
            qhead={**pn,'mesh':head,'bbox':a.g.native.bb(head)}
            d={'new_axes_separation_along_X_mm':round(float(signed_gap),7),
               'horizontal_87083_bounds_mm':pn['bbox'].round(7).tolist(),
               'outer_head_triangle_crossing_short_probe':probe(qhead,r2,-1),
               'inner_key_stop_approach':probe(l,r,+1),
               'independent_positive_radial_containment':summarize_radial(pn,r2,y,np.asarray(pn['center'][1:]))}
            out[id]={'rejected_original_axis_pair':oldaxis,'short_test':d}
    return {'status':'DIGITAL_STOP_CHECK_ONLY','right_to_remove_center_column':False,'no_power':True,'force_N':None,
             'torque_Nmm':None,'layer_commits':0,'four_mirrored_pairs':out}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('--output',type=Path,default=H/'five-x-heel-axis-check.json');A=p.parse_args()
    o=run(load(A.old),load(A.new));tmp=A.output.with_suffix('.tmp');tmp.write_text(json.dumps(o,indent=2)+'\n');tmp.replace(A.output)
