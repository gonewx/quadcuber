# 机械见证的实体追溯：逐案最小首门（HOLD）

这是 [首件实物见证](../../acceptance-mechanical-review-v1/FIRST-PIECE-WITNESS-HOLD.md) 的**审阅侧补表**，不更改 [v1 结构或密钥策略](../../acceptance-mechanical-review-v1/reviewer.cjs)，也不供控制器或 Viewer 读成动作。v1 验签、角色和时间窗，左/右 subject 固定用角色名；角色并不自动指出承力的两个实体是哪件、哪个面，也不证明力。原 [A/B 路线首断点](../REPLAY.md) 保持各案数学索引 0、0 命令及 0 实物面片提交。能确认的 CAD 名只在各自的构型生效，不会被写进实物 assemblyId。

## 每一步最少留什么

| 层 | 记录 | 拒绝条件 |
| --- | --- | --- |
| 同版身份 | 物理装配/改件 ID、配置和源 SHA、实例树摘要、方 ID；案例、逻辑步/相位、动作种类（交接、整方或层转）、实际世界轴、目标层及带符号角。另记固定参考体、独立零点/方向、标定、单位和误差。 | 错版、无法逐 ID 匹配、正负半圈被当成同一路径、局部 CAD 冒充整机。 |
| 实际承力配对 | 每侧各一条，记两个**实例 ID**、双方真实面/孔/轴名和法向，力如何经过真实连接进入固定架；旧托、杯/柱也有自己独立的配对。独立记录实际支反力/可抗扭方向、已批准下限和不确定度，关联原始文件摘要、通道、标定和观测窗。 | 同件号、可见锁销、马达电流、单侧、合力、同一样本拆成左右、迟到证据不能补。 |
| 变化和实际停止 | 同一固定基准的三份记录：旧承托仍在、尚未接手；旧承托仍在且双侧实接重；此后原托/杯/柱实退。分读持续窗、实际矩阵与目标/非目标层、独立起讫54格。分别记请求停和独立实已停的两个事件、最后已证持方、尾程余量、锁/失电/位置。 | 仅两图不插帧。接手最迟有效时刻不早于释放最早时刻、停尾进入未证区间、掉样或未知，都先拒转且不写实物面片。整方只变朝向；实际层转只变目标层。 |

扣除时标误差后，新承力已证时窗须**严格先于任一原支撑释放**，并持续覆盖实际释放和随后保持。静态 CAD/反事实有自己的数据，不足以补实物力和运动。以下来源角色不能当真机 IDs；实物未知留 null / HOLD，不填0。

## 逐案实体与独立参考

| 时序 | 已核的原生 ID（限各自来源） | 仍须看到的同版配对、变化与故障拒转 |
| --- | --- | --- |
| 四臂：旧托仍承，F/B 都接重，再下托 | 新开放托床 **b-8↔land-8、b8↔land8**（32523托脚对32524硬托轨）只属托架。另一[独立双鞋试件](../../four-arm/11478-series-bearing-feet/)的 **-1:shoe、+1:shoe→d-8** 是两真43857对后横梁；接 d8 的前侧面积为0，不能独立抗俯仰，亦未联到门扣。 | 须有 **F夹持面↔方的指定保持层**、**B夹持面↔同一保持层** 的真实实例/面 ID；两者尚未在同一新四臂整机绑定。取实际静架、B0、真实托高低挡为独立参考。托承→托与F/B同承→下托仍双抓。空床仍能闭双扣、任侧失接或后鞋俯仰均拒；固定 B 不借旧 B 驱动。 |
| 转台：双侧实开并锁、杯独立托方，才准整方；双夹支撑和 D 另核 | 239 的2780根 **-1:fixed:56、-1:fixed:88、1:fixed:56、1:fixed:88** 只证 CPU +Y8 及退让，不是左右实开锁。独立低61中 **u-32054↔真实4255缸** 是待证配对；**u-32054↔outer-upright** 不能传给缸。独立74仍是不同母源。 | 绑定同机**左、右夹口↔同一方非目标层**、**杯底承载面↔方底**、**两只开锁实体↔各自物理硬挡**。以真实机床轴为基准分读杯和方。A 型先杯承重→双夹接触→保持；B 型先实际两侧开锁到位再整方；D 要实证上两层保持。任一开锁未知、方未随杯或销仍在立柱却离缸，都不继续。 |
| 单掌：四柱仍承，两杯真实接手，再退柱 | 原198树的 **center-cap--4--4、center-cap--4-4、center-cap-4--4、center-cap-4-4** 有真实例；其名义顶面不是实际载荷。独立 G2 的 **shoe/-1/-8、shoe/-1/-24、shoe/1/8、shoe/1/24** 不属于旧柱树。旧 **z-p-dial/z-n-dial** 只是名义拨环。 | 绑定同一掌架的**两受方杯/托鞋↔方接触区**及固定回架/正止拔；原柱帽↔方底另记。先证两侧，再退选定的同版原13件；若用另版32件笼，须先证笼带柱、横挡和腕架净空。任侧未知、侧偏丢一对承脚或D板没回固定掌架，都不得先撤柱。 |

