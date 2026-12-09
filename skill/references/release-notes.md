# 3.6.3

- 首页「对内报价单」数量列去掉自定义格式 `0.###`（该格式会把整数 1 显示成 `1.`），改回 Excel 默认「常规」格式：整数显示 1，小数按实际位数显示（如 9.952），数值本身不变、仍参与运算。
- 底稿与 BOM 的数量格式不变（BOM 仍按模板 `0.###`）；仅首页展示层调整。
- 测试断言由 `0.###` 改为 `General`；全量 160 例（154 pass / 0 fail / 6 skip）。

# 3.6.2

- 首页「对内报价单」不再按上下/前后/左右拆 EPS 行：所有保护包材合并为一行——全为 EPS 时标签「EPS」，含其他包材时标签「包材」；数量 1（套），金额=`'报价底稿'!保护材料合计`。
- 底稿保护材料区不变（仍逐面计数 H16/H17/H18、逐片尺寸/单价/金额），首页只是展示层合并；计入成本合计与含税整箱价的仍是同一笔包材成本。
- 测试改为断言「首页包材只占一行、标签 EPS、数量 1、明细和=成本合计」；全量 160 例（154 pass / 0 fail / 6 skip）。

# 3.6.1

## 默认六面 EPS

- `packaging.protection` 未列 EPS 时自动补 6 片：上下（长×宽）、前后（长×高）、左右（宽×高），每片厚 1cm；`packaging.epsThicknessCm` 显式值优先，否则木件重量 ≥5kg 或 ≥30% 净重时取 1.5cm，判断依据写入 `assumptions`。
- `packaging.topBottomClearanceCm` 默认从 3 改为 **0**，片材尺寸直接等于箱规；仍可显式留缝。
- `packaging.epsFaces` 可裁剪面组（默认 `["topBottom","frontBack","side"]`），每面要求 ≥2 片；覆盖校验改为逐面统计（`fitToCarton` 优先，其余按「最小余量面积」归面），`epsCoverage` 增 `thicknessCm/faces/leftRight`，`requiredPanelsPerCarton = faces×2`。
- 底稿保护材料区改为三行计数（H16 上下 / H17 前后 / H18 左右，计数直接取每箱用量 C 列，不再乘 B13），结论区 `F19:I19` 要求三面各 ≥2 片；BOM 含税公式同步 `AND(H16>=2,H17>=2,H18>=2)`。

## 测试

- 新增「未列 EPS 时按六面 1cm 默认生成；木质较重默认 1.5cm」与「首页默认 EPS」用例（3.6.2 起合并为一行）；样例输入统一改为 `protection: []`；全量 160 例（154 pass / 0 fail / 6 skip）。

# 3.6.0

## 整箱报价（一箱 N 件）

- **计价口径**：`calculate()` 的 `costs` 改为整箱金额——主料/配件/加工/喷涂按 `order.unitsPerCarton`（N）放大，`costs.carton` 取整箱价（不再 `/unitsPerCarton`），`fixedPackaging = fixedPackagingFor(N).total`（`9N+3.10`）；新增 `order.basis`（`piece` 默认 / `carton` 声明底稿用量已按整箱录入，`cartonFactor=1`）与 `order.cartonFactor`；`totals` 增加 `perCarton`（=afterTax）、`perPiece`（=afterTax/N）、`beforeTaxPerPiece`；`weights` 增加 `grossCarton`/`netCarton`。
- **固定费用**：`FIXED_PACKAGING` 每项加 `perCarton` 标记（贴标、护角按箱，说明书/装柜/包装人工按件），新增导出 `fixedPackagingFor(unitsPerCarton)`；N=2 合计 21.10。
- **保护包材按箱重算**：`packaging.protection[]` 支持 `fitToCarton: "topBottom"|"frontBack"|"side"`，按外箱长宽高各减 `clearance`（默认 3cm）重算片材长宽、厚取原值；`perCarton:true` 或 `fitToCarton` 的条目不再乘 N，其余按 N；EPS 覆盖检查直接按每箱片数统计。
- **底稿用量口径**：`write_bottom` 的「每件用量」C 列在 N>1 时写死单件数值，避免再引用已 ×N 的 BOM 数量列；纸箱费用行改为 `=展开面积×平方单价`（一箱 1 只）。
- **BOM 页**：金属/木重量、配件数量、说明书/装柜/包装人工数量按 N 写；纸箱行 D=1、标签「整箱纸箱费用（元/箱）」；右上 J/K 提示区显示每箱件数、含税整箱价、折合单件价。

