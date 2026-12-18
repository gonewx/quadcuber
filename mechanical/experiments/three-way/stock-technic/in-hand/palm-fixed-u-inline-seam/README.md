# 真单手：同轴导梁往两边错开仍撞腕柱（HOLD）

只试旧静导梁保持 X48、Y−48 而在 Z 各向外移16 mm。旧两根32278共占 Z−11.6…11.6。按8 mm格点，向外各移8仍共占7.2 mm，各移16才相隔8.8 mm；原 Z−104…104 范围内只有 Z0 孔不再存在，下一支撑所需 Z±8 孔仍能在这两个真实原厂件上找出。超过该移动时部分 Z±8 孔也消失。

**这条改法不成立。** 旧架其余件不动时，两件候选分别穿自己一侧的腕柱和上固定销；例正 Z 腕柱 [49.6820,−47.2000,44.1357]。正 Z 梁还穿原 X 静导梁。侧杯闭位与已撤 48 mm 两个原样点都出现同一静架反例，不能通过改变杯位置解决。无需把真实同孔重复当成原机器合格、也不删固定件。这一叶只排除同轴平滑移，不代表别的静架拓扑不可能；四柱不动，未试实机。

```sh
d=mechanical/experiments/three-way/stock-technic/in-hand
python -B "$d/palm-fixed-u-inline-seam/seam.py" /path/to/frozen-c5835d \
  "$d/palm-64781-slide-sweep/extract.cjs" "$d/palm-64781-stock-bearing-pair/bearings.py" \
  | cmp - "$d/palm-fixed-u-inline-seam/report.json"
```
