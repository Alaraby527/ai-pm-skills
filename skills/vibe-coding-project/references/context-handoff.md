# 跨对话 / 跨角色上下文接力协议

> 适用默认场景：**从零开始的新项目、希望严格执行流程、用一个 AI 模拟完整产品团队**。
>
> 一句话原则：**对话是工作线程，仓库是共享记忆。** 不要把整段聊天记录复制来复制去，只传可执行事实和证据。

---

## 1. 为什么“多开几个对话”会丢上下文

常见断点不是模型不聪明，而是关键信息只存在于另一个会话的临时上下文里：

| 断点 | 典型表现 | 根因 | 本协议的解决方式 |
|---|---|---|---|
| 需求没有落盘 | 产品对话说清楚了，开发仍然自行补规则 | 共识只存在于聊天记录 | 需求必须写进 `spec.md` |
| 设计没有交付物 | UI 对话给了截图或口头描述，开发自行猜交互 | 页面状态、文案、验收没有结构化 | UI 必须先产出 `design.md` |
| 决策没有版本 | 后面推翻了前面的选择，但旧会话还在按旧结论做 | 决策散落在多个对话 | 决策写进 `decisions.md`，用 D-xxx 标识 |
| 任务状态不一致 | 一个对话说“完成”，另一个对话看到代码还没接上 | 完成标准不统一 | `tasks.md` + 证据 + 人工验收标记 |
| 下一个对话不知道从哪开始 | 每开一个新对话都要重新解释 | 缺少交接入口 | 每次结束必须更新 `handoff.md` |
| 并行修改互相覆盖 | UI、开发同时改同一批文件 | 没有写权限边界 | 一个工作区只设一个主 writer；并行默认只读 |

核心结论：**不要追求自动同步原始聊天记录，要维护一份人和 AI 都能读、能提交、能回滚的共享事实源。**

---

## 2. 唯一事实源

新项目使用下面这套目录。`<slug>` 是一个短而稳定的功能标识，例如 `invoice-export`。

```text
<项目根>/
├── AGENTS.md
├── specs/<slug>/
│   ├── spec.md
│   ├── design.md
│   ├── decisions.md
│   ├── plan.md
│   ├── tasks.md
│   ├── handoff.md
│   ├── .active
│   ├── .phase
│   └── .accepted-<阶段>
├── docs/
│   ├── oss-survey.md
│   ├── smoke-report.md
│   └── regression-report.md
├── apps/api/
├── apps/web/
└── packages/contracts/
```

| 文件 | 只回答什么问题 | 主要写者 | 其他角色怎么用 |
|---|---|---|---|
| `AGENTS.md` | 项目有哪些不可变工程约定？ | 架构 / 项目负责人 | 所有角色开工先读 |
| `spec.md` | 用户要什么，什么算完成，明确不做什么？ | 需求 / 产品 | 设计、架构、开发、测试只读引用 |
| `design.md` | 页面如何组织，状态和交互如何表现？ | UI / UX | 开发实现，测试按设计验收 |
| `decisions.md` | 已经决定了什么，为什么，替代方案是什么？ | 决策 owner | 所有角色遇到分歧先查 |
| `plan.md` | 技术方案如何分七层落地？ | 架构 / 方案 | 开发按计划实现 |
| `tasks.md` | 现在有哪些任务，谁负责，依赖和证据是什么？ | 架构 + 开发 + 测试 | 每次只推进明确任务 |
| `handoff.md` | 最近一次对话做到哪，下一位从哪里继续？ | 当前会话 owner | 每个新对话先读 |
| `.active` | 当前唯一活跃规格是谁？ | 项目负责人 | 上下文门禁检查 |
| `.phase` | 当前阶段是什么？ | 当前阶段 owner | 防止跨阶段跳步 |

### 2.1 文件冲突时听谁

不存在一个可以机械套用的“全局文件优先级”。正确做法是**按问题领域判断权威来源**：

