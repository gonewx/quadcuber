# 两套合法乱方的原厂静态附表（HOLD）

不改原 route-debug、原 REPLAY.md、v0/v1、viewer、控制器或任何已有断点。本附带入口实际重跑原两组 54 格输入和独立复演，把原完整 JSON **原值不变**置于 routeUnchanged，另给 staticCAD 与 gapAtFirstLogicalIndex。静态附表来源锁到 7f099c287a540c5c4634096fe41a654ce7b75171 和五份已入仓精确 SHA，不能替换为同件数/同外观的场景。输出只给数据，不驱动或合并动作。

| 附表 | 已存在的 CAD 证据 | 仍不能推进的事 |
| --- | --- | --- |
| 四臂 [短轨](../four-arm/11478-compact-two-height-rail/) 和 [开床](../four-arm/11478-open-seat-keeper/) | 短轨 V68/V80 属于不同固定塔/垫片。新开床的两个独立固定工位 V64/V76 每侧名义平面压合约 46.888228 mm²，接触处下界为 0。空床无托盘也能同时关扣、插两根轴。 | 已关锁不能代替 F/B 或托床左右真实承重，也没有能切换这两个高度的装置。旧名义 B 头不可直接替代固定 B。 |
| 转台 [低61对置框](../turntable/independent-61-opposed-stock-base/) 和 [独立74原厂槽试件](../turntable/independent-74-A-native-input-slot/) | 低61的新增20件左框对原旋转组30件的名义分离界 4.40 mm；不含真实上夹。独立74的套件名义升程4 mm，用一只41665研究8个姿态条件，没建立实际 A 输入，不能抓持全部套件。 | 两者都不是原附表的239；也不能承接旧600的先夹、整方或底层轨迹。需要同机的开位双保持、实际A联动和可确认的落座。 |
| 真单手 [候选活动笼](../in-hand/palm-g2-candidate-moving-cage/) | 同一虚拟父节点32件，193个采位下撤24 mm只对独立G2局部；±2.125 mm虚拟侧偏可各失两处原柱支点，未证横向轴防脱。 | 不跟固定U合并；实际四柱可能不跟笼同动，D板也未回整掌。四柱仍持方才可确认两侧接重，之后才谈退柱。 |

首门以**每个案例与方案的三个具名数据位、两个有序区间**作为这个附表的最小证据组织方式，另列左右故障拒证；这不是三帧就能通过的规范，不能横跨不同原件树，也不能将多个案例的共用见证当作重复独立样本。某些数据位可能为同一几何坐标而受力信号不同。需要同一整机的原生ID、固定/随动变换、实际保持、起止+途中完整动态或连续扫掠界；对丢锁、错接、空床、未停稳分别有不转/不写格证据。目前 6 个原首断点仍在数学索引0。

- A：原数学 U′。旧四臂先整翻 X+90° 再物理 B（世界 F）−90°；旧600首段是在杯上双夹收拢，之后才有底杯 −90°；它们不是新托或新支架的动作。
- B：原数学 R2。旧四臂不整翻、物理 R +180°；旧600首段是夹全开位的 +Y90° 整方，之后才有底杯 +180°。旧单掌需要 Z+ 接管再世界U−180°，也不导入 G2。绝不从空台夹合或旧轴数字直接下指令。

## 复验

Node 24 与 Python 3；不用包管理器、浏览器、实物或网络。两个输入分别是已授权的**原 6f6b52b 需读字节**和**当前含静态报告的工作树**。同一个完整 Git 克隆可以用锁定历史对象在临时目录准备两套源；若当前 CHECKPOINT 与冻结原报告不同，不可将当前工作树直接冒充旧输入（或去掉原SHA）。

    p=mechanical/experiments/three-way/stock-technic/acceptance-route-debug
    node "$p/route-static-appendix.cjs" --route-repo "$FROZEN_6F6B52B" --static-repo "$CURRENT"
    QC_ROUTE_REPO="$FROZEN_6F6B52B" QC_STATIC_REPO="$CURRENT" node --test "$p/route-static-appendix.test.cjs"

从同仓对象准备两套输入的最小示例（以下临时目录不进入 Git）：

    gitroot=$(git rev-parse --show-toplevel)
    tmp=$(mktemp -d)
    mkdir "$tmp/frozen" "$tmp/static"
    mapfile -t inputs < <(node -e 'const m=require("./"+process.argv[1]); for (const i of Object.values(m.files)) console.log(i.path)' "$p/baseline.json")
    GIT_NO_LAZY_FETCH=1 git --no-replace-objects -C "$gitroot" archive 6f6b52b1a4d39ecb976be3fc8dc1c243a546bb85 -- "${inputs[@]}" | tar -xf - -C "$tmp/frozen"
    s=mechanical/experiments/three-way/stock-technic
    GIT_NO_LAZY_FETCH=1 git --no-replace-objects -C "$gitroot" archive 7f099c287a540c5c4634096fe41a654ce7b75171 -- \
      "$s/four-arm/11478-compact-two-height-rail/report.json" "$s/four-arm/11478-open-seat-keeper/report.json" \
      "$s/turntable/independent-61-opposed-stock-base/witness.json" "$s/turntable/independent-74-A-native-input-slot/witness.json" \
      "$s/in-hand/palm-g2-candidate-moving-cage/witness.json" | tar -xf - -C "$tmp/static"
    node "$p/route-static-appendix.cjs" --route-repo "$tmp/frozen" --static-repo "$tmp/static"

没有已批准历史对象先保留 HOLD，不取网络，也不更换成近似件。测试额外检查变造静态数字应停止，而且不写假附表或放行。输出没有 HTML、原件或缓存。
