# 真单手：两条 64781 外线扩展到侧杯翻转包络

沿用同版 X 向 152 mm 扫掠、Y−60/Z64 和 Z72 这两条候选。对四个侧杯中实际挂在翻转环上的 92 根网格，从真实几何求其到各自 X 或 Z 旋转线的最大半径；轴向用 0／48 mm 位置扩成全段。即使各轴任意错开，转一整圈仍包含在该圆柱中，无需靠少量旋转样点。两线对最近的侧杯实体包络下限均约 7.14 mm；最近者是 Z+ 杯沿件，实体最大半径约 48.86 mm，而齿条盒离其轴线至少约 56.00 mm。

这里的 7.14 mm **只对四侧旋转件**，不能覆盖静态导梁；上一轮直动包络中较近的固定 Z 导梁仍约 4 mm。中心掌和上下夹按原冻结姿态，不含舵机、轴承及架、走线、实际装序或带方。下一关可优先留 Z72 外线，但只有完整传动及独立预锁进模型才有资格比选；不据此放行整手。

    d=mechanical/experiments/three-way/stock-technic/in-hand
    python -B "$d/palm-64781-roll-envelope/audit.py" /path/to/frozen-quadcuber "$d/palm-64781-slide-sweep/extract.cjs" \
      | cmp - "$d/palm-64781-roll-envelope/report.json"

复用原掌架源码哈希与网格，不发布新的几何。