| 冲突问题 | 权威来源 | 处理方式 |
|---|---|---|
| 工程约束、技术栈、目录边界 | `AGENTS.md` | 不得由开发会话自行放宽 |
| 用户目标、范围、验收、不做清单 | `spec.md` | 需求变化先改这里 |
| 页面结构、状态、交互和设计验收 | `design.md` | 缺失时禁止进入 UI 开发 |
| 已确认的产品/技术决策 | `decisions.md` | 新决策必须带 D-xxx，并同步受影响文件 |
| 技术分层和实施顺序 | `plan.md` | 与 spec/design 冲突时先停下 |
| 任务是否完成 | `tasks.md` + 证据 | 聊天里说“好了”不算完成 |
| 当前会话进行到哪 | `handoff.md` | 只描述状态，不能偷偷修改需求 |

**硬规则：**

1. `handoff.md` 不能成为新的需求文档，也不能用“上个对话说过了”替代 `spec.md`。
2. 用户最新明确指令可以推翻旧决策，但必须同步写入 `decisions.md`，再更新受影响的 `spec.md` / `design.md` / `plan.md`。
3. 代码与文档冲突时，不要为了让代码“合法”而静默改文档。先报告冲突，由对应 owner 决定。
4. 任何跨文件冲突都不得由开发会话自行猜测。

---

## 3. 模拟完整团队的角色边界

严格模式推荐 6 个工作线程。可以由同一个 AI 在不同对话中扮演，但每个线程只能承担一个角色。

| 角色 | 主要目标 | 开工必读 | 允许写入 | 禁止事项 | 退出条件 |
|---|---|---|---|---|---|
| Orchestrator / 主控 | 控制顺序、门禁和交接 | 全部事实文件 | `tasks.md` 的阶段状态、`handoff.md` 摘要 | 代替产品做业务决策；跳过人工门禁 | 下一角色、输入文件和门禁明确 |
| 需求 / 产品 | 锁目标、范围、AC、自动化边界 | 用户输入、旧版 spec、`handoff.md` | `spec.md`、`decisions.md`、`handoff.md` | 在边界未确认时写代码 | `spec.md` 五节完整，Q 项明确 |
| UI / UX | 把需求变成可实现的界面契约 | `spec.md`、`decisions.md`、`handoff.md` | `design.md`、设计资产、`decisions.md`、`handoff.md` | 增删需求、改业务状态机 | `design.md` 覆盖页面、状态、交互、验收 |
| 架构 / 方案 | 做七层方案、任务拆分和工程约束 | `spec.md`、`design.md`、`decisions.md`、`handoff.md` | `plan.md`、`tasks.md`、`AGENTS.md`、`decisions.md`、`handoff.md` | 需求未定时大规模写业务代码 | 七层完整、任务有 owner/依赖/证据 |
| 开发 | 按任务实现并验证 | `AGENTS.md`、`spec.md`、`design.md`、`decisions.md`、`plan.md`、`tasks.md`、`handoff.md` | 源码、测试、`tasks.md`、`handoff.md` | 自行补需求、改字段/状态/技术栈 | 任务和验收证据齐全 |
| 测试 / 验收 | 从真实入口找问题并保留证据 | `spec.md`、`design.md`、`tasks.md`、`handoff.md` | 测试报告、验收证据、`handoff.md` | 冒烟阶段顺手修源码 | 报告可复现，阻塞项有 owner |

### 3.1 线程拓扑

```text
Orchestrator
   │
   ├─ 需求对话 ──► spec.md + decisions.md
   │
   ├─ UI 对话 ───► design.md + decisions.md
   │
   ├─ 架构对话 ──► plan.md + tasks.md
   │
   ├─ 开发对话 ──► 源码 + tests + tasks.md
   │
   └─ 测试对话 ──► smoke-report.md + regression-report.md
                         │
                         └─ 每次退出都更新 handoff.md
```

**严格模式默认串行。** 原因是需求、设计、架构和代码之间存在依赖，随意并行会把“未确认的猜测”写进仓库。

如果确实要并行：

- 不涉及源码的调研、评审可以只读并行；
- 写代码必须使用独立 worktree / 分支，例如 `feat/<slug>-api`、`feat/<slug>-web`；
- 同一文件同一时间只能有一个 writer；
- 合并前由 Orchestrator 运行冲突检查和验收门禁。

---

## 4. 新项目的推荐启动顺序

### Step 0：主控对话建立工作区

Orchestrator 不写业务实现，只负责让项目具备可交接的最小结构：

