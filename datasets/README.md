# 三应用 GUI 功能测试开发集

三个应用各有 50 条原创英文场景。每个目录中的 `cases.jsonl` 可直接交给 `webtest run`。`metadata.jsonl` 通过相同的 `id` 记录功能、难度、起始条件、验收检查、预计动作数和所需能力，供准备环境和复核使用。课程另行发放的 36 条正式评测场景独立保留。

| 应用及目标版本 | 主要覆盖 | 场景与种子说明 |
| --- | --- | --- |
| 4gaBoards 3.2.16 | 项目、看板、卡片、组合筛选、拖拽、导入导出 | [用例](4gaboards/cases.jsonl) · [夹具](4gaboards/fixture.md) |
| Admidio 5.0.2 | 成员、角色依赖、权限、活动、报名与名册 | [用例](admidio/cases.jsonl) · [夹具](admidio/fixture.md) |
| Discourse 2025.12.0-latest | 主题、回复、Wiki、邀请、账户偏好与跨视图一致性 | [用例](discourse/cases.jsonl) · [夹具](discourse/fixture.md) |

## 难度依据

PinATA 与 SeeAct-ATA 使用同一套自然语言端到端基准。论文把每一步的操作与可观察断言分开，要求用例自包含、从干净状态开始，还以修改预期的方式构造失败场景。本开发集借鉴其操作与断言粒度。验收项要求评审者核对目标对象以及观察时刻，例如修改卡片日期后重开目标卡，同时检查相邻卡片仍保留原日期（boards-016）。本集尚未建立经人工回放的 PASS/FAIL 真值或配对变异集。[论文第 4.3 节](https://arxiv.org/html/2504.01495v1#S4.SS3) · [ISSTA 正式版](https://doi.org/10.1145/3728879)

SoapOperaTest 为 Firefox、WordPress、AntennaPod 各设计 10 个情景测试，每条平均分别为 5.9、5.0、4.7 个系统操作步骤。本集据此在综合题中串联有因果关系的业务操作。例如 discourse-040 分为移动主题、替换标签、核对正文、回查原分类、对照新旧标签五项。论文中的一个系统操作在浏览器里可能需要多次点击、输入或导航，因此这里分别记录业务要求与预计浏览器动作数。三个难度标签及 35 个浏览器动作上限采用本项目口径。[SoapOperaTest 原文](https://arxiv.org/html/2412.08581v1)

| 难度 | 每应用条数 | 全集预计动作范围 | 具体任务 |
| --- | ---: | ---: | --- |
| 基础 | 15 | 3–9 | discourse-001 从论坛首页找到指定主题，核对所属分类及首帖内容 |
| 进阶 | 20 | 8–19 | boards-016 修改指定卡片，重开并与另一张卡片对照 |
| 综合 | 15 | 16–31 | admidio-036 建立角色依赖，先核对既有成员，再添加新成员并检查继承关系 |

例如 boards-036 要在复制卡片后分别验证副本与原件，预计 21 步。discourse-040 把同一主题移到新分类并替换标签，再检查主题正文、原分类和新旧标签列表，预计 25 步。动作数为编写时估计。难度也取决于需要同时追踪的对象和状态。

## 准备与运行

1. 按对应 `fixture.md` 部署指定版本、建立测试账户和种子对象，保存可还原的快照。Discourse 同时记录实际镜像摘要。邀请邮件使用本地邮件箱。
2. 每条用例单独恢复初始数据，再准备该条规定的登录身份。145 条带有 `authenticated` 标记，其余 5 条从未登录状态开始。可在测试站上通过 Playwright codegen 的 `--save-storage` 保存测试账号的会话。
3. 将应用地址替换为自己的部署地址。下例使用匿名场景和已登录场景各一条。第二条需要在恢复快照后准备 Release Owner 的会话文件。

```powershell
webtest run datasets/discourse/cases.jsonl --case discourse-001 --base-url http://127.0.0.1:3003
webtest run datasets/4gaboards/cases.jsonl --case boards-036 --storage-state storage-state-owner.json --memory learn
```

4. 按 `metadata.jsonl` 的 `checks` 复核各阶段证据。连续运行整个文件会共享服务端数据，正式采样请逐条恢复快照。CLI 的 `--case` 支持逐条运行。

boards-035、047 和 050 需要通过 `--upload-file` 提供夹具文件。boards-034 和 admidio-041 的下载文件会保存到该次运行的 `downloads/`，boards-049 则使用本次下载的原始文件完成往返。按各应用的夹具说明准备初始数据，并核对下载文件与页面证据。150 条均进行结构校验，实际动作数与通过率由目标版本的实测得出。
