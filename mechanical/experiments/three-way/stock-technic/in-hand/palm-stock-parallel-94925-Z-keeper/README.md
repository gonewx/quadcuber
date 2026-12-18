# 原厂14720 双根挡圆枢 Z 逃 (HOLD)

这不是老3706轴的独立防拔。只对原水平H/长32316混合装入版本的外置圆枢边车增两个三件试片，装一个挡件不拆原上下横桥、固定底或原四柱。未连接动力/末端、未做实物测试或推送。当前名义挡面和装序仅证明圆枢边车这个局部。

- 新挡每侧 **1×14720横H + 2×6558**，跨原真实固定内外64179的两 Z 孔。孔轴X72/104,Y−72,Z−16/+32；挡板中心 X88,Y−72,Z−32/+48，长销沿 Z 中心 −24/+40。两根不是同一轴或同一孔；有共同原掌框与原厂弹性销，未证明任失一销仍保护。
- 原边车H主件在移除中心销约束的 CAD 平移挑战里，名义不碰、Z signed .400 仍无严格相交，.425 双签均有真面。外移动载至新增横H跨两个固定旧64179；内移动载至现有中央15100原吊接。Z0向外例 [86.8136,−69.0359,−28.4]、向内 [86.5853,−90.8294,−19.975]；Z16签向反过来，例 [83.326,−70.6223,44.4]、[86.5853,−90.8294,35.975]。探针0.025不是制造公差；原新护架/插销的承载、松脱、撞击与实际开口未测。
- 对**仍约束在前案±5.125°范围**的边车，用真面平面并集验证接触区域，在每0.25°区间移动边界用0.125°半格上界。四个签向/端面组合均无遗漏区；从试点至真边界最低外.612116 mm、内.196760 mm，半格移动上界各.046864/.028425 mm。它只约束该角区的Z逃，不证明有限Z错位时先前的硬挡角是否不变；不升级之前的2.149齿带推算。
- 两新增横挡虽各自终态所有非配合严格交线0，但 **Z0、Z16在保留老部件时装序不同**。Z16横挡、两只长6558均从外侧+Z以26 mm完全进退，相邻新旧件在位时无非配合严格交线；Z0按镜像外Z进，横挡余15.5 mm撞旧《long_40490_1/-1》[70.6223,−76.674,−43.6]；X72长销外向余20 mm也撞该件。不会删掉上/下旧桥或旧40490伪作可装。Z0找到完整拆出：原两轴、旧桥、边车、四柱、Z16挡都保留；先将两销朝盒内+Z反退26 mm，再将横挡升+Y 24 mm、移−Z 40 mm、再升+Y 40 mm。各段以0.125 mm取样均无非配合严格交线，终态 Y−19.6..3.6/Z−76..−68。安装可反向重放并由盒内向−Z把两销推入。若不横移而继续竖拔，24.875 mm已碰旧上杯壳，不能取代这套装序。配合扣唇被认可为OEM弹性连接，工具/手位、夹具误差、真实强度没有测。
- 新件最低Y−83.6、两裸3706上界Y−85.6、净分离2.0 mm，原轴沿X窜动不会被新增挡抓住。边车防Z窜与输出轴X防拔是两个不同问题。外挡的每枚长销抽取两个104三角的真扣唇端部：名义无严格交线，向相应孔壁拔出方向.025 mm两端都真咬，反向.025均无。从几何上可见不是仅靠轴套摩擦；不代表真实防脱承力、力矩或整机验收。

## 重放

这是源包，不含任何原厂或衍生网格，不会下载或修改工作树。设
`QC_BASELINE_C5835D` 为固定 c5835d 树绝对路径，
`QC_PALM_EXTRACT` 为被冻结的 `extract.cjs` 绝对路径，
`QC_PALM_HELPER` 为被冻结的 `native_palm_geometry.py` 绝对路径。
需要 Python 3、NumPy、SciPy、Node.js 和系统 GEOS，另保留本目录相邻的
`palm-stock-parallel-94925-offaxis/audit.py`（它为 `guard.py` 和 `lips.py` 提供原件读取）。
外部两份辅助源不在本包。如果它们未准备好，可以检查冻结观测，但不能称已重跑全路径。

初始干净 Git 树没有 `viewer/meshes.js` 缓存。本仓
`native-viewer/preflight/prepare_pinned_inputs.py` 可从已有签名源准备 c5835d 输入；
只将输出树中该固定 c5835d 目录用作参数，不提交缓存。
`verify-inputs.py` 逐字节校验准备后的缓存、模型及所有共通原件源。

从本目录执行：

```bash
set -euo pipefail
: "${QC_BASELINE_C5835D:?fixed source tree}" "${QC_PALM_EXTRACT:?fixed palm extractor}" "${QC_PALM_HELPER:?fixed geometric helper}"
python3 -B verify-inputs.py "$QC_BASELINE_C5835D" "$QC_PALM_EXTRACT" "$QC_PALM_HELPER"
sha256sum -c SHA256SUMS
export PYTHONPATH="$(dirname "$QC_PALM_HELPER")" OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for f in static.py alternate.py service-final.py service-Z0-staged.py; do
  python3 -B "$f" "$QC_BASELINE_C5835D" "$QC_PALM_EXTRACT"
done
python3 -B guard.py "$QC_BASELINE_C5835D"
python3 -B lips.py "$QC_BASELINE_C5835D"
```

仓快照：`c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f`。原部件Mesh留在仓源（14720 作者 Philippe Hurbain、6558 James Jessiman，原LDraw许可证CC BY 4.0），不复制授权不明网格。辅助 `extract.cjs` SHA 6d588e7aad39127273ff6f3e4d345cea6047768993bc6e710b9dd9a7aa479510、`native_palm_geometry.py` 0bf8b2358969853b3edcffe2c7b54dd765a15d27668fddc59381d2decea99ba6；`guard.py` 还读取同级已冻 `palm-stock-parallel-94925-offaxis/audit.py` 和系统GEOS。
