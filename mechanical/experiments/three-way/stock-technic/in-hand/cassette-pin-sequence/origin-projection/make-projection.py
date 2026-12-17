#!/usr/bin/env python3
"""Actual LDraw Type-1 origin projection. No meshes, no 3D, no motions."""
import argparse
from hashlib import sha256
from html import escape
import json
from pathlib import Path

ORIGINS_SHA256='7dfe225dbbcc435ffc14108b5553285f24272b587e86753b45417d3d3d824fd7'
SPECS=(('palm-35-no-carrier-pins-static.ldr','c4e4799ca34ae1f7f54c6470ebdad43bca9f377fb0c8a3af0a485b0ec6e68b3c',35),
       ('palm-39-nominal-closure-static.ldr','c1f88264ef9433bb17e634e1be85afb7f39c271bd0f402353ba0ddbb989264f4',39))
CASES=(('A','缺四枚盒销','35 件 · 到座 0 mm，停在当前证据'),('B','四销名义在位','39 件 · 独立静态参考，不是下一步'))
C={'ink':'#14253b','sub':'#4b5c72','blue':'#155689','muted':'#697b8f','grid':'#e4ebf1','stronggrid':'#b0c7d8',
   'paper':'#f3f7fb','card':'#ffffff','outline':'#ccdae5','box':'#18847e','support':'#3568bf','pin':'#b9571e','pinbg':'#fff0e5','badge':'#e8f1f9'}

def need(c,n):
    if not c:raise ValueError(n)

def field(dir, name, h, n):
    b=(dir/name).read_bytes();need(sha256(b).hexdigest()==h,'not the exact refs-only root: '+name)
    ls=b.decode().splitlines()
    need(all(l.startswith(('0 ','1 ')) and not l.startswith(('0 FILE','0 !DATA')) for l in ls),'not reference-only lines')
    lines=[l for l in ls if l.startswith('1 ')];need(len(lines)==n,'expected native instance count')
    q=[]
    for li in lines:
        parts=li.split();need(len(parts)==15,'invalid LDraw type-1 row')
        x,y,z=map(float,parts[2:5]); xyz=[round(.4*x,6),round(-.4*y,6),round(-.4*z,6)]
        q.append((parts[-1],xyz))
    return lines,q

def from_numeric_lock(refs=None):
    raw=(Path(__file__).resolve().parent/'palm35-39-origins.json').read_bytes()
    need(sha256(raw).hexdigest()==ORIGINS_SHA256,'not the original numerical reference lock')
    d=json.loads(raw); marks=d['common35']; extras=d['additionalIn39']
    need(d['schema']=='quadcuber.palm.cassette.frozen-reference-origins/v1' and len(marks)==35 and len(extras)==4,'wrong static input counts')
    def coords(q):
        p,x,y,z=q
        return (p,[round(.4*x,6),round(-.4*y,6),round(-.4*z,6)])
    a=list(map(coords,marks))
    b=a+list(map(coords,extras))
    if refs is not None:
        raw_a, checked_a=field(refs,*SPECS[0]);raw_b, checked_b=field(refs,*SPECS[1])
        need(raw_b[:35]==raw_a and a==checked_a and b==checked_b,'original references do not agree with the numeric lock')
    return a,b


