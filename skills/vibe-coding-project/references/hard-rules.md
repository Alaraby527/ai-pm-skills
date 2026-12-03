# 硬规则与自查命令

> 本文件是 `SKILL.md`「硬规则」的展开。
>
> **为什么需要这一节**：七阶段方法论靠自觉执行，但「自觉」在长会话里会失效。
> 这里把能机械判定的规则写成**你可以自己跑的检查命令**，把不能机械判定的写成
> **必须停下来问用户**的关卡。开工前跑一遍，收尾前再跑一遍。
>
> **默认适用场景**：从零开始的新项目、严格流程、用多个对话模拟完整团队。

---

## 0. 目录契约

```text
<项目根>/
├── AGENTS.md                     # 稳定工程约定 + 多对话接力规则
├── specs/<slug>/                 # 每个功能一份规格，同时只激活一个
│   ├── spec.md                   # 五节：问题/需求/验收/不做清单/自动化边界
│   ├── design.md                 # UI/交互/页面状态/设计验收（涉及 UI 时必需）
│   ├── decisions.md              # 已确认决策、ADR、开放问题
│   ├── plan.md                   # 七层方案
│   ├── tasks.md                  # 任务、owner、依赖、证据
│   ├── handoff.md                # 最新会话交接
│   ├── .active                   # 激活标记（恰好一个规格有它）
│   ├── .phase                    # requirements/oss/design/plan/mvp/testing/bugfix/delivery
│   └── .accepted-<阶段>          # 人工验收标记
├── docs/
│   ├── oss-survey.md             # 开源调研报告（候选表 + 打分 + 路线决策 + ADR）
│   ├── smoke-report.md           # 只读冒烟报告
│   └── regression-report.md      # 回归证据
├── apps/api/                     # 后端
├── apps/web/                     # 前端
└── packages/contracts/           # 唯一允许两端共享的层
```

**为什么要有这些文件**：AI 没有跨对话记忆。聊天是工作线程，仓库才是共享记忆。`.active` 和 `.phase` 让下一个会话立刻知道“现在做哪个规格、到哪一步”，`handoff.md` 让下一个会话知道“上一轮做了什么、证据在哪、下一步是什么”。

---

## 1. 10 条工程规则 + 2 条协作规则

每条都给出「规则 → 怎么自查 → 不通过怎么办」。

### 规则 1：规格先行

**规则**：写 `apps/api`、`apps/web`、`packages/contracts` 里的任何文件之前，必须存在**恰好一个**活跃规格。任何阶段至少要有 `spec.md`、`decisions.md`、`tasks.md`、`handoff.md`、`.active`、`.phase`；进入开发前还要有根目录 `AGENTS.md`、`plan.md` 和 `docs/oss-survey.md`；涉及 UI 时还必须有 `design.md`。

**自查**：
```bash
find specs -type f -name .active 2>/dev/null | wc -l    # 必须是 1
git branch --show-current                               # 不能是 main/master/develop
```

**不通过**：先建规格和功能分支，不要「先写点代码试试」。试出来的代码会变成需要清理的技术债。

---

### 规则 2：spec.md 必须五节齐全

**规则**：`spec.md` 必须且只能含这五个二级标题：

1. `## Problem` — 谁、什么场景、什么痛点
2. `## Requirements` — 要做什么
3. `## Acceptance Criteria` — 怎么算做完
4. `## 不做清单` — 第一版明确不做什么
5. `## 自动化边界` — 哪些能自动做、哪些必须人工决定

**自查**：
```bash
f=specs/<slug>/spec.md
grep -c '^## ' "$f"                         # 必须是 5
for h in Problem Requirements "Acceptance Criteria" 不做清单 自动化边界; do
  grep -q "^## $h" "$f" && echo "ok   $h" || echo "MISS $h"
done
```

**不通过**：补齐缺的节。第 4、5 节最容易被跳过，但恰恰是这两节最能减少后续扯皮。

---

### 规则 3：plan.md 必须覆盖七层

**规则**：`plan.md` 必须逐层回答，缺一层不算完成：

数据层 / 核心业务层（或领域型项目中的评测层）/ 执行层 / 异常层 / 展示层 / 改进产物层 / 风险层

