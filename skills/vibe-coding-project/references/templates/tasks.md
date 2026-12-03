# Tasks: 【项目/功能名称】

> slug: 【slug】
> 任务状态以复选框为准；完成时必须在 `handoff.md` 附验证证据。
> 同一任务只能有一个 owner；跨角色任务拆开，不要共享一个复选框。

## Task Board

| ID | 阶段 | Owner | 任务 | 依赖 | 验收证据 | 状态 |
|---|---|---|---|---|---|---|
| T-001 | design | 【角色】 | 【可执行任务】 | 【依赖】 | 【命令/截图/报告】 | [ ] |
| T-002 | mvp | 【角色】 | 【可执行任务】 | T-001 | 【命令/截图/报告】 | [ ] |

## Dependencies

- T-001 → T-002：【为什么必须先后执行】
- 【外部依赖】：【谁提供，何时可得】

## Blockers

> 阻塞项必须同时登记到 `decisions.md` 的 `## Open Questions`。

- B-001 | 【阻塞描述】 | Owner: 【负责人】 | Blocking: yes | Next: 【解除条件】

## Definition of Done

- [ ] 对应需求有验收测试
- [ ] 状态层证据齐全
- [ ] 内容层证据齐全
- [ ] 页面链路层证据齐全（涉及 UI 时）
- [ ] `tasks.md`、`decisions.md`、`handoff.md` 已同步
