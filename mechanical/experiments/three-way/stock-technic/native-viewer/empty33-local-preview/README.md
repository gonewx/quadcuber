# 95658 原厂33件：本地空盘 WebGL 源入口（HOLD）

**真实数字模型页面已可从源生成，浏览器尚未运行。** 独立空盘 0° → +22.5° 单击；不控制硬件，不是底层 D、整方翻转、三案总成或解方。R8、单掌、旧 Outboard50 页和浏览器 CI 不更改。

## 在已批准的本地仓重建

同一候选仓树需要 [冻结的33根摆位](../../turntable/direct-95658-fourface/empty33-refs/)、[两签五站数值](../../turntable/direct-95658-fourface/empty33-five-stations/)、[单击合同及绘制适配器](../empty33-render-contract/)，以及现有 [原生解析器和页面模板](../local-action-source/source/common/)。Git 必须已本地具备 c5835d 的原厂 MPD、原 Three 代码、色表和许可；源验证不匹配即停，不向网络加载或查找替换。需要 Python 3／NumPy，源码复验也需 Node。仓内只保留本目录源码和数字核查记录，不包含生成的页面、网格或副本。

从仓根只读核验实际构建（只在临时目录生成，结束自动删）：

    d=mechanical/experiments/three-way/stock-technic/native-viewer/empty33-local-preview
    sh "$d/verify.sh" .

要在已批准并能打开本机文件的浏览器中另作真实验收，生成一个仅限本机的新文件：

    o=$(mktemp -d)
    python3 -B "$d/build-preview.py" --repo . --output "$o/Empty33-LOCAL-HOLD.html"
    sha256sum "$o/Empty33-LOCAL-HOLD.html"

核冻结 SHA 后，通过本机文件管理器打开；保持浏览器安全设置，不需要 HTTP 服务、公开上传或网络。初始应看到原厂固定座与空盘；可拖/缩，待初始显示 *0°* 后，单击一次“下一点”，预期仅同版空盘到 *+22.5°*；视角不跳，固定座不动。禁用下一点不代表下一个机械动作通过。相机按钮中的“重置视角”不回拨空盘。检查结束可删除临时目录。

单击合同的更严正验要另外使用**已有且获准**的本机 Chromium 二进制。按 [contract.py](../empty33-render-contract/contract.py) 的既有参数提供同一份五站 proof、该页精确 SHA 和 Chromium，显式运行 `--run-browser`；只有实际获得 `PASS_ONE_EMPTY_COUPON_CLICK_ONLY` 才可记录本局部通过。当前无真实浏览器报告。其他页面、任意旧的浏览器测试或这次构建/JS语法检查不可代替。

## 同源真实实例与拒绝条件

1. 使用 [原分体根定义](../../turntable/direct-95658-fourface/empty33-five-stations/trial.py#L36-L46)，复验两个角位的全部34条根记录 SHA 才允许构建。33件、34根是因为原95658真实定子/转子拆作为两个渲染根；解析型号由同仓 148 个原厂署名几何段闭包给出，不根据颜色逆猜根身份。编译器按签名根分次复用现有 `NativeGeometry.frame`（原代码没有根ID侧带），然后复用几何/颜色桶并记录附到真实 `setMatrixAt` 的全部槽号；两角槽号和几何必须一致。36 槽中 30 槽真移动；四固定根的六槽不写，包括原壳三个色槽和其余三个真固定根。转子一个真槽；固定与移动没有重号。
2. 点击校验试件、正向序列、源起点与唯一目标。反向、异试件和跳步都不写新矩阵，只在旧位重画以记录拒绝。正向才临时写移动槽；真实渲染和 `tap` 读回实际 GPU 上传对应的 CPU 槽矩阵，核原定子与相对转子，并比较点击前后相机、根和固定壳保持；通过才更新 station、pose、commit。异常恢复原槽、使读回失效、遮住可能为旧缓冲的画布，保留最后已确认数字键，不能用按钮文字冒充绘制。
3. 这只验证目前允许的一个无方数字点。仍无真实 WebGL 像素、点击、实物保持、相机遮挡、 33→45/旧50 同版关系、连续干涉、带载或 D 层证明。四个固定根中，只有定子独立被 `tap` 读到真实绘制，另三个只经源码槽映射和不写入保证，不能称已独立观察过。

最近同源仓快照基线：`e3bf60bb4697da9f94f4d6e8c1f81481092e8da2` 的现有模板和真实 c5835d Git 资产；源候选的装配回放未新增模拟。