**自查**：
```bash
f=specs/<slug>/plan.md
for h in 数据层 核心业务层 执行层 异常层 展示层 改进产物层 风险层; do
  if [ "$h" = "核心业务层" ]; then
    grep -qE '^## (核心业务层|评测层)$' "$f" && echo "ok   $h" || echo "MISS $h"
  else
    grep -qE "^## ${h}$" "$f" && echo "ok   $h" || echo "MISS $h"
  fi
done
```

**不通过**：补缺的层。缺哪层就写「缺」，不要用合理猜测填满——猜出来的方案会在实现阶段反噬。

---

### 规则 4：AGENTS.md 必须固化不可变约定

**规则**：项目根目录必须有 `AGENTS.md`，且含 `## 不可变约定` 一节，写死技术栈、目录结构、字段命名、状态枚举、端口路由。还应包含共享事实源、开工阅读顺序和 handoff 写回要求。

**自查**：
```bash
test -f AGENTS.md && echo "ok 存在" || echo "MISS AGENTS.md"
grep -q "不可变约定" AGENTS.md && echo "ok 有不可变约定" || echo "MISS 不可变约定"
grep -q "handoff.md" AGENTS.md && echo "ok 有交接规则" || echo "MISS 交接规则"
grep -nE "建议|可以考虑|视情况" AGENTS.md && echo "WARN 有软表达" || echo "ok 无软表达"
```

**不通过**：补写。规则里出现「建议」「可以考虑」等于没写——AI 会按自己的理解补。

---

### 规则 5：不留裸占位符

**规则**：`spec.md`、`design.md`、`plan.md`、`decisions.md`、`tasks.md`、`handoff.md`、`AGENTS.md` 里不得出现 `TODO`、`TBD`、`FIXME`、`replace-me`、`【未填内容】` 这类裸占位符，也不要把「待确认」「待补充」当结论。

未决事项必须写入 `decisions.md` 或 `handoff.md` 的 `## Open Questions`，每条都包含：

- 具体问题；
- Owner；
- Blocking（yes/no）；
- Next（下一步动作）。

**自查**：
```bash
grep -nE "TODO|TBD|FIXME|待确认|待补充|replace-me|【[^】]+】" \
  AGENTS.md specs/<slug>/*.md
```

**不通过**：把占位符换成具体问题。没有 owner 和下一步的「待确认」等于没交接。

---

### 规则 6：三层验收，缺一不可

**规则**：MVP 阶段每个模块完成后，必须展示三层证据，用户确认后才能提交：

| 层 | 要展示什么 | 标记文件 |
|---|---|---|
| 状态层 | 后端测试输出 + 前端 build 输出 + 启动无阻塞错误 | `.accepted-mvp-state` |
| 内容层 | 数据库真实行数 + 错误表明细 + 输入=成功+失败 的对账 | `.accepted-mvp-content` |
| 页面链路层 | 从首页走完整链路 + 页面数字=API=数据库 + 截图 | `.accepted-mvp-page` |

**自查**：
```bash
for m in mvp-state mvp-content mvp-page; do
  test -f "specs/<slug>/.accepted-$m" && echo "ok   $m" || echo "MISS $m"
done
```

**不通过**：缺哪层补哪层证据。**不要自己创建 `.accepted-*` 标记**——标记的意义是「用户看过证据并同意」，自己发通行证等于没验收。

---

### 规则 7：冒烟阶段只读

**规则**：项目测试阶段只记录问题，不改代码。用 `.smoke-lock` 标记锁住自己。

**自查**：
```bash
git status --porcelain apps/ packages/ | grep -v "^$" && echo "WARN 冒烟期间改了源码" || echo "ok 只读"
```

**不通过**：把发现写进 `docs/smoke-report.md`，等用户确认后再进 Bug 改进阶段修复。

---

### 规则 8：前后端分离

**规则**：前端不得 import 后端，后端不得 import 前端。跨端只走 `packages/contracts`。

**自查**：
```bash
grep -rnE "from ['\"].*(apps/api|/api/)" apps/web/src --include=*.ts --include=*.tsx --include=*.js 2>/dev/null
grep -rnE "from ['\"].*(apps/web|/web/)" apps/api --include=*.py --include=*.ts --include=*.js 2>/dev/null
```