## 并排交付首页

- **合并工作簿**（`merge_quotes.py`）：新增 `build_landing_sheet(workbook, products)`，把各款 landing 块按列并排（`i*(LANDING_COLS+1)` → A/F/K/P，间隔列宽 3），以本批最长款对齐明细、合计行统一到 `global_total`（`map_row` 只下移汇总行）；新增 `rewrite_landing_formula(formula, *, col_delta, map_row, sheet_targets)` 把块内引用改到「本款分表 + 行偏移」；`build_product_sheet` 只复制 报价BOM+报价底稿。首页最终 `create_sheet(index=0)` 插到最前，`active=0`。
- **单款首页**（`write_landing`）：R1 货号/含税整箱价（元/箱）、R2 产品名称/合计、R3 装箱件数（件/箱）/折合单件价（元/件）、R4 四列表头、明细 R5 起；数量格式 `0.###` 纯数字；合计行「含税合计（元/箱）」。
- **校验**：`verify_merge.py` pairs 改 6 元素（`[sheet, source, front_rows, bottom_rows, front_start, bottom_start]`），产品分表比 BOM/底稿两块，首页按块逐格比对值与改写后公式，输出 `landing.blocks`。
- **汇总**：`SUMMARY_HEADERS` 25 列（新增 装箱件数、含税整箱价 Q、折合单件价），合计只累加第 10–22 列；`SUMMARY_NOTES` 与 `checks.landing` 同步整箱口径。

## 测试

- `test/pricing.test.mjs` 增整箱用例（N=2 各项 2×、纸箱不除 N、固定 21.10、`perPiece`、`basis:"carton"`）；`test/landing.test.mjs` 改 R3/R4 结构与纯数字数量断言；`test/batch.test.mjs` 改 25 列与首页并排断言。
- 全量 159 例（153 pass / 0 fail / 6 skip），四款狗笼样例 `examples/dog-crates/` 端到端通过。

# 3.5.0

## 对内报价单首页（三表交付）

- **表序与选中**：`build()` 先用模板生成「报价BOM」，再追加「报价底稿」，最后 `create_sheet(LANDING, 0)` 把「对内报价单」插到最前，`workbook.active = 0` 且逐表 `tabSelected = (index == 0)`；`xlsx` 关系里首页排第一，打开即首页。
- **首页版式**（`write_landing`）：A/B/C/D 四列 = 成本明细/数量/单价/金额，列宽 34/16/14/18；R1 货号 + SKU（B1:C1 合并，15pt）+「含税合计（元/件）」；R2 产品名称 + `=D{total}`（20pt 红）；R3 表头；明细 R4 起。数量列数字格式 `0.###"kg|个|套|箱|件|项"`，单价 `=IF(B>0,D/B,0)` 格式 `0.00`，金额 `=SUM`/单元格引用。合计区：成本合计 `=SUM(D4:D{cost-1})`、管理费 `='报价BOM'!G{management}`、利润 `='报价BOM'!G{profit}`、税金（C=`='报价底稿'!B9` 格式 0%，D=`=SUM(...)*C`）、含税合计 `=IFERROR(SUM(...),"待核价")`。打印：`A1:D{footer}`、A4 横向、`fitToWidth=1`、`fitToHeight=1`、水平居中、页脚提示「价格依据见报价底稿」、`freeze_panes='A4'`。
- **行序**：材料（`=SUM('报价BOM'!E8:E9)` kg，`='报价BOM'!H12`）→ 配件（紧固件合并行优先）→ 开料、焊接及打磨（BOM 加工行）→ 喷粉（`needsCoating === false` 时省略）→ 纸箱（`=1/'报价底稿'!B13` 箱）→ 护角 → 说明书、贴标（`=H26+H27`）→ 保护包材逐条（底稿 protection 区块）→ 包装人工 → 验货、装柜。
- **合并规则**（`landing_label`/`LANDING_ALIASES`/`LANDING_FASTENER`）：≥2 条名称命中 `螺丝|螺母|螺钉|螺栓|垫圈|垫片|弹垫|平垫|紧固` → 一行「紧固件（螺丝、螺母）」1 套，金额 `=SUM(H14,...)`，其余规格明细只在底稿；模板同义行按别名归并（合页/铰链/荷叶、锁扣/锁具/锁体/门锁、脚垫/脚套/脚粒/脚塞、泡沫/EPE/epe/气泡膜/珍珠棉…）；模板行（`LANDING_TEMPLATE_LABELS`）单价缺失时按模板口径合并，其余按「同名同单位同单价」合并，数量/金额 `SUM`。
- **JS 侧**：`SHEET_LANDING` 导出；`sheets` 三元素；读回后强校验 `landing.total === totals.afterTax`（1e-6），草稿必须是字符串「待核价」；`checks.landing` 汇总 `total/afterTax/matchesBom/costRow/costAmount/taxRate/fixedFees/fastenerRow/rows`。

