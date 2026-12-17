"""Old high-tray native entrance and new double-bridge custody assessment. No machine IO."""
from hashlib import sha256
from pathlib import Path
import importlib.util,json,sys
import numpy as np
here=Path(__file__).resolve().parent
suffix=Path('mechanical/experiments/three-way/stock-technic/four-arm')
archive=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here.parents[5]
upper=archive/suffix/'B-upper-handoff/report.json'
bridge=archive/suffix/'B-double-bridge-shoulder/report.json'
expected_upper='382ec511ea5987b94840ad5c98299cd179b14595aef50ad9643f841cc12fe60a'
expected_bridge='8e0317d5b2b7c512717ac53134ad1dec2d13d5eaa146b5f0e532d79f41751810'
assert sha256(upper.read_bytes()).hexdigest()==expected_upper
assert sha256(bridge.read_bytes()).hexdigest()==expected_bridge
x=json.loads(upper.read_text()); y=json.loads(bridge.read_text())
assert x['noCubeInArmToArmSweep'] and not x['actualSupportMeasured'] and x['hardwareCommandsIssued']==0
assert y['guideAtFirstZeroPhaseHardMesh']['externalStatorBoreOverlap_mm']==0
assert y['guideAtFirstZeroPhaseHardMesh']['wingBoreOverlap_mm']==0
assert not y['bridgeAttachmentAxialRetentionProven'] and not y['upperTrayLoadAndInterlockProven']
inward=next(k for k in y['inwardIndependentEndStopRejected'] if k['advanceInward_mm']==24)
assert inward['externalStatorBoreOverlap_mm']==0 and not inward['strict']
src=archive/suffix/'B-upper-handoff/SOURCE-SHA256SUMS'
for l in src.read_text().splitlines():
 h,n=l.split('  ',1)
 assert sha256((archive/n).read_bytes()).hexdigest()==h,n
spec=importlib.util.spec_from_file_location('known_original_build',archive/'mechanical/experiments/three-way/four-arm/build.py')
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B);C=B.C; M=B.M
K=B.index_parts()
fixture=B.frame_parts()+B.pivot_parts()+[p for p in C.core_parts(0) if B.ROLE[p.note]!='lever']+B.lever(0)+K
assert len(fixture)==311
key_records=[dict(original_mesh=p.name,original_role=p.note,native_center_XYZ_mm=(p.pos*.4).tolist())for p in K]
eps=1.e-5
lo=np.array([-28.,-128.,-28.])+eps
hi=np.array([28.,28.,28.])-eps
def clip(v,i,k,sign):
 out=[]
 for p,q in zip(v,np.roll(v,-1,axis=0)):
  p_in=sign*(p[i]-k)>=0
  q_in=sign*(q[i]-k)>=0
  if p_in:out.append(p)
  if p_in!=q_in:out.append(p+(q-p)*(k-p[i])/(q[i]-p[i]))
 return np.array(out).reshape((-1,3))
def scan(ang):
 group=fixture+C.state_parts({a:(M.OPEN_S,ang[a])for a in M.ARMS},candidate=True)
 hits=[]; count={}
 for p in group:
  arm=p.arm or 'fixture'; i=count.get(arm,0); count[arm]=i+1
  native=C.world(p);best=None
  for t in np.flatnonzero(((native.min(1)<hi)&(native.max(1)>lo)).all(1)):
   q=native[t]
   for axis in range(3):q=clip(clip(q,axis,lo[axis],1),axis,hi[axis],-1)
   if len(q)<3:continue
   z=q[np.argmin(q[:,1])]
   if best is None or z[1]<best[0][1]:best=(z,t,q)
  if best is not None:
   z,t,q=best
   hits.append(dict(id=arm+str(i),part=p.name,note=p.note,
     material='nominal rubber' if p.name=='50945_nominal.dat' else 'hard plastic model',
     tri_index=int(t),native_triangle=native[t].tolist(),
     earliest_vertex_in_interior_sweep_XYZ_mm=z.tolist(),
     cube_Y_center_at_first_entry_contact_mm=float(z[1]-28.),clipping_contour_mm=q.tolist()))
 return sorted(hits,key=lambda h:(h['cube_Y_center_at_first_entry_contact_mm'],h['id']))
