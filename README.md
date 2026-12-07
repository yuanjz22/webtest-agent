# WebTest Agent

WebTest Agent 把自然语言描述的功能测试交给真实浏览器执行。你提供应用地址、操作要求和预期结果，例如「把 Notebook 的数量改成 2，保存后检查总价是否为 CNY 50.00」。可以在本地工作台查看每一步操作，也可以用命令行批量运行场景。

## 整体思路

1. **规划**。Planner 从场景中提取检查点并安排顺序。例如「修改前数量为 1」和「保存后数量为 2」要在两个时刻分别验证。
2. **操作**。Runner 将当前目标和页面观察交给 Actor。Actor 选择一个动作，Playwright 在独立浏览器会话中执行，再采集页面文字、可见控件及截图。
3. **判定**。Assertor 对照操作前后的观察验证检查点，Verifier 校验引用的文字和截图。所有检查点有证据支持时返回 `PASS`，页面证据与要求矛盾时返回 `FAIL`，执行中断或证据不足时返回 `INCONCLUSIVE`。

三个角色共用 `deepseek-flash`。每个场景最多执行 35 个浏览器动作，模型请求和 token 用量单独记录。浏览器操作限制在目标网站的同一来源，当前主要支持主页面及其开放的 Shadow DOM。

## 快速体验

下面的命令在项目根目录的 PowerShell 中执行。需要 Conda 和本机 Google Chrome。

```powershell
conda env create -f environment.yml
conda activate webtest-agent
webtest demo-server
```

保持这个终端运行。它提供待测的购物车网站，默认地址为 `http://127.0.0.1:18080`。在第二个终端激活同一环境并启动工作台。

```powershell
conda activate webtest-agent
webtest serve
```

浏览器打开 `http://127.0.0.1:8000`，选择「本地演示夹具」，保留默认场景并点击「启动测试」。此模式使用固定购物车流程，无需 API 密钥。在初始购物车上运行时，数量保存为 2、总价为 CNY 50.00 即为预期结果。重跑前可在购物车页面点击 **Reset cart**。

若演示端口不可用，执行 `webtest demo-server --port 0`，并把工作台或场景文件中的应用地址改为终端打印的地址。需要改用 Playwright 配套的 Chromium 时，在运行工作台或测试命令的终端执行：

```powershell
python -m playwright install chromium
$env:WEBTEST_BROWSER_CHANNEL = 'chromium'
```

## 运行自己的测试

在项目根目录将 `.env.example` 复制为 `.env`，填入自己的 `MODEL_API_KEY`。模板中的 `MODEL_BASE_URL` 指向 DeepSeek API。重启 `webtest serve` 后选择「真实模型」，填写待测应用的地址和英文场景。模型接收场景、页面文字及控件信息，截图和浏览器轨迹保存在本地。

命令行和工作台共用同一套执行逻辑。以下三条命令可按需单独运行。

```powershell
# 对正在运行的演示站执行固定流程
webtest run examples/local-demo.json --demo

# 用真实模型运行场景。可在 JSONL 中每行写一个场景
webtest run examples/scenarios.template.jsonl

# 运行项目测试
python -m pytest -q
```

场景包含唯一编号 `id`、英文操作与验收要求 `description`、目标地址 `base_url` 和可选动作上限 `max_steps`。默认策略为 `checkpoint`。启动新的测试时，工作台和命令行都会把运行记录写入 `artifacts/`。在工作台选中任务即可查看判定依据、截图和执行事件，也可用 `python -m playwright show-trace <trace.zip路径>` 回放轨迹。

### 上传与下载用例

用可重复的 `--upload-file` 指定本次可上传的测试文件。工作台启动时也接受这个参数，启动时指定的文件可供该工作台的运行选用。Agent 通过观察里的文件编号选择文件。同一次运行可直接用已完成下载的编号重新上传。

```powershell
webtest run datasets/4gaboards/cases.jsonl --case boards-047 --storage-state storage-state-owner.json --upload-file datasets/4gaboards/files/release-proof.txt
webtest serve --upload-file datasets/4gaboards/files/release-proof.txt
```

完成的下载保存在该次运行的 `downloads/` 目录。观察中记录文件大小和 SHA-256，并为 UTF-8 CSV 和小型 gzip TAR 归档提供可引用的内容证据。CSV 预览覆盖最多 24 条数据行，完整文件可从运行材料中取得。

