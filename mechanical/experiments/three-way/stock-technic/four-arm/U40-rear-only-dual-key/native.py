#!/usr/bin/env python3
"""45590 two-key cross-W face-pad, with shorter hard rails and original 32mm input links."""
import argparse,hashlib,json,math,subprocess
from pathlib import Path

import numpy as np

import geometry as G
from face_helpers import face_area

S='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
PFX='mechanical/experiments/three-way/stock-technic/four-arm/'
BEAM=np.array([[0.,0.,1.],[1.,0.,0.],[0.,1.,0.]])
AXW=np.array([[0.,0.,1.],[0.,-1.,0.],[1.,0.,0.]])
# Canonical x towards cube, y outward from cube face, z along ±W. All 4x index matrices proper.
BRACKET=np.column_stack([[-1.,0.,0.],[0.,0.,1.],[0.,1.,0.]])
I=np.eye(3)
OLDREMOVE={137,138,139,140,141,142,143,144,145,146,147,148,149,150,151,152,153,154,159,160,161,162}
def sha(B):return hashlib.sha256(B).hexdigest()
def git(P,*arg):return subprocess.check_output(['git','-C',str(P),*arg])
def Z(a):
 c,s=math.cos(a),math.sin(a)
 return np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
def load(base,src):
 M=G.load(base)
 names=json.loads(git(src,'show',f'{S}:{PFX}asset-sources.json'))
 used={}
 for n in sorted(names):
  B=git(src,'show',f'{S}:{PFX}ldraw/{n}')
  assert names[n]['sha256']==sha(B)
  M.files[n]=B.decode('utf-8-sig').splitlines()
  used[PFX+'ldraw/'+n]=sha(B)
 n=PFX+'b2/ldraw/24316.dat'
 B=git(src,'show',f'{S}:{n}')
 assert sha(B)=='9dc8ccbeff15c6a7ef20e9109d8d5eac17a4ef9e9a7ff229cec58a56880062f0'
 M.files['24316.dat']=B.decode().splitlines()
 used[n]=sha(B)
 for n in ['45590.dat','24316.dat','32316.dat','41677.dat','3705.dat','32524.dat','3673.dat','32523.dat']:
  assert len(M.mesh(n))>0
 return M,used
def mk(M,n,pos,r):
 assert abs(float(np.linalg.det(r))-1)<1e-9
 return n,M.mesh(n)*.4@r.T+pos
def beta(x):
 D=math.hypot(x-64.,32.)
 return math.atan2(-32.,x-64.)+math.acos((D*D+24.**2-40.**2)/(2*24.*D))