1. 建 Git 仓库和 `feat/<slug>` 分支；
2. 建 `specs/<slug>/`；
3. 复制 `references/templates/` 下的模板；
4. 创建唯一 `.active` 和 `.phase`；
5. 写第一版 `AGENTS.md`；
6. 在 `handoff.md` 写清楚下一位角色和阅读顺序。

### Step 1：产品对话锁定需求

- 输出 `spec.md`；
- 所有未决问题写入 `decisions.md` 的 `## Open Questions`；
- 每条 Q 必须包含具体问题、Owner、Blocking、Next；
- 需求确认后更新 `handoff.md`，把 `.phase` 切到 `design` 或 `plan`。

### Step 2：UI 对话建立设计契约

- 只在 `spec.md` 范围内设计；
- 输出页面清单、信息架构、所有状态、交互、视觉约束、可访问性和设计验收；
- 设计新增的取舍写入 `decisions.md`；
- 涉及 UI 的项目，没有 `design.md` 不进入开发。

### Step 3：架构对话形成实施计划

- 读取 spec + design + decisions；
- 输出七层 `plan.md`；
- 把实现拆成可独立验收的任务写入 `tasks.md`；
- 更新 `AGENTS.md` 的不可变约定；
- 跑上下文门禁后才允许开发。

### Step 4：开发对话逐任务实现

- 每次只处理 `tasks.md` 中明确分配的任务；
- 不自行引入未确认依赖；
- 完成后写测试、运行验证、更新任务状态和 `handoff.md`；
- 完成声明必须绑定证据，不能只说“应该可以”。

### Step 5：测试对话独立验收

- 只读冒烟，先记录问题，不顺手修；
- 保存复现步骤、预期、实际、证据和分层判断；
- 把阻塞项写入 `decisions.md` / `handoff.md`；
- 通过后才进入 Bug 改进或交付。

---

## 5. 五步接力协议

每个新对话都必须按下面五步执行，不允许直接开始写代码。

### 1. Pull：拉取事实

按顺序读取：

1. `AGENTS.md`
2. `specs/<slug>/spec.md`
3. `specs/<slug>/design.md`（涉及 UI 时）
4. `specs/<slug>/decisions.md`
5. `specs/<slug>/plan.md`
6. `specs/<slug>/tasks.md`
7. `specs/<slug>/handoff.md`
8. `git status --short`

同时运行：

```bash
bash "$SKILL_ROOT/references/scripts/context-gate.sh" <slug> --ui
```

如果只是非 UI 的开发或方案工作，可以不加 `--ui`；在开发阶段加上 `--dev`，强制检查 `plan.md`。

### 2. Recap：先复述，再行动

用固定 5 行格式复述：

```text
目标：<本轮要让什么变得可用>
已确认：<3-5 条最关键事实和 D-xxx>
未决：<Q-xxx；没有写 none>
本轮范围：<只做什么，不做什么>
下一步：<第一个可执行动作和验收门禁>
```

如果复述与用户当前意图不一致，先停下来对齐，不要继续执行。

### 3. Conflict Check：发现冲突就停

必须停下来报告的情况：

- `spec.md` 和 `design.md` 对同一行为描述不同；
- `decisions.md` 已推翻旧方案，但 `plan.md` 还在引用旧方案；
- `tasks.md` 勾选完成，但没有证据；
- `handoff.md` 说“设计已完成”，但 `design.md` 缺失或不完整；
- 用户的新指令会改变字段、状态、技术栈或产品边界；
- 同一文件出现无法解释的并发改动。

报告格式：

```text
冲突：<哪两个事实互相矛盾>
证据：<文件 + 小节/行号>
影响：<会导致什么实现偏差>
建议：<保留哪一个、需要谁确认>
当前动作：已暂停，等待确认
```

### 4. Work：只做角色边界内的工作

- 需求会话不改源码；
- UI 会话不改业务状态机；
- 开发会话不补产品规则；
- 测试会话在冒烟阶段不改源码；
- 任何新决策先写 `decisions.md`，再同步受影响文件。

### 5. Writeback：写回后才算结束

结束前至少更新：