## 合并与校验三块化

- `merge_quotes.rewrite_formula(formula, *, block_delta, deltas)`：`deltas` 为 `{源表名: 行偏移}`，跨表引用按块改写，替代原来的 `bottom_delta` 双参数。
- `build_product_sheet`：依次复制 对内报价单（4 列）→ 报价BOM（12 列）→ 报价底稿（12 列），块间空 3 行，返回 `landingRows/frontStart/landingStart/bottomStart`；列宽取三表逐列最大。
- `verify_merge.py` 对三块逐格比对（pairs 数组扩为 `[sheet, source, landingRows, frontRows, bottomRows, landingStart, frontStart, bottomStart]`），`lib/batch.mjs` 生成处同步；`index.mjs` 分表行数显示改为「对内x+BOMx+底稿x」。

## 测试

- 新增 `test/landing.test.mjs` 6 例：三表顺序与默认选中/四列/打印；无配件产品四项固定费用 12.10 只计一次；多规格螺丝+螺母+垫片+门锁（紧固件紧跟材料、按套合价、门锁一行、明细覆盖税与合计）；多件装纸箱按件拆分；改铁单价首页与 BOM 同步；缺价草稿显示「待核价」。
- 原两表断言更新为三表（`test/quote.test.mjs`、`test/single-accessory.test.mjs`）；全量 159 例（153 pass / 0 fail / 6 skip）。

# 3.4.0

## 价格记忆「写了但没生效」的根因修复

- **读写解耦**：`lib/ali1688.mjs` 原先 `const useMemory = useMemory !== false && refresh !== true` 同时门控读与写，`if (useMemory) rememberSearch/rememberOffer` 让 `refresh:true` 或 `useMemory:false` 的整轮抓取全部丢弃（历史 34 次 offer 抓取 0 条落盘）。现在 `readMemory` 只决定是否读，`result.memorySaved = await rememberSearch/rememberOffer(...)` 无条件执行。
- **单规格 offer 可缓存**：`isCacheableOfferResult` 由 `offers.length>0` 放宽为 `offers.length>0 || tiers.length>0`（保留 `!blocked`/`!error`/`detail.1688.com` 校验）；`openOffer` 记忆命中分支允许 tiers-only 返回。
- **待推送落盘**：push 失败写 `stateDir/price-memory-pending-push.json`（仓库外，不被 `git add` 提交）；`getSearchMemory`/`getOfferMemory` 读取时补推（每 5 分钟最多一次），成功后删除标记；`statusMemory` 新增 `pendingPushMarked`。
- **关键词去重与重试提示**：`searchOffers` 对同一关键词/图片 10 分钟内复用上次真实结果并返回 `deduped:true`；被拦截返回 `retryAdvice`（先处理验证码再重试同一词）、空结果返回换词/以图搜款建议。

## 工具输出瘦身与参数收敛

- `hwq_1688_search`/`hwq_1688_offer` 移除公开 `useMemory` 参数（内部仍兼容旧调用），只保留 `refresh`。
- 搜索 render 每条候选只留标题（≤40 字）/URL/价格·单位·MOQ，去掉 `matchHint` 与 `evidence.snippet`；近似候选只留标题与 URL；回显记忆状态（命中/首次查询/已存入/待推送）与 `retryAdvice`。
- `skill/SKILL.md` 新增「调用预算」硬约束；`references/pricing-basis.md` 新增口径速查表与「不要读 `lib/*.mjs`」硬规则；`references/quotation-rules.md` 增加同款提示。

## 测试

