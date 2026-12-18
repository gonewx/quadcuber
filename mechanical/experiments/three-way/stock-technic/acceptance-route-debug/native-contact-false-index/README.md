# 共同的最小硬门：索引到位不是与承力件接合（HOLD）

三个不同的独立局部给出同一类反例：**看见锁件仍在，不等于实际承力件还在。** 这里保存的是机械源证据，不改变任何查看器、四臂/239/单掌的首断点、接管顺序、硬件或生产门。三案不共享模型和阈值。

| 局部证据 | 独立得到的否证 | 验收还要分别确认的量 |
| --- | --- | --- |
| [四臂两种开放托床](../../four-arm/11478-open-seat-keeper/) | h0/d20 与 h13.25/d32 是不同固定工位。名义两侧各有46.888228 mm²压合面，但原报告的静态无托盘样件也能双扣闭合且两轴插入，不碰到阻断。这不是空台关扣的整段可执行运动。 | 实际托盘在位、真实两脚分别承力；不能读到闭扣就卸掉当前持方。 |
| [独立低61右 U 销](../../turntable/independent-61-U-stock-shock-study/) | 销在名义 Z[20,44]、实际4255缸Z[20,28]、外立柱Z[28,36]。销局部 +Z 超过8.0 mm，缸和销的整件 Z 投影必分离。**+8.041 至 +8.759 mm 的闭区间**内，真实销边仍严格切过同一原厂立柱三角，离缸至少0.041 mm。因此“销仍见于立柱”不能代表缸被保持。 | 直接核实销对真实承力缸的键入、轴向正止退和实际载荷；不要仅读入到外立柱或把穿入当保持力。 |
| [单掌活动笼](../../in-hand/palm-g2-candidate-moving-cage/) | 真实原柱束到笼两承脚：沿任一已检的带符号纯 Z 偏移，达到绝对偏移 **>2.0 mm** 时对应一整对轴端和承脚的 Z 投影不再相交。原 ±2.125 mm 两个原生样点上每只失承脚的投影间隙为0.125 mm，且全组与笼无严格穿入。只给包络足够分离的界，不能推为第一次实际失载的阈值，也没有证明能无碰到达这两个横向姿态。 | 四柱仍有握持/托方时，两侧分别证明真实承重，另证活动笼横向和轴向保持。无G2 D板整体闭合、无可执行退柱。 |

低61的区间不是插值：以实际 native 32054 销的有向边与原32524立柱三角为一配对，平移中三段有向线段/重心参数为仿射函数；保持严格内部条件的正余量。另用整件 Z 投影截去与缸可能重合的区域，再对区间端调用原严格检测器交叉验证。输出包括 seed、边/三角号、线段/重心参数与每毫米斜率，便于复核。这里的相交是**原厂数字几何负证**，不是机械压力/止挡、可插入路径或建议行程。任何允许真正交接的门都须比“销在或夹闭”多一个可独立核对的**实际承力配对的证据**，两侧不能由一侧或同一个总量代替。

## 同仓只读复算

不需要页面、浏览器或硬件。Python 3、NumPy、SciPy、Node；旧原厂缓存与历史对象依各自来源教程。固定报告取实验分支 3a968b2065c71fb2e19caae1c4b40c9eb6d06676，不重写原零件。启动前已确知 DD9887、C5835D、B02261、carrier51 是同仓对应的原版本，脚本要求重放低61和单掌两份原生见证并逐字比对。

    a="$SRC/acceptance-route-debug/native-contact-false-index"
    h=$(mktemp -d)
    export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
    export GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0
    (cd "$a" && sha256sum -c SHA256SUMS)
    QC_FROZEN="$DD9887" python3 -B "$a/audit.py" \
      --bed-report "$SRC/four-arm/11478-open-seat-keeper/report.json" \
      --shock-source "$SRC/turntable/independent-61-U-stock-shock-study/shock.py" \
      --cage-source "$SRC/in-hand/palm-g2-candidate-moving-cage/cage.py" \
      --dock "$DOCK51" --correction "$B02261_CORRECTION" --stock "$C5835D" \
      --extractor "$SRC/in-hand/palm-64781-slide-sweep/extract.cjs" \
      --sweep "$SRC/four-arm/B65-FB-custody-geometry/audit.py" > "$h/ready-negative.json"
    cmp "$h/ready-negative.json" "$a/witness.json"

缺历史对象、放宽哈希的伪输入、或任何原始报告不一致均停止。无新增页面、源码中的运动事件、资产或硬件许可。