下面是审阅记录的形状示例；全为待绑定，不是可提交给 v1 或控制器的包。前/重叠/后记录须附实际观察矩阵或支反力，不由当前静态点生成。

~~~json
{
  "kind": "quadcuber-contact-trace-intake/HOLD",
  "assemblyId": null,
  "instanceTreeSha256": null,
  "logicalFirstUnpermittedIndex": 0,
  "linkedRunAndEventIds": null,
  "phase": "dual_support_before_old_release",
  "coordinateFrame": {"fixedReferenceId": null, "zeroAndCalibrationSha256": null},
  "newSupportOnIndependentSides": [
    {"side": "first", "members": null, "surfaces": null, "reactionSourceAndRawSha256": null, "windowWithError": null},
    {"side": "second", "members": null, "surfaces": null, "reactionSourceAndRawSha256": null, "windowWithError": null}
  ],
  "oldSupportPairAndReleaseWindow": null,
  "actualMotionReferenceAndBeforeOverlapAfter": null,
  "faultRefusalAndIndependentlyObservedStop": null,
  "requestedStepExecutable": false,
  "commandsIssued": 0,
  "committedPhysicalFacelets": 0
}
~~~

## 一个新静态对照：低61右U销仍碰立柱，已离承力缸

[原连续局部否证](../native-contact-false-index/README.md) 的 **+Z8.4 mm** 样点可单独导出三件原厂引用，只含 u-32054/+Z8.4、actual-U-cylinder-4255、outer-upright。缸的 ID 是这份审阅用别名，对应 shock.py 中真实4255的 U 网格，**不是已登记真机 ID**。样点与立柱仍有严格网格交，销/缸有0.40 mm Z区间间隔；不表示可以到达或应试这个位置。不画低61整机、弹簧、驱动，无动作键或插值。两个原始零件命名空间共享的9个依赖逐三角一致，去重52个原厂块均有作者及许可；不复制几何。

    d=mechanical/experiments/three-way/stock-technic
    w="$d/acceptance-route-debug/contact-trace-mapping"
    out=$(mktemp -d)
    export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0
    (cd "$w" && sha256sum -c SHA256SUMS)
    QC_FROZEN="$DD9887" python3 -B "$w/export-low61-static-red.py" \
      --late-renderer "$d/native-viewer/late-static-fragments/static-fragments.py" \
      --false-index "$d/acceptance-route-debug/native-contact-false-index/audit.py" \
      --shock-source "$d/turntable/independent-61-U-stock-shock-study/shock.py" \
      --stock "$C5835D" --dock "$DOCK51" --correction "$B02261_CORRECTION" \
      --sweep "$d/four-arm/B65-FB-custody-geometry/audit.py" --output "$out/low61-u-fault.ldr"
    printf '%s  %s\n' 985b178d8c3bc75b0476a00c7cb2cb9bfa8501e95a55f57b1f8cdf01086d5303 "$out/low61-u-fault.ldr" | sha256sum -c -

原件的本机设置见[低61局部](../../turntable/independent-61-U-stock-shock-study/README.md)和连续否证。无网页、生成 .ldr 或几何随包入仓，无实机或放行结果。
