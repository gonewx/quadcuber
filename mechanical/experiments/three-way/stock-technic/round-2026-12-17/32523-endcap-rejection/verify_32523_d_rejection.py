#!/usr/bin/env python3
"""Standalone repo-only counterexample, no other experiment code or network required."""
import functools, hashlib, json, math, pathlib, sys
p=pathlib.Path(sys.argv[1])
data=p.read_bytes()
sha=hashlib.sha256(data).hexdigest()
assert sha=='1664a50d7c2fcc087fef35ca7e1b8ab701066da1fd55c682afbb9cf020b371b6'
def name(s):return s.lower().replace(chr(92),'/')
blocks={};key=None
for row in data.decode().splitlines():
 row=row.strip()
 if row.upper().startswith('0 FILE '):
  key=name(row[7:].strip());blocks[key]=[]
 elif row.upper()=='0 NOFILE': key=None
 elif key and row:blocks[key].append(row)
@functools.cache
def triangles(k):
 out=[]
 for row in blocks[k]:
  t=row.split(maxsplit=14)
  if t[0]=='1':
   tr=[float(w) for w in t[2:5]]
   mat=[float(w) for w in t[5:14]]
   child=name(t[14])
   def xf(v):
    return tuple(tr[j]+sum(mat[3*j+i]*v[i] for i in range(3)) for j in range(3))
   out.extend(tuple(xf(v) for v in tri) for tri in triangles(child))
  elif t[0] in ('3','4'):
   nums=list(map(float,t[2:]))
   v=[tuple(nums[i:i+3]) for i in range(0,len(nums),3)]
   out.append(tuple(v[:3]))
   if t[0]=='4':out.append((v[0],v[2],v[3]))
 return tuple(out)
def clip(poly,i,b,s):
 out=[]
 if not poly:return out
 for u,v in zip(poly,poly[1:]+poly[:1]):
  a=(u[i]-b)*s;c=(v[i]-b)*s
  if (a>=0)!=(c>=0):
   t=a/(a-c)
   out.append(tuple(x+t*(y-x) for x,y in zip(u,v)))
  if c>=0:out.append(v)
 return out
raw=triangles('32523.dat')
assert len(raw)>100
ret={}
for s in (-1,1):
 a=math.radians(25*s);co=math.cos(a);si=math.sin(a)
 Y0,Y1=-28,-28/3
 lo=[-28,Y0,-28];hi=[28,Y1,28]
 ls=[]
 for tri in raw:
  C=[(48-.4*z,-8+.4*x,16*s-.4*y) for x,y,z in tri]
  poly=[(x*co-z*si,y,x*si+z*co) for x,y,z in C]
  for i in range(3):
   poly=clip(clip(poly,i,lo[i],1),i,hi[i],-1)
  if len(poly)<3:continue
  u,y,v=(sum(points)/len(poly) for points in zip(*poly))
  margin=min(28-abs(u),28-abs(v),y-Y0,Y1-y)
  if margin>1e-5:ls.append((margin,[u*co+v*si,y,-u*si+v*co],[u,y,v],C))
 assert len(ls)>0, (s,'missing strict native triangle witness')
 a=max(ls)
 ret[str(s)]=dict(physical_yaw_not_measured_deg=25*s,OEM_cap_model_xyz_mm=a[1],D_local_xyz_mm=a[2],
                  real_OEM_cap_surface_triangle_world_xyz_mm=a[3],
                  minimum_strict_clearance_to_D_prism_plane_mm=a[0],clipped_OEM_triangles_crossing_D_prism=len(ls))
print(json.dumps(dict(status='REJECT_32523_LOWER_CAP_FIXED_EVEN_WITH_IDEAL_ANCHOR',
    source_path=p.name,source_sha256=sha,native_32523_triangle_count=len(raw),
    same_lower_cap_assembly_mirrored_Z_original_shafts=[16,-16],
    verification='A clipped real OEM surface triangle strictly inside ideal 56mm D layer at signed 25 degrees',
    signed_D_strict_counterexamples=ret,physicalAcceptance=False),indent=2))