def compose(source=None):
    a,b=from_numeric_lock(source)
    pins=b[35:];need(all(k=='3673.dat' and z==0 for k,(x,y,z) in pins),'not four actual original 3673 pins')
    fit={(x,y) for k,(x,y,z) in pins};need(fit=={(x,y) for x in (-28,28) for y in (88,104)},'pin layout drift')
    floor=[]
    for i in range(0,8,2):
        k,(x,y,z)=a[i];j,(u,v,w)=a[i+1]
        need(k=='3713.dat' and j=='3708.dat' and (x,z)==(u,w),'original pillar pair lost')
        floor.append((x,z))
    need(set(floor)=={(x,z) for x in (-4,4) for z in (-4,4)},'original four support anchors differ')
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1110" viewBox="0 0 1920 1110" role="img" aria-labelledby="title desc">',
         '<title id="title">单掌轴盒｜两张静态定位对照</title>',
         '<desc id="desc">按原厂零件引用的定位原点投影绘制。相同尺度比较35件缺四销和39件四销名义在位；原四柱未撤。不是3D、实际装配或运动示意。</desc>',
         '<style>text{font-family:Noto Sans CJK SC, Noto Sans, sans-serif} .h{font-weight:700} .mono{font-family:Noto Sans Mono CJK SC,monospace}</style>']
    def rect(x,y,w,h,fill,stroke=None,r=0):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"'+(f' stroke="{stroke}" stroke-width="1.5"' if stroke else '')+'/>')
    def line(x1,y1,x2,y2,p,width=1,dash=None):
        out.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{p}" stroke-width="{width}"'+(f' stroke-dasharray="{dash}"' if dash else '')+'/>')
    def text(x,y,value,size=20,color=C['ink'],style='',anchor='start'):
        out.append(f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-size="{size}" class="{style}" text-anchor="{anchor}">{escape(value)}</text>')
    def circle(x,y,r,fill,stroke=None,width=2,dash=None):
        out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{fill}"'+(f' stroke="{stroke}" stroke-width="{width}"' if stroke else '')+(f' stroke-dasharray="{dash}"' if dash else '')+'/>')
    def diamond(x,y,r,color):
        out.append(f'<polygon points="{x-r:.2f},{y:.2f} {x:.2f},{y-r:.2f} {x+r:.2f},{y:.2f} {x:.2f},{y+r:.2f}" fill="{color}"/>')
    rect(0,0,1920,1110,C['paper']);rect(52,40,6,90,C['blue'])
    text(72,64,'QUADCUBER / 局部几何研究',18,C['blue'],'h')
    text(70,117,'单掌轴盒｜两张静态定位对照',49,C['ink'],'h')
    rect(1481,70,383,52,C['pinbg'],r=26);text(1672,104,'二维原点投影 · 不是 3D 或动作',20,C['pin'],'h',anchor='middle')
    text(72,159,'原厂零件定位原点 / 同版、同视角、同尺度 / 两图不连成动作',23,C['sub'])
    for ix,rows in enumerate((a,b)):
        xx=(54,698)[ix];tag,title,sub=CASES[ix]
        rect(xx,194,620,811,C['card'],C['outline'],22)
        rect(xx+28,221,46,43,C['badge'],r=10);text(xx+51,251,tag,24,C['blue'],'h','middle')
        text(xx+86,252,title,30,C['ink'],'h');text(xx+29,285,sub,19,C['sub'])
        x0=xx+310;y0=658;s=3.19
        px=lambda v:x0+v*s
        py=lambda v:y0-v*s
        for x in [-40,-28,-20,0,20,28,40]:
            col=C['stronggrid'] if x==0 else C['grid']
            line(px(x),py(-82),px(x),py(110),col,1)
            if x not in (-20,20):text(px(x),py(-82)+23,str(x).replace('-','−'),16,C['sub'],'mono','middle')
        for y in [-76,-40,0,40,80,88,104]:
            col=C['stronggrid'] if y==0 else C['grid']
            line(px(-47),py(y),px(47),py(y),C['pin'] if y in (88,104) else col,1,'3 6' if y in (88,104) else None)
            if y!=80:text(px(-47)-9,py(y)+5,str(y).replace('-','−'),16,C['pin'] if y in (88,104) else C['sub'],'mono','end')
        text(px(-47)-29,py(110)+4,'Y mm',16,C['sub'],'mono','end');text(px(47)+7,py(-82)+23,'X mm',16,C['sub'],'mono')
        for i,(part,(x,y,z)) in enumerate(rows[:35]):
            x=px(x);y=py(y)
            if i<8:diamond(x,y,5.3,C['support'])
            elif i<22:circle(x,y,4.0,C['muted']);
            else:circle(x,y,4.8,C['box']);
        for n,(part,(x,y,z)) in enumerate(pins,1):
            xp,yp=px(x),py(y)
            if ix:
                circle(xp,yp,10,C['pin'],C['card'],2.6);circle(xp,yp,2.2,C['card'])
            else:
                circle(xp,yp,9,C['card'],C['pin'],2,'3 3')
            text(xp+(-17 if x<0 else 17),yp+5,str(n),16,C['pin'],'h','end' if x<0 else 'start')
        text(xx+26,963,'XY 正视 · 忽略 Z 深度，重合原点可叠在一起。',18,C['sub'])
        text(xx+26,987,'空心圈仅标盒销的位置。' if not ix else '实心圈为这份源中实际存在的定位引用。',18,C['sub'])
    xx=1342
    rect(xx,194,524,382,C['card'],C['outline'],22);text(xx+29,248,'唯一区别：4 条盒销引用',27,C['ink'],'h')
    text(xx+29,284,'件号：原厂 3673 · 四处 Z 均为 0 mm',20,C['sub'])
    for i,(part,(x,y,z)) in enumerate(pins,1):
        yy=310+(i-1)*47;rect(xx+29,yy,41,32,C['pinbg'],r=8);text(xx+50,yy+23,str(i),17,C['pin'],'h','middle')
        text(xx+90,yy+23,f'X {x:+.0f} mm      Y {y:.0f} mm'.replace('-','−'),20,C['ink'],'mono')
    text(xx+29,542,'同源两图其余 35 条引用完全相同。',20,C['sub'])
    rect(xx,599,524,406,C['card'],C['outline'],22);text(xx+29,653,'四根中心柱在两图保留',27,C['ink'],'h')
    text(xx+29,686,'XZ 俯视放大 · 仅显示四柱原点',19,C['sub'])
    ox,oy=xx+163,807;zoom=13
    line(ox-90,oy,ox+91,oy,C['stronggrid']);line(ox,oy-80,ox,oy+80,C['stronggrid'])
    text(ox+100,oy+6,'+X',16,C['sub'],'mono');text(ox-11,oy-88,'+Z',16,C['sub'],'mono')
    for x,z in sorted(floor):
        g,k=ox+x*zoom,oy-z*zoom;diamond(g,k,7,C['support'])
        text(g+(12 if x>0 else -12),k+(22 if z<0 else -10),(f'{x:+.0f}, {z:+.0f}').replace('-','−'),16,C['support'],'mono','start' if x>0 else 'end')
    text(xx+305,751,'蓝菱形：中心柱',19,C['support'],'h')
    text(xx+305,785,'灰点：固定上下文',18,C['muted'])
    text(xx+305,819,'绿点：轴盒部件',18,C['box'])
    text(xx+30,937,'四柱以真实 3713 套与 3708 轴成对。',19,C['sub'])
    text(xx+30,967,'这里显示原点，不是接触面或载荷。',19,C['sub'])
    line(56,1030,1864,1030,C['outline'],1.1)
    text(58,1065,'不展示零件外形、间隙、运动或实际承重。39 件不表示真实装销、接管或可拧 U 层。',22,C['ink'],'h')
    text(58,1098,'坐标：RH +Y 向上，原源 LDraw 0.4 mm/LDU，(X,Y,Z)=(x,−y,−z)×0.4。资产与复算入口见审查说明。',17,C['sub'])
    out.append('</svg>')
    evidence=dict(schema='quadcuber.palm.cassette.2d-origin-projection/v1',authorFrame='RH_Y_UP',projection='XY; secondary XZ pillar view',
       nativeRowsUnchanged=35,pins=[[x,y,z] for _,(x,y,z) in pins],pillarXZmm=sorted(floor),
       files=[dict(name=n,sha256=h,rootCount=v) for n,h,v in SPECS],meshUsed=False,hardwareOrCameraVerified=False,sequenceClaim=False)
    return ('\n'.join(out)+'\n').encode(),evidence

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--verify-refs',type=Path,help='optional authorized original 35/39 refs directory; exact identity only');a.add_argument('--svg',type=Path,required=True)
    a.add_argument('--audit',type=Path,required=True);args=a.parse_args()
    svg,audit=compose(args.verify_refs)
    with args.svg.open('xb') as f: f.write(svg)
    with args.audit.open('x',encoding='utf-8') as f:json.dump(audit,f,indent=2);f.write('\n')
