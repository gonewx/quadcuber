# 真单手固定 U：反扭矩接点离开带轴套的四角（HOLD）

前一报告的四角两层直梁都撞原下套 32123a，所以保留原套和四柱，改找下套长边中间孔对应原静掌。偏移按原厂孔距筛选两个假设梁高。64 个方向和高度组合中，52 个不与被比较的其它静止掌根及下套外包络重叠。这只是粗筛，不是 52 个可安装方案。

优先在两面各试 Z±8：下套 [32,−24,±8] 到原固定导梁 [48,−48,±8]，沿 Y 差 24 mm，横向 X 差 16 mm。仍要查真实梁、侧杯实际姿态、轴捕获及两向受力，不因此删掉现有轴套。

```sh
d=mechanical/experiments/three-way/stock-technic/in-hand
python -B "$d/palm-fixed-u-offset-search/search.py" /path/to/frozen-c5835d \
  "$d/palm-64781-slide-sweep/extract.cjs" "$d/palm-fixed-u-hard-root-grid/screen.py" \
  | cmp - "$d/palm-fixed-u-offset-search/report.json"
```
