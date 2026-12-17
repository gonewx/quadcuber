#!/usr/bin/env python3
"""Small reproducible native MPD, only five frozen no-cube inspection frames."""
import argparse,hashlib,json,importlib.util
from pathlib import Path
import numpy as np
from native_palm_geometry import name,open_palm
D=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('prior',D/'middle-band-audit.py')
M=importlib.util.module_from_spec(S);S.loader.exec_module(M)
OLDSHA='db04cb3231dcb973518e680ac2c977b1d1d04f1980a1229280705add250b1da9'
def num(x):
 x=round(float(x),11)
 return '0' if x==0 else str(x)
def read_mpd(p):
 sec={};tag=None
 for l in p.read_text().splitlines():
  if l.startswith('0 FILE '):tag=name(l[7:]);sec[tag]=[]
  elif l.startswith('0 NOFILE'):tag=None
  elif tag is not None:sec[tag].append(l)
 return sec
def dep(l):
 p=l.split()
 return name(' '.join(p[14:])) if p and p[0]=='1' else None
def main(root,baseline,proof,output):
 master=root/M.SOURCE
 assert hashlib.sha256(baseline.read_bytes()).hexdigest()==OLDSHA and hashlib.sha256(master.read_bytes()).hexdigest()==M.FBSHA
 data={**read_mpd(master),**read_mpd(baseline)}
 old=data['a_zero.ldr']
 changes=json.loads(proof.read_text())['inspection_native_poses_registration']
 lead=np.diag([1,-1,-1])
 rows=['0 FILE opposed-middle-cad-proof.ldr',
 '0 Static native empty-palm frames. Open by default and choose the named submodel as desired.',
 '0 Insertion of OEM pins, positive hold, common-angle closure, actual sensing and motion are not approved.',
 '1 16 0 0 0 1 0 0 0 1 0 0 0 1 '+changes[0]['label'].lower()+'.ldr','0 NOFILE']
 needed={j for x in old if (j:=dep(x))}
 for f in changes:
  rows+=['0 FILE '+f['label'].lower()+'.ldr','0 Original 204 pieces plus real OEM locators, no cube object.',*old]
  for key,items in f['OEM_data_only_no_cube_or_control'].items():
   for a in items:
    needed.add(a['part'])
    center=2.5*lead@np.asarray(a['center_world_xyz'])
    tr=lead@np.asarray(a['raw_local_ldraw_basis_to_world'])
    assert abs(np.linalg.det(tr)-1)<1.e-8
    color=25 if a['part']=='11478.dat' else (3 if a['part']=='15100.dat' else 46)
    rows+=['0 QC '+a['id'],'1 '+str(color)+' '+' '.join(map(num,[*center,*tr.ravel()]))+' '+a['part']]
  rows+=['0 NOFILE']
 seen=set()
 while needed:
  k=needed.pop()
  if k in seen:continue
  seen.add(k)
  for x in data[k]:
   if (n:=dep(x)) and n not in seen:needed.add(n)
 for k in sorted(seen):rows+=['0 FILE '+k,*data[k],'0 NOFILE']
 output.write_text('\n'.join(rows)+'\n')
 digest=hashlib.sha256(output.read_bytes()).hexdigest()
 ref=open_palm(baseline,sha=OLDSHA,scene='a_zero.ldr',count=204)
 N=M.local_oem(baseline,master,['15100.dat','11478.dat','32073.dat','32123a.dat'])
 for f in changes:
  r=open_palm(output,sha=digest,scene=f['label'].lower()+'.ldr',count=216)
  assert len(set(r)-set(ref))==12
  for k in ref:assert np.array_equal(r[k]['mesh'],ref[k]['mesh']),(f['label'],k)
  for i in f['OEM_data_only_no_cube_or_control'].values():
   for p in i:
    expect=M.addpose(N[p['part']],p['raw_local_ldraw_basis_to_world'],p['center_world_xyz'])
    observed=r[p['id']]['mesh']
    assert np.allclose(observed,expect,atol=1.e-8,rtol=0),(f['label'],p['id'])
 print(len(changes),'MPD frames, 216 stock pieces each; original 204 verified untouched at every triangle. MPD sha256',digest)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('baseline',type=Path);p.add_argument('proof',type=Path);p.add_argument('--mpd',type=Path,required=True);a=p.parse_args()
 main(a.root,a.baseline,a.proof,a.mpd)
