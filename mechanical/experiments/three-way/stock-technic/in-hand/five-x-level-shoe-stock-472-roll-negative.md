# 472 件单掌外门：原正向杯架绕 X 转动被拒

**单独补充数字负证，不改低挡断电装配包、任何模型姿态或中央托柱。** 使用已冻结的[472件真原生单帧](five-x-level-shoe-stock-outboard-inspection.mpd)和[低位输入复算](five-x-level-shoe-stock-outboard-notes.md)。保持Y −0.4mm的平台低挡及X行程0。归属假设：同侧转盘杯绕世界X轴、过魔方中心旋转；同侧真实EV3和同轴支承框不随杯转。仅转动472外门模块新接到杯上的七件；这条子集已有反例，不把其他结构的未知误作通过。

| 世界X转角 | 真零件 | 原仓坐标见证（mm） |
|---|---|---|
| −23.5°，负向 0.5°补采的首个严交样点 | 门外32123a轴套 x-p-level-472-cover-outboard-collar × 旧32523竖梁 coax-shaft-upright-104-1 | [112.6324487, -19.4742446, 27.96811] |
| +62.5°，正向 0.5°补采的首个严交样点 | 固定轮87083轴 x-p-level-472-outward-shoulder-87083 × 旧32523竖梁 coax-shaft-upright-80--1 | [87.5717745, -19.5148521, -25.0155277] |
| +65°，另一个外门的明确反例 | 真41677门 x-p-level-472-outboard-removable-41677 × 旧32523竖梁 coax-shaft-upright-104--1 | [108.7631782, -17.5115386, -27.1423288] |

每侧从 −180°到+180°按5°扫描73个姿态。X正侧26个姿态见严格原生三角交叉；X负侧没有对称安装同款的真实EV3同轴框，0个命中不能读作负侧实机安全。0.5°补采是上表的**已经命中的样点**，不是全连续、真实塑料公差或操控时的精确卡止角。结论：472仍只能供无方、断电、低挡的台架拆装检查，不准套用这份静态维修几何做自动翻方、动力测试或真实撤柱。报告不含任何后续备挡候选。

在仓库根用低挡重放生成 $T/all--.4.json 后：

```sh
H=mechanical/experiments/three-way/stock-technic/in-hand
python -B "$H/five-x-level-shoe-band-472-roll-audit.py" "$T/all--.4.json" "$PWD" --output "$T/roll-negative.json"
cmp "$T/roll-negative.json" "$H/five-x-level-shoe-stock-472-roll-negative.json"
```

[逐点三角见证及真实旧框成员列表](five-x-level-shoe-stock-472-roll-negative.json)。低挡MPD SHA256：a6d1c48f4e273eed109c7f57319421d3135f63bf4588e37d19d999a000c2a3db。
