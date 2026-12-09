# 五金产品报价 · DSH 插件（hardware-quote 3.6.3）

把 Codex 版 `hardware-quote` 2.4.1 重做成 DeepSeek Harness 插件：**1 个技能 + 8 个 `hwq_*` 工具**，保留原有全部报价规则，并重做 1688 自动登录/搜索/证据这条最薄弱的能力。3.3.0 起增加**跨机共享的物料价格记忆**与**后台查价 + 验证时弹窗**策略；3.4.0 修掉「记忆不生效、查询白花钱」；3.5.0 新增**对内报价单首页**（四列落地页，默认选中）；3.6.0 改为**整箱报价 + 并排首页**：一箱 N 件按整箱计价，合并工作簿首页由各款从左到右并排（A/F/K/P…），产品分表只留 BOM 与底稿；3.6.1 把默认包材改为**六面 1cm EPS**（木质重时 1.5cm），尺寸由外箱尺寸推算；3.6.2 首页把包材合并为**一行「EPS」/「包材」**；3.6.3 首页数量列改回 Excel 默认格式（整数不再显示多余小数点）。

- 技能名：`hardware-quote`
- 包名：`hardware-quote-dsh-plugin`（bundle 入口 `lib/index.mjs`，`inject: ["tools"]`）
- 依赖：宿主 Node（v24+）、DSH 运行时自带 Python（openpyxl + Pillow）；**不需要** LibreOffice、不需要 MCP、不需要第三方 npm 包

## 3.6.3 新增

- **数量列改回默认格式**：首页数量列不再套用 `0.###`（该格式会让整数显示成 `1.`），改用 Excel 常规格式——整数显示 `1`、`2`，小数显示 `9.952`，仍是纯数字可直接参与运算。

## 3.6.2 新增

- **首页包材只占一行**：不再按上下/前后/左右拆行，合并为一行「EPS」；若包材里还含非 EPS 项目则显示「包材」。数量固定 1（套），金额取底稿保护材料合计，逐片尺寸与单价仍完整保留在底稿。

## 3.6.1 新增（历史；首页三行已被 3.6.2 合并为一行）

- **默认六面 EPS**：`packaging.protection` 未列 EPS 时自动补 6 片——上下 2 片（长×宽）、前后 2 片（长×高）、左右 2 片（宽×高），每片厚 1cm；尺寸直接由外箱尺寸推算，不再预留 3cm（`topBottomClearanceCm` 默认 0，需要时可覆盖）。
- **木质重则 1.5cm**：木件重量 ≥5kg 或 ≥30% 净重时默认厚 1.5cm（也可用 `packaging.epsThicknessCm` 显式指定），判断依据写进 `assumptions`。
- **面组可裁剪**：`packaging.epsFaces` 可只保留 `topBottom`/`frontBack`/`side` 中的部分，默认三面全要；每面仍要求 ≥2 片，缺片报 `insufficient_eps_coverage`。
- **向后兼容**：显式列出的 EPS 条目仍以录入为准（`fitToCarton` 按箱规重算）；首页 3.6.2 起合并为一行「EPS」，金额计入成本合计与含税整箱价。

## 3.6.0 新增（历史；默认包材已被 3.6.1 取代，见上）

- **整箱报价（一箱 N 件）**：主料、配件、开料焊接打磨、喷粉全部按箱内件数 ×N（单价不变）；底稿「每件用量」仍是单件口径，已按整箱录入的用量用 `order.basis:"carton"` 声明、不再乘 N。纸箱一箱 1 只，按该款实际外箱尺寸算整箱价；保护包材按整箱尺寸重算（`fitToCarton`；3.6.1 起默认六面 1cm、不再预留 3cm）。
- **固定费用按箱**：说明书 2.50×N、包装人工 5.00×N、验货装柜 1.50×N，贴标 1.50×1/箱、护角 8×0.20=1.60/箱 ⇒ 每箱 `9.00N+3.10`（单件 12.10、双件 21.10）；首页把「说明书、贴标」合并为一行 `2.50N+1.50`。
- **并排首页**：合并工作簿第一张「对内报价单」由各款并排组成，每款 4 列、块间空 1 列（A/F/K/P…）；各款同一行起、明细区取本批最长款、合计行对齐（短的补空行）；新增款式向右排。块内 R1 货号+含税整箱价（元/箱）、R2 产品名称、R3 装箱件数+折合单件价（元/件）、R4 表头，明细 R5 起。产品分表只留 报价BOM+报价底稿，`00_汇总`/`00_口径说明` 随后。
- **数量纯数字**：首页数量列不带「个/套/kg/箱」后缀（3.6.3 起改用 Excel 常规格式，整数不显示小数点），可直接参与运算。
- **三处同一口径**：首页、产品 BOM、`00_汇总` 的含税整箱价取同一计算结果，`buildQuote`/`buildBatch` 强校验到 1e-6；汇总新增「装箱件数」「含税整箱价 Q」「折合单件价」列。

