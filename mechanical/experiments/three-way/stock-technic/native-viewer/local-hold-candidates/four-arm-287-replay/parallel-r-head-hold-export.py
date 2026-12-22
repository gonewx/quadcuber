import sys,numpy as np, itertools
import argparse, hashlib, json
from pathlib import Path
p=argparse.ArgumentParser(description='Export true stock four-arm R parallel-jaw design checkpoint (HOLD).')
p.add_argument('historical_mechanical',type=Path)
p.add_argument('geometry_module_directory',type=Path)
p.add_argument('--travel',type=float,choices=[0,5.4815455,10.963091,11.157798],default=0)
p.add_argument('--strict',action='store_true')
a=p.parse_args()
for file,sha in [('candidate.py','8d8afb59e15e700b29d38a89e32537cba37298ad'),
                 ('inputs/baseline_model.py','aae1f20d27b32b565268c822996623e05d6a838f')]:
 data=(a.historical_mechanical/file).read_bytes()
 assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==sha
sys.path[:0]=[str(a.historical_mechanical),str(a.geometry_module_directory)]
import candidate as C, geometry as G
parts=[]
D=np.diag([1.,-1.,-1.]); S=np.array([[1,0,0],[0,0,-1],[0,1,0]]); Y=np.array([[0,0,1],[1,0,0],[0,1,0]]); Z=np.array([[0,1,0],[0,0,1],[1,0,0]]); A=np.array([[0,-1,0],[1,0,0],[0,0,1]])
def M(n,R,q):
 assert np.isclose(np.linalg.det(R),1)
 out=C.mesh(n+'.dat')*.4@R.T+q
 parts.append(dict(part=n+'.dat',position_mm=q,rotation=R.tolist()))
 return out
news=[('near32278',M('32278',S,[40,0,z]))for z in[-16,16]]+[('far32525',M('32525',S,[40,0,z]))for z in[-56,56]]
news +=[('guide3707',M('3707',Z,[40,y,z]))for y in[-40,-8,8,40]for z in[-36,36]]
for sy,sz in itertools.product([-1,1],repeat=2):
 T=np.array([[0,0,1],[0,-sz,0],[sz,0,0]])
 for n,r,t in [('32140',T,[48,sy*40,sz*16]),('6536',A,[48,sy*48,sz*24]),('front4519',Z,[40,sy*48,sz*20]),('mid4519',Y,[48,sy*44,sz*24]),('rear3705',Y,[64,sy*36,sz*16])]:
  mesh=n[-4:] if n not in ['32140','6536'] else n;news.append((n+f':{sy}/{sz}',M(mesh,r,t)))

# v2 static carriage joints; X pins, shoe spacers, half-bush limits, circular followers.
Q=np.array([[0,1,0],[0,0,1],[1,0,0]])
Xb=np.array([[0,0,1],[0,1,0],[-1,0,0]])
def carriage(travel):
 out=[]
 for sy,sz in itertools.product([-1,1],repeat=2):
  z=sz*(32+travel)
  out.append(('shoe',M('32523',Q,[24,24*sy,z])))
  for k in [16,32]:
   y=k*sy;sgn=(-1 if k==16 else 1)*sy
   out.append(('block',M('6536',np.diag([1.,sgn,sgn]),[40,y,z])))
   out.append(('xaxle',M('3705',np.eye(3),[32,y,z])))
   out.extend(('xbush',M('32123a',Xb,[x,y,z]))for x in [18,30,34,46])
 return out

out=carriage(a.travel)
hits=[]
if a.strict:
 for i,(n,V) in enumerate(news+out):
  for m,T in (news+out)[:i]:
   if h:=G.strict(V,T):hits.append([n,m,h['world_mm']])
ignore=sorted(set(range(120,154))|set(range(158,162))|set(range(163,167)))
result=dict(status="HOLD",historical="c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f",
 units="mm relative to cube center [0,140,0]",arm="R, historical roll 90°, positive X layer",
 remove_historical_R_C_module_indices=ignore,retained_driver_C_module_indices=[154,155,156,157,162],
 travel_mm=a.travel, parts=parts, new_new_strict_intersections=hits if a.strict else None,
 missing=["physical 40mm two-mirror drive linkage", "independent non-friction dual axis capture",
          "whole-machine sweep and practical grip tolerance", "production assembly"])
print(json.dumps(result,ensure_ascii=False,indent=2))