- `test/memory.test.mjs` 13 → 16 例：新增「单规格 tiers-only 可写入并命中」「读写解耦回归（源码断言无 `if (useMemory) { result.memorySaved`）」「push 失败落盘标记 + 恢复远端后补推清除」；原「只缓存成功非空」改为 `offers:[] + tiers:[]` 才算不可缓存。
- 全量 153 例（147 pass / 0 fail / 6 skip）。

# 3.3.0

## 物料价格记忆（跨机共享）

- 新增 `lib/memory.mjs` 与 `hwq_price_memory`：搜索候选、详情 SKU 价写入 GitHub 同仓库独立分支 `price-memory`（`search/<sha256>.json`、`offer/<offerId>.json`，README 说明 schema），本机保留克隆 `~/.dsh/hardware-quote/price-memory-git` 与镜像目录；只存成功非空结果，被拦截/异常/空结果不缓存。
- 查价顺序固定：pull 记忆 → 抓取超过 `maxAgeDays`（默认 180 天）必须重查并更新 → 缺失才 1688 搜索。`hwq_1688_search`/`hwq_1688_offer` 新增 `useMemory`/`refresh`/`maxAgeDays`，命中返回 `fromMemory`/`cachedAt`/`memoryAgeDays`/`memoryKey`，并按当前 `limit`/`sameSpecOnly`/`skuHint` 重新过滤与选 SKU；`queriedAt` 保留原始日期。
- 多机合并按 `capturedAt`/`storedAt` 新者胜；pull 节流 60s、push 节流 15s；离线保留待推；clone/push 失败降级 `local-fallback` 并在 `status` 标记 `degraded`；`HWQ_MEMORY=0`/`HWQ_MEMORY_GIT=0`/`HWQ_MEMORY_DIR` 可切换或关闭后端。
- 新增 `test/memory.test.mjs`（13 例，临时 bare git 仓库离线跑）：键规范化、图片 hash、TTL、`useMemory:false`、过期、只缓存成功、损坏文件、双机共享、并发、冲突取新、离线降级、`status/list/prune/forget/clear/sync`。

## 后台查价 + 验证弹窗

- 正常查价全程后台（屏外最小化、`Target.createTarget{background:true}`、不 `bringToFront`）。检测到登录墙/验证码时 `auto` 模式**立即**置前（不再等用户空闲），截图并返回 `userActionRequired{kind,message,howToResume}`，原子写 `~/.dsh/hardware-quote/challenge.json`；用户处理完重试成功后自动 `minimizeWindow` 收回并清 challenge。
- `HWQ_WINDOW=background` 绝不弹窗、`visible` 始终可见；旧 `HWQ_SURFACE_IDLE_MS` 仅保留为诊断，`shouldSurfaceWindow` 旧语义保留给 3.1 测试，新增 `shouldSurfaceForChallenge(mode)`、`readChallenge`/`clearChallenge`、`challengeUserAction`。

## 包装默认值调整

- `packaging.cartonType` 新增：默认「对口箱」，可选「全搭侧封箱」；面积分别 `(长+2×高+2)×(2×宽+2×高+2)/10000`、`(长+2×高+2)×(2×宽+3×高+2)/10000`，单价均 4.2 元/m²；未知箱型报 `invalid_carton_type`。
- 默认 EPS 由「上下各 1 片共 2 片」改为 **4 整片**：上下各 1 片 `(长−3)×(宽−3)` + 前后两面各 1 片 `(长−3)×(高−3)`；`epsCoverage` 分 `topBottom`/`frontBack` 统计，任一类不足 2 片报 `insufficient_eps_coverage` 并阻止含税报价；BOM 底稿改为 H16/H17 两行计数与 `F18:I19` 结论，含税公式改为 `AND(H16>=2,H17>=2)`。
- 测试更新：pricing 60 例、quote/batch/single-accessory 夹具改为 4 片 EPS；全量 150 例（144 pass / 0 fail / 6 skip）。

# 3.2.0

## 多产品合并交付（一个工作簿、每款一张分表）

