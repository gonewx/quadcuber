
# 600 原厂四端：最小断电试装与第一组实测

保留旧模型：572＝双自由端中性弹性件；576＝增加两牵引端长轴、真Y滑座与测量圈；600＝四个OEM弹性件均真正接入原厂随动载架，中性原生形态。CAD较572净加28实例，不等于28种新件。**四端保力、实际壳、实体半空失持接方和三个电机带载都未验证；不通电、不自动拧层。**

## 三套可分开做的试装，不是三套可运行整机

| 试装组 | 原生 MPD / BOM | 仅在断电时核对 |
| --- | --- | --- |
| A：真实舵机四耳、双向Z止挡 | geekservo-fit/geekservo-ear-pattern-gauge.mpd；geekservo-fit/z-lock/oem-servo-zlock-study.mpd 及各自原厂BOM。 | 实物铭牌、四孔/两侧真实耳肩、硬挡和电线出口。先从后沿Z拔四销，再拿后挡。正负两向分别测轴套剩余插合与前向防顶底，不能从±0.8/1.6mm图位推实物。 |
| B：独立双端弹性试片 | geekservo-fit/preload-fixture/oem-two-end-preload-test-fixture.mpd 和对应BOM。 | 一个脱开机器动力的真实原厂87761，先独立量它的两端再合测；翻/换上下，低外−Y、高外+Y。原型错拨+15°撞叉轴，不能试堵转。台架不替代整机力路。 |
| C：600四端整机试装 | geekservo-fit/combined-preload/drive-end-n2/572-four-point-preload-trial.mpd（历史源名572、实际600件），600-full-native-instance-bom.csv、600-confirmed-stock-model-deltas.csv。 | 在同一真件和本机夹头坐标基础上，先装长18651、独立6536Y滑座及各自15L，再装原厂41677半薄拨片、45590、两端真反力支路。保持四端可拆能量，不把安装夹在一个假共用销上。任何轴止、预紧档摩擦或线束是否保持均需独立证据。 |

## 第一组实测

1. 用断电、隔离驱动的保护台架，夹头为空、不悬方、不执行自动动作。先实物核对型号、量具零/分辨率、正负基准和两个实际Z硬边。保护罩与台架可隔离，不代表原机已有N−1实体接方。
2. 下自由、下牵引、上自由、上牵引先各量真实位移零、再单端和双方轻缓施力、卸掉力后回位。低外−Y，高外+Y。两端分别记录位移、力、校准误差、同一试架实际编号。不能用PWM、近端力、打印的箭头或另一个端点代回读。48条原生光路中，42次当前直视、6次只接受上牵引端真实左前斜视。无遮挡几何也不是实装的传感器或证书。
3. 候选台架判据为实际内浮+U≤0.20mm，U≤0.05mm；各端弹性恢复行程至少0.25mm再加**实测**定位/磨耗余量。±0.25mm原生设定件的无干涉验证并不会制造恢复力。每端实测力下限、两方向反扭矩、卡销保留与调臂不回转必须单独建立。所有真实力阈值和机主件尺寸仍未填。任何掉位、挡位打滑、盲端等一项不确定即保持停。
4. 正常已落座空返可参照已有已验证几何，不代表半空能接住。实体N−1方案未过，**严禁把反拖或自由落坠作为手摇试验**；不要装方、不要通电试堵转，也不做自动复原。首次真台架只交实测数据供审核。

600-measured-signed-bench.csv 有4端×8项，共32条未测；实测字段一概留空。four_point_preload_measured_gate.py 只复核同一无电试架、四路独立真实数值、正向力余量、迟滞恢复和轴端保持，即使有好记录也绝不发出动力指令或允许贴纸提交。**左右镜像/交叉轴的原厂切面与同角位见证只证几何，不证实测保力；两个端不互为替代。**

## 版本、入口、源码依赖齐全

