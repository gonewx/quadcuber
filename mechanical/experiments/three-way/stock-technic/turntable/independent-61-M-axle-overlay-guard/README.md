# 低61：实原厂32062与3705的错误叠装，独立双射线反证

**不许操作，不改原证。** 保留 77b7c06 的固定32062为历史比较、194011e 的长3705为替代后的同版两曲柄。原21档已经除去固定32062；下面的共同内点拒绝的是**把新长轴磁贴式叠到旧固定键上**，不否定已正确删除旧试键的数字样件。

- [短桥原14件](../independent-61-M-short-output-bridge/)与[新21档](../independent-61-M-right-angle/)均从原冻结网格和输入独立逐字重跑。原32062的轴向Y[4,20] mm，替代3705为Y[4,36] mm。两颗60483的真实十字孔为Y[4,12]和[28,36]。使用原厂真实三角，(72.137,11.765,80.213) mm向+X和+Z各发一条不穿边界的射线；旧键及新轴的21个相位在这两个方向各有奇数个交点，分别支持同一点在两材料体内。已冻结的21档脚本中确实没有旧键组件，不把反例写成新件自身的碰撞。
- 通过两颗真60483外圆孔向量独立反读角度。L39.50/40.00/40.50时，世界右手+Y参考，输入和输出角度增量都为 **+3.5833216985° / 0° / −3.5833216985°**；两曲柄各自参考相差−90°，不是马达绝对相位实测。与[早期拆耳](../low61-split-crank-endpoints-hold/)的+Z轴正交，两轴线最短距12mm，不借旧±45或旧停位。原有支架是真件，不是运行许可。
- **轴承孔壁几何风险：** 194011e 的3705和既有 `front-7L` 孔壁在20/21（所有非中位）样点出现原网格严格交，L40中位无此交。这个命名配合不等于全无干涉；实际间隙、回差、圆孔与键的配合以及传矩都未测，也不能把网格结论说成确定物理卡死。
- 194011e 在中位分别沿±Y试撤轴时没有找到严格穿入见证；这不是运行间隙，也没有双向机械止退。[b6c6220 的原厂41665局部槽见证](../independent-61-M-X-slot-screen/)说明冻结轴误投影会在16/21样点冲突，然而没有固定输出X导轨；[同轮原厂87083/3713单肩](../independent-61-M-Y-single-shoulder/)只是**另外的** −Y名义反力且逆序装入有硬碰。两者与旧32062比较是独立的，不混作同一次机械安装。不启动任何转台或夹方。静态孔面、正反拧层、两端保持及实际受力各自验收。

## 用同仓原输入复跑

`SRC` 为包含本目录和冻结版本的 `mechanical/experiments/three-way/stock-technic`。其它路径同[原短桥复跑](../independent-61-M-short-output-bridge/README.md)和[拆耳输入](../low61-split-crank-endpoints-hold/README.md)；`DOCK51` 是现有跟踪ZIP内三个既已校对的源，`B02261_CORRECTION` 和 `C5835D` 是旧真源的固定树。已装 Python/NumPy/SciPy，无网络或几何下载，无HTML、网格、浏览器及硬件写入。

```bash
v="$SRC/turntable/independent-61-M-axle-overlay-guard"
set -o pipefail
(cd "$v" && sha256sum -c SHA256SUMS)
export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
export GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0
QC_FROZEN="$DD9887" python3 -B "$v/audit.py" "$SRC" "$DOCK51" "$B02261_CORRECTION" \
    "$SRC/four-arm/B65-FB-custody-geometry/audit.py" "$C5835D" | cmp - "$v/witness.json"
```

## 独立查看空托 W0 / W2

另一案的[两份同父端位](../../native-viewer/open-bed-empty-step/)用原指南先在本机生成和核SHA。已经安装、配置同版LDraw库且有图形桌面的Linux，可按**已有程序**二选一。先让命令确认程序已在PATH；下面只读取 `zero.ldr` / `plus2.ldr`，不运行硬件、不插值、不发布。

```bash
# 已装 LeoCAD：
command -v leocad >/dev/null && { leocad "$work/zero.ldr" & leocad "$work/plus2.ldr" & }

# 或已装 LDView（实际二进制可以叫 ldview 或 LDView）：
if viewer=$(command -v ldview || command -v LDView); then
  "$viewer" "$work/zero.ldr" & "$viewer" "$work/plus2.ldr" &
fi
```

这台验证环境没有这两个阅读器或图形DISPLAY，双击 `.ldr` 被系统当文本，不发送打不开的演示链接。只验证了生成、同版身份与端位选择；实际本机窗口打开/拖动需由已有阅读器另验。
