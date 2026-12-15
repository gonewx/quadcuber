"""R8 resolves a hidden coaxial solid conflict: one OEM 6L carries both jobs."""
from pathlib import Path
from itertools import combinations
import argparse,hashlib,json
import numpy as np
import twin_stock_8184_install as S
import twin_8184_dual_pilot as P
import twin_8184_two_real_base_axes_r4 as R4
import twin_8184_two_real_base_axes_r5 as R5
import twin_8184_two_real_base_axes_r6 as R6

D=Path(__file__).resolve().parent
OEM_OLD='dock-side-through-pin-rear-P-lower'
OEM_NEW='R8-3706-single-shaft-retains-old-dock-and-new-32056-laps'
ADD_OLD='real-coupler-stepped-rear-eye-3L'
SLEEVE_A='actual-original-eye-half-bush-46'
SLEEVE_B='dock-side-end-bush-rear-P-lower-46'

def inside_solid(tri,p):
    # Direction deliberately generic so no axis-aligned face seam counting.
    e1=tri[:,1]-tri[:,0]; e2=tri[:,2]-tri[:,0]
    d=np.array([1.,.037321,.152741]); h=np.cross(d,e2)
    v=np.einsum('ij,ij->i',e1,h)
    nz=np.abs(v)>1.e-10
    s=p-tri[:,0]
    u=np.divide(np.einsum('ij,ij->i',s,h),v,where=nz,out=np.full(len(v),np.nan))
    j=np.cross(s,e1)
    w=np.divide(j@d,v,where=nz,out=np.full(len(v),np.nan))
    t=np.divide(np.einsum('ij,ij->i',e2,j),v,where=nz,out=np.full(len(v),np.nan))
    k=t[nz&(u>=-1.e-8)&(w>=-1.e-8)&(u+w<=1.0+1.e-8)&(t>1.e-7)]
    return bool(len(np.unique(np.round(k,7)))%2)

def adapt(org,foot):
    donor=[]
    for p in org:
        if p['id']==OEM_OLD:
            assert p['part']=='3705.dat'
            v=np.asarray(p['xyz_mm'])+[0.,0.,8.]
            donor.append(dict(p,id=OEM_NEW,part='3706.dat',xyz_mm=v.tolist()))
        else:donor.append(p)
    assert all(p['id']!=OEM_OLD for p in donor)
    out=[q for q in foot if q['id'] not in (ADD_OLD,SLEEVE_A)]
    assert len(foot)-len(out)==2
    return donor,out

def known_factory_changes(witness,true,original_mates):
    a,b=witness['parts']
    if OEM_NEW in (a,b):
        other=({a,b}-{OEM_NEW}).pop()
        if other in original_mates:return 'formerly used 3705 stock Y axle only lengthened; same centre-axis factories'
        if other in ('paired-OEM-32056-folded-link-50','paired-OEM-32056-folded-link-54','actual-original-eye-half-bush-58'):
            return 'real new two round thin bores and stock same axis half bush seating'
    return true(witness)

def verified_bores(H,L,fresh,discovered):
    expected={
       'dock-side-5L-riser-rear-P':('32316.dat',40.),
       'dock-W-round-hole-7L-rail-P':('32524.dat',24.),
       'dock-side-end-bush-rear-P-lower-18':('32123a.dat',18.),
       'dock-side-end-bush-rear-P-lower-46':('32123a.dat',46.),
    }
    listing={q[0]:q for q in fresh}
    rows=[]
    for z in discovered:
        k=(set(z['parts'])-{OEM_NEW}).pop()
        if k not in expected:continue
        n,y=expected[k]; h=listing[k]
        assert h[1]==n
        t=np.array([96.,y,-24.])
        if n=='32123a.dat':
            # Authenticated native half-bush with cross bore and same
            # transformed axis. Cross footprint falls in named hardware fit.
            constraints=[line for line in H.N.C.files[n] if
                         line.startswith('1 ') and any(s in line for s in ('axl2hole','axlehol','bush','4-4cyli'))]
            assert constraints and np.allclose(h[3],t) and abs(h[4][1,2])>.99999
            native=[t.tolist()];kind='stock molded half-bush cross aperture'
        else:
            native=P.true_holes(L,n,h[4],h[3],1,t)
            assert native
            constraints=[];kind='true LDraw round bearing window'
        p=np.array(z['point_native_mm'])
        radius=float(np.linalg.norm(p[[0,2]]-t[[0,2]]))
        if radius>2.41: continue
        rows.append(dict(body=k,part=n,verified_hole_datum=native,native_aperture_kind=kind,
                         matching_primitive_reference_lines=constraints,face_intersection_radius_mm=radius,
                         strict_surface_mating_witness=z,
                         classification='named fitting geometry only, known OEM insertion/axial retention not concluded'))
    return rows

