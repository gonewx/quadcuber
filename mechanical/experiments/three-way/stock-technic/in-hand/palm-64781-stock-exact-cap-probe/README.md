# 真单手：用原厂真三角核轴尖止挡，不以包围盒代替（HOLD）

给上一轮两根 3705 防脱轴的端挡做独立几何核查。保留下方 32316 在 Y−64/Z104，上方 32449 在 Y−24，逐一比较 Z88／96／104。沿每根轴的中心及八个中心附近点发射穿过真实原厂三角的轴向射线，取最先能触到的轮廓。轴尖近中心的名义包络足供这 9 个探针，但未查全轴截面偏转。

- 上梁 Z88 或 Z96：两根轴在同一组标称采样里都找到与下梁相配的 0.8 mm 名义窜动间隔。它比只看边界盒更可靠，但只是离散截线，不是实装或负载下的硬限位。
- 上梁 Z104：有一根轴的第一实际表面明显更深，9 线计算间隔 **4.4 mm**，另一根仍 0.8 mm。淘汰这个位置，不再引用包围盒统一的 0.8 mm。
- 没有改原结构。端挡固定、接触面积和两端受力、两轴装入顺序和刚度，仍待验证；不拿数字当实物公差或可运行性。

```sh
d=mechanical/experiments/three-way/stock-technic/in-hand
python -B "$d/palm-64781-stock-exact-cap-probe/probe.py" . "$d/palm-64781-slide-sweep/extract.cjs" \
  "$d/palm-64781-stock-bearing-pair/bearings.py" | cmp - "$d/palm-64781-stock-exact-cap-probe/report.json"
```
