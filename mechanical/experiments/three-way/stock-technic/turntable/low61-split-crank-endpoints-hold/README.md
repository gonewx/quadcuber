# 低61右侧原厂60483：两份轴孔矩阵，不是可以执行的端位

**HOLD，无运动键。** 这是无方、无装上驱动的数字诊断。只给同一源的 −45° / +45° 矩阵和原始固定件身份，不导出场景、不插值、不换旧端页、不把独立74鞋的证据借给低61。

| 同版真源 | 可说的 | 不可说的 |
| --- | --- | --- |
| [低61拆耳](../independent-61-right-split-drive-seat/) | 60483 十字孔从原生子件调用 `axlehol4.dat`，两口为 (60,−20,44) 和 (60,−20,36) mm；原生 +Y 朝分析世界 −Z。数字审计角另以世界右手 +Z 作正角。15个拆耳件与同版底架/左右支架101件逐ID固定；两个角矩阵只改变 `output-60483`，其外圆孔中心分别为 (54.343146,−14.343146,40) 与 (54.343146,−25.656854,40) mm。 | `parent=frame` 只是坐标父项，不是固定轴承或传动。源明确未建真实轴、舵机壳、双向轴向止退、链接或转到停止后的保持。 |
| [独立74 Z54外鞋](../independent-74-Z-outboard-return-shoe/) | 在原74同源原件中有单套条件数字动作。高位外侧孔 (8,−34,70) mm，且套卡高时鞋也能在高位撤走。 | 无鞋的固定导轨/Z硬止、实际已停的杯、A实接或低位独立回读。既不能用鞋撤出证明套落，也不能许可B。未把 74 或 Z52 混进 61。 |

原来两根中心32524在原网格的73/73样点真严交。在拆耳后的同版模型，原37个 −45°…+45° 样点给连续名义分离下界 **4.546841 mm**。这不是装配路径或对其它机架的通用边隙。

两个额外否决是由真网格重算，不是从报告文字猜的：

1. 对十字孔 Z36…44 的中心线段，116个不动件的网格AABB距离下界最近仍有 **8.400 mm**（`outer-upright`）。轴孔正确，但源中没有同轴实件进入该段；这个尺寸不是插轴通道或径向公差。
2. 每端与所有不动件的AABB分离下界 **4.800035 mm**。用60483实网格最大回转半径 **11.6 mm**，沿同一虚拟轴再向外10°的任何点最多移动 `2×11.6×sin(5°)`；仍保守相隔 **2.778021 mm**。因此不是闭止点，已模型零件不能在 ±45° 挡停。没有把 −55°/+55° 另导端位或推荐超行程。

**让第一段成为真实局部动作所缺的最小证据：** 在同一个版本的空试件里，为 60483 指明真实同轴 *轴—键孔*、固定轴承/舵机壳—机架的实例ID与坐标，核两个轴向肩面和两签向正止回框；再以同一固定参考记录角度、物理止点、零速后保持和故障不继续（如拔掉键、一个轴挡缺失或角度不符）。必须能区分手拨位形与电机动作；不能先夹方试。外鞋路线则必须先接上真实Z/Y导向和固定锚，并独立核杯零速、下托先低、套真到低位、鞋真到外止。引导端的时序不能由摆放角或“已撤”反推。两案仍无可放行按钮。

## 只读本地复算

`SRC` 是已批准实验树的 `mechanical/experiments/three-way/stock-technic`，针脚源与Z54数字见证已核存在于 `148aef629fd5e6ac9c3c9ff1b0a4619e7017518d`。输入同[静态引用指南](../../native-viewer/late-static-fragments/README.md)：`C5835D` 精确工件树（含生成的原 `FB0-held.mpd`）、`DD9887` 原基础工作树、`B02261_CORRECTION` 同版转台纠正源；`DOCK51` 可从仓内已跟踪 `carrier51-and-94-rejection.zip` 只抽出 `bowl94-subassembly.mpd`、`verify_bowl94.py`、`dock_geometry_v2.py`。使用本来已装 Python、NumPy、SciPy；不 fetch、不启浏览器、不重分发网格。

```bash
set -o pipefail
v="$SRC/turntable/low61-split-crank-endpoints-hold"
(cd "$v" && sha256sum -c SHA256SUMS)
export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
export GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0
QC_FROZEN="$DD9887" python3 -B "$v/audit.py" --sources "$SRC" --stock "$C5835D" \
    --dock "$DOCK51" --correction "$B02261_CORRECTION" \
    --sweep "$SRC/four-arm/B65-FB-custody-geometry/audit.py" | cmp - "$v/witness.json"
```

先逐字重放旧拆耳见证，再作孔轴/两端/API键空的独立检查。错误源字节拒绝。这个目录仅源码和数值，不是3D操作、WebGL、实体安装、受力保持、D层或整机解方的验收。
