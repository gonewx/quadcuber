# Read-only offline witness. Usage: python p79-passive-stock-verify.py /path/to/complete-ldraw.zip /path/to/native_check_module_parent
# Bare witness only. Includes original tessellation; it is not a commanded motion or a mass model.
from functools import lru_cache
import numpy as np, json, sys, zipfile
sys.path.insert(0,sys.argv[2])
from native_check import crossing,gap
lib=zipfile.ZipFile(sys.argv[1]);index={a.lower():a for a in lib.namelist()}
def lines(s):return [l.strip().split(maxsplit=14) for l in s.splitlines() if l.strip()]
def decode(ref):
 for prefix in ('ldraw/parts/','ldraw/p/'):
  n=prefix+ref.lower().replace(chr(92),'/')
  if n in index:return lib.read(index[n]).decode('latin1')
 raise KeyError(ref)
def pos(a):
 t=np.array([float(x) for x in a[2:14]]);return t[:3],t[3:].reshape(3,3)
@lru_cache(None)
def geometry(ref):
 all=[]
 for a in lines(decode(ref)):
  if a[0]=='1':
   t,m=pos(a);all.append(geometry(a[14])@m.T+t)
  elif a[0] in ('3','4'):
   xyz=np.array([float(x) for x in a[2:]]).reshape(-1,3);all.append(xyz[None] if len(xyz)==3 else xyz[[[0,1,2],[0,2,3]]])
 return np.concatenate(all) if all else np.empty((0,3,3))
def frames(s, label, t=np.zeros(3), m=np.eye(3)):
 result=[]
 for a in lines(s):
  if a[0]!='1':continue
  tr,rot=pos(a)
  b=geometry(a[14])@(m@rot).T+tr@m.T+t
  result.append((label+':'+a[14]+':'+str(len(result)+1),b))
 return result
from pathlib import Path
models=(Path(__file__).with_name('author-flipper-rails-p65.ldr').read_text(),Path(__file__).with_name('author-flipper-p79-stock-joints-witness.ldr').read_text())

def scan(a,b):
 bo=[];ct=0
 for na,xa in a:
  for nb,xb in b:
   if gap(xa,xb)>1e-8:continue
   ct+=1;x=crossing(xa,xb)
   if x is not None:bo.append([na,nb,x])
 return {'AABB':ct,'crossings':bo}
RAILS=frames(models[0].replace('-90 ','-80 ').replace('90 ','80 '),'rails')
MODULE=frames(models[1],'joint')
PIVOT=np.array([0,152,24])
def is_passive(name):
 return '32068.dat' in name or '55013.dat' in name or name.endswith('32271.dat:9') or name.endswith('32271.dat:10')
def pose(deg):
 t=np.radians(deg); c,s=np.cos(t),np.sin(t)
 r=np.array([[1,0,0],[0,c,-s],[0,s,c]])
 return [(n,(v-PIVOT)@r.T+PIVOT if is_passive(n) else v) for n,v in MODULE]
def contact(deg):
 p=pose(deg)
 pairs=[(n,b) for n,b in p if is_passive(n)]
 fixed=[(n,b) for n,b in p if not is_passive(n)]
 return scan(pairs,fixed)
if __name__=='__main__':
 neutral=scan(MODULE,RAILS)
 assert neutral['AABB']==14 and not neutral['crossings'],neutral
 assert not contact(0)['crossings']
 assert len([k for k in contact(.0001)['crossings'] if '55013.dat' in k[0]])==2
 assert len([k for k in contact(3)['crossings'] if '32068.dat' in k[0]])==2
 for deg in (0,2,3,5):
  print(json.dumps({'relativeAngleDeg':deg,'moduleToRails':scan(pose(deg),RAILS),'movingToFixed':contact(deg)}))
