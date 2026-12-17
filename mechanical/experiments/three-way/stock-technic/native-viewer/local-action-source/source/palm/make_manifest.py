"""Build metadata only for proven native offset poses and explicitly unrelated static holds."""
import hashlib,json,sys
from pathlib import Path
d=Path(__file__).resolve().parent
v=d/"viewer"
o=d/"native"
info=json.loads((o/"fourteen-source-binding.json").read_text())
data=o/"cassette-approach-and-hold-evidence-embedded.mpd"
digest=hashlib.sha256(data.read_bytes()).hexdigest()
assert digest==info["withAllDependenciesSHA256"]
rows=[]
for i,x in enumerate(info["stations"]):
    q=x["offsetAboveYmm"]
    assert x["strictCrossingCount"]==x["carrierPinsInserted"]==0 and x["instances"]==35
    rows.append(dict(id=f"approach-{i:02}",label=f"高于耳座 {q:g} mm · 未装四盒销",
         leaves=35,sha=digest,file=data.name,root=x["root"],
         note=("13件轴盒保留原相对摆位，沿+Y高度坐标到本实算取证点；22件固定参照未动。只查原采样，不插值。"
             +(" 已到0 mm；侧向盒销未装，停在这里，不转层。" if q==0 else "")),
         origin="OPEN-ROOF-CASSETTE-EVIDENCE · 原审计 af68752c… · 同源 offset_above_work_mount_Y_mm"))
base=dict(file=data.name,sha=digest)
refs=[
 dict(id="independent-closed",label="闭合名义参照 · 39件",leaves=39,root="C40-closed-stock-coupon-HOLD.ldr",
      note="此画面是独立的闭合后静态对照，不是装入流程的第15帧。四侧盒销的已插姿态不证明装入顺序和承力。",**base),
 dict(id="no-pin-escape",label="拒绝 · 缺四盒销退出 +8 mm",leaves=35,root="C50-no-carrier-pins-escape-plus8.ldr",
      note="故障反例不是正常流程的一环。安全责任与装入途中+8不同；名义几何恰相同，不借显著运动伪造区别。",rejected=True,**base),
]
for r in refs:r["origin"]="原公开取证包中的C40、C50根逐字保留 · 非原生驱动序列"
variant=[
 dict(id="approach14",label="14个实际复算的入耳样点",note="裸局部、无U层动作，单步走到0 mm即停。不同站间不生成任何帧。",samples=rows),
 dict(id="independent-hold",label="独立对照（不属于装入步骤）",note="切到该组不能继续上一条进路。无动作或运行放行。",samples=refs)]
m=dict(schema=1,families=[dict(id="palm-cassette",label="单掌开放轴盒 · HOLD",variants=variant)])
out=Path(sys.argv[1]) if len(sys.argv)>1 else v/"manifest.json"
out.write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n")