## 3.5.0 新增（历史；3.6.0 已改为整箱口径，见上）

- **对内报价单首页**：单产品工作簿改为三张表，顺序固定「对内报价单」「报价BOM」「报价底稿」，打开即停在首页。首页只留「成本明细/数量/单价/金额」四列（原模板「系数」列改为「单价」），顶部放大 货号 与「含税合计（元/件）」，底部依次 管理费、利润、税金、含税合计。
- **金额全部是公式**：首页每一行金额=`'报价BOM'`/`'报价底稿'` 单元格引用，单价=`金额÷数量`（不加 ROUND，只在显示上两位小数），所以改底稿单价会同步联动；首页合计与 BOM 含税报价逐分一致（`buildQuote` 会强校验，不一致直接失败）。
- **合并规则**：同用途同单位同价配件合并；≥2 条螺丝/螺母/垫片等紧固件合并成「紧固件（螺丝、螺母）」1 套×合价；模板同义行（合页/铰链→荷叶、锁扣→门锁、脚垫→脚塞、泡沫→珍珠棉…）按别名归并；底稿仍逐规格保留。
- **固定费用只计一次**：护角 8×0.2、说明书、贴标 1×4.0、包装人工 1×5.0、验货、装柜 1×1.5，合计 12.10 元/件；无配件产品也照样计入。
- **多件装纸箱按件拆**：纸箱数量=`1/每箱产品数`、金额取 BOM 每件纸箱费，四件装即四分之一。
- **待核价**：缺关键价格时首页合计显示「待核价」，不出现假金额。
- **表序不再靠索引**：合并工作簿、导出后处理、读回校验全部按工作表名定位；每产品分表自上而下为 对内报价单 → 报价BOM → 报价底稿，合并校验按三块逐格比对。
- `checks.landing` 新增首页证据（`total`/`matchesBom`/`costRow`/`fixedFees`/`fastenerRow`/逐行 `quantity·unitPrice·amount`）。

## 3.4.0 新增

- **读写解耦（关键修复）**：`useMemory`/`refresh` 从此只影响「是否读记忆」，抓到的新结果**无条件写回**。旧版把写入也挂在同一个开关上，模型一旦传 `refresh:true` 或 `useMemory:false`，整轮抓取就全丢——历史 34 次详情抓取 0 条落盘、3 条提交一直推不上去，就是这么来的。
- **单规格 offer 也能记住**：`isCacheableOfferResult` 允许「只有价格档位、没有 SKU 行」的详情页入库（螺丝/方管/扎带这类最常见），并允许 tiers-only 命中。
- **push 失败不再静默丢**：失败时把待推送标记写到 `~/.dsh/hardware-quote/price-memory-pending-push.json`（仓库外），下次读写记忆补推（每 5 分钟最多一次），成功后自动清除；`hwq_price_memory status` 新增 `pendingPushMarked`。
- **同一关键词 10 分钟内去重**：重复搜索直接复用上次真实抓取并返回 `deduped:true`（历史一次报价对同一关键词连刷 5 次）；被验证码拦下或空结果返回 `retryAdvice`，提示下一步而不是连刷。
- **公开参数收敛**：`hwq_1688_search`/`hwq_1688_offer` 的 `useMemory` 从 schema 移除（内部仍兼容），只保留 `refresh`；搜索 render 瘦身（每条候选只回 URL/标题/价格/单位/MOQ，去掉 `matchHint` 与 `evidence.snippet`），并回显记忆命中的记忆状态与「已存入/待推送」。
- **技能省钱约束**：`SKILL.md` 新增「调用预算」硬约束（单产品 ≤25 工具回合、同一物料 ≤2 次搜索、禁止读 `lib/`/`test/`/`examples/`）；`references/pricing-basis.md` 增加口径速查表，核对费率公式不必再看源码。

## 3.3.0 新增

