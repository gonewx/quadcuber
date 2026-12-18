# 真单手：4L 穿轴＋双半轴套替代直接扣销（HOLD）

对原 32278 导梁两个原孔，各改验一根原厂 3705（4L 十字轴）与两个 32123a（4 mm 厚半轴套），一侧贴原梁外面，另一侧贴 6536 外面。原厂网格给出的轴套半径约 3.60 mm，大于圆孔口槽半径 3.2 mm。实际外廓显示这套组合能跨过 18.0–18.1 mm 孔堆，两端仍各伸出 3.00 或 2.95 mm。3L 轴不足以贯穿全厚度双轴套。每根 3705 从下方直插的保守路径（裸轴，不含轴套安装）与其余原机构至少间隔 4.11 mm，与齿条至少 9.6 mm；从上方的包络与既有小齿轮重叠，不能选作已通过的装入方向。

**这仍不是正锁。** 半轴套不能穿过孔，但半轴套自身靠十字轴摩擦，会被拉移；两处连接仍需要结构性防转、机械挡止和可安装的轴套路径。下一步核对能否夹住外露轴套，避免用摩擦当唯一防脱。没有改原零件、结构文件或固件。

```sh
d=mechanical/experiments/three-way/stock-technic/in-hand
python -B "$d/palm-64781-stock-axle-washer/stack.py" . "$d/palm-64781-slide-sweep/extract.cjs" \
  "$d/palm-64781-stock-bearing-pair/bearings.py" "$d/palm-64781-stock-fixed-bridge/bridge.py" \
  | cmp - "$d/palm-64781-stock-axle-washer/report.json"
```
