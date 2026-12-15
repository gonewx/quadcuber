"""Stock Technic slider-crank analytical prescreen only; no mate/clearance approval."""
import math
import json

V=[8,16,24]
E=[-8,0,8]
L=[24,32,40,48,56,64,72,80]
R=[90,110,120,140,160,180]
D=[18,20,22,24,28,32]
def f(a,r,l,e):
 y=r*math.sin(a)-e
 return r*math.cos(a)+math.sqrt(l*l-y*y)
def slope(a,r,l,e):
 return -r*math.sin(a)-r*math.cos(a)*(r*math.sin(a)-e)/math.sqrt(l*l-(r*math.sin(a)-e)**2)
allrows=[]
for r in V:
 for l in L:
  for e in E:
   for deg in R:
    a,b=map(math.radians,(90-deg/2,90+deg/2))
    if deg>=160 and l<r*2:continue
    ts=[a+j/360*(b-a) for j in range(361)]
    if max(abs(r*math.sin(t)-e) for t in ts)>=l:continue
    deriv=[slope(t,r,l,e) for t in ts]
    if max(deriv)>=-0.5:continue
    travel=f(a,r,l,e)-f(b,r,l,e)
    if travel<18:continue
    lever_angles=[math.degrees(math.asin((r*math.sin(t)-e)/l)) for t in ts]
    if max(map(abs,lever_angles))>25:continue
    allrows.append(dict(r_mm=r,l_mm=l,guide_offset_mm=e,input_range_deg=deg,travel_mm=travel,
       min_mech_velocity_mm_per_rad=min(map(abs,deriv)),max_mech_velocity_mm_per_rad=max(map(abs,deriv)),
       max_rod_angle_deg=max(map(abs,lever_angles)),window_deg=[90-deg/2,90+deg/2]))
preferred=sorted([x for x in allrows if x['r_mm']==16 and x['input_range_deg'] in (90,110,120) and x['l_mm']>=40],
 key=lambda x:(x['guide_offset_mm']!=0,x['input_range_deg'],x['l_mm']))
out={'scope':'Planar Euler equations on nominal 8mm stock grid; not native-mesh packaging, force, LEGO fit, hard-stop, play, or autonomous motion proof.',
'linear_stroke_rule':'gear-free alternative, two independent inputs remain motor roll and servo slide. Slider requires passive preload or separate staged jaw action.',
'rows':len(allrows),'preferred':preferred[:12]}
print(json.dumps(out,indent=2))
