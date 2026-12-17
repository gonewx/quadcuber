#!/usr/bin/env python3
"""A build-free, legible reference illustration based on the numeric audit."""
import html,json,sys
D=json.load(open(sys.argv[1]))
E=next(q for q in D['readout'] if q['wing']=='R'and q['W_side']==1)
P=E['points_in_one_local_near_eye']
w0,v0=85.,440.
X=lambda w:w0+w*24.
Y=lambda v:v0+(v+28.)*13.
def txt(x,y,t,f=18,c='#e7ecf5',b=False):
    weight=' font-weight="700"'if b else ''
    return f'<text x="{x:.2f}" y="{y:.2f}" font-size="{f}" fill="{c}"{weight}>{html.escape(t)}</text>'
def ln(a,b,c,d,col,width=2,dash=''):
    return f'<line x1="{a:.2f}" y1="{b:.2f}" x2="{c:.2f}" y2="{d:.2f}" stroke="{col}" stroke-width="{width}"'+(f' stroke-dasharray="{dash}"'if dash else '')+'/>'
def dot(x,y,c):
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="6" fill="{c}"/>'
s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1010 555" role="img" aria-label="四臂同视场参考线，正确深度与视差反例">',
   '<rect width="1010" height="555" rx="18" fill="#121a29"/>',
   '<g font-family="Noto Sans CJK SC, sans-serif">',txt(45,54,'四臂 A/B：同视场，分深度',34,b=True),
   txt(45,88,'原 R 正 W 侧   •   真实原件示例，虚拟方缝   •   不是夹持放行',17,'#9caac3'),
   '<rect x="42" y="121" width="512" height="371" rx="14" fill="#1b2639"/>',
   '<rect x="570" y="121" width="395" height="371" rx="14" fill="#1b2639"/>',
   txt(65,150,'W–V 局部侧剖（非相机图）',19,b=True),txt(600,150,'把叉边误投到方顶会怎样？',19,b=True)]
s.append(ln(X(0),Y(-28),X(17.8),Y(-28),'#99a6c0',2))
s.append(txt(X(0)+6,Y(-28)+30,'真实比较必须在共同标定坐标，按各自深度还原',14,'#a8b5cd'))
spec=[('visible_tire_crown_outer_width_only','胎冠可见，不是压接','#ffd179',10),
      ('hard_fork_side_boundary','原硬叉外缘','#76c4ff',12),
      ('virtual_seam_match_U_of_fork','理想层缝锚','#91ebbe',-10)]
dots={}
for key,label,col,d in spec:
    u,v,w=P[key]['point_UVW_mm'];x,y=X(w),Y(v);dots[key]=(x,y)
    s.extend([dot(x,y,col),txt(x+10,y+d,label,16,col)])
x,y=dots['hard_fork_side_boundary'];xS,yS=dots['virtual_seam_match_U_of_fork']
s.extend([ln(x,y,x,yS,'#76c4ff',1,'5 5'),ln(x,yS-27,xS,yS-27,'#91ebbe',4),txt(x-37,yS-40,'1.333 mm',16,'#91ebbe',True)])
s.extend([dot(X(3),Y(-28),'#f1818c'),txt(X(3)-41,Y(-28)-12,'贴面胎边：两眼遮挡',15,'#f1818c')])
p=E['wrong_top_plane_hard_margins_mm']
s.extend([txt(400,413,'+W →',16,'#9caac3'),txt(600,203,f"近眼：假余量 +{p['near_eye']:.3f} mm",23,'#ffd179',True),
          txt(600,244,f"远眼：假跨缝 {p['far_eye']:.3f} mm",23,'#f1818c',True),
          txt(600,282,'两者都发生在零像素误差时。',16,'#a8b5cd')])
for i,r in enumerate(E['B_software_only_comparison_examples']):
    lo,hi=r['delta_interval_mm']
    s.append(txt(600,340+44*i,f"模拟改善 +{r['pure_synthetic_point_change_mm']:.2f}：[{lo:+.3f}, {hi:+.3f}]",18,
                 '#91ebbe'if lo>0 else '#ffd179',True))
s.extend([txt(600,451,'实际差下界须 >0；遮挡或深度未知记 NA。',15,'#a8b5cd'),
          txt(43,529,'资料图只画一侧；现场须用真实层缝、同一工况及独立误差预算。',15,'#9caac3'),'</g></svg>'])
print('\n'.join(s))