def build(M,f,tip):
 assert f>=0 and f<=1 and tip==40
 P={i:p for i,p in enumerate(M.state_parts({'R':(f*M.m.OPEN_S,0.)}),1) if p.arm=='R'}
 X=P[156].pos*.4
 angle=beta(X[0])
 old={i:(p.name,M.world(p))for i,p in P.items() if i not in OLDREMOVE}
 added={}
 data={}
 for sg,u,o,j,key in [(1.,121,159,160,'bottom'),(-1.,129,161,162,'top')]:
  # Native closed 32524 radius follows old angle; replace pose to drive revised output.
  Ax=np.array([64.,32.*sg,0.])
  # Lower jaw world x points inward, lower outward +V; upper flips z for proper orientation.
  J=Z(angle*sg)@np.diag([-1.,sg,-sg])
  j0=np.array([0.,0.,0.]); pivot=(P[u].pos*.4)
  assert np.allclose(pivot,Ax)
  # new arm uses unchanged central beam at pivot, private cross orientation about actual W
  Cmat=np.column_stack([J[:,1],J[:,2],J[:,0]])
  assert np.linalg.det(Cmat)>0
  added[str(u)+'-existing-rocker-reindexed']=mk(M,'32524.dat',Ax,Cmat)
  old.pop(u)
  def add(i,n,t,r):
   added[key+'-'+i]=mk(M,n,Ax+J@t,J@r)
  for wi in (-1.,1.):
   w=int(wi)
   for x0 in (16.,24.):
    add(f'root-strut-{int(x0)}-{w}','41677.dat',np.array([x0,0.,14.*w]),BRACKET@np.diag([-1.,1.,-1.]))
   # 3L thick stock rail has three native holes U16/U24/U32.
   add(f'pad-side-rail-{w}','32523.dat',np.array([24.,-8.,8.*w]),BEAM)
  for x0 in (16.,24.):
   add(f'root-long-axle-{int(x0)}','3705.dat',np.array([x0,0.,0.]),AXW)
   add(f'upper-root-link-axle-{int(x0)}','3705.dat',np.array([x0,-8.,0.]),AXW)
  add('two-eye-pad','45590.dat',np.array([tip-8.,-8.,0.]),I)
  # Heads opposite; front axle needs a new bracket. Do not call this proposed state captive.
  for idx,xi in enumerate((tip-8.,float(tip))):
   flip=1 if idx==0 else -1
   R=AXW if flip==1 else AXW@np.diag([-1.,1.,-1.])
   add(f'pad-key-{idx}','24316.dat',np.array([xi,-8.,.8*flip]),R)
  H=Ax+J@[-24.,0.,0.]
  Rvec=(H-X);Rvec[2]=0.;Rvec/=np.linalg.norm(Rvec)
  assert abs(np.linalg.norm(H-X)-40.)<=1e-9
  Ln=np.column_stack([np.cross([0.,0.,1.],Rvec),[0.,0.,1.],Rvec])
  assert np.linalg.det(Ln)>0.
  lv=P[o].pos[2]*.4
  Qpos=X+16.*Rvec+[0,0,lv]
  added[key+'-push-link']=mk(M,'32524.dat',Qpos,Ln)
  jp=P[j]
  jp0=H+[0.,0.,jp.pos[2]*.4]
  added[key+'-new-position-old-link-pin']=mk(M,jp.name,jp0,jp.rot)
  data[key]=dict(pivot_MM=Ax.tolist(), input_R156_MM=X.tolist(), swing_link_axis_MM=H.tolist(),
    original_pivot_id=122 if sg>0 else 130, original_front_root_local_x_mm=[16,24],
    arm_local_XYZ_matrix_to_world_R=J.tolist(),
    physical_rail_holes_local_X_mm=[16,24,32],rails_axis_and_pad_eye_direction_local=[0,0,1],
    root_strut_W_faces_outboard_mm=[-16,-12,12,16],two_pad_eyes_local_MM=[[tip-8,-8,0],[tip,-8,0]])
 old |= added
 return angle,data,old,added
def gap(T,s,face='target'):
 # Clip original triangle surfaces to ideal R target layer face projection; interior depth means modeled
 # intrusion of rigid pad geometry, not contact pressure. Use finite true disc surfaces.
 lo,hi=([G.SEAM,-1e6,-G.SEAM],[28.,1e6,G.SEAM])
 hit=[]
 sx=(T[...,0].max(1)>=lo[0])&(T[...,0].min(1)<=hi[0])&(T[...,2].max(1)>=lo[2])&(T[...,2].min(1)<=hi[2])
 Q=np.flatnonzero(sx)
 for i in Q:
  A=list(T[i])
  for k in [0,2]:
   A=G.clip(G.clip(A,k,lo[k],1),k,hi[k],-1)
   if not A:break
  if A:
   q=min(A,key=lambda p:s*p[1])
   hit.append((float(s*q[1]-28.),int(i),q.tolist()))
 return min(hit) if hit else None
def hits(A,B,H):
 # Identify actual old or new collision without reporting a coarse envelope as a strict point.
 x={}
 for i in A:
  for j in B:
   if i==j:continue
   a,b=H[i][1],H[j][1]
   if np.any(np.minimum(a.max((0,1)),b.max((0,1)))-np.maximum(a.min((0,1)),b.min((0,1)))<=G.EPS):continue
   hit=G.strict(a,b)
   if hit:x[str(i)+' × '+str(j)]=dict(part_ids=[H[i][0],H[j][0]],**hit)
 return x