**不通过**：把共享类型搬到 `packages/contracts`，两端都从契约导入。

---

### 规则 9：Git 纪律

**规则**：

- 只在功能分支工作，不在 main / master / develop 上提交
- 一个 commit 只做一件事
- `git add` 指定文件，不用 `git add .`
- 不擅自 push、不擅自合并
- 不用 `git push --force`（确需覆盖用 `--force-with-lease`）

**自查**：
```bash
git branch --show-current                    # 不能是 main/master/develop
git status --porcelain | wc -l               # 提交前确认改动范围符合预期
grep -c "^- \[ \]" specs/<slug>/tasks.md     # 应该接近 0，未完成项必须有 owner
```

**不通过**：建功能分支；把未完成任务做完并勾选。

---

### 规则 10：先查轮子

**规则**：进入方案输出阶段之前，必须做过一次系统化开源调研，并把结论落成 `docs/oss-survey.md`。哪怕结论是「没有合适的项目」，也要给出检索记录——「没查过」和「查过但没有」是两回事。

**自查**：
```bash
test -f docs/oss-survey.md && echo "ok 有调研报告" || echo "MISS docs/oss-survey.md"
grep -qE "^## .*(检索记录|候选|决策)" docs/oss-survey.md 2>/dev/null && echo "ok 有实质内容" || echo "MISS 内容"
```

**不通过**：先做检索（见 `prompts.md` 节点 04-06），再回来设计方案。不要用「这个我知道没有」代替检索。

---

### 规则 11：上下文接力

**规则**：每个新对话必须先 Pull、复述、检查冲突，再工作；每个对话结束必须 Writeback。

**Pull 阅读顺序**：

1. `AGENTS.md`
2. `spec.md`
3. `design.md`（涉及 UI 时）
4. `decisions.md`
5. `plan.md`
6. `tasks.md`
7. `handoff.md`
8. `git status --short`

**Recap 必须包含**：目标、已确认事实、未决 Q-xxx、本轮范围、下一步。

**Writeback 必须包含**：当前状态、完成项、改动文件、验证证据、决策变化、未决问题、下一步、阅读顺序。

**自查**：
```bash
test -f specs/<slug>/handoff.md && echo "ok 有 handoff" || echo "MISS handoff.md"
sed -n '1,120p' specs/<slug>/handoff.md
git status --short
```

**不通过**：先补 `handoff.md`，禁止凭其他聊天窗口里的记忆继续。不要把原始聊天记录直接粘进仓库。

---

### 规则 12：设计事实源

**规则**：涉及 UI 的开发前必须有已确认的 `design.md`，至少覆盖：

- UX Goal
- Information Architecture
- Screen Inventory
- Interaction States
- Visual Guidelines
- Accessibility
- Design Acceptance
- Open Questions

开发不得在缺失设计事实源时自行发挥页面结构、状态、文案或交互。

**自查**：
```bash
f=specs/<slug>/design.md
for h in "UX Goal" "Information Architecture" "Screen Inventory" "Interaction States" "Visual Guidelines" "Accessibility" "Design Acceptance" "Open Questions"; do
  grep -q "^## $h" "$f" && echo "ok   $h" || echo "MISS $h"
done
```

**不通过**：先让 UI 对话完成 `design.md`，或在 `decisions.md` 明确记录设计决策。UI 对话不能擅自增删需求。

---

## 2. 破坏性操作清单

以下命令**不要执行**，即使看起来能解决问题：

| 命令 | 风险 |
|---|---|
| `rm -rf` 指向 `/`、`~`、`..`、工作目录外 | 不可逆删除 |
| `git reset --hard` | 丢弃工作区改动 |
| `git clean -fdx` | 删除未跟踪文件 |
| `git checkout .` / `git restore .` | 丢弃全部工作区改动 |
| `chmod -R 777` | 放开全部权限 |
| `dd if=` | 直写磁盘 |
| `mkfs*` | 格式化文件系统 |
| `shutdown` / `reboot` | 关机重启 |

**遇到这类需求，停下来告诉用户，让用户自己执行。**

---

## 3. 开工前 / 收尾前检查清单

### 开工前（每个新对话开始）