- **物料价格记忆（GitHub 共享）**：搜索候选与详情 SKU 价格写入同仓库独立分支 `price-memory`（一条记录一个 JSON，`search/<sha256>.json`、`offer/<offerId>.json`），本机只保留克隆和镜像。换电脑只要同一个 `price-memory` 分支就能复用同一批记忆；公开仓库里只有 1688 公共页面价格，不含账号、Cookie、截图或报价文件。
- **查价顺序固定**：先 pull 价格记忆 → 上次查询超过 **180 天（6 个月）** 的物料必须重新查询并更新记忆 → 记忆里没有的物料才走 1688 搜索/详情。`hwq_1688_search`/`hwq_1688_offer` 命中返回 `fromMemory:true`、`cachedAt`、`memoryAgeDays`；可用 `useMemory:false` 强制实时查询、`refresh:true` 重查并覆盖、`maxAgeDays` 临时放宽/收紧有效期。新增 `hwq_price_memory`（`status/list/forget/prune/clear/sync`）。
- **窗口策略调整（后台优先，验证才弹窗）**：正常查价全程后台（屏外最小化、`Target.createTarget{background:true}`、不 `bringToFront`）；命中登录墙/验证码时**立即**把窗口置前（不再等用户空闲）并截图、返回 `userActionRequired`、写入 `challenge.json`；用户处理完重试成功后自动收回后台。`HWQ_WINDOW=background` 仍绝不弹窗，`visible` 始终可见；`HWQ_SURFACE_IDLE_MS` 仅保留为诊断信息。
- **包装**：`packaging.cartonType` 可选「对口箱」（默认，方便打包）或「全搭侧封箱」，面积分别按 `(长+2×高+2)×(2×宽+2×高+2)/10000`、`(长+2×高+2)×(2×宽+3×高+2)/10000`；默认 EPS 由 2 片改为 **4 整片**：上下各 1 片（长×宽各−3cm）+ 前后两面各 1 片（长×高各−3cm）。

## 3.0.1 修了什么（相对 3.0.0）

- **P0：1688 中文关键词搜索乱码已修。** 旧实现用 `encodeURIComponent` 生成 UTF-8 百分号编码，而 `s.1688.com/selloffer/offer_search.htm` 是老端点，按 **GBK** 解码 `keywords`，于是页面标题和搜索框变成「鍐呭叚瑙掓硶鍏伴潰铻轰笣」这类乱码、搜索结果也跟着错。现在 `lib/ali1688.mjs` 用内置 `TextDecoder('gbk')` 反向建表做 GBK 百分号编码（仍零依赖），真机对比两种编码已确认一个正常一个必乱。
- `hwq_1688_search` 在 `sameSpecOnly` 过滤到 0 条时给出 `nearMisses`（最多 3 条未通过标题级初筛的近似候选 + 未通过原因），只能进详情页核对，不得当作已匹配证据。
- **单配件产品可导出**：模板保留的 2 条配件行里多余那行整行留空（不再报「第2条配件行为空」），并新增回归用例。
- 版本号 3.0.1，新增真实证据示例 `examples/sample-real-evidence.json`（配件价来自真机抓的 1688 详情页）。

## 安装

本机 desktop profile 以 `link:` 方式安装（`hardware-quote-dsh-plugin 3.6.3` → `link:D:/工作/Projects/DSH/hardware-quote`），改完源码重载插件即生效。重装/更新：

```
plugin_manager({action:"install_bundle", target:"D:/工作/Projects/DSH/hardware-quote"})
```

`package.json` 的 `dsh.bundle.patch` → `cordis.patch.yml` → 插入 id `hardware-quote`、specifier `hardware-quote-dsh-plugin`。

### 从 GitHub 安装（第二台机器 / 换机）

仓库：<https://github.com/RCC123555/DSH-plugin>（public，插件放在仓库根目录，本插件在分支 `五金报价`）。DSH 桌面端「设置 → 插件 → 安装」里直接粘贴 spec：

```
github:RCC123555/DSH-plugin#五金报价
```

想锁版本、避免两台机器随上游漂移，就钉 tag（推荐，tag 名带插件前缀）：

```
github:RCC123555/DSH-plugin#五金报价-v3.6.3
```

装好后在 profile 里登记为 `hardware-quote-dsh-plugin`，`cordis.patch.yml` 自动插入 id `hardware-quote`。