- 冻结 QC_FROZEN 指向 dd9887f89cb694b91a218a5c93368be3f4a5aa34 的签出（例 /tmp/qc-stock-base）。该Git须有 cdd8e07 的已发布LDraw原件以提取45590及其变换原语。原始目录 mechanical/experiments/three-way/turntable 下的 mechanism.js、design.py、audit_contact_pairs.py、audit_complete.py、audit_native.py 与 build_complete.py 必须完整；用本机 Node、Python3/NumPy/SciPy，不使用联网模拟方色。
- 在当前 stock-technic/turntable/correction 下相邻依赖用整目录而非挑出一个脚本：native_check.py、build_correction.py、verify_cartridge.py、verify_opposed_machine_envelope.py、build_opposed_12_fixture.py、build_geekservo_drive_coupon.py、build_dual_APQ_opposed_12.py、build_integrated_turntable_candidate.py、screen_wide_reaction_bridge.py、build_wide_rack_full_fit.py、build_stock_rack_datum.py、audit_integrated_dynamics.py、verify_rack_action_dual_views.py、prove_rack_preload_probe_access.py 和原有 ldraw/ 原件。两EV3、旧四杆运动入口和原杯继续使用已有源码，没替换机构状态。
- A：依次运行 geekservo_ear_gauge.py、build_geekservo_slot_study.py、build_geekservo_positive_zlock.py、verify_oem_servo_zlock_paths.py。geekservo_zlock_measure_gate.py 是只读的测前数据门。四耳和Z止挡都没有实型号结论。
- B：运行 build_oem_preload_bench.py 与 verify_oem_preload_bench_stroke.py；后一项还引用 reproduce_geekservo_fixture_rejections.py 的真单端抬齿负例。从本地历史获取45590，而非制造假弹簧。
- C：依次以相同冻结环境运行 screen_551_independent_preload_lanes.py、build_551_independent_free_pickups.py、screen_oem_preload_on_moving_carriers.py、screen_572_driven_end_bayonets.py、build_572_four_point_preload_trial.py、verify_572_four_point_mixed_motion.py，最后 summarize_600_unpowered_packet.py 生成全机/变更BOM与32未测记录。可设置 OPENBLAS_NUM_THREADS=1。官方41677原文件、署名与SHA在 geekservo-fit/drive-assets/，归档许可 CC BY 4.0，[官方原件](https://library.ldraw.org/parts/7991)。
- 落座回程辅助：verify_551_unguarded_landing_return.py 和 turntable_guarded_return_gate.py，只用于实际杯与独立捕捉保护均已有真证的回程审核，不是防掉方实物。准确名义扫验是49松夹和361空返；中间监护读回只能确保不冒险发下一动作。

## 禁止采用的几何

- 第二顶部/固定框独立接方试片的安装基础确实不在转环上，但仍有20/50/16/54处原生冲突（收纳摇转、持方翻、落座松、空返），纯直落接触也只有29/31。screen_572_fixed_frame_drop_catch.py 与 geekservo-fit/combined-preload/catch-n2/ 是不可采用的实形负证，不是第四备选实装。紧凑单梁筛也只缩小位置范围，不代表挂牢，更不是接住。
- 两根齿条直接向内复制43093，会碰对侧撑梁/最早q2.75穿对侧短销；把半薄41677翻成错误后伸也会穿固定圆冠。不能因为镜像类似就在另一侧照搬结论。600的592名义姿态和12种联动/回差组合均没硬碰，只用于装样先检查。**无明确实体半空接方、真实压力、Z留量、读回量具、三个驱动加载，不允许带电。**

### 新装模块的传递源码清单
发布或旁路搬运时，下面是明确依赖，不靠其他会话或临时下载。相对本目录：
- 地基、杯、马达：build_correction.py、native_check.py、verify_cartridge.py、build_rocker_EV3_mount.py、build_geekservo_drive_coupon.py、build_integrated_turntable_candidate.py、audit_integrated_dynamics.py、verify_opposed_machine_envelope.py。
- 真实左右滑架、原有力路与8.8座：build_rack_fixture.py、build_stock_rack_datum.py、build_opposed_12_fixture.py、build_right_guide_adapter.py、build_keyed_input_coupon.py、verify_right_PQ_replacement.py、build_dual_APQ_opposed_12.py、build_wide_rack_cartridge.py、screen_wide_reaction_bridge.py、build_wide_rack_full_fit.py。
- 四端、轴向硬挡、落座复核：build_geekservo_slot_study.py、geekservo_ear_gauge.py、build_geekservo_positive_zlock.py、verify_oem_servo_zlock_paths.py、build_oem_preload_bench.py、verify_oem_preload_bench_stroke.py、reproduce_geekservo_fixture_rejections.py、screen_551_independent_preload_lanes.py、build_551_independent_free_pickups.py、screen_oem_preload_on_moving_carriers.py、screen_572_driven_end_bayonets.py、build_572_four_point_preload_trial.py、verify_572_four_point_mixed_motion.py、prove_rack_preload_probe_access.py、verify_rack_action_dual_views.py、build_551_return_cup_keeper.py、verify_551_unguarded_landing_return.py、turntable_guarded_return_gate.py、four_point_preload_measured_gate.py。
- 独立拒绝与打包：screen_572_fixed_frame_drop_catch.py、rank_572_compact_independent_catch_slots.py（未装配的查位记录，禁止继承接方“通过”）、summarize_600_unpowered_packet.py。保留同级 ldraw、geekservo-fit/drive-assets，以及冻结树的原始 turntable 源和 Git 历史中的 cdd8e07 原几何。不能只拷 MPD 便说试验可复现。

0.20mm内浮是 gear/rack 原生齿形条件连续域的证据，不是用户尺寸：需要另行复算时使用 prove_wide_rack_contact.py（还需系统 GEOS C ≥3.11）与 verify_wide_rack_axial_flanks.py，输出 wide-rack-contact-proof.json 和 wide-rack-flank-width-proof.json。该齿宽证据不推满宽承载。600本轮刚体复算不重复测料号，更不把左右几何照搬为实物保力。
