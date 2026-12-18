# 真单手：中段双梁仅在侧杯已撤位置避让（HOLD）

避开四角止挡后，用原厂 32523 真网格在两侧 Z±8 试实际导梁中段。四根中心柱、原下套与原掌仍不动。上梁 Y−32、下梁 Y−40，各用同一原件，沿 X 跨16 mm。

- 侧杯保留在原零滑位，四个位置都能在真实原厂三角找到上梁碰杯的交线。例如正 X、正 Z 时的原 Z 杯支件交点 [32.7814,−34.2447,10.2446]。先这么把梁固定，再让侧杯完全闭合，已经有明确硬碰。
- 四侧杯同步撤到原直线 48 mm 冻结位置，两个层高都未发现意外严格交线；与此前四角即使撤杯也碰原 32123a 的结果不同。固定 U 首件若完全不引入换握，可把侧杯在已撤位置当作一个可继续验证的独立工况，不能把这两个端点升级成全程可动或手动装入路线。
- 暂无原厂连接件的正反抗扭、止拔或装入证明。没有承载、舵机动作、四柱卸载或任何实物测试。

```sh
d=mechanical/experiments/three-way/stock-technic/in-hand
python -B "$d/palm-fixed-u-middle-twin/ties.py" /path/to/frozen-c5835d \
  "$d/palm-64781-slide-sweep/extract.cjs" "$d/palm-64781-stock-bearing-pair/bearings.py" \
  | cmp - "$d/palm-fixed-u-middle-twin/report.json"
```