nominal=scan(dict.fromkeys('RLFB',50))
static_wrong=scan(dict.fromkeys('RLFB',50)|{'F':0})
assert not nominal and len(static_wrong)==5
hard=next(i for i in static_wrong if i['material']=='hard plastic model')
assert hard['id']=='F152' and hard['part']=='42610.dat'
assert abs(hard['cube_Y_center_at_first_entry_contact_mm']+82.4995435996114)<1e-9
assert static_wrong[0]['id']=='F153'
assert len(x['lockedCageWasAbsentDuringFreeSweeps']['B'])==26
assert len(x['lockedCageWasAbsentDuringFreeSweeps']['F'])==26
result=dict(status='HOLD BEFORE LOWERING: B DOUBLE BRIDGE CAN APPROACH BUT IS NOT A TRUE END BLOCK OR LOAD HANDOFF',
 fixed_git_source_commit='0a0a0fba221b335f88fe62a96f172432de038706',
 source_SHA256=dict(cad_manifest=sha256(src.read_bytes()).hexdigest(),B_high_report=expected_upper,new_B_double_bridge_report=expected_bridge),
 nominal=dict(old_high_fixture_count=311,old_upper_keys=key_records,old_full_open_stroke_mm=M.OPEN_S*.4,
    native_axis='Y physically down',ideal_cube_mm=56,all_open_park_deg=50,
    in_center_Y_mm=[-100.,0.],out_center_Y_mm=[0.,-100.],interior_clip_mm=eps,physical_clearance_margin_proven=False,
    strict_mesh_contacts=nominal,only_continuous_static_vertical_union=True),
 rejected_F0_shortcut=dict(state={'R':50,'L':50,'F':0,'B':50},change_to_tray_or_parts=False,
    removes_F_reindex_nominally_but_blocks_entrance_and_exit=True,contacts=static_wrong),
 transfer_context=dict(old_B_then_F_empty_samples_each=26,samples_omit_cube_and_working_lock=True,
    current_B_double_bridge_cannot_borrow_old_cassette_clearance=True,outward_first_zero_phase_guide_overlap_mm=0.,
    inward_24mm_guide_overlap_mm=0.,claims_actual_machine_or_automatic_rollback=False),
 custody_contract=dict(
    forward=[
    'HIGH CUSTODY: actual high pressure support, both true upper retentions, and stable actual load. An open route alone is not a retainer.',
    'RETURN WHILE HIGH: moving B/F free of any external work lock, independent B50 to true0 then F50 to0 with tray still holding. Empty sample sweep cannot authorize loaded return.',
    'OVERLAP: B true0 independently read, both independent response stops and static root verified, F/B actual load acceptance while D still holds.',
    'LOWER: only after overlap, and verified actual tray path with all remaining locks, may release high retentions for any lowering. Current stop is before this event.'],
    reverse=[
    'KEEP WORK CUSTODY until loaded rise is cleared and tray actually returns to high; do not release work lock or grip based on command.',
    'HIGH RECEIVES: true seat and both physical retentions, real supported load, overlap verified before the working grips or stop can release.',
    'Only then unloaded-of-load grip/lock release under verified clearance; F0 to50 then B0 to50 would still need real allowed sweep. D remains load carrier.',
    'EXIT remains supervised by actual independent support acceptance in the recipient. A reverse geometric corridor does not certify real handoff.'],
    uncertain='HOLD at last independently proven mechanical support. No action to guess where the load is, no freeing restraints, no inference that software stop keeps load.'),
 scope='No physical experiment, machine command, R clamp error sweep, altered latch, or repository change.')
print(json.dumps(result,indent=2,allow_nan=False,ensure_ascii=False))