- 走代理的机器要给 pnpm/git 同样的网络配置：`https_proxy`/`http_proxy`，并给 git 关掉吊销检查（`http.schannelCheckRevoke=false`），否则会报 `schannel: ... CRYPT_E_NO_REVOCATION_CHECK`。
- **不随仓库同步**：1688 登录态（`~/.dsh/hardware-quote/chrome-profile`，每台机器各自扫码一次）、`output/` 报价产物、`_scratch/` 试验目录。
- 本机继续用 `link:D:/工作/Projects/DSH/hardware-quote` 开发；改完 `git push`，另一台重装 `github:...#<新 commit>` 即同步。

## 多插件约定（一个仓库、多个分支）

一个仓库放多个插件：**每个插件一个分支，分支名 = 插件名**；不建子目录、不做 monorepo，每个分支的根目录就是那个插件的包根。

- 本插件在分支 `五金报价`：`github:RCC123555/DSH-plugin#五金报价`（不写 `#分支` 就装仓库默认分支）
- 中文分支名已实测可被 pnpm/git 正常解析（`pnpm add github:RCC123555/DSH-plugin#五金报价` → `hardware-quote-dsh-plugin 3.6.3`）；若某台机器或工具对非 ASCII ref 不友好，把分支改成英文名（如 `hardware-quote`）即可，仓库内文件不用动。
- 新增插件（干净起点，不带别人的文件）：

```
git checkout --orphan "新插件名"
git add -A && git commit -m "feat: 新插件名 初始提交"
git push -u origin "新插件名"
```

- tag 带插件前缀，避免跨分支撞名：`五金报价-v3.6.3`（当前版本）、`新插件名-v1.0.0`
- 好处：每个分支都满足「仓库根即包根」，`github:` spec 不需要 `#path:/子目录`，桌面端插件管理器能直接装。

## 怎么用

直接跟 DSH 对话给信息即可（技能会自动被选中，或说“用 hardware-quote 报价”）：

> 报价：这是产品图（附图片），外形尺寸 120×60×75 cm，组装净重 10 kg，订单 500 件，每箱 1 件，箱规 124×63×22 cm

流程固定 5 步：**识图拆件 → 查价取证 → 核算 → 导出三表 Excel → 用 checks 复核**。细节见 `skill/SKILL.md` 与 `skill/references/`。

只给毛重也可以：先扣包材与非组装附带件得组装净重，再扣单独计价的必需配件得主料本体重量；**禁止**用固定毛净比。

## 八个工具

| 工具 | 作用 |
| --- | --- |
| `hwq_calculate` | 纯计算：重量拆分、成本、加工/喷涂/包装、利润与税金，返回 `ready`/`draftOnly`/`blockingIssues` |
| `hwq_quote` | 单产品：生成「对内报价单 + 报价BOM + 报价底稿」三工作表 Excel（首页四列落地页并默认选中、数量纯数字、按 N 件/箱整箱计价；模板扩行、未税报价行、嵌入产品图、逐家 1688 证据、脚本复算区块） |
| `hwq_quote_batch` | 多产品：一个工作簿，首页「对内报价单」各款从左到右并排（A/F/K/P…）+ 每款一张分表（`01_…`，只含 BOM+底稿）+ `00_汇总` 跨款对比 + `00_口径说明`，公式改写为指向本款分表，附静态逐格校验 |
| `hwq_1688_login` | `status`/`open`/`show`/`hide`/`flush`：查登录态、开登录页（用户扫码）、把窗口调到前台/收回后台、把登录态强制落盘到持久 Chrome profile |
| `hwq_1688_search` | 关键词或以图搜款，返回真实候选（URL/标题/价格文本/单位/MOQ/供应商）与 `blocked`/截图 |
| `hwq_1688_offer` | 打开详情页抽 SKU、阶梯价、起订量，标出选中规格 |
| `hwq_1688_average` | 同规格、同单位、同口径的 3–5 条证据归一取算术均价，逐条报告被排除原因 |
| `hwq_price_memory` | `status`/`list`/`forget`/`prune`/`clear`/`sync`：查看价格记忆后端与条目、按 key/URL/关键词/图片遗忘单条、按天数清理、清空（需 `confirm:true`）、立即 pull+push |

## 1688 能力（本次重做的重点）