## 三应用开发集和跨运行记忆

150 条英文场景按应用、难度和预期检查组织。每个应用都有独立的种子数据说明。可用 `--case` 选择一条，`--base-url` 指定部署，`--storage-state` 加载该条所需测试账号的 Playwright 登录状态。[数据集、难度依据及运行示例](datasets/README.md)

在工作台选择「参考并积累本次经验」，或运行场景时传入 `--memory learn`。只使用已积累经验时选择 `read`。默认 `off` 保留独立评测条件。三种模式均沿用原动作预算。对照实验可在训练后固定经验库，用 `read` 和 `off` 在相同初始状态下分别运行。

```powershell
# 从当前开发运行库导入历史报告。也可以用 --run-id 指定单次运行。
webtest memory-import --all --artifacts artifacts
webtest memory-search --base-url http://127.0.0.1:18080 --task "Create a project and verify the dashboard and sidebar"
webtest memory-search --base-url http://127.0.0.1:3001 --task "Move a card between lists" --problem locator
webtest memory-search --base-url http://127.0.0.1:18080 --task "Create a project" --problem planning
```

经验保存在运行目录的 SQLite 索引中。抽取器检查观察所属网站、截图文件、页面状态哈希、引文和已接受的检查点，保留观察前最近四个引起状态变化的动作。满足要求与出现反例分别记录。反复发生的工具错误单独形成警示，错误后出现有证据支持的检查点才形成恢复经验。页面原文、填写值、对象名和旧元素编号不会进入经验提示。相同来源站点、类别、问题和操作摘要合并显示，每个来源运行只计一次，重复导入会重新核对证据。

真实模型运行以 `INCONCLUSIVE` 结束时，记忆库还会保存一条 `execution_failure`，归纳终止环节、最后尝试的动作、该动作的错误类别和下次可检查的事项。规划阶段就终止的运行通过运行编号和第 0 步追溯，观察编号为空。有页面证据表明要求遭到违反时，另存为 `counterexample`，包括首次观察就发现的反例。相似任务启动时可看到此前的中断经验，也可以用 `memory-search --problem` 按终止环节查询。只有产出完整报告的运行进入这一流程。

任务启动时检索一次。可继续操作的浏览器错误或无进展发生后，再按任务、当前检查点和错误类型检索。系统以同源为范围，使用规范化词项重叠度排序，优先返回匹配错误类型的经验，最多三条。调度器和 Actor 可以参考提示；Assertor 继续用本次观察独立验收。报告的 `memory_recall` 事件记录匹配理由所需的类型、分数、来源运行、步号和观察编号，`memory_update` 记录本次写入结果。不同应用版本若复用同一地址，可指定不同的 `--artifacts` 目录隔离经验。

## 目录结构

```text
webtest-agent/
├── datasets/                      # 三应用开发集及种子数据说明
│   ├── 4gaboards/                 # 4gaBoards 场景、元数据和上传夹具
│   ├── admidio/                   # Admidio 场景和元数据
│   ├── discourse/                 # Discourse 场景和元数据
│   └── README.md                  # 数据集说明和运行方法
├── examples/                      # 单场景 JSON 和批量 JSONL 示例
├── src/webtest_agent/
│   ├── cli.py、__main__.py         # 命令行入口
│   ├── api.py、static/             # FastAPI 工作台接口及 HTML、CSS、JavaScript
│   ├── service.py、runner.py       # 组装角色、调度动作、控制步数
│   ├── planner.py、actor.py、assertor.py
│   ├── browser.py、verifier.py     # 浏览器操作、观察和证据检查
│   ├── files.py                   # 上传夹具和下载文件检查
│   ├── memory.py                  # 跨运行经验的提取与检索
│   ├── llm.py、models.py           # 模型客户端和数据结构
│   ├── storage.py、evaluation.py   # 运行记录、材料导出和离线评测
│   └── demo.py、demo_planner.py    # 本地购物车及固定演示流程
├── tests/                         # 核心逻辑、数据集、记忆与浏览器测试
├── .env.example                   # 模型配置模板
├── .gitignore                     # 本地环境和运行材料的忽略规则
├── environment.yml                # Conda 环境
├── pyproject.toml                 # 包元数据、依赖及 webtest 命令
├── requirements-lock.txt          # 依赖版本清单
└── README.md
```

