# 真单手固定 U：销位可避，但原导梁重合不算双根（HOLD）

按侧杯停在原直退 48 mm 端点给中段两层 32523 试一条可拆销位：每侧在 Z±8 各布三枚原厂 2780；X 侧三站分别接下套／上梁、上梁／下梁、下梁／静导轨，每枚只跨两层8 mm。原厂 2780 网格在假定座位未见和其它既有部件穿过；这不等于唇边真扣好、可按顺序装入或承载。

**固定根身份失败。** 原生 X48/Y−48 的两个独立 32278 根实例（中心 Z−48 和 +48）在 Z−11.6 至 +11.6 几何重合，正盖住此次选择的 Z±8。其同一区域有 228 个完全对到的网格顶点；这不是两条独立静根。没有证据显示原架在该数字姿态能同时装下两根梁；也不能拿“都存在”作为冗余或任选删去一根后继续记同一构型。下步先重构真实单段静根或用不重合的邻孔；本叶不再为这对假重复根调整扣销。

零硬件操作、零试机、不动中心柱。证据限原始数字架，不能推断用户现有实物也重复安装。

```sh
d=mechanical/experiments/three-way/stock-technic/in-hand
python -B "$d/palm-fixed-u-pin-matrix/pins.py" /path/to/frozen-c5835d \
  "$d/palm-64781-slide-sweep/extract.cjs" "$d/palm-64781-stock-bearing-pair/bearings.py" \
  | cmp - "$d/palm-fixed-u-pin-matrix/report.json"
```
