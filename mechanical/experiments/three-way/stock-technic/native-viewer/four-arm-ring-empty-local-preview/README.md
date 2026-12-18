# 四臂移环六态：无方局部对照（HOLD）

独立查看器，不替换旧 11478 十件薄夹头页、旧整机或三案统一入口。机械输入是实验分支 `714404071c82ca8d6044971dae78ca88df107ba6` 的 [同版 MPD 和工程报告](../../four-arm/11478-relocated-ring-root/)。生成器检查两份 SHA-256 及其 Git blob，另固定 `dd9887f`、`c5835d5` 的同仓原始对象与 Three r170。不存在用另版架构替换部件的后备路径。

| 原 MPD 顺序 | 离开闭位的真实部件 | 每个参与半组的源位移 |
| --- | ---: | ---: |
| 1. 名义全闭 | 0 | 0 mm |
| 2. 仅 R 下半 | 87 | +V 13.25 mm |
| 3. 仅 R 上半 | 87 | −V 13.25 mm |
| 4. R 两半 | 174 | 对向 ±13.25 mm |
| 5. R/L 两边两半 | 348 | 对向 ±13.25 mm |
| 6. R/L 半程对照 | 348 | 对向 ±6.625 mm |

第 6 帧是取证半程，不是机械上接着执行的动作。每翼源 73 固件＋两组各 87，四翼共 988；F/B 不动，四个转子均停在其本机 0°。MPD 用 LDraw 的 +V 下向；页面作 x 轴 π 旋转换为 RH Y 向上，保持 0.4 mm/LDU。实际数字位移只在已注明的半组；蓝色原下定子与各组其它固定实体仍保留。每态本机仅显示 **940/988**：每翼 12 个原 62462 的历史闭包涉及未归属的 2-4ring6，合计 48 个固定件不绘制，不是从 MPD、BOM 或机械审计移除；不填假形。保留其余 161 个依赖块的作者/许可，包含历史 CCAL 2.0 的 11478；生成 HTML 仅留本机，不提交、不部署、不对外复制。源-only 候选不打包这些网格或库。

## 本机查看/复算

有上述 Git 对象的实验仓库根，已有 Python 3 / NumPy、Git、Node 和可打开本机文件的浏览器：

```sh
v=mechanical/experiments/three-way/stock-technic/native-viewer/four-arm-ring-empty-local-preview
src=mechanical/experiments/three-way/stock-technic/four-arm/11478-relocated-ring-root
python3 -B "$v/build-preview.py" --repo . --assembly "$src" --output ./11478-four-wing-empty-HOLD.html
sh "$v/verify.sh" . "$src"
```

原文件目录不会改变，输出同名时拒绝覆盖。用户本机打开新生成的 HTML，用拖动/缩放看六态，切换来源明确的数字快照；无网络、插值、自动播放、魔方、控制或未证动作。不能用受限云浏览器的本机文件通道。真正 Chromium/WebGL/拖动未验；`verify.sh` 是三项源变换检查、真实 Three CPU 的 6,580 次实例矩阵核对（六态加一次闭位回读）、七个错键无状态改变，并对照两个摘要明确保留浏览器与物理未验。原 MPD 与机械报告可用本案源目录 README 的两条命令分别生成；机械证据以使用完整 988 件的原报告为准，不以 940 件画面补碰撞或受力。

仍没有可承载一体机架、真实驱动、托盘/夹持/掉电止脱证据；禁带方、禁转任何转子或魔方层、禁整机解方。