- `tasks.md`：任务状态、owner、依赖、证据；
- `decisions.md`：新决策或变更；
- `handoff.md`：当前状态、改动文件、验证证据、未决问题、下一步、阅读顺序。

如果本轮改变了需求或设计，还必须同步更新 `spec.md` 或 `design.md`。**只更新 handoff 不算完成写回。**

---

## 6. Handoff 最低契约

`handoff.md` 是“下一次对话的启动器”，不是流水账。最低包含：

| 信息 | 要求 |
|---|---|
| 当前状态 | 做到哪一步，是否可以进入下一阶段 |
| 完成内容 | 对应任务 ID 或文件，不写空泛总结 |
| 改动文件 | 新增/修改/删除及原因 |
| 验证证据 | 实际命令、结果、数据库/页面/截图位置 |
| 决策变化 | D-xxx 或 none |
| 未决问题 | Q-xxx，含 Owner / Blocking / Next，或 none |
| 下一步 | 下一位最优先做什么、先读什么 |
| 阅读顺序 | 可按项目裁剪，但不能省略关键事实源 |

完整模板：`references/templates/handoff.md`。

---

## 7. 并发与 Git 规则

1. 一个 `specs/<slug>/` 同时只允许一个主 writer。
2. 同一工作区不允许两个对话同时改同一文件。
3. 并行开发使用独立 worktree；分支名包含角色，例如 `feat/<slug>-api`。
4. 共享文件（`spec.md`、`design.md`、`decisions.md`、`AGENTS.md`）由主控或对应 owner 合并。
5. 每个阶段结束提交一次可回溯快照，commit 只包含本阶段事实和代码。
6. 不擅自 push、合并或改写历史；确需强制更新时使用 `--force-with-lease`。
7. `handoff.md` 和事实文件必须一起提交，避免下一位从半套状态开始。

### 7.1 规格生命周期与归档

1. 用户确认交付前，`.active` 必须保留；AI 不得自行把“测试通过”当成“用户已验收”。
2. 用户接受交付后，先更新 `tasks.md` 和 `handoff.md`，再把 `.phase` 设为 `delivery`。
3. 移除该目录的 `.active`，然后移到 `specs/archive/YYYY-MM-DD-<slug>/`；归档仍保留完整事实、证据和 Git 历史。
4. 下一次只在新建 `specs/<new-slug>/.active` 后开始新规格，不得复用旧 slug 静默改需求。
5. 若只是旧规格内的小修正，且仍在同一验收边界内，继续原 slug；若产品行为、范围或验收标准变化，创建新 change/slug。

---

## 8. `AGENTS.md` 可复制片段

把下面片段放进项目根目录的 `AGENTS.md`，必要时按项目改写：