- 新增 `hwq_quote_batch`：`items` 逐款给 `input|inputPath`、分表简称 `name`、`imagePath`、`allowDraft`、`note`，另可给 `outputDir/workDir/label/pythonPath`；输出**一个**工作簿：`00_汇总`（23 列跨款对比：SKU/名称/尺寸/外箱/净重/毛重/铁木主料/成本拆分/C/P/M/U/T/Q/备注风险）、`00_口径说明`、`01_产品…`（每款一张分表，上半「报价BOM」、下半「报价底稿」）。某款未就绪整体失败；全部仅缺价时逐款 `allowDraft:true` 出草稿并在文件名标「待核价」。
- 新增 `lib/batch.mjs`（`buildBatch`/`buildSummary`/`summaryRows`/`SUMMARY_HEADERS`/`reserveOutput`）、`python/merge_quotes.py`（分表合并 + 公式改写）、`python/verify_merge.py`（逐格值/公式/合并区/链接/图片静态校验）。`lib/quote.mjs` 导出 `resolvePython` 供复用。
- 合并实现要点：BOM 与底稿两块各复制 12 列（必须含 BOM `L41/L42`，底稿 `H11` 引用 `'报价BOM'!L42` 净利率）；底稿整体下移到 `frontRows+4`（`GAP=4`），本表引用按区块加行偏移、跨表引用改写为同表引用；**字符串字面量必须用捕获组拆分**（非捕获组会把 `=IF(H16>=2,"…","…")` 的两个文本参数吃掉，公式退化成 `=IF(H62>=2,,)`）；样式/合并区/行高/超链接(location 同步改写)/图片(anchor 行偏移)随源表复制，列宽取两表逐列最大；网格线关、无冻结。
- 交付命名 `<日期>_<label>[_待核价]_报价_vNN.xlsx`（vNN 自动避让）；多产品同单必须交付合并件，不得拆成多个文件。
- 真机验证：星商宠物笼 5 款合并件 7 个 sheet，Excel COM 重算后与 5 份单款逐格比对（A..L、BOM 与底稿两区块）mismatch=0、错误串 0、每分表图片 1 张、超链接 25/18/13/21/14；`00_汇总` Q 合计 836.46 与分表一致。

# 3.1.0

## 后台查价与窗口策略

- **默认后台查价，不抢前台。** 插件 Chrome 启动即放到屏外并最小化，新标签改用浏览器级 `Target.createTarget{background:true}`（原先 `/json/new` 会激活标签并把窗口拉回前台），查价过程不再 `Page.bringToFront`。搜索、详情抽取与报价写入在窗口最小化/后台状态下照常完成。
- **只在用户空闲时打扰。** 检测到登录墙/验证码时，用 Windows `GetLastInputInfo` 读取空闲时长；只有 idle ≥ `HWQ_SURFACE_IDLE_MS`（默认 120000ms）才把窗口置前并截图。PowerShell 不可用/超时时视为「空闲未知」，一律不弹窗（不打扰优先）。
- 新增 `hwq_1688_login action:"show"|"hide"`：手动调出/收回后台窗口（`show` 优先挑登录页、其次搜索页——验证码常挂在搜索页）；用户显式 `action:"open"` 总是置前。
- 模式与阈值可用 `HWQ_WINDOW=auto|background|visible`（默认 `auto`）、`HWQ_SURFACE_IDLE_MS` 环境变量覆写；复用已存在的浏览器时不改变其窗口状态。
- **修复：验证码被误报成「没搜到商品」。** 1688 滑块验证常以 iframe（`x5secdata`/`punish`/`captcha`/`_____tmd_____`）挂在搜索页，此时 `body.innerText` 为空；现在把该 iframe 作为信号，`detectBlock` 归为 `blocked:"captcha"` 并保存截图，详情页同样处理。
- 新增 `test/cdp-window.test.mjs`（7 例）覆盖启动参数、模式解析、阈值与空闲判定，`ali1688.test.mjs` 增加「后台建标签不改变窗口状态」live 断言；离线套件 128 例（123 pass / 0 fail / 5 skip），live 31 例全通过（窗口最小化状态下跑通搜索与详情抽取）。

# 3.0.0

DSH 宿主重写：技能经 `ctx.skills.register({content})` 注入模型上下文（无 YAML frontmatter、无 Codex 依赖），报价能力由 `hwq_calculate`、`hwq_quote`、`hwq_1688_login`、`hwq_1688_search`、`hwq_1688_offer`、`hwq_1688_average` 六个工具提供；Excel 由内置 Python/openpyxl 生成，1688 由插件自带持久 Chrome + 零依赖 CDP 客户端执行。业务公式逐条对齐旧版 2.4.1。

## 3.0.1 变更（DSH 版迭代）