def run(repo,src,out):
    H,F,L,_=S.source(repo,src); P.asset(H)
    native=(src/Path(S.PATH).relative_to(S.STOCK)).read_bytes()
    assert hashlib.sha1(f'blob {len(native)}\0'.encode()+native).hexdigest()==P.BLOB
    base,_=R5.shortened(H,S.pose(native,H))
    feet=R6.lower_brace(F,8.)
    old=S.direct(base,H,104.,90.)
    donor,newfeet=adapt(base,feet)
    fresh=S.direct(donor,H,104.,90.)
    p=next(q for q in old if q[0]==OEM_OLD)
    v=P.pack(next(q for q in feet if q['id']==ADD_OLD),H)
    ya=lambda t:[float(t[...,1].min()),float(t[...,1].max())]
    desired_sameaxis_overlap= min(ya(p[2])[1],ya(v[2])[1])-max(ya(p[2])[0],ya(v[2])[0])
    q={'old_oem_3705':ya(p[2]),'added_R6_4519':ya(v[2]),'impossible_same_axis_overlap_mm':desired_sameaxis_overlap}
    wiso=[]
    for y in (37.2,41.125,46.7):
        t=np.array([96.15,y,-24.21])
        wiso.append(dict(point_native=t.tolist(),material_in_original_3705=inside_solid(p[2],t),material_in_added_4519=inside_solid(v[2],t)))
    assert all(x['material_in_original_3705'] and x['material_in_added_4519'] for x in wiso)
    orig_bush=next(s for s in old if s[0]==SLEEVE_B)
    dup_bush=P.pack(next(s for s in feet if s['id']==SLEEVE_A),H)
    second=[]
    for x,z in ((98.75,-24.12),(96.1,-21.02),(93.15,-24.2)):
        t=np.array([x,46.75,z])
        second.append(dict(p=t.tolist(),old=inside_solid(orig_bush[2],t),added=inside_solid(dup_bush[2],t)))
    assert any(x['old'] and x['added'] for x in second)
    rnew=next(x for x in fresh if x[0]==OEM_NEW)
    assert np.allclose(rnew[3][[0,2]],p[3][[0,2]])
    assert abs(ya(rnew[2])[0]-16.2)<1.e-6
    assert abs(ya(rnew[2])[1]-63.8)<1.e-6
    original_hits=P.cross_all([p[:3]],[q1[:3] for q1 in old if q1[0]!=OEM_OLD],H)
    ok={name for f in original_hits for name in f['parts'] if name!=OEM_OLD}
    # Native stock occupancy of all prior support collars/holes is explicit.
    # Do not ignore a novel pair from the longer axle.
    extra=P.cross_all([rnew[:3]],[s[:3] for s in fresh if s[0]!=OEM_NEW],H)
    bore=verified_bores(H,L,fresh,extra)
    ok|={q['body'] for q in bore}
    remain=[f for f in extra if not (set(f['parts']) & ok)]
    true=R4.type_pair
    R4.type_pair=lambda x:known_factory_changes(x,true,ok)
    res=dict(status='HOLD_R_ONLY_COMPONENT_PATH_REPAIRED_PENDING_TEST_AND_LOCK',
        replaced_no_parallel_overlap=True,published_donor_commit=S.COMMIT,
        old_R6_invalid_support_volume=q,R6_axle_overlap_explicit_point_in_both_solids=wiso,
        R6_duplicate_half_bush_material_double_claim=second,retained_existing_OEM_donor_bush=SLEEVE_B,
        R8_native_3706_axis_world_centre=rnew[3].tolist(),R8_native_3706_plane_reach_Y_mm=ya(rnew[2]),
        goal='one 6L actual cross axle replaces old 4L + invalid extra 3L; spans all old registered bodies with no extra co-location; Y46 old half bush, two 32056 thickness4 at Y50/54, only Y58 new half bush',
        same_donor_known_stock_mate_count=len(extra)-len(remain),real_old_donor_apertures=bore,novel_hard_inner_pairs=remain,
        declared_matched_legacy_aperture_part_keys=sorted(ok),native_parts_new_stand=newfeet,model_tests=[])
    for y in (0.,24.4,48.8):
        rr=R4.scan(H,F,L,[s[:3] for s in fresh],newfeet,y)
        res['model_tests'].append(dict(tray_mm=y,actual_mesh_results=rr))
        tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps(res,indent=2)+'\n');tmp.replace(out)
        print('R8',y,{k:z.get('no_pair_if_none',[f['parts'] for f in z.get('strict_nonmating',[])]) for k,z in rr.items()},
              'new donor internal', [r['parts'] for r in remain],flush=True)
    for y in (0.,48.8):
        f=out.with_name(out.stem+f'-R-tray{y:g}.mpd')
        d=R5.read_assembly(H,F,donor,newfeet,y)
        H.mpd(d,f)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    p.add_argument('--stock-sources',type=Path,default=D/S.STOCK)
    p.add_argument('--out',type=Path,default=D/'twin-8184-r8-single-through-axis.json')
    q=p.parse_args();run(q.baseline,q.stock_sources,q.out)
