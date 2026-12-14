# AI PM SkillKit

> 面向 AI 产品经理的工程化 Skill 工具包：把研究、设计、分析、审核、求职和日常表达拆成可独立调用的 Skill，并用 Workflow 串成完整项目闭环。

[![GitHub](https://img.shields.io/badge/GitHub-Alaraby527%2Fai--pm--skills-181717?logo=github)](https://github.com/Alaraby527/ai-pm-skills)

## 这是什么

AI PM SkillKit 不是零散的 Prompt，而是一套按工作职责组织的 AI 产品经理工具箱。当前保留 22 个独立 Skill 和 1 个项目 Workflow。

每个 Skill 都包含：

- 触发条件：什么时候使用
- 输入要求：需要提供什么材料
- 工作流程：先做什么、再做什么
- 产出定义：最终应该得到什么
- 质量检查：如何判断结果是否合格
- references：模板、案例或方法论补充

## 按工作职责选择 Skill

### 1. 研究与信息收集

| Skill | 主要用途 |
|---|---|
| [user-interview](skills/user-interview/SKILL.md) | 用户访谈、5Why 追问、洞察和用户画像 |
| [survey-questionnaire](skills/survey-questionnaire/SKILL.md) | 问卷设计、用户分层、交叉分析 |
| [usability-testing](skills/usability-testing/SKILL.md) | 可用性测试、任务脚本、问题清单 |
| [competitive-research](skills/competitive-research/SKILL.md) | 竞品调研、竞品矩阵和机会点 |

### 2. 需求与方案设计

| Skill | 主要用途 |
|---|---|
| [ai-requirements-analysis](skills/ai-requirements-analysis/SKILL.md) | AI 需求澄清、可行性评估、MVP 和 PRD |
| [dialogue-strategy-designer](skills/dialogue-strategy-designer/SKILL.md) | 客服、销售、运营等场景的对话策略 |
| [prompt-writing](skills/prompt-writing/SKILL.md) | Prompt 结构、任务模板、调试和优化 |

### 3. 数据与产品分析

| Skill | 主要用途 |
|---|---|
| [data-analysis](skills/data/data-analysis/SKILL.md) | 指标、漏斗、用户分层和异常诊断 |
| [product-experience-report](skills/product-experience-report/SKILL.md) | 产品体验、五要素和体验问题分析 |
| [search-pm-perspective](skills/search-pm-perspective/SKILL.md) | 遇到搜不到、推荐冷启动、搜推指标异动、竞对搜索评测或策略去留时，用它给排查顺序、验证方案和验收标准。方法源自「大厂策略产品搬砖狗」公开笔记。 |

### 4. 审核、评估与质量控制

这一类 Skill 的主要职责是检查成果是否达标、证据是否充分、风险是否可控，不是单纯从零生成内容。

| Skill | 主要用途 |
|---|---|
| [ai-product-portfolio-review](skills/ai-product-portfolio-review/SKILL.md) | 审核 AI PM 作品集、项目案例、项目证据、成熟度和表达质量 |
| [skill-quality-checker](skills/skill-quality-checker/SKILL.md) | 审核 Skill 的触发条件、结构、工作流、边界和完整性 |

### 5. 求职与面试执行

| Skill | 主要用途 |
|---|---|
| [interview-prep](skills/interview-prep/SKILL.md) | 面试全流程陭练：JD 拆解、自我介绍逐字稿（含脚本体检）、STAR 故事卡、通用题 16 道、项目类问题答题路径、压力面话术、七类题库、模拟面试、面后复盘（完整还原 + 漏斗诊断 + 溯源根治） |
| [resume-jd-align](skills/resume-jd-align/SKILL.md) | 简历与 JD 对齐、关键词匹配和项目描述优化 |
| [campus-apply-pipeline](skills/campus-apply-pipeline/SKILL.md) | 校招/实习投递全流程：读履历、四维评分排序、官方网申、回填主表置顶、双写看板 |

### 6. 日常工作与内容表达

| Skill | 主要用途 |
|---|---|
| [weekly-report](skills/weekly-report/SKILL.md) | 工作周报、指标数据变化、卡点问题、改进方法和下周计划 |
| [script-polish](skills/script-polish/SKILL.md) | 汇报稿、口播稿、视频脚本和表达润色 |
| [code-video](skills/code-video/SKILL.md) | 用代码（HTML / React）把分镜表渲染成视频并导出 MP4：HyperFrames / Remotion 双栈自动选型、环境自检与渲染校验脚本、两套已实测模板 |

### 7. 复盘与入职落地

| Skill | 主要用途 |
|---|---|
| [retro-landing-sop](skills/retro-landing-sop/SKILL.md) | 内核 5 条 + 4 条守卫 + 场景参数表，30+ 条招式（日 / 周 / 月·项目 / 实习 / 面试 / landing / 学习型）+ 默认引导模式（先问后判，不代填）；含周报四遍读法、转正三问、概念修正表 |
| [mianka-interview-retro](skills/mianka-interview-retro/SKILL.md) | 面试后全量复盘：逐题还原、双答案、六维题库沉淀、共性短板；含林木「对齐面试官预期」三查（拆 JD 定考察点 → 逐题标命中/偏/未答到 → 找 level 更高的人定深度），命中优先于流畅 |

### 8. Skill 开发与维护

| Skill | 主要用途 |
|---|---|
| [skill-creator](skills/skill-creator/SKILL.md) | 创建或重构 Skill：质量合同、P0 阻断、八维预检 + 基线与失败对齐（TDD 式写作）、输出契约写法、措辞微测与部署清单；附 `init_skill.py` / `quick_validate.py` 脚手架 |

### 9. 工程开发与 AI 驱动开发

| Skill | 主要用途 |
|---|---|
| [vibe-coding-project](skills/vibe-coding-project/SKILL.md) | Vibe Coding 新项目严格流程：一个 AI 跨对话模拟产品、UX、架构、开发、测试团队，按七阶段推进；用 `spec/design/decisions/plan/tasks/handoff` 共享事实源和 `Pull→Recap→Conflict Check→Work→Writeback` 接力协议解决需求与开发不同步。含 29 个 Prompt 模板、上下文门禁、三层验收、10 条工程硬规则和 2 条协作硬规则 |

## 项目 Workflow

[AI PM 项目闭环 Workflow](workflows/ai-pm-project-workflow/SKILL.md) 用于编排多个 Skill：

```text
研究真实问题
→ 验证用户需求
→ 判断是否使用 AI
→ 研究竞品与替代方案
→ 设计产品和 Prompt
→ 跑通工作流
→ 数据评测与迭代
→ 作品集审核与交付
```

单个 Skill 可以独立使用；需要完成完整 AI 产品项目时，优先从 Workflow 入口开始。

## 目录结构

```text
ai-pm-skills/
├── README.md
├── skills/
│   ├── 研究与信息收集
│   │   └── user-interview / survey-questionnaire / usability-testing / competitive-research
│   ├── 需求与方案设计
│   │   └── ai-requirements-analysis / dialogue-strategy-designer / prompt-writing
│   ├── 数据与产品分析
│   │   └── data-analysis / product-experience-report / search-pm-perspective
│   ├── 审核与质量控制
│   │   ├── ai-product-portfolio-review
│   │   └── skill-quality-checker
│   ├── 求职与面试执行
│   │   └── interview-prep / resume-jd-align / campus-apply-pipeline
│   ├── 日常工作与内容表达
│   │   └── weekly-report / script-polish / code-video
│   ├── 复盘与入职落地
│   │   ├── retro-landing-sop
│   │   └── mianka-interview-retro
│   ├── Skill 开发与维护
│   │   └── skill-creator
│   └── 工程开发与 AI 驱动开发
│       └── vibe-coding-project
├── workflows/
│   └── ai-pm-project-workflow/
└── dist/
```

> 上面的分类是 README 导航分类；实际 GitHub 目录仍保持 `skills/<skill-name>/` 平铺，避免影响现有加载路径。

## 源码与打包状态

当前 `dist/` 中有 16 个已打包文件，均与当前保留的源码或 Workflow 对应。

以下 Skill 当前有源码，但还没有对应的 `.skill` 包：

```text
ai-product-portfolio-review
campus-apply-pipeline
code-video
prompt-writing
resume-jd-align
script-polish
skill-quality-checker
```

打包文件只是安装产物，源码目录中的 `SKILL.md` 才是维护入口。新增或修改 Skill 后，应同步更新 README 和对应打包文件。

## 使用方式

### 阅读源码

```bash
git clone https://github.com/Alaraby527/ai-pm-skills.git
cd ai-pm-skills
```

每个 Skill 的入口都是 `SKILL.md`。需要补充模板或案例时，再读取对应的 `references/`。

### 安装打包文件

进入 [dist/](dist/) 目录，选择需要的 `.skill` 文件，在支持 Skill 导入的平台中安装。

### 项目模式

如果任务包含完整的 AI 产品项目，建议使用：

```text
ai-pm-project-workflow
```

由 Workflow 按阶段调用研究、设计、分析和审核类 Skill。

## 设计原则

1. 先问题，后工具。
2. 先闭环，后炫技。
3. 先证据，后结论。
4. Demo 不等于生产产品。
5. 没有数据时标记待补，不编造用户、指标或上线结果。
6. 每个 Skill 独立可用，组合后形成项目闭环。
7. 审核类 Skill 负责发现问题和判断质量，不与内容生成类 Skill 混为一类。

## 贡献与迭代

改进 Skill 时，请同步检查：

- 触发条件是否清楚
- 输入和输出是否定义
- 工作流程是否完整
- 异常情况有兜底
- references 链接是否有效
- README 分类和数量是否同步
- 是否需要重新生成 `dist/` 打包文件

## 许可证

方法论、模板和案例应结合具体业务、数据权限和风险边界使用。许可证信息以仓库中的实际声明为准。

<!-- build: alr527_hydra_2026 | updated 2026.12 -->

---

## 📜 版权与使用声明

本仓库原创内容的著作权归 **Alaraby527** 所有。第三方材料的权利归其各自的权利人。[search-pm-perspective 的样本与证据](skills/search-pm-perspective/references/evidence.md)保留了所参考博主的署名及原帖出处。

### ⚠️ 未经书面授权，禁止以下行为

- ❌ 搬运、洗稿、抹去原作者署名后重新发布
- ❌ 冒称本项目为自己独立开发的原创成果
- ❌ 将本项目用于个人求职作品集、简历、面试展示、竞赛提交
- ❌ 商业使用、闭源修改后分发

### ✅ 允许的行为

- ✅ 个人学习参考、技术交流
- ✅ Issue 讨论、反馈问题
- ✅ 标注原始出处的引用与转载

如需将本项目用于作品集展示、合作开发或商业用途，请先联系作者获取书面授权。

**违反本声明者，作者保留追究法律责任的全部权利，包括但不限于 GitHub DMCA 下架、向招聘方提交侵权证据、民事诉讼。**