- **修复 P0：1688 中文关键词搜索乱码。** 旧实现用 `encodeURIComponent`（UTF-8 %XX）拼 `s.1688.com/selloffer/offer_search.htm?keywords=`，而该 legacy 端点按 GBK 解码 keywords，导致结果页标题与搜索框出现「鍐呭叚瑙掓硶鍏伴潰铻轰笣」乱码、搜索结果错乱。现改为 `encodeGbkComponent()`（用内置 `TextDecoder('gbk')` 反向建表生成 GBK 百分号编码，仍零依赖）；真机对比同一关键词两种编码，GBK 编码标题正常、UTF-8 编码必乱码。
- **修复：只有 1 条配件的产品无法导出。** 模板固定留 2 条配件行，旧校验要求两行都有名称，单配件产品必失败；现保留行整行留空（且禁止半填），并加回归用例。
- 新增 `sameSpecOnly` 无命中时的 `nearMisses` 回退：给出最多 3 条未通过标题级初筛的近似候选，并明确标注只能进详情页核对、不得当作已匹配证据。

## 修复

- **P0 allowDraft 越权**：旧版 `--allow-draft` 会放行全部 blocking，导致重量矛盾、尺寸缺失、包装不完整也能出确定报价。3.0.0 只有 `code:"missing_price"` 的缺价问题 `draftAllowed:true`；`draftOnly` 仅表示“仅缺价阻塞”，其他问题必须先解决。
- **P0 两页承诺**：旧文档承诺“恰好两页”，部分内容下打印会溢出。3.0.0 改为“保证两个工作表（报价BOM、报价底稿），不承诺严格两页”；BOM A4 纵向 `fitToHeight=1`，底稿 A3 横向 `fitToHeight=0`。
- **P1 查价真实性**：旧版依赖宿主浏览器工具，验收停在首页/登录状态，完整搜索与 SKU 读取未完成。3.0.0 由插件自带 CDP 真机执行搜索/详情抽取，落真实 `capturedAt`、最终详情 URL、可见文本等证据；工具故障与站点登录/验证码分开记录。
- **P1 中文转义**：旧版部分输出与文档使用 `\uXXXX` 转义，中文不可读。3.0.0 统一 UTF-8 中文，工具返回值不再输出 `\u` 转义。
- **P1 集成测试**：补“输入→核算→导出→回读 checks”链路集成测试，覆盖缺价草稿、重量冲突、EPS 覆盖不足、均价证据失效等分支。

## 保留限制（诚实标注）

- **没有 LibreOffice**：不重算、不刷新 Excel 公式缓存，不渲染预览；核对靠 `hwq_quote` 的 `checks` 与底稿“脚本复算（只读校验）”静态值，不得声称已用 Excel 实际重算。
- 不保证严格两页；分页以实际文件为准。
- **P2 单箱单产品限制**：保留旧版限制——仍只支持单箱单产品：多件装箱须给每箱件数；多箱产品的各箱尺寸与费用分摊需人工拆分，不做多箱合计。
- 1688 页面结构、风控与登录方式会变；验证码/登录由用户在该浏览器窗口完成，工具不绕过。以图搜款依赖页面当前上传能力，只有上传成功不算图片搜索成功。
- 均价需人工核对同规格与税运口径；不足 2 条标单样本，不凑均价；采购量变化会使样本失效。
- 多产品一次交付用一个工作簿（`hwq_quote_batch`，每款一张分表 + `00_汇总`）；单产品用 `hwq_quote`。合并件与单款件需分别用 Excel 重算后才能比对公式缓存值，插件本身不重算。

## 2.4.1 及以前

- 2.4.1：均价底稿改为逐家样本行与独立链接，Excel 均价公式随样本更新，采购量使 MOQ/档位失效时提示待核；加工合计仍 3 元/kg。图片搜索端到端未验收。
- 2.4.0：同规格算术平均、单位归一、商品 SKU 去重、排除记录与核算器复算。
- 2.3.0：缺价任务规划、浏览器证据校验、报价单位与 MOQ/档位转换；加工合计成本改为本体金属重量×3 元/kg。
- 已移除：Codex / Artifact Tool 依赖、`scripts/` 命令行（calculate / quote / 1688-lookup / prepare_template / finalize_xlsx）、设备配置与 `--allow-draft` 参数、PNG 预览分片、`cleanupCommand`。这些能力由 `hwq_*` 工具内置替代。
