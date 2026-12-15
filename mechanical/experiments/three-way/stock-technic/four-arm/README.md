# 原厂四臂夹头，A/B 操作式 3D

查看对照：在此分支仓库根运行下列命令（Python 及 NumPy 已安装）：

```sh
d="$PWD/mechanical/experiments/three-way/stock-technic/four-arm"
QC_STOCK_BASE="$PWD" python -B "$d/viewer/build_view.py" --models "$d" --baseline "$PWD" --out "$PWD/QuadCuber-原厂夹头对照.html"
```

双击生成的 HTML。支持两侧同步拖动、缩放、0/25/50/75/100%张开、30/45/60/90/180°单臂夹持转动，以及只看夹端。两份模型分别 169 / 175 个实例，共 35 种真实零件网格（执行器是已有项目外形模型）；文件没有外网依赖。已在 Chromium 验证打开、拖动、姿态变化和 390px 布局。本页只对照候选夹头，不模拟刚性推杆下的四臂握持，也不是已验证整机解方模型。

如需 LDraw 原件场景：`QC_STOCK_BASE="$PWD" python -B "$d/stock_head.py" --out /tmp/qc-stock-head`。生成合拢、全开、45°、90°、180° 场景和按实件号的 BOM。切换目标姿态之前，不改变原件网格尺寸。

| 原厂接触候选 | 同组偏差下邻层胶面余量 | 当前结论 |
|---|---:|---|
| A：10197 / 32123a / 59895 | +0.169 mm | 不选。较大偏差下实网格胶胎明确进入旋转邻层，且半轴套防脱未成立。 |
| B：[45590 双孔柔性 Technic 件](https://www.lego.com/en-gb/pick-and-build/pick-a-brick?appearsIn=40894) / 32039 / 32062 | +3.595 mm | 先做此方向，但 B 的盲座仅靠摩擦，不能用它直接拧方。需把承载轴做成机械阻挡的防退结构，复查端位和带载。 |

这是固定持方头对邻层全转扫掠，模型比较时施加 ±1 mm 偏心、±2° 偏角，不是乐高制造容差或实机测量。B 在同压力下主拧层非接触硬件的连续下界约 1.984 mm；各方向间隙不可相加。现有 B 名义闭合角约 10.246°，与 A 的 3.842° 不同，不得复用旧舵机脉宽。转动仍要通过真实支承、托盘、相邻头和防掉方联锁。

防脱、夹持橡胶弯曲、受扭回差、四臂交接和生产布置仍开放。候选不是采购或通电许可。

## 当前装料反例

保留现有低置杠杆、托盘在上位时，原 50°→0° 的正交张开路径已不能用于 B。以 2° 采样，F、B 头分别检出 12、8 对原件网格相交。F 臂的 32062 轴在约 24° 进入托盘 32523 立柱。此为实件网格仿真，不是实物测量。应先更改装料顺序或支座，再验证轴端正挡，不能沿用旧轨迹直接装上四个。

[候选 BOM 与装配数据](stock-head-model.json) · [本层主动连续报告](checks/two_B_own_layer.json) · [B 装料见证](checks/two_B_current_fixture.json) · [独立点扫掠复跑](checks/coordinator-stock-scan.py) · [原厂夹持及防脱复核](bench/three-stock-retention.md)
