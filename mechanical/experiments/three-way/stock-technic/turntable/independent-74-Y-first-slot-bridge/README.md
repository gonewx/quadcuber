# 同74：先装真外Y轴，后加闭槽桥；桥撞旧件，放弃这一构型

本叶保持原74、早先已签外6536/6558根与原厂3705。只在外端 X40/Z8 试一只原厂41665，槽长沿X、孔轴Y、槽中点Y−44；不是早先装到+Z短套腰部的试件，也不是重新修改横向短轴或旧24316孔。未改变实际机器人、采购或电机。

- **真第一步有：** 原厂3705先从+Y装进外6536，161样无无关硬交；单看槽和裸轴可以沿Y通过。之后把41665从上落到同一外轴时，与**旧的** `X-long-key-3705/1/16` 无关撞在余15.8mm，点(33.1608,−32,16.7609)。终点严格叠入旧X键、旧上半套、旧7L和9L。四个横向从外尝试也各有真硬交；仅拿掉外轴，末位重叠照样存在，不是可装而只是退不出。反过来先放槽再装轴，也不能消除槽体干涉。
- **槽的条件作用不能拿来放行：** 与孤立原外轴的X向正负首样各4.15mm，Z向正负首0.15mm。若槽体被独立刚性保持，原外根绕X两向首±0.55°才见槽壁接触。实际没有该桥的实体固定根，并且把槽体数学留在该处，外原厂3705仍可沿±Y各40mm退出规定路径，并无轴向止退。没有将相位、摩擦、套撑或“先画上去”作为保护。
- **保留的是分立距离不是装机：** 同一名义试姿对原+Z下托的4mm数字采样没有擦它，对21旧固定件有纯Y全角下界10mm。槽体回转半径约72.994mm，大于之前下托68.072mm约4.922mm；未来外侧支架或带载均不可继承。槽顶Y−36只跟名义D底面齐平，对该理想方的静态轮廓离散不见穿越也没有实际公差。原74低位、双向实体闭锁与独立可退出动作依然未证。

此单构型停，不再微调角度或在此桥上拼补。下一类若要走该外根，需体积更小的真实卸桥、真实实体锚和沿Y防脱动作同版过；这份反例不否定其他原厂设计。HOLD。

## 重放

`QC_FROZEN` 为实际 `dd9887f89cb694b91a218a5c93368be3f4a5aa34` Git工作树，Python/NumPy/SciPy均为已有。不下载、不分发原件网格，不接设备。

```sh
w=/path/to/existing/workspace
QC_FROZEN="$w/root-quadcuber-qa/frozen-dd9887" sh "$w/qc-independent-74-Y-first-slot-bridge/verify.sh" \
  "$w/qc-independent-dock/mechanical/experiments/three-way/turntable/independent-dock" \
  "$w/qc-600-D-low-stop/b02261-source/mechanical/experiments/three-way/stock-technic/turntable/correction" \
  "$w/qc-independent-51-raised-deck-retains-collars/witness.json" \
  "$w/qc-independent-57-four-way-D-guide/witness.json" \
  "$w/qc-independent-68-D-keyed-Z-sleeves/witness.json" \
  "$w/qc-turntable-D-90-bench-native-source/11478.dat" \
  "$w/qc-independent-74-Z-below-sleeve-lift/witness.json" \
  "$w/qc-independent-74-Z-outboard-return-shoe/Z54-witness.json" \
  "$w/qc-independent-74-rotor-side-cross-root/witness.json" \
  "$w/five-cad-next/baseline-c5835d/mechanical/experiments/three-way/stock-technic/four-arm/sequence/ldraw/41665.zip"
```