- **自带持久 Chrome**：默认端口 19222、独立 profile（插件 state 目录），零依赖 CDP 客户端，不接管用户其它浏览器。**默认后台运行**：启动即屏外最小化、新标签用 `Target.createTarget{background:true}`，正常查价全程不抢前台；只有检测到登录墙/验证码时才**立即**把窗口置前（auto 模式），截图并返回 `userActionRequired`，同时写 `~/.dsh/hardware-quote/challenge.json`；处理完重试成功后自动收回后台。`HWQ_WINDOW=background` 绝不弹窗、`visible` 始终可见；也可用 `hwq_1688_login action:"show"`/`"hide"` 手动控制。
- **登录**：`open` 打开登录页由用户扫码；`status` 用 cookie 信号 + 页面信号双证据判断（不读 cookie 值）；`flush` 优雅关闭并按同一 profile 重启以强制落盘，重启后仍登录。
- **搜索**：`s.1688.com` 关键词搜索（中文按 GBK 编码进 URL，UTF-8 会整页乱码）；先解析 HTML，JS 壳页面回退可见 DOM 卡片（实测 60 个真实卡片）；以图搜款走 `s.1688.com/youyuan/index.htm` 上传本地图片。
- **详情**：优先读 `window.context.result.data`，回退可见 DOM；返回 SKU 列表、价格文本、MOQ、阶梯。
- **规格匹配是硬门槛**：螺纹规格（M6）、长度（×15）、头型必须与目标一致才允许 `specMatched:true`；“套装/配螺母/大全”不得当单颗价。
- **证据合同**：`url/supplier/title/selectedSpec/quoteUnit/targetUnit/observedText/queriedAt/evidenceKind/searchMethod/keywords|inputImage/specMatched/currency/priceKind/originalPrice/targetUnitsPerQuoteUnit`，由 `lib/lookup.mjs` 的 `validatePriceEvidence` 复核；无有效价一律 `unitPrice:null` + `sourceType:pending`，**禁止编造 URL/日期/价格**。

## 价格记忆

- 后端：GitHub 仓库 `RCC123555/DSH-plugin` 的独立分支 **`price-memory`**（与插件分支 `五金报价` 分开），克隆到 `~/.dsh/hardware-quote/price-memory-git`；默认 TTL **180 天**。可用 `HWQ_MEMORY_DIR` 改成本地/同步盘目录、`HWQ_MEMORY_GIT=0` 只用目录、`HWQ_MEMORY=0` 全关。
- 记录内容：搜索记录（关键词规范化后的 hash key，含候选列表、来源 URL、`capturedAt`）与详情记录（`offerId`，含 SKU 档位、标题、供应商、`capturedAt`）。命中后仍按**当前** `limit`/`sameSpecOnly`/`skuHint` 重新过滤与选 SKU，不直接复用旧筛选结果；`queriedAt` 永远是原始抓取日期，不会伪造成今天。
- 只缓存成功且非空的结果；被登录墙/验证码拦截、异常、空结果不写记忆。pull 默认节流 60s、push 节流 15s；离线时保留待推送，恢复后自动补推；多机冲突按 `capturedAt`/`storedAt` 新者胜；clone/push 失败降级本地目录并在 `hwq_price_memory status` 标记 `degraded`。
- 环境变量：`HWQ_MEMORY=0`、`HWQ_MEMORY_GIT=0`、`HWQ_MEMORY_DIR`、`HWQ_MEMORY_TTL_DAYS`、`HWQ_MEMORY_PULL_INTERVAL_MS`、`HWQ_MEMORY_PUSH_INTERVAL_MS`、`HWQ_MEMORY_GIT_URL`、`HWQ_MEMORY_GIT_BRANCH`。

## 验证（可复跑）

```
NODE="C:/Users/Lenovo/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/node/bin/node.exe"
"$NODE" --test "hardware-quote/test/*.test.mjs"   # 150 例：144 pass / 0 fail / 6 skip（live 需 HWQ_LIVE=1）
# 单独跑：pricing 60 + memory 13 + lookup + quote + batch + single-accessory + cdp-window + ali1688 离线（另 6 例 live）
```

工具级冒烟（已实测通过）：

