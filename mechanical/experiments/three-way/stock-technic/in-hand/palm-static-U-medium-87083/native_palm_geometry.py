#!/usr/bin/env python3
"""Read a local sealed LDraw MPD's actual type 1, 3, and 4 faces, in CAD millimetres."""
from collections import Counter
from functools import lru_cache
import hashlib
from pathlib import Path
import numpy as np

SCALE=np.array([.4,-.4,-.4])
SHA='7d3f25c027388af31550090d751b4cbcad3ae8f5bf01851e163a324f1b01fa97'
REL='mechanical/experiments/three-way/stock-technic/in-hand/five-x-level-shoe-two-stops-inspection.mpd'

def name(s):
 return s.strip().lower().replace('\\','/')

def open_palm(path, *, sha=SHA, scene=None, count=435):
 data=Path(path).read_bytes()
 assert hashlib.sha256(data).hexdigest()==sha, 'wrong frozen assembly'
 section=None; table={}; root=None
 for line in data.decode().splitlines():
  if line.startswith('0 FILE '):
   section=name(line[7:]);assert section not in table
   table[section]=[]
   if root is None:root=section
  elif line.startswith('0 NOFILE'):section=None
  elif section is not None:table[section].append(line.strip())
 def xf(q):
  return np.array(q[2:5],float),np.array(q[5:14],float).reshape(3,3)
 @lru_cache(None)
 def load(n):
  r=[]
  for l in table[n]:
   q=l.split()
   if not q:continue
   if q[0]=='1':
    d,m=xf(q);r.extend(load(name(' '.join(q[14:])))@m.T+d)
   if q[0] in ('3','4'):
    v=np.array(q[2:],float).reshape(-1,3)
    r.append(v[[0,1,2]])
    if len(v)==4:r.append(v[[0,2,3]])
  return np.asarray(r).reshape(-1,3,3)
 parts={}
 ident=None
 for s in table[scene or root]:
  if s.startswith('0 QC '):ident=s[5:]
  if s.startswith('1 '):
   q=s.split();d,m=xf(q);n=name(' '.join(q[14:]))
   if ident is None:ident=f"added-stock-{len(parts)+1}"
   assert ident not in parts
   parts[ident]={'part':n,'center_mm':d*SCALE,'mesh':(load(n)@m.T+d)*SCALE,'raw_matrix':m}
   ident=None
 assert len(parts)==count
 return parts

def search_planes(parts,subset=None):
 summary={}
 for i,p in parts.items():
  if subset and not subset(i):continue
  s=np.round(p['mesh'],7)
  summary[i]={'part':p['part'],'r':[[float(a),float(b)] for a,b in zip(s.min((0,1)),s.max((0,1)))],
    'faces':[Counter(s[:,0,k][np.ptp(s[:,:,k],axis=1)<1.e-7]).most_common(5) for k in range(3)]}
 return summary

class Rays:
 def __init__(self,parts):
  self.ids=list(parts)
  self.tri=np.concatenate([p['mesh'] for p in parts.values()])
  self.which=np.repeat(np.arange(len(self.ids)),[len(p['mesh']) for p in parts.values()])
  self.lo=self.tri.min(axis=1)
  self.hi=self.tri.max(axis=1)
 def hit(self,a,b,ext=0.):
  # Only need the segment through the feature, with a tiny extension to
  # classify edge hits. Analytic ray/mesh intersection, double sided.
  a=np.asarray(a,float);b=np.asarray(b,float)
  ab=b-a; length=np.linalg.norm(ab);d=ab/length
  norm=np.abs(d)>1.e-13
  lo=(self.lo[:,norm]-a[norm])/d[norm]
  hi=(self.hi[:,norm]-a[norm])/d[norm]
  T0=np.minimum(lo,hi).max(axis=1);T1=np.maximum(lo,hi).min(axis=1)
  possible=(T0<=T1+1.e-8)&(T1>=-1.e-8)&(T0<=length+ext+1.e-8)
  if len(norm)>np.count_nonzero(norm):
   possible&=np.all((self.lo[:,~norm]<=a[~norm]+1.e-8)&(self.hi[:,~norm]>=a[~norm]-1.e-8),axis=1)
  idx=np.flatnonzero(possible)
  tri=self.tri[idx]
  e=tri[:,1]-tri[:,0];f=tri[:,2]-tri[:,0]
  h=np.cross(d,f);det=np.einsum('ij,ij->i',e,h)
  place=np.abs(det)>1.e-10
  tri=tri[place];e=e[place];f=f[place];h=h[place];det=det[place];idx=idx[place]
  off=a-tri[:,0]
  u=np.einsum('ij,ij->i',off,h)/det
  q=np.cross(off,e); v=q@d/det
  t=np.einsum('ij,ij->i',f,q)/det
  good=np.flatnonzero((u>=-1.e-9)&(v>=-1.e-9)&(u+v<=1.+1.e-9)&(t>=-1.e-9)&(t<length+ext+1.e-8))
  if not len(good):return None
  i=good[np.argmin(t[good])]
  return {'part_id':self.ids[self.which[idx[i]]],'before_target_mm':round(float(length-t[i]),8),
          'point_mm':[round(float(k),8) for k in a+t[i]*d]}

if __name__=='__main__':
 import sys
 p=open_palm(sys.argv[1])
 for k,v in search_planes(p,lambda z:any(i in z for i in sys.argv[2:])).items():
  print(k,v)