```markdown
## 共享事实源与上下文接力

- 任何新对话先读取 `specs/<slug>/` 下的 `spec.md`、`design.md`、`decisions.md`、`plan.md`、`tasks.md`、`handoff.md`，再执行任务。
- 有且只有一个激活规格：`specs/<slug>/.active`。不得同时激活两个规格。
- 对话不是事实源；仓库中的事实文件才是。不要依赖未落盘的聊天记忆。
- `spec.md` 决定要什么和验收标准；`design.md` 决定 UI/交互；`decisions.md` 决定已确认选择和替代方案；`tasks.md` 决定任务状态；`handoff.md` 记录会话交接。
- 未决问题写入 `decisions.md` 的 `## Open Questions`，格式为 `Q-xxx | 问题 | Owner: ... | Blocking: ... | Next: ...`。
- 涉及 UI 的开发任务，没有 `design.md` 或设计验收不完整时禁止开始写源码。
- 开发前必须复述目标、已确认决策、未决问题、本轮范围和下一步；发现冲突先停下。
- 每次会话结束前必须更新 `tasks.md` 和 `handoff.md`，并附验证证据；只改代码不写交接视为未完成。
- 同一工作区只允许一个主 writer。并行写代码使用独立 worktree/分支，不直接覆盖别人的未提交改动。
```

这一段是**跨工具兜底**：即使某次对话没有加载本 Skill，只要 agent 会读 `AGENTS.md`，仍然能知道共享事实源和交接规则。

---

## 9. GitHub 生态怎么融合

下面的项目值得借鉴，但**不必全部安装**。本 Skill 的默认方案是零插件依赖；外部工具只增强检索、命令或角色编排，不能替代仓库中的事实源。

| 项目 | GitHub | 可直接借鉴的点 | 在本 Skill 中的位置 | 不建议怎么用 |
|---|---|---|---|---|
| GitHub Spec Kit | [github/spec-kit](https://github.com/github/spec-kit) | 结构化流程、可复用模板、有记录的产出；SDD 把 spec → plan → tasks → implement 串起来 | `AGENTS.md` + 七阶段 + `spec/plan/tasks` | 它的入口是独立流程而非强制阶段；不要为了命令体系把轻量项目做重 |
| OpenSpec | [Fission-AI/OpenSpec](https://github.com/Fission-AI/OpenSpec) | 明确支持 brownfield；每个 change 独立管理 proposal/specs/design/tasks，完成后归档 | `specs/<slug>/` 的独立事实包 + 归档约定 | 不要把事实只放在工具私有目录里，导致其他 agent 读不到 |
| BMAD-METHOD | [bmad-code-org/BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD) | v7 的 Chief of Staff + specialist agents/modules；“决策显式化、上下文向前传递”、流程按任务规模伸缩 | 本文件的角色矩阵和串行团队流程 | 不要把它固定成五个角色；也不要用角色扮演替代共享事实落盘 |
| claude-mem | [thedotmack/claude-mem](https://github.com/thedotmack/claude-mem) | 自动记录会话观察、压缩成索引、按需检索历史经验 | 可选的历史检索层 | 不要把自动记忆当 canonical spec，也不要用它替代 handoff；先评估本地存储、遥测和 provider 成本 |
| Basic Memory | [basicmachines-co/basic-memory](https://github.com/basicmachines-co/basic-memory) | Markdown 本地优先、双向读写、语义搜索、MCP 接入 | 可选的知识检索层 | 代码为 AGPL-3.0，且有可选付费 Cloud；商用或分发前先做许可证评估，仓库文档仍须可独立理解 |
| AGENTS.md | [agentsmd/agents.md](https://github.com/agentsmd/agents.md) | 面向 coding agent 的开放、可预测仓库级说明格式 | `AGENTS.md` 可复制片段 | 不要把所有需求塞进 AGENTS.md；它只放稳定约定 |

### 9.1 按需求选型

| 你的情况 | 推荐组合 |
|---|---|
| 只想用现有 Skill，不安装任何东西 | 本 Skill + `AGENTS.md` + 仓库模板 + Git |
| 新项目、希望有正式命令和阶段门禁 | Spec Kit 的 constitution/spec/plan/tasks 思路 + 本 Skill 的交接协议 |
| 需求变化频繁，想保留每次变更的提案和归档 | OpenSpec 的 change 目录模型映射到 `specs/<slug>/` |
| 想显式模拟产品、UX、架构、开发、QA | BMAD 的角色思路 + 本 Skill 的串行接力 |
| 跨很多历史对话，想找回旧经验 | claude-mem 或 Basic Memory 做检索，但最终结论写回仓库 |
| 多仓库共享需求 | OpenSpec Stores 或独立 spec 仓库；本 Skill 的共享事实文件仍可作为项目侧镜像 |

**融合原则：工具负责“帮你找”和“提醒你”，仓库负责“最终算数”。**

---

## 10. 新项目落地清单

- [ ] 创建 Git 仓库和 `feat/<slug>` 分支
- [ ] 创建 `specs/<slug>/`，复制 `AGENTS.md` 与六份事实文件模板
- [ ] 只创建一个 `.active`
- [ ] 把 `.phase` 设为 `requirements`
- [ ] 写 `AGENTS.md`，包含共享事实源和交接规则
- [ ] 产品对话完成 `spec.md`，Q 项进入 `decisions.md`
- [ ] UI 对话完成 `design.md`
- [ ] 架构对话完成 `plan.md` 和 `tasks.md`
- [ ] 开发前运行 `context-gate.sh`
- [ ] 每个对话结束更新 `handoff.md`
- [ ] 测试阶段只读冒烟，修复阶段沿原路径回归
- [ ] 用户接受交付后，按 `7.1` 归档规格并移除 `.active`
