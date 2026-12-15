"""Failure-first W-captivity check: the nominal fixture has no mounted end caps."""
import json
import numpy as np
import and_latch as L
from sweep_assembly import mesh_cross
H=L.H
def posed(c,j,b):
    parts=L.fixture(c,j,0.)
    for p in parts:
        if p['id']=='transverse-32mm-keyed-bolt':p['xyz_mm'][2]=b
    return parts
def proposed_cap(c,sign):
    # 41677 webs between the native two cross holes, positioned W=24 planar hard face.
    return dict(id='unmounted prospective OEM end-web',part='41677.dat',
      xyz_mm=[c,-4.,26.*sign],rot=L.R(-L.X,L.W,L.Y).tolist(),group='fixture-proxy',step=9,color=4)
def hits_fixture(b,sign):
    parts=posed(24.,0.,b)
    bolt=next(x for x in parts if x['group']=='bolt')
    q=L.A.world(bolt)
    caps=L.A.world(proposed_cap(24.,sign))
    cap=mesh_cross(q,caps)
    caps_frame=[]
    for p in parts:
        if p['group']=='bolt':continue
        q0=mesh_cross(q,L.A.world(p));r=mesh_cross(caps,L.A.world(p))
        if r is not None:caps_frame.append({'part':p['id'],'collision':r[0].round(6).tolist()})
    return {'b_mm':b,'cap_as_unmounted_isolated_coupon_hit':None if cap is None else cap[0].round(6).tolist(),
        'candidate_cap_against_existing_mates':caps_frame}
def run():
    # Extreme off-design escape: prove a positive W restraint is necessary, not just a controller limit.
    data={'status':'HOLD',
          'tip_motion_without_mounted_caps':[], 'unmounted_cap_positive_web_check':[],
          'caveat':'An unmounted 41677 web can catch a tip, but may hit the fixed stator/frame through travel and has no load path back to the moving carrier. No physical axe capture or driven cam is provided.'}
    for b in (-28.5,-24.,-16.,-8.,8.,16.,24.,28.5):
        pp=posed(24.,0.,b)
        v=L.A.world(next(p for p in pp if p['group']=='bolt'))
        hits=[]
        for j in pp:
            if j['group']=='bolt':continue
            r=mesh_cross(v,L.A.world(j))
            if r is not None:hits.append({'part':j['id'],'witness_mm':r[0].round(6).tolist()})
        z=v[...,2];lo,hi=float(z.min()),float(z.max())
        caploss=max(lo-12.,-4.-hi,0.)
        data['tip_motion_without_mounted_caps'].append({'b_mm':b,'bolt_world_W_mm':[lo,hi],'lost_contact_gap_to_all_carriage_guides_W_mm':caploss,'all_assembly_strict_surface_crossings':hits})
    for s in (-1,1):
        for t in (8.,8.25,8.5):
            data['unmounted_cap_positive_web_check'].append(hits_fixture(t*s,s))
    (H/'bolt-captivity-hold.json').write_text(json.dumps(data,indent=2)+'\n')
    print('escape',[(v['b_mm'],v['lost_contact_gap_to_all_carriage_guides_W_mm'],len(v['all_assembly_strict_surface_crossings'])) for v in data['tip_motion_without_mounted_caps']])
    print('unmounted cap',[(v['b_mm'],v['cap_as_unmounted_isolated_coupon_hit'],v['candidate_cap_against_existing_mates']) for v in data['unmounted_cap_positive_web_check']])
if __name__=='__main__':run()
