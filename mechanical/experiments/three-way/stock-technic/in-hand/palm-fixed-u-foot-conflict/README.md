# 真单手固定 U：局部后止可挡轴，但原腕足没有正确回架

只用同一固定 U 数字架、真侧杯退48的姿态，查新32526与两根2780对右后24316的局部保持，同时独立检查其父固定脚到原掌的真连接。旧四柱不动，现有 gear/EV3不操作。两条证据**不可相借**。

- 新 L 梁和两销的座位，按样逐个从外回位未见非配对严格交。后轴在局部另一端原43857约0.825 mm首挡，新 L 梁方向在名义 3.625 mm 首挡，不代表无窜动或仍能承真实力。
- 真正致命是回架：原腕足与腕柱的两个现有销方向不对，两枚实际销的真三角分别穿原脚体和腕柱；原腕足还与原基梁相穿。不能把新的局部机械挡止当成实际承载静架。
- 下一阶段重新排确切的原厂孔向和完整固定掌架。不能通过删一根原固定件或拿工作台代持方。四柱的高度保留只留几何基准，未作负载或复原证明。

从冻结原厂文件复跑（取两个已入实验分支的审计，不引入第三方网格）：

    d=mechanical/experiments/three-way/stock-technic/in-hand
    OPENBLAS_NUM_THREADS=1 python -B "$d/palm-fixed-u-foot-conflict/foot.py" /path/to/frozen-c5835d "$d/palm-64781-slide-sweep/extract.cjs" "$d/palm-fixed-u-end-anchor/audit.py" | cmp - "$d/palm-fixed-u-foot-conflict/report.json"
