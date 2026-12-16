# 三案离线 3D handoff 独立复核

**本轮只核原离线 handoff，没有更换任何模型或发布远程。** 当前文件 QuadCuber-offline-handoff-review.html，SHA-256 **4a2934c1e945061a00b58fe8480adc4a0ddbe321f1f5622da960535c13d3ff7c**。旧 inspection 文件 13504a32… 的浏览器记录不能移植。

| 核验 | 结论 |
|---|---|
| 现货原样与来源 | 3 份 SHA 清单共 37 项通过；四个实际研究源 MPD 与输入文件逐字一致。重建 7,038,136 字节／734 个原厂或模型块，重建 HTML 与现货逐字一致。 |
| 程序逻辑与离散样点 | 9/9单元测试通过；实际交付JS和真实 Three CPU 网格在替代DOM/渲染器中覆盖三项的11帧切换与导出，以及19帧旧样点逐字保留。替代网络设施 0请求。不是浏览器WebGL，不是指针拖动，也不是机械动作。 |
| 受管实际浏览器 | 读该本地文件时，浏览器明示 URL 安全策略阻止 file:（仅准 http/https）。不提供临时 HTTP、公网代理、项目预览或上传绕过。 |
| 本机浏览器构建 | Chromium 启动器存在但实际二进制缺失；Playwright 已装但 Chromium／Firefox／WebKit 的执行文件均不存在。未安装新浏览器、未改变配置。 |
| 视觉／人机 | 当前文件的 WebGL画面、拖转、滚轮、触屏、电气/机械所有动态演示均不作通过断言。页面本身只有上一个／下一个和手动选原生样点，没有连续插值、自动解方或控制。 |

## 现页到底包含什么

| 三案 | 现页原厂证据 | 和最新研究的界线 |
|---|---|---|
| 四臂 | 单R中带接管原 stock-r-middle-cradle；六张是独立证据根，含固定桥冲突、尚未交接就碰轮毂、偏心等拒绝证据。source SHA 27b69e7e…。两帧明确有50945名义胎及理想方覆盖，不称全真胎。 | 只代表该被拒局部试片；不是同底架可动四臂或下一步独立侧摆接管。 |
| 单臂＋转台 | 59 件双扩片名义传扭支路、56 件未接杯控制，各一帧且非前后连续。source SHA ef95764f…／5c665aa4…。 | 无止退/无正底隙的原59对照不替换为54，也不是旧600；后续 88738/18939 直结合罩只有数值和正式18938独立对照，raw网格不进入此页。 |
| 单掌 | 204 件下套0°／−0.75°／+0.75°，后两幅是实体交叉的硬挡负证。source SHA db04cb32…。 | 原四柱保持；不证明上环反力。更新的外站两接触和支路分析不在此页，不能说明上环接回掌架，更不能写U层贴纸。 |

## 复跑

到原 handoff 目录（需保留 baseline、input、源模板），把侧证据写到另一目录：

    sha256sum -c HANDOFF-SHA256
    sha256sum -c INPUT-SHA256
    sha256sum -c BASELINE-SHA256
    OPENBLAS_NUM_THREADS=1 python -B -m unittest -v test_build test_native_geometry test_candidate test_witness_style
    OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 python -B build.py --repo baseline --models input --output /path/to/qa-copy.html
    cmp /path/to/qa-copy.html QuadCuber-offline-handoff-review.html
    node qa/verify-handoff-node.cjs QuadCuber-offline-handoff-review.html baseline/published-inspection.html

如果在自有普通浏览器里另做允许的本地视觉检查：直接用文件方式打开以上 SHA 的原 HTML，记录浏览器版本、OS、WebGL/GPU信息；三案分别确认初次模型实际绘制，拖动前后视角确有变化，滚轮/缩放与复位有用；选该案的同名原厂版本逐点点击上一个/下一个，观察样点和 HOLD 文字、拒绝帧、MPD导出是否对得上。本轮没做到这一步；它本身也不替代实物验收。
