# 四翼原厂 R8 双底轴支架，HOLD

四翼各有两条Y向定位轴，通过原底台的三层真孔（24个位置）。R在旧X96/W−32路径只将原8L 3707替为16L 50451，保留旧套和交叉承块；X104/W−32另穿一根12L 3708。L/F/B使用同一局部坐标的原台真孔。R/L原厂55615墙用32523桥和两根2780重新接回，Y128横撑让出近盘通道；原厂F/B没有这两面墙，没有虚构侧壁。

| 门 | 模型证据 | 不能据此开闸 |
|---|---|---|
| R6 共占否证 | 原3705与另加4519同轴共料12.0mm；既有/新增Y46半套也共料。报告中有两件内共同材质见证。 | R6不是可装版，外部扫掠不能弥补这个否证。 |
| R8 静态连接 | 单根真3706 6L把旧支撑与新两片32056串起。取掉旧3705、额外4519和重复Y46半套。真实实体轴Y16.2–63.8，保留旧Y18/Y46端套，新增Y58端套。命名实际孔缘接触半径2.3794mm；已识别实心轴无同轴共料。 | 不是一般内部体积无重叠证明；未证半套的轴向抗窜或拉脱强度。 |
| R8 四翼姿态 | 原件CAD三个位0/24.4/48.8mm，四翼真脚、供体、原台、以及六组邻对之间没有未配合硬撞。每个MPD有912实例，不包括魔方、夹指、驱动。 | 仅三个静态盘位。R6的50盘位/88裸轴外场不冒充R8运动。 |
| R8 R翼插入 | 新6L由+Y馈入145样，移墙支点Y80销37样，55615墙49样，均未见未配合硬撞。墙探查按记录暂拆手柄/旧件。 | 不等连续实物装配；L/F/B拔插顺序没有在本报告单独复验。 |
| 传扭与轴向保持 | 两根原厂柱和交接孔有真实几何。 | 未装夹指，工况下夹持、反扭、半套拉脱及上下罩间隙仍须断电测。禁止带实方或上电。 |

R8装配顺序：裸台架先侧置；把旧X96/W−32轴换成50451还原五半套、两交叉块，插第二列X104/W−32轴；取出W−24旧4L，保留原3713及端套定位，先不套Y58；从+Y馈入一根3706通过真正两片32056与旧座，再装Y58。罩壁先固定32523及两2780，再插55615整体脚。如阶段暂拆杠杆手柄，复装后必须空手确认全部行程，不强推。半套不是正锁。独立台架要测两个方向的拉脱、窜量、扭矩与位移；两底轴沿X相隔8mm，但不能把8mm误当绕X的抗扭力臂。

## 版本和依赖

- 固定供体：8184d9f06438a79e61b1a0ea0e2d4e50962d1ad6，文件路径为 axial/narrow-root/housing-129/twin-axial-port-3L-experiment/twin-axial-seated-1.mpd，文件Git blob e8c045908b44e3ed7369b3601cfe5e7fb39ec13e（脚本核对）。R8另换2根60485 9L、2根32525 11L、4翼各换3706，不继承8184内部0.8mm。
- 较早R2/R4/R5/R6脚本只以已检查定义作为模块依赖，原R6是否证。OEM原始压缩档位于oem/，保留原CC BY头。无需旧临时目录。
- 依赖cdd8e07的 mechanical/experiments/three-way/stock-technic/four-arm 及基线 mechanical/candidate.py，Python 3+NumPy+SciPy。命令不联网、不写Git。坐标mm，Y朝下；盘0高，48.8低。

## 复算命令

    BASE=/path/to/quadcuber
    STOCK=$BASE/mechanical/experiments/three-way/stock-technic/four-arm
    OUT=/path/to/recompute
    mkdir -p "$OUT"
    python -B twin_8184_r6_four_anchor_sites.py --baseline "$BASE" --stock-sources "$STOCK" --out "$OUT/twin-8184-r6-four-base-holes-scout.json"
    python -B twin_8184_r8_single_through_axis.py --baseline "$BASE" --stock-sources "$STOCK" --out "$OUT/twin-8184-r8-single-through-axis.json"
    python -B twin_8184_r8_coax_occupied_shaft_check.py --baseline "$BASE" --stock-sources "$STOCK" --out "$OUT/twin-8184-r8-coax-volume-check.json"
    python -B twin_8184_r8_install_route.py --baseline "$BASE" --stock-sources "$STOCK" --out "$OUT/twin-8184-r8-install-route.json"
    python -B twin_8184_r8_four_physical_mounts.py --baseline "$BASE" --stock-sources "$STOCK" --out "$OUT/twin-8184-r8-four-physical-mounts.json"

运行 sha256sum -c SHA256SUMS 检验冻结原档。