- `hwq_calculate(inputPath: hardware-quote/examples/sample-input.json)` → READY，C=142.1041、含税 Q=190.0827、净利率 8.5%
- `hwq_quote(...)` → `2026-11-04_DEMO-ONLY_报价_v01.xlsx`，BOM 40×9、底稿 79×9、`formulaErrors=[]`、4 条内部超链接
- `hwq_quote(..., imagePath: work/demo-product.png)` → `imageEmbedded=true`
- `hwq_1688_login(action:"status")` → 已登录（`__cn_logon__` 标记 + 页面头像）
- `hwq_1688_search(keywords:"内六角法兰面螺丝 M6*15")` → 60 个真实卡片（GBK 编码，标题为正常中文）
- 真实证据全链路：`node work/build-real-demo.mjs` → 用真机抓的详情页证据（铁艺餐桌脚 ¥5.80/个、起订≥4个）算出 C=216.2602、含税 289.2761、净利率 8.5%，导出 `2026-11-04_DEMO-REAL-EVIDENCE_报价_v01.xlsx`（BOM 40×9、底稿 79×9、`formulaErrors=[]`、图片已嵌入）

## 如实说明的限制

1. **没有 LibreOffice/Excel 重算引擎**：导出校验靠 python 读回 + 自研求值器 + `fullCalcOnLoad=1`；不得声称“已用 Excel 验证公式”。
2. **打印页数未渲染验证**：BOM A4 纵向 `fitToWidth=1/fitToHeight=1`、底稿 A3 横向 `fitToWidth=1/fitToHeight=0` 已写入，但底稿 79 行预计不止 1 页——只保证三张工作表，首页/ BOM 各压一页，底稿不保证严格一页。
3. **1688 页面结构易变**：解析层对 JS 壳/改版有回退，但搜索页单位与 MOQ 常缺失，必须进详情页确认；反爬/验证码交用户手动完成。
4. **以图搜款**走平台上传面板，端到端稳定性弱于关键词搜索，建议关键物料仍用关键词复核。
5. 整箱报价按「一箱 N 件」建模（纸箱一箱 1 只、材料/配件/加工 ×N）；未接旧包的 6 份补充模板。
6. 插件内 Chrome 与宿主 ego 浏览器是两套独立实例；两者不要同时操作同一个 1688 账号的敏感操作。
7. **价格记忆是“上次抓到的价格”**：180 天内直接复用可省时间，但市场调价、SKU 下架或页面改价不会立刻反映；关键单要求实时价时传 `useMemory:false`。记忆放在 public 仓库，只有 1688 公共页面价格与供应商/标题，不含账号、Cookie、截图和报价 Excel；介意公开可改用 `HWQ_MEMORY_DIR` 私有目录或另建私有仓库。
8. **包装默认值是报价口径，不是实物测量**：3.6.1 默认按外箱尺寸推六面 EPS（厚 1cm，木件重时 1.5cm），不预留间隙；3.6.2 首页只展示一行包材合计；若实物是分体垫块或护角，按实际尺寸录入并说明，工具只校验整面片数，不判断结构合理性。

## 目录

```
hardware-quote/
  lib/index.mjs        插件入口：注册 hardware-quote 技能 + 8 个工具
  lib/pricing.mjs      定价引擎（旧 calculate.mjs 全量移植 + blockingIssues 分类）
  lib/lookup.mjs       证据校验与均价（旧 1688-lookup.mjs 移植）
  lib/quote.mjs        三表 Excel 导出编排（对内报价单 → template 扩行 → python → 读回复核；整箱 N 件口径）
  lib/batch.mjs        多产品合并交付编排（逐款导出 → 汇总 → 合并 → 静态校验）
  lib/cdp.mjs          零依赖 CDP 客户端（持久 Chrome、导航、求值、截图、cookie 元数据）
  lib/ali1688.mjs      1688 业务层（登录态、搜索、以图搜款、详情、证据映射、挑战/弹窗闭环）
  lib/memory.mjs       价格记忆（GitHub price-memory 分支 / 目录后端、TTL、合并、降级）
  python/build_workbook.py  openpyxl 生成工作簿 + 读回求值校验
  python/merge_quotes.py    多产品合并（并排首页 + 分表只留 BOM/底稿，公式改写为指向本款分表）
  python/verify_merge.py    合并件逐格静态校验
  skill/SKILL.md       技能正文（注册进 DSH skills 服务）
  skill/references/    报价规则/输入契约/1688 流程/定价依据/发布说明
  skill/assets/对外报价BOM表.xlsx  唯一在用模板（SHA256 已核对）
  examples/            演示输入：sample-input.json（合成）、sample-real-evidence.json（真实 1688 配件价）
  test/                node:test 用例与真实抓取 fixture
  _legacy/             旧 2.4.1 源文件（对照用，不参与运行）
```
