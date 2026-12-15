# QuadCuber 四臂窄指桥式新头

这是一个按实尺寸加工和装配接口建模的候选，不是生产定版。标准 56 mm 魔方不改，保留四组旋转马达和开合舵机的两自由度；未增加整头轴移，也未增加主旋转支承。更新的是夹指与近方工作头，原四臂的框架、传动与托盘继续作为基线。按原库存的两大一中，完整四臂仍缺至少一个兼容的编码旋转驱动。

| 项 | 原头 | 新候选 |
| --- | --- | --- |
| 靠方的硬外廓 | 两片 32449 约 16 mm | 窄鼻 7 mm；后方 8 mm 根段留在邻层扫掠半径外 |
| 贴方接触 | 轮毂、轮轴和轮胎 | 5 mm 可换固定胶靴，无近方轮轴 |
| 根部 | 原四臂 Technic 支承及轴控 | 延用夹指根两侧围住根轴（32 mm 支承中心距）；工作指本身重新建模，主旋轴双承改型未做 |
| 定制件 | 无新增 | 每臂两根一体指、两枚可换靴；四臂合计 8+8，两种加工件，首件不采购放行 |

## 目前证据

- [连续邻层扫掠](sweep-bridge-layer.json)：固定参考 L 头，各硬件和名义胶靴的真实网格与 56 mm 方体邻层的 ±90°/180° 连续并集。居中硬件名义余量约 5.83 mm；假设偏心 ±1 mm、角偏 ±2° 的四种符号组合，原头最低约 −0.85 mm，新头约 **+3.59 mm**。这只证明所述固定夹持构型的邻层方向余量，不代表整机运动都留 3.59 mm。
- [自拧层共转精查](sweep-co-rotating-bridge.json)：同一假设负载偏差下，指定夹头对它所转方层的硬件间隙连续保守下界约 **0.53 mm**，比筛查门只多约 0.03 mm，尚未计真实材料、安装和负荷变形。它是下一项应优先扩大裕量和做实件测量的部位。
- [整机关键动作采样](sweep-rig-nominal.json)：57 个阶段、484 个名义姿态。包含相邻臂、夹头开合、托盘、整翻、回位；未记录硬件进方体的严格见证，但机构互碰在此报告主要做了包围盒粗筛，且不能证明样点之间的全程净空，阶段仍列为未决。
- [失持、错层或掉电的程序门](four-protocol.md)：锁存停止、不自动卸夹或回零；数字夹具能复演正常及故障序列，不等于真机反馈已经接通。
- [夹持力预算和材料边界](three_architecture.md)：实际两向扭矩、夹力、靴压缩、根座挠度、松旷尚未测；示例不得当作采购或 PWM 参数。[接方开口敏感性](catch-screen.json)不等于已经有接方器。
- [加工与放行顺序](ACCEPTANCE.md) · [选型比较](DECISIONS.md)。**目前不放行带载连续拧动。**

## 重建

本目录（Python 3、NumPy、SciPy、CadQuery 2.7；测试浏览器使用 Playwright）：

```bash
python -B head_model.py
python -B sweep_bridge_layer.py -o sweep-bridge-layer.json
python -B five-build.py --require-candidate --output /tmp/QuadCuber-next-head-3D.html
python -B -m unittest -v head_model_test sweep_plan_test three_budget_test
node --test four-protocol.test.cjs
```

旧分支、上版托盘模型及控制文件未覆盖。新件 STEP 模型仅作为尺寸和第一对臂的验证输入，不是上电或量产文件。
