# LDraw 与生成资产边界

- 只引用不包含网格时，输出是零件号与定位。LDraw 的 [CAreadme](https://library.ldraw.org/library/official/CAreadme.txt) 分开说明仅引用模型、原始部件和派生资产。把三角面/原始部件嵌入或编译进 HTML 不是同一分发口径；[官方法律信息](https://library.ldraw.org/documentation/licenses-and-legal/legal-information) 要求转换部件的归属记录。本包没有这样做，生成物仅用于本地。
- 三个本地产物的闭包扫描：R8 157 个 .dat 段，146 CC BY 4.0、8双 CC BY、2历史 CCAL2、1验证引用辅助段；单掌128段，126 CC BY 4.0、2双 CC BY；外置转台69段，66 CC BY 4.0、2双 CC BY、1历史 CCAL2。完整零件/原语作者头跟随各冻结输入；第三方完整许可不由本仓说明替代。
- [11478官方原生文件](https://library.ldraw.org/library/official/parts/11478.dat) 作者 Max Martin Richter，现版头为 CC BY 4.0。旧冻结头保留 CCAL version 2.0（据官方 CAreadme 表示 CC BY 2.0）。官方原生与旧冻件的21条规范变换/BFC几何数据逐项相同，规范SHA256为 2c3dd3e8ed1a395fab4fadda34fd27c36a5fad64b6003411cccab3f8c836aaa5。此仅为证据，不覆盖旧头、更换冻件或决定整包再分发。
- R8 的 2-4ring6.dat 是项目验证引用辅助段，并非官方原件：仅放两次 Franklin W. Cain 的 1-4ring6.dat 季圆原语（一次镜像），后者本地头标历史 CC BY 2.0。未附辅助段或原件；若后来要分发生成 HTML，列明确的作者、作品与许可链接和这一变换。保留 [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) 、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 正文链接与上游版本。Three.js 引用自外部冻结源码及其 MIT notice；该二进制附材未收入本包。
- 未经确认的 88738 raw 网格、旧 Geekservo 近似网格及其可恢复派生数据不入包。最终也是本地数字证据，不开硬件、不声称官方背书，不改变外部资产分享权限。