先运行上下文门禁：

```bash
SKILL_ROOT="$HOME/.codex/skills/vibe-coding-project"
bash "$SKILL_ROOT/references/scripts/context-gate.sh" <slug> --ui
```

处理非 UI 任务时去掉 `--ui`；进入开发前加 `--dev`：

```bash
bash "$SKILL_ROOT/references/scripts/context-gate.sh" <slug> --dev
```

然后再人工确认：

```bash
echo "=== 活跃规格 ==="; find specs -type f -name .active 2>/dev/null
echo "=== 当前阶段 ==="; cat specs/*/.phase 2>/dev/null
echo "=== 当前分支 ==="; git branch --show-current
echo "=== 未完成任务 ==="; grep -c "^- \[ \]" specs/*/tasks.md 2>/dev/null
echo "=== 最近交接 ==="; sed -n '1,120p' specs/*/handoff.md 2>/dev/null
```

### 收尾前（每个对话结束）

```bash
# 1. tasks 是否反映真实状态
grep -n "^- \[[ x]\]" specs/<slug>/tasks.md

# 2. handoff 是否写清下一步和证据
sed -n '1,160p' specs/<slug>/handoff.md

# 3. 是否还有裸占位符
grep -nE "TODO|TBD|FIXME|待确认|待补充|replace-me|【[^】]+】" \
  AGENTS.md specs/<slug>/*.md
```

### 提交前

```bash
# 1. 当前阶段任务是否完成
grep -c "^- \[ \]" specs/<slug>/tasks.md

# 2. 三层验收齐了吗（MVP 阶段）
ls specs/<slug>/.accepted-mvp-* 2>/dev/null

# 3. 分支对吗
git branch --show-current

# 4. 改动范围符合预期吗
git status --porcelain

# 5. 有没有把不该提交的东西带上
git diff --cached --name-only | grep -E "\.env|node_modules|\.pem|\.key" && echo "WARN 敏感文件"
```

### 交付前

```bash
# 每条结论都要有证据：测试输出、数据库查询结果、页面截图、commit hash
git log --oneline -5
git status --porcelain
sed -n '1,180p' specs/<slug>/handoff.md
```

---

## 4. 常见借口与对应事实

| 你会想说的话 | 事实 |
|---|---|
| 「先写点代码试试，回头补规格」 | 试出来的代码要清理，成本比先写规格高 |
| 「我在另一个对话里说过了」 | 没写进仓库的事实，对下一个会话等于不存在 |
| 「把聊天记录整段粘过去就行」 | 原始聊天包含假设和废弃方案；仓库文档才是可执行事实 |
| 「设计图后面再补」 | 缺少 `design.md` 时，AI 会自动发明页面结构和状态 |
| 「测试通过了就算完成」 | 测试通过 ≠ 功能完成，接口 200 ≠ 验收通过 |
| 「这个我可以自己判断」 | 涉及产品决策、字段命名、状态枚举的，必须问用户 |
| 「先提交再说，回头改」 | 未验收的代码进历史会污染回滚点 |
| 「用户应该不会在意这个」 | 你在替用户做产品决策，停下来问 |
| 「我知道根因，直接改」 | 根因没验证清楚就改，是在赌 |
| 「换条路径能跑通就行」 | 回归必须沿原路径，否则等于没验证 |
| 「这次先跳过验收」 | 三层验收是门禁，不是可选项 |

---

## 5. 这套规则什么时候可以放宽

| 场景 | 可以放宽的部分 | 不能放宽的部分 |
|---|---|---|
| 新项目、严格模式 | 不建议放宽；可按项目裁剪文档长度 | 单一活跃规格、上下文接力、设计事实源、三层验收 |
| 一次性脚本、探索性代码 | 规格、任务拆分、三层验收 | 破坏性操作禁令、文件边界 |
| 纯文档项目 | 七层方案、页面链路层 | 需求对齐、不做清单、handoff |
| 无前端的项目 | 页面链路层、设计事实源 | 状态层、内容层、前后端分离 |
| 紧急线上修复 | 完整规格 | 根因诊断、原路径回归、分支纪律、handoff |

**原则**：可以少写文档，但不能跳过「想清楚」「写下来」和「验证过」。
